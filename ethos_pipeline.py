import asyncio
import json
import math
import os
import random
import re
import subprocess
import wave
from pathlib import Path

import edge_tts
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CUSTOM_TOPIC = os.environ.get("CUSTOM_TOPIC", "").strip()

WIDTH, HEIGHT = 1080, 1920
FPS = 30
WORK_DIR = Path("build_temp")
WORK_DIR.mkdir(parents=True, exist_ok=True)

STORY_SEEDS = [
    ("airplane_hole", "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you plug it with chewing gum"),
    ("gallium_padlock", "How one tiny drop of liquid gallium metal turns a solid aluminum padlock into crumbly wet paper"),
    ("vault_wedge", "How a teenager tricked a 10-ton steel bank vault door using nothing but a tiny yellow rubber wedge"),
    ("bullet_train", "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside mountain tunnels"),
]


def parse_json_clean(raw_text: str) -> dict | None:
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    cleaned = re.sub(r"^```(?:json)?|```$", "", cleaned, flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        return None
    blob = re.sub(r",\s*([}\]])", r"\1", match.group(0))
    data = json.loads(blob)
    beats = data.get("beats", [])
    if len(beats) < 5:
        return None
    return data


def generate_rick_script(story_type: str, topic: str) -> dict:
    system_prompt = """You are a viral YouTube Shorts scriptwriter specializing in visual-first 2.5D animated explainers (32-36 seconds total, 100% understandable even on MUTE).

Output STRICT valid JSON only. No markdown fences, no commentary.

MANDATORY 5-BEAT VISUAL STORYTELLING STRUCTURE:
- Beat 0 (Act 1 — Visual Hook, ~4.5s): Protagonist Rick tests the exact object in the scene (e.g. pressing pink chewing gum onto an airplane window pinhole, or testing a padlock/vault/train). NO dates, NO years, NO "Did you know".
- Beat 1 (Act 2 — Mockery, ~6.5s): A skeptical attendant, guard, or engineer laughs right in Rick's face.
- Beat 2 (Act 3 — Escalation, ~7.5s): Physical danger/cracking/pressure builds visibly without explaining the science yet.
- Beat 3 (Act 4 — "You see..." X-Ray Cutaway, ~10s): Starts with exact words "You see," and explains the hidden internal physics in 2 crisp sentences.
- Beat 4 (Act 5 — Physical Payoff, ~6s): Rick pokes/triggers the object and it visibly shatters/crumbles/opens in a complete, punchy final sentence ending with a period. NO dangling prepositions like "into", NO wrap-up moral, NO "Subscribe".

SPOKEN TEXT RULES:
- Natural spoken English ONLY. Every beat MUST end with a complete grammatical word and period. No em-dashes (--), no hyphens inside words, no ALL-CAPS words.

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Science",
  "cutaway_title": "3-PANE BLEED HOLE",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "hud_label": "WINDOW PINHOLE",
      "accent_word": "GUM"
    }
  ]
}"""

    user_msg = f"Write a 5-beat visual-first script (~34s total, complete final sentence ending in a period, zero em-dashes) about: {topic}"

    if GEMINI_API_KEY:
        for g_model in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                print(f"[Gemini Script Attempt]: {g_model}")
                g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{g_model}:generateContent?key={GEMINI_API_KEY}"
                resp = requests.post(
                    g_url,
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_msg}"}]}],
                        "generationConfig": {"temperature": 0.65, "responseMimeType": "application/json"},
                    },
                    timeout=45,
                )
                if resp.status_code == 200:
                    txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = parse_json_clean(txt)
                    if parsed:
                        parsed["story_type"] = story_type
                        return parsed
            except Exception as e:
                print(f"  -> Gemini error: {e}")

    if GROQ_API_KEY:
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
        try:
            m_resp = requests.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=20)
            if m_resp.status_code == 200:
                blocked = ("whisper", "guard", "tts", "embed", "vision", "orpheus", "allam", "compound", "safeguard")
                live_ids = [
                    m["id"] for m in m_resp.json().get("data", [])
                    if not any(x in m["id"].lower() for x in blocked)
                ]
                for model_id in live_ids[:4]:
                    resp = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers=headers,
                        json={
                            "model": model_id,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_msg},
                            ],
                            "temperature": 0.65,
                            "max_tokens": 3000,
                        },
                        timeout=45,
                    )
                    if resp.status_code == 200:
                        parsed = parse_json_clean(resp.json()["choices"][0]["message"]["content"])
                        if parsed:
                            parsed["story_type"] = story_type
                            return parsed
        except Exception as e:
            print(f"[Groq fallback error]: {e}")

    raise RuntimeError("Failed to generate script JSON. Check GEMINI_API_KEY in Ethos Vision repo secrets.")


def clean_spoken_text(text: str) -> str:
    text = re.sub(r"\[.*?\]|\(.*?\)|\*.*?\*", "", text)
    text = text.replace("—", " ").replace("–", " ").replace("--", " ").replace("-", " ")
    def fix_caps(m):
        w = m.group(0)
        return w if w in {"PSI", "MM", "KM", "DNA", "USA", "TV", "AI", "IQ", "FT"} else w.lower()
    text = re.sub(r"\b[A-Z]{2,}\b", fix_caps, text)
    text = re.sub(r"\s+", " ", text).strip()
    if text and text[-1] not in ".!?":
        text += "."
    return text


