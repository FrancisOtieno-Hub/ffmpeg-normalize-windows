#!/usr/bin/env python3
"""Measure files with the bundled ffmpeg and fail if they are not at the target loudness.

usage: check_loudness.py FFMPEG TARGET_LUFS FOLDER      (checks every *.normalized* file in FOLDER)
Prints only file names (as ASCII escapes) and numbers.
"""
import os
import re
import subprocess
import sys


def main():
    ffmpeg, target, folder = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    files = sorted(f for f in os.listdir(folder) if ".normalized" in f)
    bad = 0
    if not files:
        print("FAIL  no result files found")
        sys.exit(1)
    for name in files:
        p = subprocess.run([ffmpeg, "-nostats", "-hide_banner", "-i", os.path.join(folder, name), "-vn",
                            "-af", "ebur128", "-f", "null", "-"], capture_output=True)
        found = re.findall(r"I:\s+(-?\d+\.\d) LUFS", p.stderr.decode("utf-8", "replace"))
        value = float(found[-1]) if found else None
        ok = value is not None and abs(value - target) <= 1.0
        bad += 0 if ok else 1
        print("%s  %s  %s LUFS" % ("PASS" if ok else "FAIL", ascii(name), value))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
