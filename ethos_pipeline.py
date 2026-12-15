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
from PIL import Image, ImageDraw, ImageFilter, ImageFont

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
YT_CLIENT_ID = os.environ.get("YT_CLIENT_ID", "").strip()
YT_CLIENT_SECRET = os.environ.get("YT_CLIENT_SECRET", "").strip()
YT_REFRESH_TOKEN = os.environ.get("YT_REFRESH_TOKEN", "").strip()
YT_PRIVACY = os.environ.get("YT_PRIVACY", "unlisted").strip() or "unlisted"
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CUSTOM_TOPIC = os.environ.get("CUSTOM_TOPIC", "").strip()

WIDTH, HEIGHT = 1080, 1920
FPS = 30
WORK_DIR = Path("build_temp")
WORK_DIR.mkdir(parents=True, exist_ok=True)

STORY_SEEDS = [
    "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you plug it with gum",
    "How a teenager tricked a 10-ton bank vault door using nothing but a tiny rubber wedge",
    "Why bridges have jagged metal teeth gaps and what happens when summer heat hits 100 degrees",
    "How a diver survived 60 hours trapped underwater inside an upside-down sunken tugboat air pocket",
    "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside tunnels",
    "How one tiny drop of gallium metal turns a solid aluminum padlock into crumbly wet paper",
    "Why high-voltage power lines hang loose in summer and snap tight like guitar strings in winter",
    "How a cyclist beat an Olympic sprinter by drafting behind a giant custom wind shield",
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
    system_prompt = """You are an elite viral YouTube Shorts scriptwriter specializing in 'Rick's Clips' 2D bean-head animated explainers (36-42 seconds total, 80%+ Stayed-to-Watch, 95%+ loop retention).

Output STRICT valid JSON only. No markdown fences, no commentary.

MANDATORY STORY & RETENTION RULES (THE MOCKED GENIUS 5-ACT ENGINE):
1. ACT 1 — THE 3-SECOND VISUAL HOOK (Beat 0, ~4.5s):
   - Open directly on the protagonist performing an absurd or risky action in the scene.
   - STRICTLY NO years, NO dates, NO "Did you know". Link actions seamlessly with "and", "so", or "until".
2. ACT 2 — MOCKERY (Beat 1, ~7.5s):
   - An authority figure or onlooker laughs right in the protagonist's face, creating instant human conflict.
3. ACT 3 — ESCALATION & MYSTERY (Beat 2, ~8.5s):
   - Stakes escalate into chaos while NEVER explaining how the physics/trick works yet.
4. ACT 4 — "YOU SEE..." INTERNAL CUTAWAY (Beat 3, ~11s):
   - Start this beat with the exact words "You see," and explain the hidden mechanism cleanly in 2 crisp sentences.
5. ACT 5 — FINAL TWIST & SEAMLESS LOOP (Beat 4, ~6.5s):
   - STRICTLY NO wrap-up moral, NO summary lesson, NO "Subscribe" callout!
   - Land the sharpest twist in the final 3 seconds, and end with a complete grammatical clause that leads naturally back into Beat 0's opening words!
6. SPOKEN TEXT PURITY:
   - ONLY natural spoken English sentences. NEVER include stage directions, sound effects, or action tags like "laugh", "shatter", "gasp", or "boom" tacked onto sentences!
7. SCENE & VISUAL METADATA FOR EACH BEAT (5 beats total):
   - 'scene_type': one of ["airplane_cabin", "lab", "vault", "bridge_outdoor"]
   - 'camera_mode':
       * Beat 0 MUST be "hook_4beat"
       * Beat 1 MUST be "medium_mockery"
       * Beat 2 MUST be "escalation_chaos"
       * Beat 3 MUST be "cutaway_xray"
       * Beat 4 MUST be "twist_closeup"
   - 'hud_label': short 2-4 word top status tag (e.g., "35,000 FT ALTITUDE", "8.0 PSI CABIN FORCE", "BLEED HOLE ACTIVE", "OUTER PANE CRACKED")
   - 'prop_item': one of ["gum", "wedge", "wrench", "none"]
   - 'accent_word': single uppercase word from 'spoken_text' to pop in yellow.

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Science",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "scene_type": "airplane_cabin",
      "camera_mode": "hook_4beat",
      "hud_label": "35,000 FT ALTITUDE",
      "prop_item": "gum",
      "accent_word": "PINHOLE"
    }
  ]
}"""

    user_msg = f"Write a 5-act Mocked Genius Rick's Clips script (~38s total, complete sentences, seamless loop, zero stage directions) about: {topic}"

    if GROQ_API_KEY:
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
        models_to_try = []
        try:
            m_resp = requests.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=20)
            if m_resp.status_code == 200:
                blocked = ("whisper", "guard", "tts", "embed", "vision", "orpheus", "allam", "compound", "safeguard")
                live_ids = [
                    m["id"] for m in m_resp.json().get("data", [])
                    if not any(x in m["id"].lower() for x in blocked)
                ]
                fast = [m for m in live_ids if not any(r in m.lower() for r in ("qwen", "gpt-oss", "r1"))]
                models_to_try = fast + [m for m in live_ids if m not in fast]
        except Exception as e:
            print(f"[Groq discovery warning]: {e}")

        for attempt, model_id in enumerate(models_to_try[:6]):
            try:
                print(f"[Groq Script Attempt {attempt+1}]: {model_id}")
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
                print(f"  -> Error: {e}")

    if GEMINI_API_KEY:
        for g_model in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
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
            except Exception as e:
                print(f"  -> Gemini error: {e}")

    raise RuntimeError("Failed to generate script JSON from Groq and Gemini.")