async def synthesize_natural_voice(text: str, out_mp3: Path, is_last: bool = False) -> tuple[float, list[dict]]:
    text = clean_spoken_text(text)
    voices = [
        "en-US-AndrewMultilingualNeural",
        "en-US-BrianMultilingualNeural",
        "en-US-ChristopherNeural",
        "en-US-GuyNeural",
    ]
    words = []
    audio_chunks = bytearray()
    success = False

    for attempt in range(5):
        voice = voices[attempt % len(voices)]
        words.clear()
        audio_chunks.clear()
        try:
            comm = edge_tts.Communicate(text, voice, rate="+0%", pitch="+0Hz")
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    audio_chunks.extend(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    st = chunk["offset"] / 10_000_000.0
                    du = chunk["duration"] / 10_000_000.0
                    clean_tok = re.sub(r"[^\w']", "", chunk["text"])
                    if clean_tok:
                        words.append({"word": clean_tok, "start": st, "end": st + max(0.10, du)})
            if len(audio_chunks) > 1000:
                out_mp3.write_bytes(audio_chunks)
                success = True
                await asyncio.sleep(0.5)
                break
        except Exception as e:
            print(f"  [TTS retry {attempt+1} ({voice})]: {e}")
            await asyncio.sleep(1.5)

    if not success:
        from gtts import gTTS
        gTTS(text=text, lang="en", tld="com").save(str(out_mp3))

    # Do NOT trim the end of the last clip so the final word is never clipped!
    trimmed_mp3 = out_mp3.with_suffix(".trim.mp3")
    if is_last:
        af = "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-50dB,apad=pad_dur=0.45"
    else:
        af = "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-50dB,areverse"

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(out_mp3), "-af", af, str(trimmed_mp3)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    trimmed_mp3.replace(out_mp3)

    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(out_mp3)
    ]).decode().strip())

    if not words:
        raw_w = [re.sub(r"[^\w']", "", w) for w in text.split()]
        raw_w = [w for w in raw_w if w]
        total_c = max(1, sum(len(w) for w in raw_w))
        cur = 0.0
        for w in raw_w:
            wd = (dur - (0.45 if is_last else 0.0)) * (len(w) / total_c)
            words.append({"word": w, "start": cur, "end": cur + wd})
            cur += wd

    return dur, words


