"""Lay two consecutive frames over each other, as the eye sees the 96 by 80
picture (each frame draws half its columns).

    python3 tools/look.py A.png B.png OUT.png
"""
import sys
from PIL import Image, ImageChops

a = Image.open(sys.argv[1]).convert("RGB")
b = Image.open(sys.argv[2]).convert("RGB")
ImageChops.lighter(a, b).save(sys.argv[3])
