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
    "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you block it",
    "How a teenager tricked a 10-ton bank vault door using nothing but a tiny rubber wedge",
    "Why bridges have jagged metal teeth gaps and what happens when summer heat hits 100 degrees",
    "How a cyclist beat an Olympic sprinter by hiding behind a giant cardboard wind shield",
    "Why ship anchors have a weird hinged claw and how one tiny chain stops a 200,000-ton tanker",
    "How a chess player hid a tiny vibrating motor inside his shoe to beat a grandmaster",
    "Why high-voltage power lines hang loose in summer and snap tight like guitar strings in winter",
    "How a diver survived 60 hours trapped underwater inside an upside-down sunken tugboat air pocket",
    "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside tunnels",
    "How one tiny drop of gallium metal turns a solid aluminum padlock into crumbly wet paper",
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
    system_prompt = """You are an elite viral YouTube Shorts writer specializing in 'Rick's Clips' 2D bean-head animated explainers (40-44 seconds total, 80%+ Stayed-to-Watch, 95%+ loop retention).

Output STRICT valid JSON only. No markdown fences, no commentary.

MANDATORY RETENTION & STORY RULES (THE MOCKED GENIUS 5-ACT ENGINE):
1. ACT 1 — THE 3-SECOND VISUAL HOOK (Beat 0, ~4s):
   - Open directly on a protagonist performing an absurd or dangerous action in a vivid scene.
   - STRICTLY NO years, NO dates, NO commas that create dead pauses, NO "Did you know". Link clauses seamlessly with "and", "so", or "until".
2. ACT 2 — MOCKERY (Beat 1, ~8s):
   - An authority figure or onlooker laughs right in the protagonist's face, creating instant human conflict.
3. ACT 3 — ESCALATION & MYSTERY (Beat 2, ~9s):
   - Stakes escalate into chaos while NEVER explaining how the trick/physics works yet. Keep curiosity locked!
4. ACT 4 — "YOU SEE..." INTERNAL CUTAWAY (Beat 3, ~11s):
   - Start this beat with the exact words "You see," and explain the hidden mechanism/physics cleanly in 2 crisp sentences.
5. ACT 5 — FINAL TWIST & SEAMLESS LOOP (Beat 4, ~7s):
   - STRICTLY NO wrap-up moral, NO summary lesson, NO "Subscribe" callout!
   - Land the sharpest twist in the final 3 seconds and craft the last 4-6 words so they flow grammatically straight back into the first word of Beat 0 when the video loops!
6. SPOKEN TEXT RULE:
   - Natural sentence-case words ONLY. No ALL-CAPS, no brackets, no sound effects written in text.
7. VISUAL & MACRO-INSERT METADATA FOR EACH BEAT (5 beats total):
   - 'environment': one of ["cabin", "lab", "street_night", "workshop", "vault"]
   - 'camera_mode':
       * Beat 0 MUST be "hook_4beat" (Wide -> Snap Hand -> Tilt Gauge -> Pull Back Grin)
       * Beat 1 MUST be "medium_mockery" (Medium-tight 2-character confrontation)
       * Beat 2 MUST be "escalation_dynamic" (Dynamic zoom + macro gauge insert)
       * Beat 3 MUST be "cutaway_xray" (Internal cross-section cutaway diagram)
       * Beat 4 MUST be "twist_closeup" (Extreme close-up + macro readout)
   - 'prop_label': short 2-4 word HUD/gauge readout (e.g., "8.0 PSI FORCE", "0.02 MM GAP", "99.9% LOCKED", "300°C THERMAL")
   - 'gauge_percent': integer 15..98 representing the physical stress/meter level in that beat.
   - 'accent_word': single uppercase word from 'spoken_text' to highlight in yellow.

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Science",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "environment": "cabin",
      "camera_mode": "hook_4beat",
      "prop_label": "8.0 PSI FORCE",
      "gauge_percent": 35,
      "accent_word": "CRACKED"
    }
  ]
}"""

    user_msg = f"Write a 5-act Mocked Genius Rick's Clips script (~40s total, seamless loop, zero wrap-up moral) about: {topic}"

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
            print(f"[Groq model discovery warning]: {e}")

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
                else:
                    print(f"  -> HTTP {resp.status_code}: {resp.text[:150]}")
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
    def fix_caps(m):
        w = m.group(0)
        return w if w in {"PSI", "MM", "DNA", "USA", "TV", "AI", "IQ"} else w.lower()
    text = re.sub(r"\b[A-Z]{2,}\b", fix_caps, text)
    return re.sub(r"\s+", " ", text).strip()