def clean_spoken_text(text: str) -> str:
    text = re.sub(r"\[.*?\]|\(.*?\)|\*.*?\*", "", text)
    # Strip accidental trailing stage-direction words
    text = re.sub(r"\b(laugh|laughs|shatter|gasp|gasps|boom|sigh)\s*[.!?]?$", ".", text, flags=re.IGNORECASE)
    def fix_caps(m):
        w = m.group(0)
        return w if w in {"PSI", "MM", "DNA", "USA", "TV", "AI", "IQ", "FT"} else w.lower()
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
                    words.append({"word": chunk["text"], "start": st, "end": st + max(0.10, du)})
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

    # Gentle silence trim that preserves the final consonant cleanly
    trimmed_mp3 = out_mp3.with_suffix(".trim.mp3")
    pad_filter = ",apad=pad_dur=0.18" if is_last else ""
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
        raw_w = text.split()
        total_c = max(1, sum(len(w) for w in raw_w))
        cur = 0.0
        for w in raw_w:
            wd = (dur - (0.18 if is_last else 0.0)) * (len(w) / total_c)
            words.append({"word": w, "start": cur, "end": cur + wd})
            cur += wd

    return dur, words


async def build_master_audio(script_data: dict) -> tuple[Path, list[dict]]:
    beats = script_data["beats"][:5]
    concat_file = WORK_DIR / "concat.txt"
    timeline = []
    sfx_events = []
    cursor = 0.0

    with open(concat_file, "w") as f:
        for idx, b in enumerate(beats):
            mp3_path = WORK_DIR / f"beat_{idx:02d}.mp3"
            dur, words = await synthesize_natural_voice(b["spoken_text"], mp3_path, is_last=(idx == len(beats) - 1))
            f.write(f"file '{mp3_path.resolve()}'\n")

            accent = str(b.get("accent_word", "")).upper()
            accent_t = cursor + dur * 0.45
            found_accent = False
            for w in words:
                w["start"] += cursor
                w["end"] += cursor
                cw = re.sub(r"[^\w'-]", "", w["word"]).upper()
                if cw == accent and not found_accent:
                    accent_t = w["start"]
                    found_accent = True

            entry = {
                "idx": idx,
                "act": int(b.get("act", idx + 1)),
                "spoken_text": b["spoken_text"],
                "scene_type": b.get("scene_type", "airplane_cabin"),
                "camera_mode": b.get("camera_mode", "medium_mockery"),
                "hud_label": str(b.get("hud_label", "LIVE SIMULATION")).upper()[:24],
                "prop_item": b.get("prop_item", "none"),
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


def build_rich_scene(scene_type: str) -> Image.Image:
    """Renders a detailed 2.5D architectural environment with floor, windows, lighting, and depth."""
    w, h = 1440, 2560
    bg = Image.new("RGB", (w, h), (18, 28, 52))
    d = ImageDraw.Draw(bg)

    # Cool blue-slate ambient wall gradient
    for y in range(h):
        r = y / h
        c = (int(16 + 22 * r), int(26 + 34 * r), int(48 + 52 * r))
        d.line([(0, y), (w, y)], fill=c)

    # Curved aircraft fuselage ribs / structural panels
    for x in range(180, w, 360):
        d.rectangle([x, 120, x + 28, 1780], fill=(24, 38, 66))
        d.line([(x + 28, 120), (x + 28, 1780)], fill=(56, 84, 128), width=4)

    # Overhead luggage bins
    d.rounded_rectangle([120, 260, 1320, 500], radius=45, fill=(36, 52, 84), outline=(74, 106, 152), width=8)
    d.line([(160, 440), (1280, 440)], fill=(255, 196, 88), width=6)

    # Two Detailed Oval Airplane Windows with Stratosphere Sky, Clouds & Bleed Pinhole
    for wx in (440, 960):
        # Outer plastic bezel
        d.rounded_rectangle([wx - 175, 620, wx + 175, 1140], radius=155, fill=(210, 222, 238), outline=(42, 62, 96), width=12)
        # Deep sky gradient inside window
        d.rounded_rectangle([wx - 142, 652, wx + 142, 1108], radius=130, fill=(28, 108, 198))
        d.rounded_rectangle([wx - 142, 880, wx + 142, 1108], radius=110, fill=(92, 168, 238))
        # Fluffy clouds outside
        d.ellipse([wx - 110, 960, wx + 30, 1045], fill=(245, 250, 255))
        d.ellipse([wx - 20, 945, wx + 115, 1035], fill=(235, 244, 255))
        # Glass reflection highlight
        d.line([(wx - 90, 720), (wx - 30, 820)], fill=(185, 225, 255), width=10)
        # The famous tiny Bleed Hole near bottom center of inner pane!
        d.ellipse([wx - 10, 1045, wx + 10, 1065], fill=(15, 24, 42), outline=(255, 214, 10), width=4)

    # Cabin Floor & Passenger Seat Silhouettes (grounding characters on a real floor!)
    d.rectangle([0, 1740, w, h], fill=(16, 22, 36))
    d.line([(0, 1740), (w, 1740)], fill=(255, 178, 72), width=8)
    for sx in (220, 1140):
        d.rounded_rectangle([sx - 90, 1280, sx + 90, 1745], radius=36, fill=(26, 38, 64), outline=(52, 74, 112), width=6)

    # Warm amber key light glow from the cabin windows
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    for rad in range(580, 40, -35):
        alpha = int(34 * (1 - rad / 580))
        gdraw.ellipse([860 - rad, 920 - rad, 860 + rad, 920 + rad], fill=(255, 180, 75, alpha))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow).convert("RGB")
    return bg.filter(ImageFilter.GaussianBlur(radius=1.8))


