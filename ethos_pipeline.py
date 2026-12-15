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
    "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you plug it with chewing gum",
    "How a teenager tricked a 10-ton steel bank vault door using nothing but a tiny yellow rubber wedge",
    "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside mountain tunnels",
    "Why suspension bridges have jagged metal teeth gaps and what happens when summer heat hits 100 degrees",
    "How one tiny drop of liquid gallium metal turns a solid aluminum padlock into crumbly wet paper",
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
    system_prompt = """You are an elite viral YouTube Shorts director and scriptwriter specializing in 'Rick's Clips' 2.5D animated explainers (36-40 seconds total, 80%+ Stayed-to-Watch, 95%+ retention).

Output STRICT valid JSON only. No markdown fences, no commentary.

MANDATORY 5-ACT MOCKED GENIUS STORY STRUCTURE:
1. ACT 1 — THE 3-SECOND VISUAL HOOK (Beat 0, ~4.5s):
   - Open directly with protagonist Rick doing a bold physical test on the machine/object in the scene.
   - STRICTLY NO dates, NO years, NO "Did you know". Connect actions smoothly with "and", "so", or "until".
2. ACT 2 — MOCKERY (Beat 1, ~7.5s):
   - A skeptical engineer or official laughs right in Rick's face, creating immediate human conflict.
3. ACT 3 — ESCALATION & MYSTERY (Beat 2, ~8.5s):
   - High-speed/high-pressure chaos hits while NEVER explaining the hidden engineering secret yet.
4. ACT 4 — "YOU SEE..." INTERNAL CUTAWAY (Beat 3, ~11s):
   - Start this beat with the exact words "You see," and reveal the engineering secret in 2 crisp, vivid sentences.
5. ACT 5 — FINAL TWIST & SEAMLESS LOOP HOOK (Beat 4, ~6s):
   - STRICTLY NO wrap-up moral, NO summary lesson, NO "Subscribe" callout, and DO NOT repeat Beat 0's sentence verbatim!
   - Land a sharp visual twist in the final 3 seconds that naturally sets up Beat 0.
6. SPOKEN TEXT PURITY:
   - Natural spoken English ONLY. No em-dashes (--), no brackets, no ALL-CAPS words, no stage directions.
7. BESPOKE 2.5D SCENE ART PROMPTS (CRITICAL FOR VISUAL QUALITY):
   - Each beat MUST include 'bg_prompt': a vivid, detailed description of the 2.5D animated background set for THAT EXACT MOMENT (e.g., Beat 0 shows the action setup, Beat 2 shows the high-tension crisis/cracking/sparks, Beat 4 shows the dramatic aftermath/open vault/revealed twist). Always specify: "2.5D stylized Pixar-meets-Rick's-Clips animated background set, cool blue ambient shadows with warm amber rim lighting, empty lower foreground floor space for characters, strictly NO people, NO characters, NO text".
   - Also include 'cutaway_prompt' at top level: a detailed prompt for Act 4's clean 2.5D glowing cyan engineering cross-section diagram showing the exact internal physics of this story, with strictly NO text or labels.

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Engineering",
  "cutaway_title": "3-PANE BLEED HOLE",
  "cutaway_prompt": "2.5D clean glowing cyan engineering cutaway cross-section diagram of...",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "bg_prompt": "2.5D stylized animated background set of...",
      "camera_mode": "hook_4beat",
      "hud_label": "35,000 FT ALTITUDE",
      "accent_word": "PINHOLE"
    }
  ]
}"""

    user_msg = f"Write a 5-act Mocked Genius Rick's Clips script (~37s total, vivid bespoke bg_prompt per beat, seamless loop, no em-dashes) about: {topic}"

    # 1. Try Gemini 2.5 Flash first (fast, reliable JSON)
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

    # 2. Fallback to Groq if configured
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


def sanitize_art_prompt(p: str) -> str:
    # Remove copyrighted studio/channel names that trigger image safety filters
    p = re.sub(r"(?i)\b(pixar|disney|dreamworks|rick'?s\s*clips|meets)\b", "", p)
    p = re.sub(r"[-–—]+", " ", p)
    return re.sub(r"\s+", " ", p).strip()


