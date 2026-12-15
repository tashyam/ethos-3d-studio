import asyncio
import io
import json
import math
import os
import random
import re
import subprocess
import wave
from pathlib import Path

import cairosvg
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
    "Why bullet trains have a 50-foot kingfisher beak nose to stop sonic booms inside mountain tunnels",
    "Why airplane windows have a tiny pinhole at 35,000 feet and what happens if you plug it with chewing gum",
    "How a teenager tricked a 10-ton steel bank vault door using nothing but a tiny yellow rubber wedge",
    "How one tiny drop of liquid gallium metal turns a solid aluminum padlock into crumbly wet paper",
]


def call_llm_text(system_prompt: str, user_msg: str, json_mode: bool = True) -> str:
    if GEMINI_API_KEY:
        for g_model in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{g_model}:generateContent?key={GEMINI_API_KEY}"
                gen_cfg = {"temperature": 0.65}
                if json_mode:
                    gen_cfg["responseMimeType"] = "application/json"
                resp = requests.post(
                    g_url,
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_msg}"}]}],
                        "generationConfig": gen_cfg,
                    },
                    timeout=60,
                )
                if resp.status_code == 200:
                    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                print(f"  [{g_model} HTTP {resp.status_code}]: {resp.text[:140]}")
            except Exception as e:
                print(f"  [{g_model} err]: {e}")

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
                            "max_tokens": 4096,
                        },
                        timeout=60,
                    )
                    if resp.status_code == 200:
                        return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"  [Groq err]: {e}")

    raise RuntimeError("No text LLM response available. Verify GEMINI_API_KEY in Ethos Vision repo secrets.")


