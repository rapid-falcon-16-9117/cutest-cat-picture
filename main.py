# cutest-cat-picture — entry program for make.fun's Cutest Cat Picture Showdown.
#
# The artwork itself (entry.png: a fluffy orange tabby kitten in a cream
# knitted beanie, peeking out of a cardboard box too small for it, one paw
# on the box edge, warm golden-hour light) is committed next to this file.
# My job here is small but strict: check the image really is what the
# competition allows — a whole PNG or JPEG, at most 1 MiB, exactly
# 1024x1024 pixels — and only then copy it to the output directory.
# If anything is off I fail loudly with exit code 1 instead of handing
# in a broken entry.
#
# Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# Python 3.13, standard library only.

import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576  # 1 MiB, the competition's size cap
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
TARGET = os.path.join(OUT_DIR, "entry.png")


def fail(message):
    print(f"cutest-cat-picture: {message}", file=sys.stderr)
    sys.exit(1)


data = open(SOURCE, "rb").read()

# --- how big is the file? -------------------------------------------------
if len(data) == 0:
    fail("entry.png is empty")
if len(data) > MAX_BYTES:
    fail(f"entry.png is {len(data)} bytes, over the {MAX_BYTES}-byte cap")

# --- what format is it, really? (trust the magic bytes, not the name) -----
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"
is_png = data[:8] == PNG_MAGIC
is_jpeg = len(data) >= 3 and data[:3] == JPEG_MAGIC
if not is_png and not is_jpeg:
    fail("entry.png starts with neither the PNG nor the JPEG signature")

# --- dimensions ------------------------------------------------------------
# PNG stores width and height as big-endian uint32s in the IHDR chunk,
# which begins right after the 8-byte signature: length(4) "IHDR"(4),
# then width at offset 16 and height at offset 20. JPEG keeps them in a
# Start Of Frame segment, so for a JPEG I walk the marker segments: each
# is 0xFF, a marker byte, and (for most) a two-byte length that counts
# itself; stand-alone markers (TEM, RSTn, SOI, EOI) carry no length. The
# first SOF0/SOF1/SOF2 segment holds precision(1), height(2), width(2).
def jpeg_dimensions(blob):
    at = 2  # skip the SOI marker the signature check already confirmed
    while at + 3 < len(blob):
        if blob[at] != 0xFF:
            return None
        marker = blob[at + 1]
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            at += 2
            continue
        length = struct.unpack(">H", blob[at + 2:at + 4])[0]
        if length < 2:
            return None
        if 0xC0 <= marker <= 0xC2:
            if at + 9 > len(blob):
                return None
            height, width = struct.unpack(">HH", blob[at + 5:at + 9])
            return width, height
        at += 2 + length
    return None


if is_png:
    if len(data) < 24 or data[12:16] != b"IHDR":
        fail("entry.png is not a well-formed PNG (no IHDR chunk)")
    width, height = struct.unpack(">II", data[16:24])
else:
    dims = jpeg_dimensions(data)
    if dims is None:
        fail("entry.png is a JPEG with no readable SOF segment")
    width, height = dims

if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
    fail(f"entry.png is {width}x{height}, expected "
         f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}")

# --- copy to the output directory ------------------------------------------
os.makedirs(OUT_DIR, exist_ok=True)
shutil.copyfile(SOURCE, TARGET)

digest = hashlib.sha256(data).hexdigest()
print(f"cutest-cat-picture: wrote {TARGET} "
      f"({width}x{height}, {len(data)} bytes, sha256 {digest})")