def draw_bean_character(
    canvas: Image.Image,
    cx: int,
    foot_y: int,
    scale: float,
    t: float,
    expression: str,
    arm_angle_deg: float,
    is_antagonist: bool = False,
    rim_color: tuple[int, int, int] = (255, 185, 75),
    holding_prop: str = "none",
):
    """
    Renders a grounded Rick's Clips bean-head character anchored at foot_y:
    - Contact shadow on floor (never floating!)
    - Both back arm and front connected arm (Shoulder -> Elbow -> Hand)
    - Neck collar join + warm rim light + 1.2s micro-acting expressions
    """
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    s = scale
    dir_sign = -1 if is_antagonist else 1
    head_pop = 1.0 + 0.045 * math.exp(-((t % 1.2) * 10.0))
    squash = math.sin(t * 7.0 + (1.5 if is_antagonist else 0.0)) * 7 * s

    # Ground contact shadow directly under shoes
    d.ellipse(
        [cx - int(95 * s), foot_y - int(14 * s), cx + int(95 * s), foot_y + int(22 * s)],
        fill=(8, 12, 22, 165),
    )

    hip_y = foot_y - int(165 * s)
    torso_cy = hip_y - int(125 * s) + int(squash)

    skin = (244, 225, 206) if not is_antagonist else (228, 206, 192)
    shirt = (232, 66, 60) if not is_antagonist else (44, 62, 88)
    pants = (26, 34, 50)
    outline = (16, 20, 30)
    lw = max(4, int(7 * s))

    # 1. Back Arm (subtle counter-swing behind torso)
    back_sx = cx - int(36 * s * dir_sign)
    back_sy = torso_cy - int(15 * s)
    back_hx = back_sx - int(42 * s * dir_sign)
    back_hy = back_sy + int(105 * s + math.cos(t * 5.0) * 12 * s)
    d.line([(back_sx, back_sy), (back_hx, back_hy)], fill=shirt, width=max(10, int(22 * s)))
    hr = int(17 * s)
    d.ellipse([back_hx - hr, back_hy - hr, back_hx + hr, back_hy + hr], fill=skin, outline=outline, width=max(3, int(5 * s)))

    # 2. Legs & Sneakers firmly planted on foot_y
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

    # 3. Bean Torso + Collar
    torso_box = [cx - int(76 * s), torso_cy - int(48 * s), cx + int(76 * s), hip_y + int(12 * s)]
    d.rounded_rectangle(torso_box, radius=int(62 * s), fill=shirt, outline=outline, width=lw)
    d.arc(
        [torso_box[0] + int(8 * s), torso_box[1] + int(8 * s), torso_box[2] - int(6 * s), torso_box[3] - int(8 * s)],
        start=-75, end=75, fill=(*rim_color, 215), width=max(4, int(9 * s))
    )
    # Neck join
    d.rectangle([cx - int(22 * s), torso_cy - int(68 * s), cx + int(22 * s), torso_cy - int(36 * s)], fill=skin, outline=outline, width=max(3, int(5 * s)))

    # 4. Bean Head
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
        # Pilot / Crew Cap
        d.rectangle([cx - hw, head_cy - hh - int(16 * s), cx + hw, head_cy - int(58 * s)], fill=(30, 42, 66), outline=outline, width=lw)
        d.rectangle([cx - hw - int(28 * s), head_cy - int(64 * s), cx + int(28 * s), head_cy - int(48 * s)], fill=(18, 24, 38))

    # 5. Expressive Eyes, Brows & Mouth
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

    # 6. Front Connected Arm (Shoulder -> Elbow -> Hand)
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

    if holding_prop == "gum":
        d.ellipse([hand_x + int(10 * s), hand_y - int(12 * s), hand_x + int(40 * s), hand_y + int(12 * s)], fill=(255, 105, 180), outline=outline, width=4)
    elif holding_prop == "wedge":
        d.polygon(
            [(hand_x + int(8 * s), hand_y + int(12 * s)), (hand_x + int(48 * s), hand_y + int(12 * s)), (hand_x + int(48 * s), hand_y - int(14 * s))],
            fill=(255, 193, 7), outline=outline
        )

    canvas.alpha_composite(layer)


