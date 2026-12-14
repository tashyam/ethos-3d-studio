import glob
import sys
import numpy as np
from PIL import Image

files = sorted(glob.glob("out/check_*.jpg"))
if not files:
    print("ERROR: No check frames generated.")
    sys.exit(1)

for path in files:
    arr = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    std = float(arr.std())
    print(f"{path}: std={std:.2f}")
    if std < 8.0:
        print(f"ERROR: {path} looks blank/uniform (std={std:.2f}).")
        sys.exit(1)

print("All check frames passed visual variance gate.")
