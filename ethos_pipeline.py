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
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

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
    "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside mountain tunnels",
    "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you plug it with chewing gum",
    "How a teenager tricked a 10-ton steel bank vault door using nothing but a tiny yellow rubber wedge",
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


# ==============================================================================
# STAGE 1: SCRIPT & VISUAL SURROUNDING BLUEPRINT
# ==============================================================================
def stage1_generate_blueprint(topic: str) -> dict:
    system_prompt = """You are a viral YouTube Shorts showrunner and visual director specializing in 2.5D animated explainers (32-36 seconds total, 100% understandable even on MUTE).

Output STRICT valid JSON only. No markdown fences, no commentary.

STAGE 1 TASK — DESIGN THE SCRIPT + EXACT SURROUNDINGS & USABLE PROPS:
1. Write a tight 5-act 'Mocked Genius' script (~34s total):
   - Beat 0 (Hook, ~4.5s): Protagonist Rick attaches/tests a wild solution on the hero machine. NO dates, NO years, NO "Did you know".
   - Beat 1 (Mockery, ~6.5s): A skeptical engineer/guard points and laughs at Rick.
   - Beat 2 (Escalation, ~7.5s): High-stakes test begins (entering tunnel / high altitude / vault alarm) with dramatic tension, WITHOUT explaining the physics yet.
   - Beat 3 ("You see..." Cutaway, ~10s): Starts with exact words "You see," and explains the hidden physics/engineering mechanism in 2 crisp sentences.
   - Beat 4 (Payoff Twist, ~6s): Visual payoff showing the mechanism succeeding/failing in a complete sentence ending with a period. NO wrap-up moral, NO "Subscribe".
2. For EACH beat (0..4), design:
   - 'surrounding_prompt': Vivid 2.5D animated background scene description specifically depicting THAT beat's physical surrounding and hero machine (e.g. Beat 0: "bright Japanese train platform with a sleek white bullet train nose cone and yellow safety line, 2.5D stylized animation background, warm sunlight and cool blue shadows, open lower foreground space, NO people, NO characters, NO text"; Beat 2: "dramatic dark mountain tunnel entrance with rushing wind streaks and glowing blue speed lines, 2.5D stylized animation background, NO people, NO text"; Beat 4: "bullet train gliding out of a sunlit mountain tunnel into a golden sunset valley, 2.5D stylized animation background, NO people, NO text"). NEVER use brand names like Pixar or Disney!
   - 'usable_prop_prompt': A single isolated foreground object/prop on a pure solid #FFFFFF white background that Rick uses or reacts to in that beat (e.g. "glued metallic kingfisher beak nose attachment isolated on pure solid #FFFFFF white background, 2.5D stylized illustration, NO text", or "yellow rubber door wedge isolated on pure solid #FFFFFF white background, NO text").
   - 'character_action': One of ["reaching_attach", "mocked_squint", "bracing_shock", "explaining_point", "celebrating_grin"]
   - 'hud_label': 2-3 word status badge (e.g., "BEAK NOSE TEST", "ENGINEER LAUGHS", "TUNNEL SHOCKWAVE", "AIRFLOW X-RAY", "SILENT EXIT")
   - 'accent_word': single uppercase word from 'spoken_text' to highlight in yellow.
3. Also include 'cutaway_prompt' & 'cutaway_title' for Beat 3's internal engineering cross-section diagram (NO text inside the diagram image).

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Engineering",
  "cutaway_title": "AIRFLOW CROSS-SECTION",
  "cutaway_prompt": "clean glowing cyan 2.5D engineering cross-section diagram of...",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "surrounding_prompt": "...",
      "usable_prop_prompt": "...",
      "character_action": "reaching_attach",
      "hud_label": "BEAK NOSE TEST",
      "accent_word": "BEAK"
    }
  ]
}"""

    user_msg = f"Create a complete 5-beat script + distinct surrounding_prompt + usable_prop_prompt for each beat about: {topic}"

    if GEMINI_API_KEY:
        for g_model in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                print(f"[Stage 1 — Script & Blueprint via {g_model}]")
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
                print(f"  -> Gemini warning: {e}")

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
            print(f"  -> Groq fallback error: {e}")

    raise RuntimeError("Stage 1 failed: Could not generate script blueprint. Verify GEMINI_API_KEY in repo secrets.")


