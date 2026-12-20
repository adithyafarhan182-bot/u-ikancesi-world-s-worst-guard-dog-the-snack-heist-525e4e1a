#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

Writes one wordless comedic image to /output/entry.png: a huge, beaming,
utterly clueless guard dog proudly hoisting a tiny masked raccoon up to the
kitchen counter so it can raid the cookie jar, instead of guarding the house.

The picture was generated for this entry and ships inside the repository as
base64 text (snack_heist_png_b64.txt), so the program is fully self-contained:
no network, no secrets, standard library only.
"""

import base64
import os
import struct
import sys

DATA_FILE = "snack_heist_png_b64.txt"
DEFAULT_OUTPUT = "/output/entry.png"
MAX_BYTES = 1_048_576  # 1 MiB gate limit
MAX_DIMENSION = 1024


def load_png_bytes():
    """Read and decode the embedded picture that sits beside this file."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, DATA_FILE), "r", encoding="ascii") as handle:
        encoded = "".join(handle.read().split())
    return base64.b64decode(encoded, validate=True)


def check_gate(png):
    """Fail loudly if the picture would not pass the entry gate."""
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("embedded data is not a PNG")
    if len(png) > MAX_BYTES:
        raise ValueError(f"PNG is {len(png)} bytes, over the 1 MiB gate")
    # IHDR is the first chunk: width and height are big-endian uint32s
    # right after the 8-byte signature, 4-byte length and 4-byte type.
    width, height = struct.unpack(">II", png[16:24])
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(f"PNG is {width}x{height}, over 1024x1024")
    return width, height


def main(argv):
    output = argv[1] if len(argv) > 1 else DEFAULT_OUTPUT
    png = load_png_bytes()
    width, height = check_gate(png)
    parent = os.path.dirname(os.path.abspath(output))
    os.makedirs(parent, exist_ok=True)
    with open(output, "wb") as handle:
        handle.write(png)
    print(f"wrote {output}: {width}x{height} PNG, {len(png)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