async def synthesize_natural_voice(text: str, out_mp3: Path) -> tuple[float, list[dict]]:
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

    # Natural 1.00x speed (rate="+0%") for maximum clarity and retention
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

    # Trim trailing silence to 0.0s for seamless loop
    trimmed_mp3 = out_mp3.with_suffix(".trim.mp3")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_mp3),
            "-af", "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,"
                   "areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse",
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
            wd = dur * (len(w) / total_c)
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
            dur, words = await synthesize_natural_voice(b["spoken_text"], mp3_path)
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
                "environment": b.get("environment", "lab"),
                "camera_mode": b.get("camera_mode", "medium_mockery"),
                "prop_label": str(b.get("prop_label", "SYSTEM ACTIVE")).upper()[:22],
                "gauge_percent": max(10, min(99, int(b.get("gauge_percent", 55)))),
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
        0.025 * np.sin(2 * np.pi * 65.4 * t_arr)
        + 0.015 * np.sin(2 * np.pi * 98.0 * t_arr) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.8 * t_arr))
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


def build_environment_backdrop(env: str) -> Image.Image:
    palettes = {
        "cabin": ((18, 28, 54), (36, 58, 102), (255, 168, 68)),
        "lab": ((14, 32, 48), (24, 64, 88), (0, 229, 255)),
        "street_night": ((16, 18, 42), (38, 32, 78), (255, 72, 164)),
        "workshop": ((26, 24, 38), (54, 46, 68), (255, 184, 52)),
        "vault": ((16, 22, 34), (34, 46, 66), (255, 145, 48)),
    }
    top_c, mid_c, warm_c = palettes.get(env, palettes["lab"])

    w, h = 1440, 2560
    bg = Image.new("RGB", (w, h), top_c)
    draw = ImageDraw.Draw(bg)

    for y in range(h):
        r = y / h
        c = tuple(int(top_c[i] * (1 - r) + mid_c[i] * r) for i in range(3))
        draw.line([(0, y), (w, y)], fill=c)

    for x in range(120, w, 240):
        draw.rectangle([x, 180, x + 16, h - 420], fill=tuple(max(0, c - 10) for c in top_c))
    draw.rectangle([0, h - 520, w, h], fill=(12, 16, 28))
    draw.line([(0, h - 520), (w, h - 520)], fill=warm_c, width=6)

    draw.rounded_rectangle([540, 560, 1280, 1480], radius=48, fill=(22, 36, 62), outline=(72, 108, 156), width=14)
    draw.rounded_rectangle([580, 600, 1240, 1440], radius=32, fill=(32, 68, 112))

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    for rad in range(620, 40, -35):
        alpha = int(38 * (1 - rad / 620))
        gdraw.ellipse([980 - rad, 980 - rad, 980 + rad, 980 + rad], fill=(*warm_c, alpha))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow).convert("RGB")
    return bg.filter(ImageFilter.GaussianBlur(radius=2.2))


