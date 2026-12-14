import json
import math
import os
import struct
import subprocess
import wave

SAMPLE_RATE = 44100

def write_wav(path: str, samples: list[float]):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))

def make_pop(path: str):
    n = int(SAMPLE_RATE * 0.14)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 180 + 520 * (t / 0.14)
        env = math.exp(-t * 28)
        samples.append(math.sin(2 * math.pi * freq * t) * env * 0.55)
    write_wav(path, samples)

def make_crack(path: str):
    n = int(SAMPLE_RATE * 0.45)
    samples = []
    seed = 12345
    for i in range(n):
        t = i / SAMPLE_RATE
        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        noise = (seed / 0x7FFFFFFF) * 2.0 - 1.0
        burst = math.exp(-t * 14) + (0.6 * math.exp(-max(0, t - 0.11) * 18) if t > 0.11 else 0)
        tone = math.sin(2 * math.pi * 1150 * t) * math.exp(-t * 30) * 0.3
        samples.append((noise * 0.75 + tone) * burst * 0.65)
    write_wav(path, samples)

def make_whoosh(path: str):
    n = int(SAMPLE_RATE * 0.24)
    samples = []
    seed = 67890
    for i in range(n):
        t = i / SAMPLE_RATE
        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        noise = (seed / 0x7FFFFFFF) * 2.0 - 1.0
        env = math.sin(math.pi * (t / 0.24))
        samples.append(noise * env * 0.22)
    write_wav(path, samples)

def find_word_sec(words, target: str, fallback: float) -> float:
    clean = target.lower()
    for w in words:
        if "".join(c for c in w["word"].lower() if c.isalnum()) == clean:
            return w["startFrame"] / 30.0
    return fallback

def main():
    voice_path = "public/audio/voice.mp3"
    if not os.path.exists(voice_path):
        return

    with open("src/data/tiempos.ts", "r", encoding="utf-8") as f:
        raw = f.read()
    start = raw.find("WORD_TIMINGS = ") + len("WORD_TIMINGS = ")
    end = raw.find(" as const;")
    words = json.loads(raw[start:end])

    os.makedirs("out/sfx", exist_ok=True)
    make_pop("out/sfx/pop.wav")
    make_crack("out/sfx/crack.wav")
    make_whoosh("out/sfx/whoosh.wav")

    gum_sec = find_word_sec(words, "gum", 2.8)
    succeed_sec = find_word_sec(words, "succeeded", 5.2)
    crack_sec = find_word_sec(words, "cracked", 6.4)
    panes_sec = find_word_sec(words, "three", 14.0)
    pressure_sec = find_word_sec(words, "pressurized", 24.0)
    drain_sec = find_word_sec(words, "drains", 46.0)
    warning_sec = find_word_sec(words, "touch", 56.0)

    events = [
        ("out/sfx/pop.wav", int(gum_sec * 1000)),
        ("out/sfx/pop.wav", int(succeed_sec * 1000)),
        ("out/sfx/crack.wav", int(crack_sec * 1000)),
        ("out/sfx/whoosh.wav", int(panes_sec * 1000)),
        ("out/sfx/whoosh.wav", int(pressure_sec * 1000)),
        ("out/sfx/whoosh.wav", int(drain_sec * 1000)),
        ("out/sfx/whoosh.wav", int(warning_sec * 1000)),
    ]

    inputs = ["-i", voice_path]
    filter_parts = ["[0:a]volume=1.0[v0]"]
    mix_labels = ["[v0]"]

    for idx, (wav_path, delay_ms) in enumerate(events, start=1):
        inputs.extend(["-i", wav_path])
        d = max(0, delay_ms)
        filter_parts.append(f"[{idx}:a]adelay={d}|{d},volume=0.55[s{idx}]")
        mix_labels.append(f"[s{idx}]")

    filter_complex = (
        ";".join(filter_parts)
        + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[out]"
    )

    mixed_path = "public/audio/voice_mixed.mp3"
    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", filter_complex, "-map", "[out]", "-b:a", "192k", mixed_path],
        check=True,
    )
    os.replace(mixed_path, voice_path)
    print("Mixed word-synced SFX into public/audio/voice.mp3")

if __name__ == "__main__":
    main()