# ==============================================================================
# STAGE 2: AUDIO SYNTHESIS & EXACT TIMESTAMP LOCKING
# ==============================================================================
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


async def synthesize_voice_clip(text: str, out_mp3: Path, is_last: bool = False) -> tuple[float, list[dict]]:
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


async def stage2_build_audio_and_timeline(blueprint: dict) -> tuple[Path, list[dict]]:
    print("[Stage 2 — Synthesizing Master Audio & Locking Beat Timestamps]")
    beats = blueprint["beats"][:5]
    cutaway_title = str(blueprint.get("cutaway_title", "INTERNAL CROSS-SECTION")).upper()[:24]

    concat_file = WORK_DIR / "concat.txt"
    timeline = []
    sfx_events = []
    cursor = 0.0

    with open(concat_file, "w") as f:
        for idx, b in enumerate(beats):
            mp3_path = WORK_DIR / f"beat_{idx:02d}.mp3"
            dur, words = await synthesize_voice_clip(b["spoken_text"], mp3_path, is_last=(idx == len(beats) - 1))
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
                "surrounding_prompt": b.get("surrounding_prompt", "2.5D stylized engineering lab"),
                "usable_prop_prompt": b.get("usable_prop_prompt", "glowing scientific gauge on pure #FFFFFF white background"),
                "character_action": b.get("character_action", "explaining_point"),
                "cutaway_title": cutaway_title,
                "hud_label": str(b.get("hud_label", f"ACT {idx+1}")).upper()[:24],
                "accent_word": accent,
                "accent_time": accent_t,
                "start": cursor,
                "end": cursor + dur,
                "duration": dur,
                "words": words,
            }
            timeline.append(entry)
            print(f"  -> Beat {idx+1} locked: {cursor:.2f}s -> {cursor+dur:.2f}s ({dur:.2f}s) | Action={entry['character_action']}")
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


# ==============================================================================
# STAGE 3: SURROUNDINGS, USABLE PROPS & LIGHTING ANALYSIS
# ==============================================================================
def sanitize_prompt(p: str) -> str:
    p = re.sub(r"(?i)\b(pixar|disney|dreamworks|rick'?s\s*clips|meets)\b", "", p)
    p = re.sub(r"[-–—]+", " ", p)
    return re.sub(r"\s+", " ", p).strip()


def is_valid_image(raw_bytes: bytes) -> bool:
    if not raw_bytes or len(raw_bytes) < 12000:
        return False
    try:
        im = Image.open(io.BytesIO(raw_bytes))
        im.verify()
        return True
    except Exception:
        return False