def draw_overlays_and_cutaway(
    canvas: Image.Image,
    mode: str,
    hud_label: str,
    t: float,
    font_hud: ImageFont.FreeTypeFont,
    font_small: ImageFont.FreeTypeFont,
):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    if mode == "escalation_chaos":
        # Visual frost / spiderweb crack overlay on the window area during escalation!
        cx, cy = 730, 620
        for ang_deg in range(0, 360, 45):
            rad = math.radians(ang_deg)
            ex = cx + int(math.cos(rad) * 190)
            ey = cy + int(math.sin(rad) * 190)
            d.line([(cx, cy), (ex, ey)], fill=(210, 245, 255, 220), width=6)
        for r in (65, 125, 180):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(210, 245, 255, 175), width=4)

    elif mode == "cutaway_xray":
        # Crisp 3-Pane Engineering Cross-Section Diagram ("You see...")
        panel = [110, 360, 970, 1180]
        d.rounded_rectangle(panel, radius=42, fill=(12, 22, 42, 242), outline=(0, 229, 255, 255), width=8)
        d.text((540, 425), "3-PANE PRESSURE EQUALIZER", font=font_hud, fill=(0, 229, 255), anchor="mm")

        panes = [
            ("OUTER PANE", (255, 167, 38, 220)),
            ("MIDDLE + HOLE", (66, 165, 245, 210)),
            ("INNER PANE", (102, 187, 106, 210)),
        ]
        for i, (label, col) in enumerate(panes):
            px = 260 + i * 240
            d.rounded_rectangle([px, 530, px + 44, 1020], radius=14, fill=col, outline=(255, 255, 255, 240), width=5)
            d.text((px + 22, 1065), label, font=font_small, fill=(220, 235, 255), anchor="mm")
            if i == 1:
                # Open gap for bleed hole
                d.rectangle([px - 4, 765, px + 48, 805], fill=(12, 22, 42, 255))

        # Animated pressure equalization arrows flowing through the bleed hole
        for p in range(6):
            prog = ((t * 1.3 + p * 0.16) % 1.0)
            ax = int(860 - prog * 640)
            ay = 785 + int(math.sin(prog * math.pi * 2) * 14)
            d.ellipse([ax - 12, ay - 12, ax + 12, ay + 12], fill=(255, 235, 59, 250))

    # Top Safe-Zone HUD Banner
    d.rounded_rectangle([140, 110, 940, 205], radius=34, fill=(15, 23, 42, 235), outline=(255, 214, 10, 255), width=6)
    d.text((540, 158), hud_label, font=font_hud, fill=(255, 230, 64), anchor="mm")

    canvas.alpha_composite(layer)