def parse_json_clean(raw_text: str) -> dict | None:
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    cleaned = re.sub(r"^```(?:json)?|```$", "", cleaned, flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        return None
    blob = re.sub(r",\s*([}\]])", r"\1", match.group(0))
    data = json.loads(blob)
    if len(data.get("beats", [])) < 5:
        return None
    return data


def generate_story_plan(topic: str) -> dict:
    system_prompt = """You are a viral YouTube Shorts director and animator specializing in 2.5D stylized cartoon explainers (30-35 seconds total, 100% understandable on MUTE).

Output STRICT valid JSON only. No markdown fences, no commentary.

MANDATORY 5-ACT VISUAL STORY STRUCTURE:
- Beat 0 (Act 1 — Hook, ~4.5s): Protagonist Rick (a young engineer in a red jacket with expressive big cartoon eyes) attaches/tests a wild solution on the hero machine. NO dates, NO years, NO "Did you know".
- Beat 1 (Act 2 — Mockery, ~6.5s): A skeptical chief engineer in a dark uniform points and laughs right at Rick's invention.
- Beat 2 (Act 3 — Escalation, ~7.5s): High-stakes test begins at full speed/pressure (e.g., bullet train hurtling toward a dark mountain tunnel entrance) with dramatic tension, WITHOUT explaining the physics yet.
- Beat 3 (Act 4 — "You see..." Cutaway, ~10s): Starts with exact words "You see," and explains the hidden engineering mechanism in 2 crisp sentences.
- Beat 4 (Act 5 — Payoff Twist, ~6s): Visual payoff showing the mechanism succeeding/failing in a complete sentence ending with a period. NO wrap-up moral, NO "Subscribe".

VISUAL SCENE DESCRIPTION FOR EACH BEAT:
- Write a vivid, concrete 'scene_spec' for each beat (0..4) specifying the exact background, lighting, character poses/expressions, and hero machinery/cutaway geometry to draw in SVG (no text inside the artwork).

JSON Schema:
{
  "title": "Catchy 55-char curiosity title #Shorts",
  "description": "2-line engaging description with #Shorts #Animation #Engineering",
  "beats": [
    {
      "act": 1,
      "spoken_text": "...",
      "scene_spec": "Detailed 2.5D vector scene description...",
      "hud_label": "BEAK NOSE TEST",
      "accent_word": "BEAK"
    }
  ]
}"""

    print("[Stage 1 — Generating 5-Act Script & Visual Scene Plan]")
    raw = call_llm_text(
        system_prompt,
        f"Create a 5-beat 2.5D animated Short (~33s total, vivid scene_spec per beat, zero hyphens/em-dashes) about: {topic}",
        json_mode=True,
    )
    plan = parse_json_clean(raw)
    if not plan:
        raise RuntimeError("Failed to parse 5-beat story plan JSON.")
    return plan


def generate_beat_svg_scene(beat_idx: int, beat: dict, story_title: str) -> Image.Image:
    """Uses Gemini 2.5 Flash to author a rich, multi-layered 1080x1920 2.5D SVG illustration for each beat."""
    svg_system = """You are an expert 2.5D vector illustrator and SVG motion designer creating keyframes for a viral vertical (1080x1920) animated explainer Short.

Output ONLY valid, self-contained <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920">...</svg> code. No markdown fences, no commentary.

VISUAL ART RULES (MAKE IT LOOK LIKE A HIGH-END 2.5D ANIMATED FILM):
1. Use rich <defs> with <linearGradient>, <radialGradient>, and soft drop-shadow/glow effects so every object has 2.5D volume, cool slate-blue shadows (#0f172a, #1e293b), and warm amber/cyan rim highlights (#fbbf24, #38bdf8).
2. Keep the main visual action centered between y=240 and y=1450 (leave y=0..220 clear for the top HUD badge and y=1480..1920 dark/clean for bottom captions).
3. Draw detailed, recognizable objects & expressive bean-head characters (rounded pill heads, large white cartoon eyes with pupils and eyebrows, expressive mouths, connected sleeves/arms, grounded shoes with floor shadows)—NEVER stick lines!
4. Strictly NO <text> elements inside the SVG (captions and HUD labels are rendered separately)."""

    user_msg = (
        f"Story: {story_title}\n"
        f"Act {beat_idx + 1}/5 | Narration: \"{beat['spoken_text']}\"\n"
        f"Scene Direction: {beat['scene_spec']}\n"
        "Generate the complete 1080x1920 2.5D SVG illustration depicting this exact moment clearly so a viewer on mute understands it immediately."
    )

    for attempt in range(2):
        try:
            raw_svg = call_llm_text(svg_system, user_msg, json_mode=False)
            raw_svg = re.sub(r"^```(?:svg|xml)?|```$", "", raw_svg, flags=re.MULTILINE).strip()
            match = re.search(r"<svg[\s\S]*?</svg>", raw_svg, flags=re.IGNORECASE)
            if match:
                svg_code = match.group(0)
                # Strip any stray <text> tags just in case
                svg_code = re.sub(r"<text[\s\S]*?</text>", "", svg_code, flags=re.IGNORECASE)
                png_bytes = cairosvg.svg2png(bytestring=svg_code.encode("utf-8"), output_width=1440, output_height=2560)
                img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
                return img
        except Exception as e:
            print(f"  [SVG render retry {attempt+1} for Beat {beat_idx+1}]: {e}")

    # Clean fallback gradient backdrop if SVG parsing fails
    fallback = Image.new("RGB", (1440, 2560), (18, 28, 48))
    d = ImageDraw.Draw(fallback)
    for y in range(2560):
        r = y / 2560
        d.line([(0, y), (1440, y)], fill=(int(18 + 20 * r), int(28 + 32 * r), int(48 + 46 * r)))
    return fallback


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
                    clean_tok = re.sub(r"[^A-Za-z0-9']", "", chunk["text"])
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
        raw_w = [re.sub(r"[^A-Za-z0-9']", "", w) for w in text.split()]
        raw_w = [w for w in raw_w if w]
        total_c = max(1, sum(len(w) for w in raw_w))
        cur = 0.0
        for w in raw_w:
            wd = (dur - (0.45 if is_last else 0.0)) * (len(w) / total_c)
            words.append({"word": w, "start": cur, "end": cur + wd})
            cur += wd

    return dur, words


async def stage2_build_audio(plan: dict) -> tuple[Path, list[dict]]:
    print("[Stage 2 — Synthesizing Natural 1.00x Voiceover & Locking Beat Timestamps]")
    beats = plan["beats"][:5]
    concat_file = WORK_DIR / "concat.txt"
    timeline = []
    sfx_events = []
    cursor = 0.0

    with open(concat_file, "w") as f:
        for idx, b in enumerate(beats):
            mp3_path = WORK_DIR / f"beat_{idx:02d}.mp3"
            dur, words = await synthesize_voice_clip(b["spoken_text"], mp3_path, is_last=(idx == len(beats) - 1))
            f.write(f"file '{mp3_path.resolve()}'\n")

            accent = re.sub(r"[^A-Za-z0-9]", "", str(b.get("accent_word", ""))).upper()
            accent_t = cursor + dur * 0.45
            found_accent = False
            for w in words:
                w["start"] += cursor
                w["end"] += cursor
                if w["word"].upper() == accent and not found_accent:
                    accent_t = w["start"]
                    found_accent = True

            entry = {
                "idx": idx,
                "act": idx + 1,
                "spoken_text": b["spoken_text"],
                "scene_spec": b.get("scene_spec", ""),
                "hud_label": str(b.get("hud_label", f"ACT {idx+1}")).upper()[:24],
                "accent_word": accent,
                "accent_time": accent_t,
                "start": cursor,
                "end": cursor + dur,
                "words": words,
            }
            timeline.append(entry)
            print(f"  -> Beat {idx+1}: {cursor:.2f}s -> {cursor+dur:.2f}s ({dur:.2f}s)")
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


def stage4_render_animated_video(
    scenes: list[Image.Image],
    timeline: list[dict],
    audio_path: Path,
    output_mp4: Path,
):
    print("[Stage 4 — Rendering Multi-Scale Camera Motion, Speed Effects & Captions]")
    total_dur = timeline[-1]["end"]
    total_frames = int(math.ceil(total_dur * FPS))

    font_hud = get_font(42)
    font_cap = get_font(108)
    font_cap_big = get_font(128)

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
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-shortest",
        str(output_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    b_idx = 0
    still_counter = 0

    for f in range(total_frames):
        t = f / FPS
        while b_idx < len(timeline) - 1 and t >= timeline[b_idx]["end"]:
            b_idx += 1
        beat = timeline[b_idx]
        scene = scenes[b_idx]
        b_dur = max(0.1, beat["end"] - beat["start"])
        b_prog = (t - beat["start"]) / b_dur

        drift_x = int(math.sin(t * 2.4) * 14)
        drift_y = int(math.cos(t * 1.9) * 10)
        pan_shift_x = 0

        if b_idx == 0:
            bt = t - beat["start"]
            if bt < 0.6:
                cam_zoom = 1.03
            elif bt < 1.4:
                cam_zoom = 1.24
                pan_shift_x = 65
            else:
                cam_zoom = 1.12 + 0.08 * b_prog
        elif b_idx == 1:
            cam_zoom = 1.10 + 0.06 * b_prog
            pan_shift_x = int(-55 + 110 * b_prog)
        elif b_idx == 2:
            cam_zoom = 1.12 + 0.16 * b_prog
            drift_x += int(math.sin(t * 36.0) * 10)
            drift_y += int(math.cos(t * 32.0) * 8)
        elif b_idx == 3:
            cam_zoom = 1.06 + 0.10 * b_prog
            pan_shift_x = int(-40 + 80 * b_prog)
        else:
            cam_zoom = 1.22 - 0.12 * b_prog

        zw, zh = int(scene.width * cam_zoom), int(scene.height * cam_zoom)
        bg_scaled = scene.resize((zw, zh), Image.Resampling.BILINEAR)
        cx_crop = max(0, min(zw - WIDTH, (zw - WIDTH) // 2 + pan_shift_x + drift_x))
        cy_crop = max(0, min(zh - HEIGHT, (zh - HEIGHT) // 2 + drift_y))
        frame = bg_scaled.crop((cx_crop, cy_crop, cx_crop + WIDTH, cy_crop + HEIGHT)).convert("RGBA")

        if b_idx in (2, 3):
            ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            if b_idx == 2:
                for s_i in range(8):
                    sy = 320 + s_i * 155
                    sx = ((int(t * 1400) + s_i * 190) % (WIDTH + 300)) - 250
                    od.line([(sx, sy), (sx + 210, sy)], fill=(0, 229, 255, 135), width=6)
            else:
                for p_i in range(6):
                    prog = ((t * 1.15 + p_i * 0.16) % 1.0)
                    ax = int(120 + prog * 840)
                    ay = 860 + int(math.sin(prog * math.pi * 2 + p_i) * 45)
                    od.ellipse([ax - 12, ay - 12, ax + 12, ay + 12], fill=(0, 235, 255, 210))
            frame.alpha_composite(ov)

        draw = ImageDraw.Draw(frame)

        draw.rounded_rectangle([140, 110, 940, 205], radius=34, fill=(15, 23, 42, 230), outline=(255, 214, 10, 255), width=6)
        draw.text((540, 158), beat["hud_label"], font=font_hud, fill=(255, 230, 64), anchor="mm")

        active_w = None
        for w in beat["words"]:
            if w["start"] <= t <= w["end"] + 0.04:
                active_w = w
                break

        if active_w:
            cw = re.sub(r"[^A-Za-z0-9']", "", active_w["word"]).upper()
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


def send_to_telegram(video_path: Path, plan: dict):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials missing; video saved locally at:", video_path)
        return

    caption = (
        f"🎬 *Ethos Vision — 2.5D Vector Animated Short*\n\n"
        f"*Title:* `{plan['title']}`\n\n"
        f"*Description:*\n`{plan['description']}`"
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
    print("✅ Delivered 2.5D SVG-rendered video & metadata to Telegram!")


def main():
    topic = CUSTOM_TOPIC if CUSTOM_TOPIC else random.choice(STORY_SEEDS)
    print(f"=== Ethos Vision 2.5D SVG Pipeline | Story: {topic} ===")

    plan = generate_story_plan(topic)
    print(f"Stage 1 ready: {plan['title']}")

    audio_path, timeline = asyncio.run(stage2_build_audio(plan))
    print(f"Stage 2 audio locked ({timeline[-1]['end']:.1f}s)")

    print("[Stage 3 — Authoring & Rendering 5 Custom 2.5D SVG Scenes via Gemini]")
    scenes = []
    for idx, entry in enumerate(timeline):
        print(f"  Rendering SVG Scene {idx+1}/5...")
        scenes.append(generate_beat_svg_scene(idx, entry, plan["title"]))

    output_mp4 = WORK_DIR / "final_short.mp4"
    stage4_render_animated_video(scenes, timeline, audio_path, output_mp4)
    print(f"Rendered: {output_mp4} ({output_mp4.stat().st_size / (1024*1024):.2f} MB)")

    send_to_telegram(output_mp4, plan)


if __name__ == "__main__":
    main()