def fetch_ai_image(prompt: str, aspect: str = "9:16") -> bytes | None:
    clean_p = sanitize_prompt(prompt)
    if GEMINI_API_KEY:
        try:
            g_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={GEMINI_API_KEY}"
            body = {
                "contents": [{"parts": [{"text": f"Generate a {aspect} stylized 2.5D illustration: {clean_p}"}]}],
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
                                time.sleep(2.5)
                                return decoded
        except Exception as e:
            print(f"  [Gemini Image warning]: {e}")

        try:
            im_url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={GEMINI_API_KEY}"
            resp = requests.post(
                im_url,
                json={"instances": [{"prompt": clean_p}], "parameters": {"sampleCount": 1, "aspectRatio": aspect}},
                timeout=55,
            )
            if resp.status_code == 200:
                preds = resp.json().get("predictions", [])
                if preds and preds[0].get("bytesBase64Encoded"):
                    decoded = base64.b64decode(preds[0]["bytesBase64Encoded"])
                    if is_valid_image(decoded):
                        time.sleep(2.5)
                        return decoded
        except Exception as e:
            print(f"  [Imagen 3 warning]: {e}")

    w, h = (768, 768) if aspect == "1:1" else (720, 1280)
    encoded = urllib.parse.quote(clean_p)
    for model in ("flux", "turbo"):
        seed = random.randint(1000, 9999999)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width={w}&height={h}&seed={seed}&nologo=true&model={model}"
        try:
            resp = requests.get(url, timeout=65)
            if resp.status_code == 200 and is_valid_image(resp.content):
                time.sleep(2.5)
                return resp.content
        except Exception:
            pass
    return None


def extract_white_bg_prop(raw_bytes: bytes, target_size: int = 340) -> Image.Image:
    """Removes solid white background from a usable prop image using corner color distance."""
    img = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    img = img.crop((int(img.width * 0.05), int(img.height * 0.05), int(img.width * 0.95), int(img.height * 0.95)))
    arr = np.array(img, dtype=np.float32)
    corners = np.array([arr[4, 4, :3], arr[4, -5, :3], arr[-5, 4, :3], arr[-5, -5, :3]])
    bg_ref = np.median(corners, axis=0)
    dist = np.sqrt(np.sum((arr[:, :, :3] - bg_ref) ** 2, axis=2))
    alpha = np.clip((dist - 24.0) * 7.0, 0, 255).astype(np.uint8)
    arr[:, :, 3] = alpha
    cutout = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    bbox = cutout.getbbox()
    if bbox:
        cutout = cutout.crop(bbox)
    scale = target_size / max(1, max(cutout.width, cutout.height))
    return cutout.resize((max(60, int(cutout.width * scale)), max(60, int(cutout.height * scale))), Image.Resampling.LANCZOS)


def sample_rim_light(surrounding: Image.Image) -> tuple[int, int, int]:
    """Samples the warmest bright highlight color from the surrounding so characters match its lighting."""
    small = surrounding.resize((64, 64)).convert("RGB")
    pixels = np.array(small).reshape(-1, 3)
    brightness = pixels.sum(axis=1)
    bright_px = pixels[brightness > np.percentile(brightness, 85)]
    if len(bright_px) == 0:
        return (255, 195, 85)
    mean_c = np.clip(bright_px.mean(axis=0) * 1.15, 90, 255).astype(int)
    return (int(mean_c[0]), int(mean_c[1]), int(mean_c[2]))


def stage3_generate_surroundings_and_elements(blueprint: dict, timeline: list[dict]) -> tuple[list[dict], Image.Image]:
    print("[Stage 3 — Generating Surroundings, Usable Props & Lighting Profiles]")
    scene_assets = []
    w, h = 1440, 2560

    for idx, entry in enumerate(timeline):
        s_prompt = (
            f"{entry['surrounding_prompt']}, crisp 2.5D animated film background set, "
            "rich depth and atmospheric lighting, clean lower foreground floor, strictly NO people, NO characters, NO text"
        )
        raw_bg = fetch_ai_image(s_prompt, aspect="9:16")

        if raw_bg:
            bg = Image.open(io.BytesIO(raw_bg)).convert("RGB")
            bg = bg.crop((0, int(bg.height * 0.06), bg.width, int(bg.height * 0.94)))
            target_ratio = w / h
            src_ratio = bg.width / max(1, bg.height)
            if src_ratio > target_ratio:
                nw = int(bg.height * target_ratio)
                left = (bg.width - nw) // 2
                bg = bg.crop((left, 0, left + nw, bg.height))
            else:
                nh = int(bg.width / target_ratio)
                top = (bg.height - nh) // 2
                bg = bg.crop((0, top, bg.width, top + nh))
            bg = bg.resize((w, h), Image.Resampling.LANCZOS)
        elif scene_assets:
            # Varied camera crop + color shift if an intermediate call hits rate limit
            bg = ImageEnhance.Color(scene_assets[-1]["surrounding"].transpose(Image.Transpose.FLIP_LEFT_RIGHT)).enhance(1.18)
        else:
            # Clean architectural fallback if image APIs are unavailable
            bg = Image.new("RGB", (w, h), (22, 34, 58))
            dd = ImageDraw.Draw(bg)
            for y in range(h):
                r = y / h
                dd.line([(0, y), (w, y)], fill=(int(20 + 25 * r), int(34 + 38 * r), int(62 + 54 * r)))
            dd.rectangle([0, 1820, w, h], fill=(16, 22, 36))
            dd.line([(0, 1820), (w, 1820)], fill=(255, 185, 75), width=8)

        # Ground shadow gradient along floor so characters sit naturally in the surrounding
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for y in range(h - 680, h):
            alpha = int(155 * ((y - (h - 680)) / 680))
            od.line([(0, y), (w, y)], fill=(10, 14, 24, alpha))
        bg = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")

        rim_col = sample_rim_light(bg)

        # Generate usable foreground prop cutout for Beats 0, 2, 4
        prop_cutout = None
        if idx in (0, 2, 4):
            p_prompt = f"{entry['usable_prop_prompt']}, 2.5D stylized illustration isolated on pure solid #FFFFFF white background, NO text, NO watermark"
            raw_prop = fetch_ai_image(p_prompt, aspect="1:1")
            if raw_prop:
                prop_cutout = extract_white_bg_prop(raw_prop, target_size=330)

        scene_assets.append({
            "surrounding": bg,
            "prop_cutout": prop_cutout,
            "rim_color": rim_col,
        })
        print(f"  -> Surrounding {idx+1}/5 ready | RimLight={rim_col} | PropCutout={'Yes' if prop_cutout else 'No'}")

    # Generate Beat 3 internal engineering cutaway diagram
    cut_prompt = (
        f"{blueprint.get('cutaway_prompt', 'clean glowing cyan 2.5D engineering cross-section cutaway diagram')}, "
        "crisp technical illustration on dark navy background, strictly NO text, NO letters, NO numbers"
    )
    raw_cut = fetch_ai_image(cut_prompt, aspect="1:1")
    if raw_cut:
        cutaway_img = Image.open(io.BytesIO(raw_cut)).convert("RGB")
        cutaway_img = cutaway_img.crop((0, int(cutaway_img.height * 0.06), cutaway_img.width, int(cutaway_img.height * 0.94)))
        cutaway_img = cutaway_img.resize((820, 620), Image.Resampling.LANCZOS)
    else:
        cutaway_img = Image.new("RGB", (820, 620), (14, 28, 52))
        dd = ImageDraw.Draw(cutaway_img)
        for gx in range(40, 820, 60):
            dd.line([(gx, 0), (gx, 620)], fill=(22, 46, 78), width=2)
        dd.polygon([(160, 310), (660, 150), (660, 470)], fill=(235, 245, 255), outline=(0, 229, 255))

    return scene_assets, cutaway_img


# ==============================================================================
# STAGE 4: LIGHTING-MATCHED COMPOSITING & RENDERING
# ==============================================================================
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
        start=-75, end=75, fill=(*rim_color, 225), width=max(4, int(9 * s))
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
        start=-70, end=70, fill=(*rim_color, 235), width=max(4, int(10 * s))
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


def stage4_composite_video(
    scene_assets: list[dict],
    cutaway_img: Image.Image,
    timeline: list[dict],
    audio_path: Path,
    output_mp4: Path,
):
    print("[Stage 4 — Compositing Characters & Usable Props into Surroundings]")
    total_dur = timeline[-1]["end"]
    total_frames = int(math.ceil(total_dur * FPS))

    font_hud = get_font(42)
    font_comic = get_font(46)
    font_cap = get_font(104)
    font_cap_big = get_font(124)

    still_indices = [
        0,
        int(total_frames * 0.22),
        int(total_frames * 0.44),
        int(total_frames * 0.66),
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
        asset = scene_assets[b_idx]
        b_dur = max(0.1, beat["end"] - beat["start"])
        b_prog = (t - beat["start"]) / b_dur

        drift_x = int(math.sin(t * 2.3) * 14)
        drift_y = int(math.cos(t * 1.9) * 10)

        # Dynamic camera scale per beat
        cam_scales = [1.05 + 0.08 * b_prog, 1.12, 1.18 + 0.08 * b_prog, 1.04, 1.16 + 0.08 * b_prog]
        cam_zoom = cam_scales[b_idx % 5]
        bg = asset["surrounding"]
        zw, zh = int(bg.width * cam_zoom), int(bg.height * cam_zoom)
        bg_scaled = bg.resize((zw, zh), Image.Resampling.BILINEAR)
        cx_crop = max(0, min(zw - WIDTH, (zw - WIDTH) // 2 + drift_x))
        cy_crop = max(0, min(zh - HEIGHT, (zh - HEIGHT) // 2 + drift_y))
        frame = bg_scaled.crop((cx_crop, cy_crop, cx_crop + WIDTH, cy_crop + HEIGHT)).convert("RGBA")

        expr_idx = int(t / 1.2) % len(expressions)
        cur_expr = "shock" if (t >= beat["accent_time"] and t <= beat["accent_time"] + 1.1) else expressions[expr_idx]
        rim_col = asset["rim_color"]
        floor_y = 1520

        # Composite usable foreground prop cutout if available for this beat
        prop_cutout = asset.get("prop_cutout")
        if prop_cutout is not None and b_idx != 3:
            bob = int(math.sin(t * 5.5) * 16)
            px = 680 - prop_cutout.width // 2 + drift_x
            py = 880 - prop_cutout.height // 2 + bob
            frame.alpha_composite(prop_cutout, (max(20, px), max(220, py)))

        if b_idx == 3:
            # Beat 3 ("You see..."): Internal Engineering Cutaway Panel
            panel = Image.new("RGBA", frame.size, (0, 0, 0, 0))
            pd = ImageDraw.Draw(panel)
            pd.rounded_rectangle([105, 310, 975, 1070], radius=42, fill=(10, 20, 38, 242), outline=(0, 229, 255, 255), width=8)
            pd.text((540, 368), beat["cutaway_title"], font=font_hud, fill=(0, 229, 255), anchor="mm")
            panel.paste(cutaway_img.convert("RGBA"), (130, 420))
            for p in range(6):
                prog = ((t * 1.2 + p * 0.16) % 1.0)
                ax = int(170 + prog * 740)
                ay = 730 + int(math.sin(prog * math.pi * 2) * 24)
                pd.ellipse([ax - 12, ay - 12, ax + 12, ay + 12], fill=(255, 235, 59, 245))
            frame.alpha_composite(panel)
            draw_bean_character(frame, 230, floor_y + 70, 0.86, t, cur_expr, -42.0, rim_color=rim_col)

        elif b_idx == 1:
            # Beat 1: Mockery confrontation with laughing antagonist + speech bubble
            draw_bean_character(frame, 290, floor_y, 1.12, t, "squint", 18.0, rim_color=rim_col)
            draw_bean_character(frame, 770, floor_y, 1.12, t, "grin", -35.0, is_antagonist=True, rim_color=rim_col)
            ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            pop = 1.0 + 0.08 * math.sin(t * 10.0)
            bw, bh = int(260 * pop), int(115 * pop)
            bx, by = 760, 740
            od.rounded_rectangle([bx - bw // 2, by - bh // 2, bx + bw // 2, by + bh // 2], radius=34, fill=(255, 255, 255, 245), outline=(18, 22, 32), width=7)
            od.polygon([(bx - 20, by + bh // 2), (bx + 25, by + bh // 2), (bx - 5, by + bh // 2 + 34)], fill=(255, 255, 255, 245))
            od.text((bx, by), "HA! HA! HA!", font=font_comic, fill=(232, 66, 60), anchor="mm")
            frame.alpha_composite(ov)

        else:
            arm_ang = -24.0 + math.sin(t * 7.0) * 18.0
            draw_bean_character(frame, 310, floor_y, 1.14, t, cur_expr, arm_ang, rim_color=rim_col)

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
    print(f"Stage 4 complete: exported {still_counter} verification stills + full MP4.")


def send_to_telegram(video_path: Path, blueprint: dict):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials missing; video saved locally at:", video_path)
        return

    caption = (
        f"🎬 *Ethos Vision — 4-Stage Asset-First 2.5D Short*\n\n"
        f"*Title:* `{blueprint['title']}`\n\n"
        f"*Description:*\n`{blueprint['description']}`"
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
    print("✅ Delivered 4-stage video & metadata to Telegram!")


def main():
    topic = CUSTOM_TOPIC if CUSTOM_TOPIC else random.choice(STORY_SEEDS)
    print(f"=== Ethos Vision 4-Stage Pipeline | Story: {topic} ===")

    # Stage 1: Script + Visual Surrounding & Prop Blueprint
    blueprint = stage1_generate_blueprint(topic)
    print(f"Blueprint ready: {blueprint['title']}")

    # Stage 2: Audio Synthesis & Exact Timestamp Locking
    audio_path, timeline = asyncio.run(stage2_build_audio_and_timeline(blueprint))
    print(f"Master audio locked ({timeline[-1]['end']:.1f}s)")

    # Stage 3: Generate Surroundings, Usable Props & Lighting Profiles
    scene_assets, cutaway_img = stage3_generate_surroundings_and_elements(blueprint, timeline)

    # Stage 4: Lighting-Matched Compositing
    output_mp4 = WORK_DIR / "final_short.mp4"
    stage4_composite_video(scene_assets, cutaway_img, timeline, audio_path, output_mp4)
    print(f"Rendered: {output_mp4} ({output_mp4.stat().st_size / (1024*1024):.2f} MB)")

    send_to_telegram(output_mp4, blueprint)


if __name__ == "__main__":
    main()
