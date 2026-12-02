#!/usr/bin/env python3
"""Make synthetic test audio/video (no real recordings, nothing private).

usage: make_testdata.py OUTDIR
Needs the Python standard library; the container/codec variants are made with the system
"ffmpeg" (installed on the Linux CI job). Nothing here is shipped.
"""
import math
import os
import random
import struct
import subprocess
import sys
import wave

RATE = 44100
SECONDS = 8


def tone_signal(peak_db, channels, seed):
    """Speech-like test signal: three tones plus a little noise, amplitude-modulated at 3 Hz."""
    rnd = random.Random(seed)
    peak = 10 ** (peak_db / 20.0)
    frames = []
    raw = []
    for i in range(RATE * SECONDS):
        t = i / RATE
        env = 0.55 + 0.45 * math.sin(2 * math.pi * 3 * t) ** 2
        v = (math.sin(2 * math.pi * 220 * t) + 0.6 * math.sin(2 * math.pi * 440 * t)
             + 0.3 * math.sin(2 * math.pi * 880 * t) + 0.15 * (rnd.random() - 0.5)) * env
        raw.append(v)
    top = max(abs(x) for x in raw)
    for v in raw:
        s = int(round(v / top * peak * 32767))
        frames.append(struct.pack("<h", s) * channels)
    return b"".join(frames)


def write_wav(path, peak_db, channels, seed):
    with wave.open(path, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(tone_signal(peak_db, channels, seed))


def run(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    quiet = os.path.join(out, "quiet.wav")
    write_wav(quiet, -30.0, 1, 1)
    write_wav(os.path.join(out, "loud.wav"), -2.0, 2, 2)
    run("ffmpeg", "-y", "-i", quiet, os.path.join(out, "quiet.flac"))
    run("ffmpeg", "-y", "-i", quiet, "-c:a", "libmp3lame", "-b:a", "128k", os.path.join(out, "quiet.mp3"))
    run("ffmpeg", "-y", "-i", quiet, "-c:a", "aac", "-b:a", "128k", os.path.join(out, "quiet.m4a"))
    run("ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=%d" % SECONDS,
        "-i", quiet, "-c:v", "mpeg4", "-c:a", "aac", "-b:a", "128k", "-shortest",
        os.path.join(out, "video.mkv"))
    print("test data written to", out, sorted(os.listdir(out)))


if __name__ == "__main__":
    main()