def draw_bean_character(
    canvas: Image.Image,
    cx: int,
    cy: int,
    scale: float,
    t: float,
    expression: str,
    arm_angle_deg: float,
    is_antagonist: bool = False,
    rim_color: tuple[int, int, int] = (255, 175, 65),
    holding_prop: str | None = None,
):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    s = scale
    head_pop = 1.0 + 0.04 * math.exp(-((t % 1.2) * 10.0))
    bob_y = int(math.sin(t * 7.0 + (1.5 if is_antagonist else 0.0)) * 10 * s)
    cy += bob_y

    skin = (242, 224, 206) if not is_antagonist else (228, 208, 194)
    shirt = (232, 68, 62) if not is_antagonist else (52, 73, 94)
    pants = (28, 36, 52)
    outline = (18, 22, 32)
    lw = max(4, int(7 * s))

    hip_y = cy + int(125 * s)
    foot_y = cy + int(295 * s)
    stride = int(math.sin(t * 6.0) * 14 * s) if not is_antagonist else 0
    for leg_dx, step in [(-38, stride), (38, -stride)]:
        lx = cx + int(leg_dx * s)
        d.line([(lx, hip_y), (lx + step, foot_y)], fill=pants, width=max(10, int(24 * s)))
        d.rounded_rectangle(
            [lx + step - int(22 * s), foot_y - int(10 * s), lx + step + int(42 * s), foot_y + int(18 * s)],
            radius=int(12 * s),
            fill=(245, 245, 245),
            outline=outline,
            width=lw,
        )

    torso_box = [cx - int(78 * s), cy - int(35 * s), cx + int(78 * s), hip_y + int(12 * s)]
    d.rounded_rectangle(torso_box, radius=int(64 * s), fill=shirt, outline=outline, width=lw)
    d.arc(
        [torso_box[0] + int(8 * s), torso_box[1] + int(8 * s), torso_box[2] - int(6 * s), torso_box[3] - int(8 * s)],
        start=-75, end=75, fill=(*rim_color, 210), width=max(4, int(9 * s))
    )

    hw = int(96 * s * head_pop)
    hh = int(124 * s * head_pop)
    head_cy = cy - int(148 * s)
    head_box = [cx - hw, head_cy - hh, cx + hw, head_cy + hh]
    d.rounded_rectangle(head_box, radius=int(88 * s), fill=skin, outline=outline, width=lw)
    d.arc(
        [head_box[0] + int(8 * s), head_box[1] + int(8 * s), head_box[2] - int(6 * s), head_box[3] - int(8 * s)],
        start=-70, end=70, fill=(*rim_color, 220), width=max(4, int(10 * s))
    )

    if not is_antagonist:
        d.chord([cx - hw, head_cy - hh - int(8 * s), cx + hw, head_cy - int(18 * s)], start=185, end=355, fill=(28, 32, 44), outline=outline, width=lw)
    else:
        d.rectangle([cx - hw, head_cy - hh - int(16 * s), cx + hw, head_cy - int(58 * s)], fill=(34, 44, 68), outline=outline, width=lw)
        d.rectangle([cx - hw - int(26 * s), head_cy - int(64 * s), cx + int(30 * s), head_cy - int(48 * s)], fill=(20, 26, 40))

    dir_sign = -1 if is_antagonist else 1
    eye_y = head_cy - int(18 * s)
    eye_r = int(23 * s)
    blink = (int(t * 10) % 37 == 0)

    for e_off in [-32, 26]:
        ex = cx + int(e_off * s * dir_sign)
        if blink:
            d.line([(ex - eye_r, eye_y), (ex + eye_r, eye_y)], fill=outline, width=lw)
        else:
            ey_scale = 1.22 if expression == "shock" else (0.72 if expression == "squint" else 1.0)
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
        d.line([(ex - int(20 * s), brow_y - tilt), (ex + int(20 * s), brow_y + tilt)], fill=outline, width=max(4, int(7 * s)))

    my = head_cy + int(44 * s)
    if expression == "shock":
        d.ellipse([cx - int(22 * s), my - int(26 * s), cx + int(22 * s), my + int(28 * s)], fill=(120, 24, 34), outline=outline, width=lw)
    elif expression == "grin":
        d.chord([cx - int(38 * s), my - int(22 * s), cx + int(38 * s), my + int(26 * s)], start=0, end=180, fill=(255, 255, 255), outline=outline, width=lw)
    elif expression == "squint":
        d.line([(cx - int(26 * s), my + int(4 * s)), (cx + int(28 * s), my - int(4 * s))], fill=outline, width=lw)
    else:
        d.arc([cx - int(32 * s), my - int(16 * s), cx + int(34 * s), my + int(20 * s)], start=10, end=165, fill=outline, width=lw)

    # Connected Arm Rigging (Shoulder -> Elbow -> Hand)
    shoulder_x = cx + int(22 * s * dir_sign)
    shoulder_y = cy + int(10 * s)
    rad = math.radians(arm_angle_deg)
    arm_len = 135 * s
    elbow_x = shoulder_x + int(math.cos(rad) * (arm_len * 0.52) * dir_sign)
    elbow_y = shoulder_y + int(math.sin(rad) * (arm_len * 0.52) + 18 * s)
    hand_x = shoulder_x + int(math.cos(rad) * arm_len * dir_sign)
    hand_y = shoulder_y + int(math.sin(rad) * arm_len)

    d.line([(shoulder_x, shoulder_y), (elbow_x, elbow_y)], fill=shirt, width=max(12, int(26 * s)))
    d.line([(elbow_x, elbow_y), (hand_x, hand_y)], fill=skin, width=max(10, int(20 * s)))
    hr = int(19 * s)
    d.ellipse([hand_x - hr, hand_y - hr, hand_x + hr, hand_y + hr], fill=skin, outline=outline, width=max(3, int(5 * s)))

    if holding_prop == "gum":
        d.ellipse([hand_x + int(10 * s), hand_y - int(12 * s), hand_x + int(38 * s), hand_y + int(12 * s)], fill=(255, 105, 180), outline=outline, width=4)
    elif holding_prop == "coin":
        d.ellipse([hand_x + int(8 * s), hand_y - int(18 * s), hand_x + int(44 * s), hand_y + int(18 * s)], fill=(255, 215, 0), outline=outline, width=4)
        d.ellipse([hand_x + int(21 * s), hand_y - int(5 * s), hand_x + int(31 * s), hand_y + int(5 * s)], fill=(32, 68, 112))

    canvas.alpha_composite(layer)