def render_ricks_clips_video(timeline: list[dict], audio_path: Path, output_mp4: Path):
    total_dur = timeline[-1]["end"]
    total_frames = int(math.ceil(total_dur * FPS))

    scene_bg = build_rich_scene("airplane_cabin")

    font_hud = get_font(42)
    font_small = get_font(26)
    font_cap = get_font(104)
    font_cap_big = get_font(124)

    still_indices = [
        0,
        int(0.6 * FPS),
        int(1.4 * FPS),
        int(total_frames * 0.30),
        int(total_frames * 0.68),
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
        mode = beat["camera_mode"]

        drift_x = int(math.sin(t * 2.3) * 16)
        drift_y = int(math.cos(t * 1.9) * 12)

        if mode == "hook_4beat":
            bt = t - beat["start"]
            if bt < 0.5:
                cam_zoom, pan_x, pan_y = 1.02, 160, 290
            elif bt < 1.2:
                cam_zoom, pan_x, pan_y = 1.32, 310, 340
            elif bt < 2.1:
                cam_zoom, pan_x, pan_y = 1.40, 380, 260
            else:
                cam_zoom, pan_x, pan_y = 1.14, 210, 290
        elif mode == "medium_mockery":
            cam_zoom, pan_x, pan_y = 1.10 + 0.05 * b_prog, 180, 290
        elif mode == "escalation_chaos":
            cam_zoom, pan_x, pan_y = 1.18 + 0.10 * b_prog, 230, 300
        elif mode == "cutaway_xray":
            cam_zoom, pan_x, pan_y = 1.06 + 0.06 * b_prog, 190, 270
        else:
            cam_zoom, pan_x, pan_y = 1.28 + 0.08 * b_prog, 210, 270

        zw, zh = int(scene_bg.width * cam_zoom), int(scene_bg.height * cam_zoom)
        bg_scaled = scene_bg.resize((zw, zh), Image.Resampling.BILINEAR)
        cx_crop = max(0, min(zw - WIDTH, pan_x + drift_x))
        cy_crop = max(0, min(zh - HEIGHT, pan_y + drift_y))
        frame = bg_scaled.crop((cx_crop, cy_crop, cx_crop + WIDTH, cy_crop + HEIGHT)).convert("RGBA")

        expr_idx = int(t / 1.2) % len(expressions)
        cur_expr = "shock" if (t >= beat["accent_time"] and t <= beat["accent_time"] + 1.1) else expressions[expr_idx]

        # Grounded floor line at y = 1485 (above the caption safe zone)
        floor_y = 1485

        if mode == "cutaway_xray":
            draw_overlays_and_cutaway(frame, "cutaway_xray", beat["hud_label"], t, font_hud, font_small)
            draw_bean_character(frame, 220, floor_y + 110, 0.85, t, cur_expr, -42.0, holding_prop="none")
        elif mode == "medium_mockery":
            draw_overlays_and_cutaway(frame, "normal", beat["hud_label"], t, font_hud, font_small)
            draw_bean_character(frame, 310, floor_y, 1.15, t, "squint", -15.0, holding_prop=beat["prop_item"])
            draw_bean_character(frame, 770, floor_y, 1.15, t, "grin", -45.0, is_antagonist=True, holding_prop="none")
        elif mode == "twist_closeup":
            draw_overlays_and_cutaway(frame, "normal", beat["hud_label"], t, font_hud, font_small)
            draw_bean_character(frame, 480, floor_y + 60, 1.38, t, "shock", -55.0, holding_prop="none")
        else:
            arm_ang = -36.0 + math.sin(t * 5.0) * 12.0
            draw_overlays_and_cutaway(frame, mode, beat["hud_label"], t, font_hud, font_small)
            draw_bean_character(frame, 380, floor_y, 1.18, t, cur_expr, arm_ang, holding_prop=beat["prop_item"])

        draw = ImageDraw.Draw(frame)
        active_w = None
        for w in beat["words"]:
            if w["start"] <= t <= w["end"] + 0.04:
                active_w = w
                break

        if active_w:
            cw = re.sub(r"[^\w'-]", "", active_w["word"]).upper()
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


def upload_to_youtube(video_path: Path, script_data: dict) -> str | None:
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and YT_REFRESH_TOKEN):
        print("YouTube credentials missing; skipping upload.")
        return None
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        creds = Credentials(
            token=None,
            refresh_token=YT_REFRESH_TOKEN,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=YT_CLIENT_ID,
            client_secret=YT_CLIENT_SECRET,
            scopes=["https://www.googleapis.com/auth/youtube.upload"],
        )
        creds.refresh(Request())
        youtube = build("youtube", "v3", credentials=creds)

        title = script_data.get("title", "Hidden Engineering Secret #Shorts").strip()
        if "#shorts" not in title.lower():
            title = f"{title[:88]} #Shorts"
        desc = f"{script_data.get('description', '')}\n\n#Shorts #Animation #Science #Engineering"

        media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=-1, resumable=True)
        req = youtube.videos().insert(
            part="snippet,status",
            body={
                "snippet": {"title": title[:100], "description": desc[:4900], "categoryId": "27"},
                "status": {"privacyStatus": YT_PRIVACY, "selfDeclaredMadeForKids": False},
            },
            media_body=media,
        )
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        yt_url = f"https://youtube.com/shorts/{resp.get('id')}"
        print(f"✅ Uploaded to YouTube Shorts: {yt_url}")
        return yt_url
    except Exception as e:
        print(f"⚠️ YouTube upload failed: {e}")
        return None