def generate_25d_artwork(prompt: str, is_square_diagram: bool = False, fallback_img: Image.Image | None = None) -> Image.Image:
    """Generates rich 2.5D illustrated backgrounds or cutaway diagrams with brand-safe prompts and cooldowns."""
    clean_p = sanitize_art_prompt(prompt)
    style_suffix = (
        ", 2.5D stylized animated film background illustration, rich painterly lighting with cool blue shadows and warm amber neon highlights, "
        "crisp depth of field, strictly NO people, NO characters, NO faces, NO text, NO letters, NO watermark"
    )
    prompts_to_try = [
        f"{clean_p}{style_suffix}",
        f"{clean_p.split(',')[0][:90]}, 2.5D stylized digital painting, dramatic cool and warm lighting, no people, no text",
    ]
    raw_bytes = None

    for attempt_p in prompts_to_try:
        if raw_bytes:
            break
        if GEMINI_API_KEY:
            try:
                g_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={GEMINI_API_KEY}"
                body = {
                    "contents": [{"parts": [{"text": f"Generate a clean 2.5D animated background scene: {attempt_p}"}]}],
                    "generationConfig": {"responseModalities": ["IMAGE"]},
                }
                resp = requests.post(g_url, json=body, timeout=55)
                if resp.status_code == 200:
                    for cand in resp.json().get("candidates", []):
                        for part in cand.get("content", {}).get("parts", []):
                            inline = part.get("inlineData", {})
                            if inline.get("data"):
                                decoded = base64.b64decode(inline["data"])
                                if is_valid_image(decoded):
                                    raw_bytes = decoded
                                    break
                else:
                    print(f"  [Gemini Flash Image HTTP {resp.status_code}]: {resp.text[:140]}")
            except Exception as e:
                print(f"  [Gemini Flash Image warning]: {e}")

            if not raw_bytes:
                try:
                    aspect = "1:1" if is_square_diagram else "9:16"
                    im_url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={GEMINI_API_KEY}"
                    resp = requests.post(
                        im_url,
                        json={"instances": [{"prompt": attempt_p}], "parameters": {"sampleCount": 1, "aspectRatio": aspect}},
                        timeout=55,
                    )
                    if resp.status_code == 200:
                        preds = resp.json().get("predictions", [])
                        if preds and preds[0].get("bytesBase64Encoded"):
                            decoded = base64.b64decode(preds[0]["bytesBase64Encoded"])
                            if is_valid_image(decoded):
                                raw_bytes = decoded
                    else:
                        print(f"  [Imagen 3 HTTP {resp.status_code}]: {resp.text[:140]}")
                except Exception as e:
                    print(f"  [Imagen 3 warning]: {e}")

        if not raw_bytes:
            w, h = (900, 900) if is_square_diagram else (720, 1280)
            encoded = urllib.parse.quote(attempt_p)
            for model in ("flux", "turbo"):
                seed = random.randint(1000, 9999999)
                url = f"https://image.pollinations.ai/prompt/{encoded}?width={w}&height={h}&seed={seed}&nologo=true&model={model}"
                try:
                    resp = requests.get(url, timeout=65)
                    if resp.status_code == 200 and is_valid_image(resp.content):
                        raw_bytes = resp.content
                        break
                except Exception:
                    pass
                time.sleep(2.5)

    if not raw_bytes:
        if fallback_img is not None:
            print(f"  [Art fallback]: Reusing & shifting tone of previous scene for: {clean_p[:50]}")
            return fallback_img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if is_square_diagram:
            # Clean procedural glowing cutaway canvas if diagram image API is rate-limited
            diag = Image.new("RGB", (820, 620), (14, 28, 52))
            dd = ImageDraw.Draw(diag)
            for gx in range(40, 820, 60):
                dd.line([(gx, 0), (gx, 620)], fill=(22, 46, 78), width=2)
            for gy in range(40, 620, 60):
                dd.line([(0, gy), (820, gy)], fill=(22, 46, 78), width=2)
            dd.rounded_rectangle([110, 110, 710, 510], radius=28, outline=(0, 229, 255), width=6)
            return diag
        raise RuntimeError(f"Could not generate 2.5D set artwork for: {clean_p[:60]}")

    # Cooldown so consecutive Gemini image requests stay under per-minute quota
    time.sleep(3.0)

    img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    img = img.crop((0, int(img.height * 0.06), img.width, int(img.height * 0.94)))

    if is_square_diagram:
        return img.resize((820, 620), Image.Resampling.LANCZOS)

    target_w, target_h = 1440, 2560
    target_ratio = target_w / target_h
    src_ratio = img.width / max(1, img.height)
    if src_ratio > target_ratio:
        nw = int(img.height * target_ratio)
        left = (img.width - nw) // 2
        img = img.crop((left, 0, left + nw, img.height))
    else:
        nh = int(img.width / target_ratio)
        top = (img.height - nh) // 2
        img = img.crop((0, top, img.width, top + nh))

    img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    img = img.filter(ImageFilter.GaussianBlur(radius=1.4))
    overlay = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(target_h - 680, target_h):
        alpha = int(175 * ((y - (target_h - 680)) / 680))
        od.line([(0, y), (target_w, y)], fill=(10, 14, 24, alpha))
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
    cutaway_title = str(script_data.get("cutaway_title", "INTERNAL MECHANISM")).upper()[:24]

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
                "act": int(b.get("act", idx + 1)),
                "spoken_text": b["spoken_text"],
                "bg_prompt": b.get("bg_prompt", "2.5D animated science laboratory interior"),
                "cutaway_title": cutaway_title,
                "camera_mode": b.get("camera_mode", "medium_mockery"),
                "hud_label": str(b.get("hud_label", "LIVE SIMULATION")).upper()[:24],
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
    """Renders a grounded Rick's Clips bean-head character with connected arms and warm rim lighting."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    s = scale
    dir_sign = -1 if is_antagonist else 1
    head_pop = 1.0 + 0.045 * math.exp(-((t % 1.2) * 10.0))
    squash = math.sin(t * 7.0 + (1.5 if is_antagonist else 0.0)) * 7 * s

    # Ground contact shadow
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

    # Legs & Sneakers firmly planted on foot_y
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

    # Torso & Neck Collar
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

    # Front Connected Arm (Shoulder -> Elbow -> Hand)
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


def render_hybrid_video(
    beat_bgs: list[Image.Image],
    cutaway_img: Image.Image,
    timeline: list[dict],
    audio_path: Path,
    output_mp4: Path,
):
    total_dur = timeline[-1]["end"]
    total_frames = int(math.ceil(total_dur * FPS))

    font_hud = get_font(42)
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
                cam_zoom, pan_x, pan_y = 1.28, 280, 320
            elif bt < 2.1:
                cam_zoom, pan_x, pan_y = 1.36, 350, 260
            else:
                cam_zoom, pan_x, pan_y = 1.12, 200, 290
        elif mode == "medium_mockery":
            cam_zoom, pan_x, pan_y = 1.10 + 0.05 * b_prog, 180, 290
        elif mode == "escalation_chaos":
            cam_zoom, pan_x, pan_y = 1.16 + 0.10 * b_prog, 220, 300
        elif mode == "cutaway_xray":
            cam_zoom, pan_x, pan_y = 1.06 + 0.06 * b_prog, 190, 270
        else:
            cam_zoom, pan_x, pan_y = 1.24 + 0.08 * b_prog, 200, 270

        bg = beat_bgs[b_idx % len(beat_bgs)]
        zw, zh = int(bg.width * cam_zoom), int(bg.height * cam_zoom)
        bg_scaled = bg.resize((zw, zh), Image.Resampling.BILINEAR)
        cx_crop = max(0, min(zw - WIDTH, pan_x + drift_x))
        cy_crop = max(0, min(zh - HEIGHT, pan_y + drift_y))
        frame = bg_scaled.crop((cx_crop, cy_crop, cx_crop + WIDTH, cy_crop + HEIGHT)).convert("RGBA")

        expr_idx = int(t / 1.2) % len(expressions)
        cur_expr = "shock" if (t >= beat["accent_time"] and t <= beat["accent_time"] + 1.1) else expressions[expr_idx]

        floor_y = 1520

        if mode == "cutaway_xray":
            # Framed Gemini-illustrated 2.5D engineering cutaway panel
            panel = Image.new("RGBA", frame.size, (0, 0, 0, 0))
            pd = ImageDraw.Draw(panel)
            pd.rounded_rectangle([105, 320, 975, 1080], radius=42, fill=(12, 22, 42, 240), outline=(0, 229, 255, 255), width=8)
            pd.text((540, 375), beat["cutaway_title"], font=font_hud, fill=(0, 229, 255), anchor="mm")
            panel.paste(cutaway_img.convert("RGBA"), (130, 425))
            # Animated energy flow dots across the diagram
            for p in range(6):
                prog = ((t * 1.2 + p * 0.16) % 1.0)
                ax = int(170 + prog * 740)
                ay = 735 + int(math.sin(prog * math.pi * 2) * 24)
                pd.ellipse([ax - 12, ay - 12, ax + 12, ay + 12], fill=(255, 235, 59, 245))
            frame.alpha_composite(panel)
            draw_bean_character(frame, 235, floor_y + 70, 0.88, t, cur_expr, -42.0)

        elif mode == "medium_mockery":
            draw_bean_character(frame, 290, floor_y, 1.12, t, "squint", 18.0)
            draw_bean_character(frame, 770, floor_y, 1.12, t, "grin", -32.0, is_antagonist=True)

        elif mode == "twist_closeup":
            draw_bean_character(frame, 340, floor_y + 30, 1.30, t, "grin", -52.0)

        else:
            arm_ang = -52.0 + math.sin(t * 7.0) * 18.0 if mode == "hook_4beat" else 22.0 + math.sin(t * 5.0) * 12.0
            draw_bean_character(frame, 300, floor_y, 1.14, t, cur_expr, arm_ang)

        # Top HUD Pill
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle([140, 110, 940, 205], radius=34, fill=(15, 23, 42, 235), outline=(255, 214, 10, 255), width=6)
        draw.text((540, 158), beat["hud_label"], font=font_hud, fill=(255, 230, 64), anchor="mm")

        # Safe-Zone Single-Word Captions (zero '--' glitches)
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
        f"🎬 *Ethos Vision — Hybrid 2.5D Short*\n\n"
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
    print("✅ Delivered hybrid 2.5D video & metadata to Telegram!")


def main():
    topic = CUSTOM_TOPIC if CUSTOM_TOPIC else random.choice(STORY_SEEDS)
    print(f"=== Ethos Vision Hybrid 2.5D Pipeline | Story: {topic} ===")

    script_data = generate_rick_script(topic)
    print(f"Script ready: {script_data['title']}")

    print("Generating 5 bespoke 2.5D animated background sets + 1 internal cutaway diagram...")
    beat_bgs = []
    for idx, b in enumerate(script_data["beats"][:5]):
        bg_img = generate_25d_artwork(b.get("bg_prompt", "2.5D animated science lab"), is_square_diagram=False, fallback_img=(beat_bgs[-1] if beat_bgs else None))
        beat_bgs.append(bg_img)
        print(f"  -> Scene {idx+1}/5 ready")

    cutaway_img = generate_25d_artwork(
        script_data.get("cutaway_prompt", "2.5D glowing cyan engineering cross-section diagram"),
        is_square_diagram=True,
    )
    print("  -> Internal cutaway diagram ready")

    audio_path, timeline = asyncio.run(build_master_audio(script_data))
    print(f"Master audio normalized to -14 LUFS ({timeline[-1]['end']:.1f}s)")

    output_mp4 = WORK_DIR / "final_short.mp4"
    render_hybrid_video(beat_bgs, cutaway_img, timeline, audio_path, output_mp4)
    print(f"Rendered: {output_mp4} ({output_mp4.stat().st_size / (1024*1024):.2f} MB)")

    send_to_telegram(output_mp4, script_data)


if __name__ == "__main__":
    main()
