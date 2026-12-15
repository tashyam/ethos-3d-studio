import asyncio
import base64
import io
import json
import math
import os
import random
import re
import subprocess
import time
import urllib.parse
import wave
from pathlib import Path

import edge_tts
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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
    "How one tiny drop of liquid gallium metal turns a solid aluminum padlock into crumbly wet paper",
    "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you plug it with chewing gum",
    "How a teenager tricked a 10-ton steel bank vault door using nothing but a tiny yellow rubber wedge",
    "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside mountain tunnels",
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


def generate_rick_script(topic: str) -> dict:
    system_prompt = """You are a viral YouTube Shorts director specializing in visual-first 2.5D animated explainers (34-38 seconds total, 100% understandable even on MUTE).

Output STRICT valid JSON only. No markdown fences, no commentary.

MANDATORY 5-BEAT VISUAL STORYTELLING STRUCTURE:
- Beat 0 (Act 1 — Visual Hook, ~4.5s): Protagonist Rick tests a tough object (e.g. smashing a massive padlock, pressing gum on an airplane window, wedging a vault door, testing a bullet train). NO dates, NO years, NO "Did you know".
- Beat 1 (Act 2 — Mockery, ~6.5s): A skeptical guard or engineer laughs in Rick's face.
- Beat 2 (Act 3 — The Secret Action, ~7.5s): Rick applies one tiny unexpected item (a silver drop of liquid gallium, a rubber wedge, etc.) and cracks/reactions begin spreading—WITHOUT explaining the physics yet.
- Beat 3 (Act 4 — "You see..." X-Ray Cutaway, ~10s): Starts with exact words "You see," and explains the hidden internal mechanism in 2 crisp sentences.
- Beat 4 (Act 5 — Physical Payoff & Seamless Loop, ~6s): Rick pokes/triggers the object and it visibly crumbles/opens/succeeds in a sharp twist that flows grammatically back into Beat 0's first word. NO wrap-up moral, NO "Subscribe".

SPOKEN TEXT RULES:
- Natural spoken English ONLY. No em-dashes (--), no brackets, no ALL-CAPS words, no stage directions.

VISUAL METADATA:
- 'story_type': one of ["gallium_padlock", "airplane_hole", "vault_wedge", "bullet_train"]
- 'scene_prompt': 1 clean description of the setting (e.g. "industrial concrete testing workshop with dramatic spotlights") — NO brand names like Pixar/Disney, NO people, NO text.
- 'cutaway_title': short 2-3 word title for Act 4 X-ray panel (e.g. "GRAIN BOUNDARIES", "3-PANE BLEED HOLE", "BOLT LEVERAGE", "NOSE AIRFLOW")
- Each beat (0..4) includes:
  * 'hud_label': short 2-3 word status badge (e.g. "SOLID PADLOCK", "GUARD LAUGHS", "GALLIUM DROP", "GRAIN BOUNDARIES", "SHACKLE CRUMBLES")
  * 'accent_word': single uppercase word from 'spoken_text' to highlight in yellow.

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Science",
  "story_type": "gallium_padlock",
  "scene_prompt": "industrial concrete testing workshop with warm amber spotlight and cool blue shadows",
  "cutaway_title": "GRAIN BOUNDARIES",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "hud_label": "SOLID PADLOCK",
      "accent_word": "PADLOCK"
    }
  ]
}"""

    user_msg = f"Write a 5-beat visual-first Rick's Clips script (~35s total, seamless loop, zero em-dashes) about: {topic}"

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
                        return parsed
                else:
                    print(f"  -> Gemini HTTP {resp.status_code}: {resp.text[:160]}")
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
                            return parsed
        except Exception as e:
            print(f"[Groq fallback error]: {e}")

    raise RuntimeError("Failed to generate script JSON. Check GEMINI_API_KEY in Ethos Vision repo secrets.")


def is_valid_image(raw_bytes: bytes) -> bool:
    if not raw_bytes or len(raw_bytes) < 12000:
        return False
    try:
        im = Image.open(io.BytesIO(raw_bytes))
        im.verify()
        return True
    except Exception:
        return False