def draw_cutaway_and_macro(
    canvas: Image.Image,
    mode: str,
    prop_label: str,
    gauge_percent: int,
    t: float,
    font_hud: ImageFont.FreeTypeFont,
):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    if mode == "cutaway_xray":
        panel = [140, 420, 940, 1260]
        d.rounded_rectangle(panel, radius=42, fill=(14, 24, 44, 238), outline=(0, 229, 255, 255), width=8)
        d.text((540, 485), "INTERNAL CUTAWAY VIEW", font=font_hud, fill=(0, 229, 255), anchor="mm")

        colors = [(255, 167, 38, 210), (66, 165, 245, 190), (102, 187, 106, 190)]
        for i, col in enumerate(colors):
            px = 280 + i * 210
            shift = int(math.sin(t * 4.0 + i) * 10)
            d.rounded_rectangle([px, 580 + shift, px + 46, 1120 + shift], radius=14, fill=col, outline=(255, 255, 255, 240), width=5)

        for p in range(7):
            prog = ((t * 1.4 + p * 0.14) % 1.0)
            ax = int(210 + prog * 660)
            ay = 860 + int(math.sin(prog * math.pi * 2) * 28)
            d.ellipse([ax - 14, ay - 14, ax + 14, ay + 14], fill=(255, 235, 59, 245))
            d.line([(ax - 36, ay), (ax, ay)], fill=(255, 235, 59, 180), width=8)

    else:
        box = [520, 470, 1010, 960]
        d.rounded_rectangle(box, radius=40, fill=(16, 22, 36, 235), outline=(255, 214, 10, 255), width=8)
        cx, cy = 765, 725
        rad = 155
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(26, 36, 56, 255), outline=(255, 255, 255, 220), width=8)

        jitter = math.sin(t * 28.0) * 3.0
        pct = max(5, min(99, gauge_percent + jitter))
        ang = math.radians(150 + (pct / 100.0) * 240.0)
        nx = cx + int(math.cos(ang) * (rad - 28))
        ny = cy + int(math.sin(ang) * (rad - 28))
        needle_col = (255, 68, 58) if pct > 75 else (0, 230, 118)
        d.line([(cx, cy), (nx, ny)], fill=needle_col, width=12)
        d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(255, 255, 255))

    d.rounded_rectangle([160, 110, 920, 210], radius=34, fill=(15, 23, 42, 235), outline=(255, 214, 10, 255), width=6)
    d.text((540, 160), prop_label, font=font_hud, fill=(255, 230, 64), anchor="mm")

    canvas.alpha_composite(layer)