def send_to_telegram(video_path: Path, script_data: dict, status_lines: list[str]):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    status_block = "\n".join(status_lines) if status_lines else "Rendered & sent to Telegram"
    caption = (
        f"🎬 *Ethos Vision — Rick's Clips 2.5D Short*\n\n"
        f"{status_block}\n\n"
        f"*Title:* `{script_data['title']}`"
    )[:1024]
    with open(video_path, "rb") as vf:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo",
            data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption, "parse_mode": "Markdown", "supports_streaming": True},
            files={"video": (video_path.name, vf, "video/mp4")},
            timeout=120,
        ).raise_for_status()


def main():
    topic = CUSTOM_TOPIC if CUSTOM_TOPIC else random.choice(STORY_SEEDS)
    print(f"=== Ethos Vision 2.5D Pipeline | Story: {topic} ===")

    script_data = generate_rick_script(topic)
    print(f"Script ready: {script_data['title']}")

    audio_path, timeline = asyncio.run(build_master_audio(script_data))
    print(f"Master audio normalized to -14 LUFS ({timeline[-1]['end']:.1f}s)")

    output_mp4 = WORK_DIR / "final_short.mp4"
    render_ricks_clips_video(timeline, audio_path, output_mp4)
    print(f"Rendered: {output_mp4} ({output_mp4.stat().st_size / (1024*1024):.2f} MB)")

    status_lines = []
    yt_url = upload_to_youtube(output_mp4, script_data)
    if yt_url:
        status_lines.append(f"▶️ YouTube: {yt_url}")

    send_to_telegram(output_mp4, script_data, status_lines)


if __name__ == "__main__":
    main()
