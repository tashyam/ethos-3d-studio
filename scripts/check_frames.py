import glob
import sys
import numpy as np
from PIL import Image

frames = sorted(glob.glob("out/check_*.jpg"))
if not frames:
    print("No check frames found.")
    sys.exit(1)

prev_arr = None
for idx, path in enumerate(frames):
    img = Image.open(path).convert("RGB").resize((270, 480))
    arr = np.asarray(img, dtype=np.float32)

    near_white_ratio = np.mean(np.all(arr > 242, axis=-1))
    if near_white_ratio > 0.35:
        print(f"FAIL [Exposure]: {path} has {near_white_ratio:.1%} blown-out white pixels (>35%).")
        sys.exit(1)

    if idx == 0 and np.std(arr) < 18.0:
        print("FAIL [Frame 1 Hook]: Opening frame lacks visual contrast.")
        sys.exit(1)

    if prev_arr is not None:
        mad = np.mean(np.abs(arr - prev_arr))
        if mad < 3.0:
            print(f"FAIL [Pacing]: Check {idx-1} and {idx} look too static (MAD={mad:.2f}).")
            sys.exit(1)
    prev_arr = arr

print(f"PASS: All {len(frames)} checkpoints passed exposure and motion rules.")