def render_ricks_clips_video(timeline: list[dict], audio_path: Path, output_mp4: Path):
    total_dur = timeline[-1]["end"]
    total_frames = int(math.ceil(total_dur * FPS))

    env_cache = {b["environment"]: build_environment_backdrop(b["environment"]) for b in timeline}

    font_hud = get_font(44)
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

        drift_x = int(math.sin(t * 2.3) * 18)
        drift_y = int(math.cos(t * 1.9) * 14)

        if mode == "hook_4beat":
            bt = t - beat["start"]
            if bt < 0.5:
                cam_zoom, pan_x, pan_y = 1.04, 160, 260
            elif bt < 1.2:
                cam_zoom, pan_x, pan_y = 1.38, 340, 340
            elif bt < 2.1:
                cam_zoom, pan_x, pan_y = 1.45, 420, 240
            else:
                cam_zoom, pan_x, pan_y = 1.18, 220, 280
        elif mode == "medium_mockery":
            cam_zoom, pan_x, pan_y = 1.14 + 0.06 * b_prog, 180, 280
        elif mode == "escalation_dynamic":
            cam_zoom, pan_x, pan_y = 1.22 + 0.12 * b_prog, 250, 300
        elif mode == "cutaway_xray":
            cam_zoom, pan_x, pan_y = 1.10 + 0.08 * b_prog, 200, 260
        else:
            cam_zoom, pan_x, pan_y = 1.32 + 0.10 * b_prog, 220, 250

        base_bg = env_cache[beat["environment"]]
        zw, zh = int(base_bg.width * cam_zoom), int(base_bg.height * cam_zoom)
        bg_scaled = base_bg.resize((zw, zh), Image.Resampling.BILINEAR)
        cx_crop = max(0, min(zw - WIDTH, pan_x + drift_x))
        cy_crop = max(0, min(zh - HEIGHT, pan_y + drift_y))
        frame = bg_scaled.crop((cx_crop, cy_crop, cx_crop + WIDTH, cy_crop + HEIGHT)).convert("RGBA")

        expr_idx = int(t / 1.2) % len(expressions)
        cur_expr = "shock" if (t >= beat["accent_time"] and t <= beat["accent_time"] + 1.1) else expressions[expr_idx]

        if mode == "cutaway_xray":
            draw_cutaway_and_macro(frame, "cutaway_xray", beat["prop_label"], beat["gauge_percent"], t, font_hud)
            draw_bean_character(frame, 230, 1290, 0.88, t, cur_expr, -35.0)
        elif mode == "medium_mockery":
            draw_bean_character(frame, 330, 1180, 1.18, t, "squint", -20.0, holding_prop="coin")
            draw_bean_character(frame, 770, 1180, 1.18, t, "grin", -45.0, is_antagonist=True)
            draw_cutaway_and_macro(frame, "macro", beat["prop_label"], beat["gauge_percent"], t, font_hud)
        elif mode == "twist_closeup":
            draw_bean_character(frame, 390, 1240, 1.42, t, "shock", -55.0)
            draw_cutaway_and_macro(frame, "macro", beat["prop_label"], beat["gauge_percent"], t, font_hud)
        else:
            arm_ang = -32.0 + math.sin(t * 5.0) * 14.0
            draw_bean_character(frame, 350, 1160, 1.22, t, cur_expr, arm_ang, holding_prop="gum")
            draw_cutaway_and_macro(frame, "macro", beat["prop_label"], beat["gauge_percent"], t, font_hud)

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
                    (WIDTH // 2, HEIGHT - 490 + pop_y),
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
    status_block = "\n".join(status_lines) if status_lines else "Rendered locally"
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
    print(f"Master audio normalized to -14 LUFS ({timeline[-1]['end']:.1f}s, 0.0s loop trim)")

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
