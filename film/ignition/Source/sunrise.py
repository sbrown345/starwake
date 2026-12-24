import sys
from pathlib import Path

import numpy as np
import OpenEXR

w = int(sys.argv[1])
a = np.frombuffer(sys.stdin.buffer.read(), dtype="float32").reshape(w // 2, w, 3)
OpenEXR.File({"compression": OpenEXR.PIZ_COMPRESSION}, {"RGB": a.astype("float16")}).write(
    str(Path(__file__).with_name("Sunrise.exr"))
)