def build_crisp_backdrop(scene_prompt: str) -> Image.Image:
    """Generates a sharp, high-contrast 2.5D illustrated backdrop (with clean procedural fallback)."""
    clean_p = re.sub(r"(?i)\b(pixar|disney|dreamworks|rick'?s\s*clips|meets)\b", "", scene_prompt)
    clean_p = re.sub(r"\s+", " ", clean_p).strip()
    full_p = (
        f"{clean_p}, crisp 2.5D stylized digital background painting, architectural workshop/lab depth, "
        "cool slate blue shadows and warm amber overhead spotlight, sharp focus, NO people, NO characters, NO text"
    )
    raw_bytes = None

    if GEMINI_API_KEY:
        try:
            g_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={GEMINI_API_KEY}"
            resp = requests.post(
                g_url,
                json={
                    "contents": [{"parts": [{"text": f"Generate a vertical 9:16 2.5D illustrated background: {full_p}"}]}],
                    "generationConfig": {"responseModalities": ["IMAGE"]},
                },
                timeout=55,
            )
            if resp.status_code == 200:
                for cand in resp.json().get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        inline = part.get("inlineData", {})
                        if inline.get("data"):
                            decoded = base64.b64decode(inline["data"])
                            if is_valid_image(decoded):
                                raw_bytes = decoded
                                break
        except Exception as e:
            print(f"  [Backdrop image info]: {e}")

    w, h = 1440, 2560
    if raw_bytes:
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        img = img.crop((0, int(img.height * 0.06), img.width, int(img.height * 0.94)))
        target_ratio = w / h
        src_ratio = img.width / max(1, img.height)
        if src_ratio > target_ratio:
            nw = int(img.height * target_ratio)
            left = (img.width - nw) // 2
            img = img.crop((left, 0, left + nw, img.height))
        else:
            nh = int(img.width / target_ratio)
            top = (img.height - nh) // 2
            img = img.crop((0, top, img.width, top + nh))
        img = img.resize((w, h), Image.Resampling.LANCZOS)
    else:
        # Crisp architectural workshop/lab backdrop
        img = Image.new("RGB", (w, h), (18, 28, 48))
        d = ImageDraw.Draw(img)
        for y in range(h):
            r = y / h
            d.line([(0, y), (w, y)], fill=(int(18 + 20 * r), int(28 + 32 * r), int(48 + 46 * r)))
        for x in range(160, w, 320):
            d.rectangle([x, 120, x + 24, 1820], fill=(24, 38, 66))
        d.rectangle([0, 1820, w, h], fill=(16, 22, 34))
        d.line([(0, 1820), (w, 1820)], fill=(255, 180, 68), width=8)

    # Darken lower floor area slightly so characters & foreground props pop with crisp contrast
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(h - 720, h):
        alpha = int(165 * ((y - (h - 720)) / 720))
        od.line([(0, y), (w, y)], fill=(10, 14, 24, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def clean_spoken_text(text: str) -> str:
    text = re.sub(r"\[.*?\]|\(.*?\)|\*.*?\*", "", text)
    text = text.replace("—", " ").replace("–", " ").replace("--", " ")
    text = re.sub(r"\b(laugh|laughs|shatter|gasp|gasps|boom|sigh)\s*[.!?]?$", ".", text, flags=re.IGNORECASE)
    def fix_caps(m):
        w = m.group(0)
        return w if w in {"PSI", "MM", "KM", "DNA", "USA", "TV", "AI", "IQ", "FT"} else w.lower()
    text = re.sub(r"\b[A-Z]{2,}\b", fix_caps, text)
    return re.sub(r"\s+", " ", text).strip()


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

    trimmed_mp3 = out_mp3.with_suffix(".trim.mp3")
    pad_filter = ",apad=pad_dur=0.25" if is_last else ""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_mp3),
            "-af", f"silenceremove=start_periods=1:start_silence=0.03:start_threshold=-50dB,"
                   f"areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-50dB,areverse{pad_filter}",
            str(trimmed_mp3)
        ],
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
            wd = (dur - (0.25 if is_last else 0.0)) * (len(w) / total_c)
            words.append({"word": w, "start": cur, "end": cur + wd})
            cur += wd

    return dur, words


async def build_master_audio(script_data: dict) -> tuple[Path, list[dict]]:
    beats = script_data["beats"][:5]
    story_type = script_data.get("story_type", "gallium_padlock")
    cutaway_title = str(script_data.get("cutaway_title", "INTERNAL STRUCTURE")).upper()[:24]

    # Deterministic 5-act visual modes so every beat shows a completely different visual composition!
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


