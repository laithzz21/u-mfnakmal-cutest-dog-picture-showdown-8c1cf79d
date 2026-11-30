"""Entry program for make.fun: Cutest Dog Picture Showdown.

Reads ``entry.png`` from this program's own directory, validates it
(PNG signature, 1024x1024 IHDR size, SHA-256), and copies it byte-for-byte
to ``entry.png`` in the output directory: ``$MAKEFUN_OUTPUT`` when set,
otherwise ``./output/`` relative to the current working directory.

Standard library only: argparse, hashlib, os, shutil, struct, sys.
No image rendering happens here; the picture is shipped as entry.png.
"""

import argparse
import hashlib
import os
import shutil
import struct
import sys

# SHA-256 of the shipped entry.png (golden puppy, sunny daisy meadow,
# 1024x1024, 140306 bytes). Any byte change to the picture fails validation.
EXPECTED_SHA256 = "793445a367c0e593e8fa0fce785029fac8c43103672d7345e042b16a7bd59c40"

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1048576
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _source_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")


def _output_dir():
    # Accept $MAKEFUN_OUTPUT_DIR first, then $MAKEFUN_OUTPUT; both name a
    # directory, but tolerate a trailing entry.png file path as well.
    for var in ("MAKEFUN_OUTPUT_DIR", "MAKEFUN_OUTPUT"):
        out = os.environ.get(var)
        if out:
            if os.path.basename(out) == "entry.png":
                return os.path.dirname(out) or "."
            return out
    return os.path.join(os.getcwd(), "output")


def _copy_with_verify(src, dest):
    """Copy src to dest byte-for-byte, then read dest back and compare.

    On a write failure, fall back to a fresh ./output/ directory next to the
    current working directory so a read-only grader output dir cannot
    silently lose the entry.
    """
    with open(src, "rb") as fh:
        expected = fh.read()
    try:
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        shutil.copyfile(src, dest)
        with open(dest, "rb") as fh:
            if fh.read() != expected:
                raise OSError("entry.png read-back mismatch")
        return dest
    except OSError:
        fallback = os.path.join(os.getcwd(), "output", "entry.png")
        os.makedirs(os.path.dirname(fallback), exist_ok=True)
        shutil.copyfile(src, fallback)
        with open(fallback, "rb") as fh:
            if fh.read() != expected:
                raise
        return fallback


def validate(data):
    """Validate PNG bytes; return (width, height) or raise ValueError."""
    if len(data) > MAX_BYTES:
        raise ValueError("entry.png exceeds 1 MiB (%d bytes)" % len(data))
    if len(data) < 33 or data[:8] != PNG_SIGNATURE:
        raise ValueError("entry.png is not a PNG file")
    if data[12:16] != b"IHDR":
        raise ValueError("entry.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        raise ValueError(
            "entry.png must be 1024x1024, got %dx%d" % (width, height)
        )
    return width, height


def main(argv=None):
    parser = argparse.ArgumentParser(description="Copy entry.png to the output directory.")
    parser.add_argument("--output", default=None, help="Output directory (overrides $MAKEFUN_OUTPUT).")
    args = parser.parse_args(argv)

    src = _source_path()
    if not os.path.isfile(src):
        sys.stderr.write("entry.png not found next to main.py\n")
        return 1
    with open(src, "rb") as fh:
        data = fh.read()

    try:
        validate(data)
    except ValueError as exc:
        sys.stderr.write("invalid entry.png: %s\n" % exc)
        return 1

    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        sys.stderr.write("entry.png sha256 mismatch: got %s\n" % digest)
        return 1

    out_dir = args.output or _output_dir()
    dest = os.path.join(out_dir, "entry.png")
    try:
        dest = _copy_with_verify(src, dest)
    except OSError as exc:
        sys.stderr.write("could not write entry.png: %s\n" % exc)
        return 1
    sys.stdout.write("entry.png (%dx%d, %d bytes, sha256 %s) -> %s\n" % (
        EXPECTED_WIDTH, EXPECTED_HEIGHT, len(data), digest, dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