async def build_master_audio(script_data: dict) -> tuple[Path, list[dict]]:
    beats = script_data["beats"][:5]
    story_type = script_data.get("story_type", "airplane_hole")
    cutaway_title = str(script_data.get("cutaway_title", "INTERNAL MECHANISM")).upper()[:24]
    forced_modes = ["hook_action", "medium_mockery", "macro_secret", "cutaway_xray", "twist_payoff"]

    concat_file = WORK_DIR / "concat.txt"
    timeline = []
    sfx_events = []
    cursor = 0.0

    with open(concat_file, "w") as f:
        for idx, b in enumerate(beats):
            mp3_path = WORK_DIR / f"beat_{idx:02d}.mp3"
            dur, words = await synthesize_natural_voice(b["spoken_text"], mp3_path, is_last=(idx == len(beats) - 1))
            f.write(f"file '{mp3_path.resolve()}'\n")

            accent = re.sub(r"[^\w]", "", str(b.get("accent_word", ""))).upper()
            accent_t = cursor + dur * 0.45
            found_accent = False
            for w in words:
                w["start"] += cursor
                w["end"] += cursor
                cw = w["word"].upper()
                if cw == accent and not found_accent:
                    accent_t = w["start"]
                    found_accent = True

            entry = {
                "idx": idx,
                "act": idx + 1,
                "spoken_text": b["spoken_text"],
                "story_type": story_type,
                "cutaway_title": cutaway_title,
                "visual_mode": forced_modes[idx],
                "hud_label": str(b.get("hud_label", f"ACT {idx+1}")).upper()[:24],
                "accent_word": accent,
                "accent_time": accent_t,
                "start": cursor,
                "end": cursor + dur,
                "words": words,
            }
            timeline.append(entry)
            if idx > 0:
                sfx_events.append(("whoosh", cursor))
            sfx_events.append(("pop", accent_t))
            cursor += dur

    raw_voice = WORK_DIR / "voice_master.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(raw_voice)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    sr = 44100
    n_samples = int(cursor * sr)
    t_arr = np.linspace(0, cursor, n_samples, endpoint=False)

    bed = (
        0.022 * np.sin(2 * np.pi * 65.4 * t_arr)
        + 0.014 * np.sin(2 * np.pi * 98.0 * t_arr) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.8 * t_arr))
    ).astype(np.float32)

    rng = np.random.default_rng(42)
    w_len = int(0.18 * sr)
    wt = np.linspace(0, 0.18, w_len, endpoint=False)
    whoosh_wave = np.convolve(rng.uniform(-1, 1, w_len), np.ones(22) / 22.0, mode="same") * (np.sin(np.pi * wt / 0.18) ** 2) * 0.25

    p_len = int(0.07 * sr)
    pt = np.linspace(0, 0.07, p_len, endpoint=False)
    pop_wave = np.sin(2 * np.pi * (180 * np.exp(-pt * 32) + 60) * pt) * np.exp(-pt * 38) * 0.28

    for kind, ev_t in sfx_events:
        s_idx = int(ev_t * sr)
        clip = whoosh_wave if kind == "whoosh" else pop_wave
        e_idx = min(n_samples, s_idx + len(clip))
        if e_idx > s_idx:
            bed[s_idx:e_idx] += clip[: e_idx - s_idx]

    bed_wav = WORK_DIR / "bed_sfx.wav"
    pcm = np.clip(bed * 32767, -32768, 32767).astype(np.int16)
    with wave.open(str(bed_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    final_m4a = WORK_DIR / "master_audio.m4a"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_voice),
            "-i", str(bed_wav),
            "-filter_complex",
            "[0:a]acompressor=threshold=-18dB:ratio=2.8:attack=5:release=50[v];"
            "[1:a]volume=-15dB[bg];"
            "[v][bg]amix=inputs=2:duration=first:dropout_transition=0,"
            "loudnorm=I=-14.0:TP=-1.5:LRA=7[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", str(final_m4a)
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return final_m4a, timeline


def get_font(size: int) -> ImageFont.FreeTypeFont:
    for p in [
        "fonts/Bangers-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def build_story_environment(story_type: str) -> Image.Image:
    """Renders an unmistakable 2.5D architectural set matching the exact story."""
    w, h = 1440, 2560
    img = Image.new("RGB", (w, h), (18, 28, 48))
    d = ImageDraw.Draw(img)

    if story_type == "airplane_hole":
        # Airplane Cabin Interior with Overhead Luggage Bins & Oval Windows!
        for y in range(h):
            r = y / h
            d.line([(0, y), (w, y)], fill=(int(24 + 26 * r), int(38 + 38 * r), int(68 + 54 * r)))
        for x in range(160, w, 360):
            d.rectangle([x, 120, x + 26, 1820], fill=(32, 50, 86))
        # Overhead luggage lockers
        d.rounded_rectangle([140, 240, 1300, 470], radius=42, fill=(44, 66, 108), outline=(92, 128, 178), width=8)
        d.line([(180, 415), (1260, 415)], fill=(255, 198, 72), width=6)
        # Left cabin window with sky & clouds
        d.rounded_rectangle([240, 620, 520, 1080], radius=130, fill=(216, 228, 244), outline=(48, 70, 108), width=10)
        d.rounded_rectangle([265, 645, 495, 1055], radius=110, fill=(38, 128, 218))
        d.ellipse([290, 920, 420, 995], fill=(245, 250, 255))
        # Cabin floor & aisle runner
        d.rectangle([0, 1820, w, h], fill=(18, 24, 38))
        d.line([(0, 1820), (w, 1820)], fill=(255, 180, 68), width=8)

    elif story_type == "bullet_train":
        # High-Speed Mountain Tunnel Entrance & Dual Tracks!
        for y in range(h):
            r = y / h
            d.line([(0, y), (w, y)], fill=(int(16 + 22 * r), int(26 + 34 * r), int(52 + 56 * r)))
        d.rounded_rectangle([240, 480, 1200, 1820], radius=440, fill=(10, 14, 24), outline=(72, 96, 138), width=20)
        for rad in (380, 280, 180):
            d.arc([720 - rad, 1020 - rad, 720 + rad, 1020 + rad], start=180, end=360, fill=(48, 74, 118), width=12)
        d.rectangle([0, 1820, w, h], fill=(20, 26, 40))
        d.line([(0, 1820), (w, 1820)], fill=(0, 229, 255), width=8)
        d.line([(420, 1820), (680, 1340)], fill=(180, 198, 222), width=12)
        d.line([(1020, 1820), (760, 1340)], fill=(180, 198, 222), width=12)

    elif story_type == "vault_wedge":
        # Bank Vault Corridor with Reinforced Steel Walls!
        for y in range(h):
            r = y / h
            d.line([(0, y), (w, y)], fill=(int(18 + 18 * r), int(24 + 24 * r), int(38 + 38 * r)))
        for x in range(180, w, 300):
            d.rectangle([x, 140, x + 22, 1820], fill=(28, 36, 54))
        d.rectangle([0, 1820, w, h], fill=(16, 20, 32))
        d.line([(0, 1820), (w, 1820)], fill=(255, 196, 54), width=8)

    else:  # gallium_padlock workshop
        for y in range(h):
            r = y / h
            d.line([(0, y), (w, y)], fill=(int(18 + 20 * r), int(28 + 32 * r), int(48 + 46 * r)))
        for x in range(160, w, 320):
            d.rectangle([x, 120, x + 24, 1820], fill=(24, 38, 66))
        d.rectangle([0, 1820, w, h], fill=(16, 22, 34))
        d.line([(0, 1820), (w, 1820)], fill=(255, 180, 68), width=8)

    return img


def draw_bean_character(
    canvas: Image.Image,
    cx: int,
    foot_y: int,
    scale: float,
    t: float,
    expression: str,
    arm_angle_deg: float,
    is_antagonist: bool = False,
    rim_color: tuple[int, int, int] = (255, 190, 80),
):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    s = scale
    dir_sign = -1 if is_antagonist else 1
    head_pop = 1.0 + 0.045 * math.exp(-((t % 1.2) * 10.0))
    squash = math.sin(t * 7.0 + (1.5 if is_antagonist else 0.0)) * 7 * s

    d.ellipse(
        [cx - int(95 * s), foot_y - int(14 * s), cx + int(95 * s), foot_y + int(22 * s)],
        fill=(8, 12, 22, 185),
    )

    hip_y = foot_y - int(165 * s)
    torso_cy = hip_y - int(125 * s) + int(squash)

    skin = (244, 225, 206) if not is_antagonist else (228, 206, 192)
    shirt = (232, 66, 60) if not is_antagonist else (44, 62, 88)
    pants = (26, 34, 50)
    outline = (16, 20, 30)
    lw = max(4, int(7 * s))

    # Back Arm
    back_sx = cx - int(36 * s * dir_sign)
    back_sy = torso_cy - int(15 * s)
    back_hx = back_sx - int(38 * s * dir_sign)
    back_hy = back_sy + int(105 * s + math.cos(t * 5.0) * 12 * s)
    d.line([(back_sx, back_sy), (back_hx, back_hy)], fill=shirt, width=max(10, int(22 * s)))
    hr = int(17 * s)
    d.ellipse([back_hx - hr, back_hy - hr, back_hx + hr, back_hy + hr], fill=skin, outline=outline, width=max(3, int(5 * s)))

    # Grounded Legs & Sneakers
    for leg_dx in (-34, 34):
        lx = cx + int(leg_dx * s)
        d.line([(lx, hip_y), (lx, foot_y - int(12 * s))], fill=pants, width=max(12, int(25 * s)))
        shoe_x1 = lx - int(20 * s) if dir_sign == 1 else lx - int(44 * s)
        shoe_x2 = lx + int(44 * s) if dir_sign == 1 else lx + int(20 * s)
        d.rounded_rectangle(
            [shoe_x1, foot_y - int(24 * s), shoe_x2, foot_y + int(8 * s)],
            radius=int(12 * s),
            fill=(245, 245, 245),
            outline=outline,
            width=lw,
        )

    # Torso & Neck
    torso_box = [cx - int(76 * s), torso_cy - int(48 * s), cx + int(76 * s), hip_y + int(12 * s)]
    d.rounded_rectangle(torso_box, radius=int(62 * s), fill=shirt, outline=outline, width=lw)
    d.arc(
        [torso_box[0] + int(8 * s), torso_box[1] + int(8 * s), torso_box[2] - int(6 * s), torso_box[3] - int(8 * s)],
        start=-75, end=75, fill=(*rim_color, 215), width=max(4, int(9 * s))
    )
    d.rectangle([cx - int(22 * s), torso_cy - int(68 * s), cx + int(22 * s), torso_cy - int(36 * s)], fill=skin, outline=outline, width=max(3, int(5 * s)))

    # Head
    hw = int(94 * s * head_pop)
    hh = int(122 * s * head_pop)
    head_cy = torso_cy - int(168 * s)
    head_box = [cx - hw, head_cy - hh, cx + hw, head_cy + hh]
    d.rounded_rectangle(head_box, radius=int(86 * s), fill=skin, outline=outline, width=lw)
    d.arc(
        [head_box[0] + int(8 * s), head_box[1] + int(8 * s), head_box[2] - int(6 * s), head_box[3] - int(8 * s)],
        start=-70, end=70, fill=(*rim_color, 225), width=max(4, int(10 * s))
    )

    if not is_antagonist:
        d.chord([cx - hw, head_cy - hh - int(8 * s), cx + hw, head_cy - int(18 * s)], start=185, end=355, fill=(28, 32, 44), outline=outline, width=lw)
    else:
        d.rectangle([cx - hw, head_cy - hh - int(16 * s), cx + hw, head_cy - int(58 * s)], fill=(30, 42, 66), outline=outline, width=lw)
        d.rectangle([cx - hw - int(28 * s), head_cy - int(64 * s), cx + int(28 * s), head_cy - int(48 * s)], fill=(18, 24, 38))

    eye_y = head_cy - int(18 * s)
    eye_r = int(22 * s)
    blink = (int(t * 10) % 37 == 0)

    for e_off in (-30, 28):
        ex = cx + int(e_off * s * dir_sign)
        if blink:
            d.line([(ex - eye_r, eye_y), (ex + eye_r, eye_y)], fill=outline, width=lw)
        else:
            ey_scale = 1.24 if expression == "shock" else (0.72 if expression == "squint" else 1.0)
            d.ellipse(
                [ex - eye_r, eye_y - int(eye_r * ey_scale), ex + eye_r, eye_y + int(eye_r * ey_scale)],
                fill=(255, 255, 255), outline=outline, width=max(3, int(5 * s))
            )
            pup_r = int(9 * s)
            d.ellipse(
                [ex + int(5 * s * dir_sign) - pup_r, eye_y - pup_r, ex + int(5 * s * dir_sign) + pup_r, eye_y + pup_r],
                fill=outline
            )
        brow_y = eye_y - int(32 * s)
        tilt = (-10 if expression == "smirk" else (12 if expression == "shock" else 0)) * s
        d.line([(ex - int(19 * s), brow_y - tilt), (ex + int(19 * s), brow_y + tilt)], fill=outline, width=max(4, int(7 * s)))

    my = head_cy + int(44 * s)
    if expression == "shock":
        d.ellipse([cx - int(22 * s), my - int(26 * s), cx + int(22 * s), my + int(28 * s)], fill=(120, 24, 34), outline=outline, width=lw)
    elif expression == "grin":
        d.chord([cx - int(38 * s), my - int(22 * s), cx + int(38 * s), my + int(26 * s)], start=0, end=180, fill=(255, 255, 255), outline=outline, width=lw)
    elif expression == "squint":
        d.line([(cx - int(26 * s), my + int(4 * s)), (cx + int(28 * s), my - int(4 * s))], fill=outline, width=lw)
    else:
        d.arc([cx - int(32 * s), my - int(16 * s), cx + int(34 * s), my + int(20 * s)], start=10, end=165, fill=outline, width=lw)

    # Front Connected Arm
    shoulder_x = cx + int(24 * s * dir_sign)
    shoulder_y = torso_cy - int(12 * s)
    rad = math.radians(arm_angle_deg)
    arm_len = 142 * s
    elbow_x = shoulder_x + int(math.cos(rad) * (arm_len * 0.52) * dir_sign)
    elbow_y = shoulder_y + int(math.sin(rad) * (arm_len * 0.52) + 16 * s)
    hand_x = shoulder_x + int(math.cos(rad) * arm_len * dir_sign)
    hand_y = shoulder_y + int(math.sin(rad) * arm_len)

    d.line([(shoulder_x, shoulder_y), (elbow_x, elbow_y)], fill=shirt, width=max(12, int(26 * s)))
    d.line([(elbow_x, elbow_y), (hand_x, hand_y)], fill=skin, width=max(10, int(20 * s)))
    fhr = int(19 * s)
    d.ellipse([hand_x - fhr, hand_y - fhr, hand_x + fhr, hand_y + fhr], fill=skin, outline=outline, width=max(3, int(5 * s)))

    canvas.alpha_composite(layer)


def draw_story_matched_visuals(
    canvas: Image.Image,
    visual_mode: str,
    story_type: str,
    cutaway_title: str,
    b_prog: float,
    t: float,
    font_hud: ImageFont.FreeTypeFont,
    font_small: ImageFont.FreeTypeFont,
    font_comic: ImageFont.FreeTypeFont,
):
    """Renders story-specific hero props, animations & cutaways so every story is 100% readable on MUTE."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = 740, 860

    # --- 1. AIRPLANE WINDOW BLEED-HOLE STORY ---
    if story_type == "airplane_hole":
        if visual_mode in ("hook_action", "macro_secret", "twist_payoff"):
            # Giant Oval Airplane Window with Sky, Clouds, Bleed Pinhole & Chewing Gum!
            d.rounded_rectangle([ox - 210, oy - 310, ox + 210, oy + 310], radius=185, fill=(224, 234, 248), outline=(36, 52, 82), width=14)
            d.rounded_rectangle([ox - 172, oy - 272, ox + 172, oy + 272], radius=155, fill=(36, 128, 224))
            d.rounded_rectangle([ox - 172, oy + 20, ox + 172, oy + 272], radius=135, fill=(98, 178, 245))
            # Moving clouds outside
            c_shift = int(math.sin(t * 1.5) * 28)
            d.ellipse([ox - 135 + c_shift, oy + 95, ox + 20 + c_shift, oy + 185], fill=(248, 252, 255))
            d.ellipse([ox - 15 + c_shift, oy + 80, ox + 145 + c_shift, oy + 175], fill=(238, 246, 255))

            # Tiny Bleed Pinhole + Bright Pink Chewing Gum Plugged Over It!
            hole_y = oy + 195
            d.ellipse([ox - 14, hole_y - 14, ox + 14, hole_y + 14], fill=(14, 22, 38), outline=(255, 214, 10), width=4)
            gum_r = 34 if visual_mode == "hook_action" else 42
            d.ellipse([ox - gum_r, hole_y - gum_r + 6, ox + gum_r, hole_y + gum_r - 6], fill=(255, 92, 168), outline=(180, 32, 98), width=5)

            if visual_mode == "hook_action":
                d.rounded_rectangle([ox - 145, oy - 395, ox + 145, oy - 325], radius=22, fill=(255, 92, 168), outline=(255, 255, 255), width=5)
                d.text((ox, oy - 360), "GUM PLUGGED!", font=font_small, fill=(255, 255, 255), anchor="mm")

            elif visual_mode == "macro_secret":
                # Spreading Ice & Frost Cracks across the window glass!
                reach = int(50 + b_prog * 145)
                for ang_deg in range(0, 360, 40):
                    rad = math.radians(ang_deg)
                    d.line([(ox, hole_y), (ox + int(math.cos(rad) * reach), hole_y + int(math.sin(rad) * reach))], fill=(215, 248, 255), width=7)
                d.rounded_rectangle([ox - 155, oy - 395, ox + 155, oy - 325], radius=22, fill=(0, 180, 255), outline=(255, 255, 255), width=5)
                d.text((ox, oy - 360), "FROST SPREADING!", font=font_small, fill=(255, 255, 255), anchor="mm")

            elif visual_mode == "twist_payoff":
                # Shattered Glass Lines + Flying Glass Shards!
                for ang_deg in range(0, 360, 25):
                    rad = math.radians(ang_deg)
                    d.line([(ox, hole_y), (ox + int(math.cos(rad) * 185), hole_y + int(math.sin(rad) * 220))], fill=(255, 255, 255), width=8)
                rng = random.Random(77)
                for s_i in range(18):
                    sx = ox + rng.randint(-150, 150) + int(b_prog * rng.randint(-90, 90))
                    sy = oy - 80 + int(((b_prog * 380 + s_i * 29) % 360))
                    d.polygon([(sx, sy), (sx + 24, sy + 12), (sx + 10, sy + 32)], fill=(210, 242, 255, 235))

        elif visual_mode == "cutaway_xray":
            # Crisp 3-Pane Airplane Window Cross-Section Cutaway!
            panel = [110, 310, 970, 1090]
            d.rounded_rectangle(panel, radius=42, fill=(10, 20, 38, 245), outline=(0, 229, 255, 255), width=8)
            d.text((540, 368), cutaway_title, font=font_hud, fill=(0, 229, 255), anchor="mm")
            panes = [
                ("OUTER PANE", (255, 167, 38, 225)),
                ("MIDDLE + HOLE", (66, 165, 245, 215)),
                ("INNER PANE", (102, 187, 106, 215)),
            ]
            for i, (label, col) in enumerate(panes):
                px = 260 + i * 240
                d.rounded_rectangle([px, 490, px + 46, 960], radius=14, fill=col, outline=(255, 255, 255, 240), width=5)
                d.text((px + 23, 1005), label, font=font_small, fill=(220, 235, 255), anchor="mm")
                if i == 1:
                    d.rectangle([px - 4, 710, px + 50, 750], fill=(10, 20, 38, 255))
            # Blocked airflow bouncing back in red!
            for p in range(5):
                prog = ((t * 1.4 + p * 0.2) % 1.0)
                ax = int(830 - prog * 280)
                d.ellipse([ax - 12, 718, ax + 12, 742], fill=(255, 82, 82, 250))
            d.text((540, 1050), "PRESSURE BLOCKED!", font=font_small, fill=(255, 230, 64), anchor="mm")

    # --- 2. GALLIUM PADLOCK STORY ---
    elif story_type == "gallium_padlock":
        if visual_mode in ("hook_action", "macro_secret", "twist_payoff"):
            if visual_mode == "twist_payoff":
                shift = int(b_prog * 55)
                d.arc([ox - 125 - shift, oy - 250 - shift, ox + 15, oy + 10], start=180, end=275, fill=(175, 185, 198), width=36)
                d.arc([ox - 15, oy - 250 + shift, ox + 125 + shift, oy + 10], start=265, end=360, fill=(140, 150, 165), width=36)
            else:
                d.arc([ox - 125, oy - 250, ox + 125, oy + 10], start=180, end=360, fill=(210, 220, 234), width=36)
            d.rounded_rectangle([ox - 175, oy - 115, ox + 175, oy + 215], radius=38, fill=(235, 178, 42), outline=(28, 34, 48), width=10)
            d.ellipse([ox - 26, oy + 10, ox + 26, oy + 62], fill=(24, 30, 44))
            d.polygon([(ox - 14, oy + 50), (ox + 14, oy + 50), (ox + 24, oy + 115), (ox - 24, oy + 115)], fill=(24, 30, 44))

            if visual_mode == "macro_secret":
                d.polygon([(ox - 28, oy - 430), (ox + 28, oy - 430), (ox + 10, oy - 320), (ox - 10, oy - 320)], fill=(200, 225, 245))
                drop_y = int(oy - 310 + ((t * 1.6) % 1.0) * 85)
                d.ellipse([ox - 16, drop_y - 20, ox + 16, drop_y + 20], fill=(0, 229, 255))
        elif visual_mode == "cutaway_xray":
            panel = [110, 310, 970, 1090]
            d.rounded_rectangle(panel, radius=42, fill=(10, 20, 38, 245), outline=(0, 229, 255, 255), width=8)
            d.text((540, 368), cutaway_title, font=font_hud, fill=(0, 229, 255), anchor="mm")
            sep = int(b_prog * 28)
            for gx1, gy1, gx2, gy2 in [
                (250 - sep, 470 - sep, 520 - sep, 710 - sep),
                (560 + sep, 470 - sep, 830 + sep, 710 - sep),
                (250 - sep, 750 + sep, 520 - sep, 990 + sep),
                (560 + sep, 750 + sep, 830 + sep, 990 + sep),
            ]:
                d.rounded_rectangle([gx1, gy1, gx2, gy2], radius=28, fill=(58, 78, 108), outline=(160, 190, 225), width=6)
                d.text(((gx1 + gx2) // 2, (gy1 + gy2) // 2), "METAL GRAIN", font=font_small, fill=(220, 235, 255), anchor="mm")
            d.rectangle([520 - sep, 460, 560 + sep, 1000], fill=(0, 229, 255, 220))
            d.rectangle([240, 710 - sep, 840, 750 + sep], fill=(0, 229, 255, 220))

    # --- 3. BANK VAULT WEDGE STORY ---
    elif story_type == "vault_wedge":
        if visual_mode in ("hook_action", "macro_secret", "twist_payoff"):
            swing = int(b_prog * 140) if visual_mode == "twist_payoff" else 0
            if swing > 20:
                # Gold bars glowing inside open vault!
                d.rounded_rectangle([ox - 180, oy - 240, ox + 180, oy + 240], radius=32, fill=(24, 32, 48), outline=(255, 214, 10), width=8)
                for row in range(3):
                    for col_i in range(2):
                        gx = ox - 110 + col_i * 120
                        gy = oy + 60 - row * 55
                        d.polygon([(gx, gy), (gx + 95, gy), (gx + 80, gy - 38), (gx + 15, gy - 38)], fill=(255, 215, 0), outline=(180, 130, 0))
            # Heavy circular vault door
            d.ellipse([ox - 220 + swing, oy - 220, ox + 220 + swing, oy + 220], fill=(130, 144, 162), outline=(34, 42, 56), width=14)
            d.ellipse([ox - 150 + swing, oy - 150, ox + 150 + swing, oy + 150], fill=(88, 100, 118), outline=(255, 204, 51), width=8)
            # Yellow rubber wedge under bottom edge!
            d.polygon([(ox - 45, oy + 235), (ox + 45, oy + 235), (ox + 45, oy + 195)], fill=(255, 214, 10), outline=(24, 28, 38))
        elif visual_mode == "cutaway_xray":
            panel = [110, 310, 970, 1090]
            d.rounded_rectangle(panel, radius=42, fill=(10, 20, 38, 245), outline=(0, 229, 255, 255), width=8)
            d.text((540, 368), cutaway_title, font=font_hud, fill=(0, 229, 255), anchor="mm")
            lift = int(b_prog * 45)
            d.rectangle([280, 520 - lift, 460, 940 - lift], fill=(120, 136, 158), outline=(255, 255, 255), width=6)
            d.rectangle([460, 680 - lift, 680, 730 - lift], fill=(255, 204, 51))
            d.polygon([(310, 960), (440, 960), (440, 960 - lift - 20)], fill=(255, 214, 10))
            d.text((540, 1040), "LOCKING BOLT CLEARED!", font=font_small, fill=(0, 230, 118), anchor="mm")

    # --- 4. BULLET TRAIN KINGFISHER NOSE STORY ---
    else:
        if visual_mode in ("hook_action", "macro_secret", "twist_payoff"):
            surge = int(b_prog * 140) if visual_mode in ("macro_secret", "twist_payoff") else 0
            tx, ty = 560 - surge, 890
            d.rounded_rectangle([tx + 160, ty - 95, tx + 560, ty + 130], radius=42, fill=(242, 246, 252), outline=(24, 36, 58), width=8)
            d.rectangle([tx + 160, ty + 20, tx + 560, ty + 58], fill=(0, 122, 255))
            d.polygon([(tx - 40, ty + 85), (tx + 175, ty - 92), (tx + 175, ty + 128)], fill=(242, 246, 252), outline=(24, 36, 58))
            d.ellipse([tx + 10, ty + 48, tx + 46, ty + 74], fill=(255, 244, 140))
        elif visual_mode == "cutaway_xray":
            panel = [110, 310, 970, 1090]
            d.rounded_rectangle(panel, radius=42, fill=(10, 20, 38, 245), outline=(0, 229, 255, 255), width=8)
            d.text((540, 368), cutaway_title, font=font_hud, fill=(0, 229, 255), anchor="mm")
            d.polygon([(240, 740), (780, 560), (780, 920)], fill=(242, 248, 255), outline=(0, 229, 255))
            for p in range(6):
                prog = ((t * 1.2 + p * 0.16) % 1.0)
                ax = int(190 + prog * 680)
                spread = int(max(0, (ax - 240) * 0.34))
                d.ellipse([ax - 10, 730 - spread - 10, ax + 10, 730 - spread + 10], fill=(0, 230, 118, 250))
                d.ellipse([ax - 10, 750 + spread - 10, ax + 10, 750 + spread + 10], fill=(0, 230, 118, 250))
            d.text((540, 1040), "AIR SPLITS SMOOTHLY!", font=font_small, fill=(0, 230, 118), anchor="mm")

    # Universal Mockery Speech Bubble in Beat 1 (so mockery is always clear on mute!)
    if visual_mode == "medium_mockery":
        pop = 1.0 + 0.08 * math.sin(t * 10.0)
        bw, bh = int(260 * pop), int(115 * pop)
        bx, by = 760, 740
        d.rounded_rectangle([bx - bw // 2, by - bh // 2, bx + bw // 2, by + bh // 2], radius=34, fill=(255, 255, 255, 245), outline=(18, 22, 32), width=7)
        d.polygon([(bx - 20, by + bh // 2), (bx + 25, by + bh // 2), (bx - 5, by + bh // 2 + 34)], fill=(255, 255, 255, 245))
        d.text((bx, by), "HA! HA! HA!", font=font_comic, fill=(232, 66, 60), anchor="mm")

    canvas.alpha_composite(layer)


def render_hybrid_video(
    backdrop: Image.Image,
    timeline: list[dict],
    audio_path: Path,
    output_mp4: Path,
):
    total_dur = timeline[-1]["end"]
    total_frames = int(math.ceil(total_dur * FPS))

    font_hud = get_font(42)
    font_small = get_font(26)
    font_comic = get_font(46)
    font_cap = get_font(104)
    font_cap_big = get_font(124)

    still_indices = [
        0,
        int(total_frames * 0.22),
        int(total_frames * 0.42),
        int(total_frames * 0.65),
        int(total_frames * 0.88),
        max(0, total_frames - 10),
    ]
    still_set = set(still_indices)

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-shortest",
        str(output_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    expressions = ["smirk", "grin", "squint", "shock"]
    b_idx = 0
    still_counter = 0

    for f in range(total_frames):
        t = f / FPS
        while b_idx < len(timeline) - 1 and t >= timeline[b_idx]["end"]:
            b_idx += 1
        beat = timeline[b_idx]
        b_dur = max(0.1, beat["end"] - beat["start"])
        b_prog = (t - beat["start"]) / b_dur
        mode = beat["visual_mode"]

        drift_x = int(math.sin(t * 2.3) * 14)
        drift_y = int(math.cos(t * 1.9) * 10)

        if mode == "hook_action":
            cam_zoom, pan_x, pan_y = 1.06 + 0.08 * b_prog, 180, 300
        elif mode == "medium_mockery":
            cam_zoom, pan_x, pan_y = 1.12, 180, 300
        elif mode == "macro_secret":
            cam_zoom, pan_x, pan_y = 1.22 + 0.08 * b_prog, 240, 280
        elif mode == "cutaway_xray":
            cam_zoom, pan_x, pan_y = 1.04, 180, 280
        else:
            cam_zoom, pan_x, pan_y = 1.18 + 0.08 * b_prog, 210, 290

        zw, zh = int(backdrop.width * cam_zoom), int(backdrop.height * cam_zoom)
        bg_scaled = backdrop.resize((zw, zh), Image.Resampling.BILINEAR)
        cx_crop = max(0, min(zw - WIDTH, pan_x + drift_x))
        cy_crop = max(0, min(zh - HEIGHT, pan_y + drift_y))
        frame = bg_scaled.crop((cx_crop, cy_crop, cx_crop + WIDTH, cy_crop + HEIGHT)).convert("RGBA")

        expr_idx = int(t / 1.2) % len(expressions)
        cur_expr = "shock" if (t >= beat["accent_time"] and t <= beat["accent_time"] + 1.1) else expressions[expr_idx]

        floor_y = 1520

        draw_story_matched_visuals(
            frame, mode, beat["story_type"], beat["cutaway_title"], b_prog, t, font_hud, font_small, font_comic
        )

        if mode == "cutaway_xray":
            draw_bean_character(frame, 230, floor_y + 70, 0.86, t, cur_expr, -42.0)
        elif mode == "medium_mockery":
            draw_bean_character(frame, 290, floor_y, 1.12, t, "squint", 18.0)
            draw_bean_character(frame, 770, floor_y, 1.12, t, "grin", -35.0, is_antagonist=True)
        elif mode == "twist_payoff":
            draw_bean_character(frame, 360, floor_y, 1.15, t, "shock", -18.0)
        else:
            arm_ang = -24.0 + math.sin(t * 7.0) * 18.0
            draw_bean_character(frame, 310, floor_y, 1.14, t, cur_expr, arm_ang)

        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle([140, 110, 940, 205], radius=34, fill=(15, 23, 42, 235), outline=(255, 214, 10, 255), width=6)
        draw.text((540, 158), beat["hud_label"], font=font_hud, fill=(255, 230, 64), anchor="mm")

        active_w = None
        for w in beat["words"]:
            if w["start"] <= t <= w["end"] + 0.04:
                active_w = w
                break

        if active_w:
            cw = re.sub(r"[^\w']", "", active_w["word"]).upper()
            if cw:
                is_acc = cw == beat["accent_word"]
                w_age = max(0.0, t - active_w["start"])
                pop_y = int(-16 * math.exp(-w_age * 20.0))
                fnt = font_cap_big if is_acc else font_cap
                col = (255, 230, 0) if is_acc else (255, 255, 255)
                draw.text(
                    (WIDTH // 2, HEIGHT - 330 + pop_y),
                    cw,
                    font=fnt,
                    fill=col,
                    stroke_width=10,
                    stroke_fill=(0, 0, 0),
                    anchor="mm",
                )

        if f in still_set:
            still_counter += 1
            frame.convert("RGB").save(WORK_DIR / f"still_{still_counter}.png")

        proc.stdin.write(frame.convert("RGB").tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("FFmpeg render failed.")
    print(f"Exported {still_counter} verification stills + full MP4 successfully.")


def send_to_telegram(video_path: Path, script_data: dict):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials missing; video saved locally at:", video_path)
        return

    caption = (
        f"🎬 *Ethos Vision — Story-Matched 2.5D Short*\n\n"
        f"*Title:* `{script_data['title']}`\n\n"
        f"*Description:*\n`{script_data['description']}`"
    )[:1024]

    with open(video_path, "rb") as vf:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo",
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "caption": caption,
                "parse_mode": "Markdown",
                "supports_streaming": True,
            },
            files={"video": (video_path.name, vf, "video/mp4")},
            timeout=120,
        ).raise_for_status()
    print("✅ Delivered story-matched 2.5D video & metadata to Telegram!")


def main():
    if CUSTOM_TOPIC:
        low = CUSTOM_TOPIC.lower()
        if "plane" in low or "window" in low or "gum" in low:
            st = "airplane_hole"
        elif "vault" in low or "wedge" in low:
            st = "vault_wedge"
        elif "train" in low or "tunnel" in low or "kingfisher" in low:
            st = "bullet_train"
        else:
            st = "gallium_padlock"
        topic = CUSTOM_TOPIC
    else:
        st, topic = random.choice(STORY_SEEDS)

    print(f"=== Ethos Vision 2.5D Pipeline | Type={st} | Story: {topic} ===")

    script_data = generate_rick_script(st, topic)
    print(f"Script ready: {script_data['title']}")

    backdrop = build_story_environment(st)
    print(f"Story-matched 2.5D environment ready ({st})")

    audio_path, timeline = asyncio.run(build_master_audio(script_data))
    print(f"Master audio normalized to -14 LUFS ({timeline[-1]['end']:.1f}s)")

    output_mp4 = WORK_DIR / "final_short.mp4"
    render_hybrid_video(backdrop, timeline, audio_path, output_mp4)
    print(f"Rendered: {output_mp4} ({output_mp4.stat().st_size / (1024*1024):.2f} MB)")

    send_to_telegram(output_mp4, script_data)


if __name__ == "__main__":
    main()