def draw_mute_readable_visuals(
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
    """
    Renders unmistakable foreground storytelling props & animations so any viewer
    understands the entire plot immediately even with the phone on MUTE.
    """
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Center-right stage coordinates for the giant hero object (Padlock / Window / Vault / Train)
    ox, oy = 740, 880

    def draw_giant_padlock(state: str, prog: float):
        # Shackle (top U-bar)
        if state == "crumble":
            # Broken shackle pieces separating + falling grey dust!
            shift = int(prog * 55)
            d.arc([ox - 125 - shift, oy - 250 - shift, ox + 15, oy + 10], start=180, end=275, fill=(175, 185, 198), width=36)
            d.arc([ox - 15, oy - 250 + shift, ox + 125 + shift, oy + 10], start=265, end=360, fill=(140, 150, 165), width=36)
            # Falling grey dust particles
            rng = random.Random(99)
            for p_i in range(28):
                px = ox + rng.randint(-140, 140)
                py = oy - 140 + int(((prog * 420 + p_i * 23) % 380))
                pr = rng.randint(6, 15)
                d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(165, 175, 188, 230))
        else:
            d.arc([ox - 125, oy - 250, ox + 125, oy + 10], start=180, end=360, fill=(210, 220, 234), width=36)
            d.arc([ox - 125, oy - 250, ox + 125, oy + 10], start=180, end=360, fill=(30, 40, 58), width=6)

        # Heavy Padlock Body
        d.rounded_rectangle([ox - 175, oy - 115, ox + 175, oy + 215], radius=38, fill=(235, 178, 42), outline=(28, 34, 48), width=10)
        d.rounded_rectangle([ox - 145, oy - 85, ox + 145, oy + 185], radius=24, fill=(250, 198, 64))
        # Keyhole
        d.ellipse([ox - 26, oy + 10, ox + 26, oy + 62], fill=(24, 30, 44))
        d.polygon([(ox - 14, oy + 50), (ox + 14, oy + 50), (ox + 24, oy + 115), (ox - 24, oy + 115)], fill=(24, 30, 44))

        if state == "impact":
            # Comic impact bounce stars & "CLANG!" badge showing the padlock refuses to scratch!
            bounce = int(abs(math.sin(t * 14.0)) * 22)
            for ang in (-35, 0, 35, 145, 180, 215):
                rad = math.radians(ang)
                sx1 = ox + int(math.cos(rad) * (195 + bounce))
                sy1 = oy + 40 + int(math.sin(rad) * (195 + bounce))
                sx2 = ox + int(math.cos(rad) * (245 + bounce))
                sy2 = oy + 40 + int(math.sin(rad) * (245 + bounce))
                d.line([(sx1, sy1), (sx2, sy2)], fill=(255, 235, 59), width=10)
            d.rounded_rectangle([ox - 135, oy - 345, ox + 135, oy - 275], radius=22, fill=(255, 82, 82), outline=(255, 255, 255), width=5)
            d.text((ox, oy - 310), "ZERO SCRATCH!", font=font_small, fill=(255, 255, 255), anchor="mm")

        elif state == "gallium_drop":
            # Pipette dropper squeezing a bright silver liquid gallium drop onto the shackle + spreading cracks!
            d.polygon([(ox - 28, oy - 430), (ox + 28, oy - 430), (ox + 10, oy - 320), (ox - 10, oy - 320)], fill=(200, 225, 245), outline=(24, 34, 52))
            d.rounded_rectangle([ox - 34, oy - 490, ox + 34, oy - 425], radius=16, fill=(0, 229, 255), outline=(24, 34, 52), width=5)
            drop_y = int(oy - 310 + ((t * 1.6) % 1.0) * 85)
            d.ellipse([ox - 16, drop_y - 20, ox + 16, drop_y + 20], fill=(235, 245, 255), outline=(0, 229, 255), width=4)
            # Spreading silver-cyan embrittlement veins across the shackle
            spread = int(prog * 110)
            d.line([(ox, oy - 232), (ox - spread, oy - 210)], fill=(0, 229, 255), width=9)
            d.line([(ox, oy - 232), (ox + spread, oy - 210)], fill=(0, 229, 255), width=9)

    if visual_mode == "hook_action":
        draw_giant_padlock("impact", b_prog)

    elif visual_mode == "medium_mockery":
        # Animated comic "HA! HA!" speech bubbles above the laughing guard so mockery is clear on mute!
        pop = 1.0 + 0.08 * math.sin(t * 10.0)
        bw, bh = int(260 * pop), int(115 * pop)
        bx, by = 760, 740
        d.rounded_rectangle([bx - bw // 2, by - bh // 2, bx + bw // 2, by + bh // 2], radius=34, fill=(255, 255, 255, 245), outline=(18, 22, 32), width=7)
        d.polygon([(bx - 20, by + bh // 2), (bx + 25, by + bh // 2), (bx - 5, by + bh // 2 + 34)], fill=(255, 255, 255, 245))
        d.text((bx, by), "HA! HA! HA!", font=font_comic, fill=(232, 66, 60), anchor="mm")

    elif visual_mode == "macro_secret":
        draw_giant_padlock("gallium_drop", b_prog)

    elif visual_mode == "cutaway_xray":
        # Glowing X-Ray Microscopic Cutaway showing liquid metal dissolving crystal grain boundaries!
        panel = [110, 310, 970, 1090]
        d.rounded_rectangle(panel, radius=42, fill=(10, 20, 38, 245), outline=(0, 229, 255, 255), width=8)
        d.text((540, 368), cutaway_title, font=font_hud, fill=(0, 229, 255), anchor="mm")

        # Metallic Crystal Grains separating as glowing silver liquid infiltrates between them
        sep = int(b_prog * 28)
        grains = [
            (250 - sep, 470 - sep, 520 - sep, 710 - sep),
            (560 + sep, 470 - sep, 830 + sep, 710 - sep),
            (250 - sep, 750 + sep, 520 - sep, 990 + sep),
            (560 + sep, 750 + sep, 830 + sep, 990 + sep),
        ]
        for gx1, gy1, gx2, gy2 in grains:
            d.rounded_rectangle([gx1, gy1, gx2, gy2], radius=28, fill=(58, 78, 108), outline=(160, 190, 225), width=6)
            d.text(((gx1 + gx2) // 2, (gy1 + gy2) // 2), "METAL GRAIN", font=font_small, fill=(220, 235, 255), anchor="mm")

        # Glowing liquid metal infiltrating the central vertical & horizontal channels
        d.rectangle([520 - sep, 460, 560 + sep, 1000], fill=(0, 229, 255, 220))
        d.rectangle([240, 710 - sep, 840, 750 + sep], fill=(0, 229, 255, 220))
        d.text((540, 1045), "BONDS DISSOLVING!", font=font_small, fill=(255, 230, 64), anchor="mm")

    elif visual_mode == "twist_payoff":
        draw_giant_padlock("crumble", b_prog)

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

        # Distinct camera framing per act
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

        # Render Mute-Readable Foreground Props & Cutaways + Grounded Bean-Head Acting
        draw_mute_readable_visuals(
            frame, mode, beat["story_type"], beat["cutaway_title"], b_prog, t, font_hud, font_small, font_comic
        )

        if mode == "cutaway_xray":
            draw_bean_character(frame, 230, floor_y + 70, 0.86, t, cur_expr, -42.0)
        elif mode == "medium_mockery":
            draw_bean_character(frame, 290, floor_y, 1.12, t, "squint", 18.0)
            draw_bean_character(frame, 770, floor_y, 1.12, t, "grin", -35.0, is_antagonist=True)
        elif mode == "twist_payoff":
            # Rick reaches out to poke the padlock shackle as it crumbles!
            draw_bean_character(frame, 360, floor_y, 1.15, t, "shock", -18.0)
        else:
            arm_ang = -24.0 + math.sin(t * 7.0) * 18.0
            draw_bean_character(frame, 310, floor_y, 1.14, t, cur_expr, arm_ang)

        # Top HUD Pill
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle([140, 110, 940, 205], radius=34, fill=(15, 23, 42, 235), outline=(255, 214, 10, 255), width=6)
        draw.text((540, 158), beat["hud_label"], font=font_hud, fill=(255, 230, 64), anchor="mm")

        # Safe-Zone Single-Word Captions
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
        f"🎬 *Ethos Vision — Mute-Readable 2.5D Short*\n\n"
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
    print("✅ Delivered mute-readable 2.5D video & metadata to Telegram!")


def main():
    topic = CUSTOM_TOPIC if CUSTOM_TOPIC else random.choice(STORY_SEEDS)
    print(f"=== Ethos Vision Mute-Readable 2.5D Pipeline | Story: {topic} ===")

    script_data = generate_rick_script(topic)
    print(f"Script ready: {script_data['title']}")

    backdrop = build_crisp_backdrop(script_data.get("scene_prompt", "industrial testing workshop"))
    print("Crisp 2.5D workshop backdrop ready")

    audio_path, timeline = asyncio.run(build_master_audio(script_data))
    print(f"Master audio normalized to -14 LUFS ({timeline[-1]['end']:.1f}s)")

    output_mp4 = WORK_DIR / "final_short.mp4"
    render_hybrid_video(backdrop, timeline, audio_path, output_mp4)
    print(f"Rendered: {output_mp4} ({output_mp4.stat().st_size / (1024*1024):.2f} MB)")

    send_to_telegram(output_mp4, script_data)


if __name__ == "__main__":
    main()
