#!/usr/bin/env python3
"""Tests of the window code (gui/ffn_gui.py) without a person: needs a display (xvfb on Linux).

usage: test_gui.py --ffmpeg PATH_TO_FFMPEG --data DIR --work DIR
Uses the source version of the window; the finished window .exe is tested separately with
its own  --selftest  mode. Prints only file names and PASS/FAIL lines.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import tkinter as tk

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gui"))
import ffn_gui  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ((" - " + detail) if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    ffmpeg = args.ffmpeg
    os.environ["FFN_FFMPEG_DIR"] = os.path.dirname(ffmpeg)
    os.environ.pop("FFMPEG_PATH", None)
    shutil.rmtree(args.work, ignore_errors=True)
    os.makedirs(args.work)

    def measure(path):
        p = subprocess.run([ffmpeg, "-nostats", "-hide_banner", "-i", path, "-vn", "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True)
        return float(re.findall(r"I:\s+(-?\d+\.\d) LUFS", p.stderr.decode("utf-8", "replace"))[-1])

    def probe(path):
        return subprocess.run([ffmpeg, "-hide_banner", "-i", path], capture_output=True).stderr.decode("utf-8", "replace")

    # ---- pure functions
    check("parse_target", ffn_gui.parse_target("-23  (EBU R128 standard)") == -23.0
          and ffn_gui.parse_target("-16,5") == -16.5 and ffn_gui.parse_target("abc") is None
          and ffn_gui.parse_target("5") is None and ffn_gui.parse_target("-80") is None)
    e, o = ffn_gui.plan("a.mp3", "aac", -23.0, "192k", "48000")
    check("plan: audio -> .m4a with AAC and 48000 Hz", e == ".m4a" and "aac" in o and "48000" in o)
    check("plan: mkv video -> .mkv, mp4 video -> .mp4 without subtitles",
          ffn_gui.plan("a.mkv", "aac", -23, "192k", "48000")[0] == ".mkv"
          and ffn_gui.plan("a.mp4", "aac", -23, "192k", "48000")[0] == ".mp4"
          and "-sn" in ffn_gui.plan("a.mp4", "aac", -23, "192k", "48000")[1])
    check("plan: FLAC and WAV drop video", all("-vn" in ffn_gui.plan("a.mp4", f, -23, "192k", "48000")[1]
                                                for f in ("flac", "wav")))
    d = os.path.join(args.work, "reserve")
    os.makedirs(d)
    src = os.path.join(d, "x.wav")
    open(src, "wb").write(b"original")
    a = ffn_gui.reserve_output(src, ".wav")
    open(a, "wb").write(b"mine")
    b = ffn_gui.reserve_output(src, ".wav")
    check("reserve_output never reuses a name", a != b and os.path.exists(a) and os.path.exists(b)
          and open(a, "rb").read() == b"mine" and open(src, "rb").read() == b"original",
          "%s / %s" % (os.path.basename(a), os.path.basename(b)))

    # ---- the window
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print("no display, window tests skipped:", exc)
        sys.exit(1)
    root.withdraw()
    app = ffn_gui.App(root)

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end and app.running:
            root.update()
            time.sleep(0.03)
        root.update()

    # work on copies so the originals in the data folder stay untouched
    folder = os.path.join(args.work, "files \u00e9 \u4e0d")
    os.makedirs(folder)
    names = ["quiet.wav", "quiet.mp3", "video.mkv", "loud.wav"]
    copies = []
    for n in names:
        shutil.copy(os.path.join(args.data, n), os.path.join(folder, n))
        copies.append(os.path.join(folder, n))
    before = {c: sha(c) for c in copies}

    # drop simulation: only a queue.Queue is touched by the "drop handler"
    app.drop_queue.put([copies[0], copies[1], folder, copies[0]])   # a folder and a duplicate too
    root.update()
    time.sleep(0.25)
    root.update()
    check("drop queue adds files, skips folders and duplicates", app.files == copies[:2], str(len(app.files)))
    app.add_paths(copies[2:])
    check("Add files path list", app.files == copies)

    app.start()
    pump(300)
    outs = {os.path.basename(r[0]): r for r in app.results}
    check("all four files finished", len(app.results) == 4 and all(r[2] for r in app.results), str([r[2] for r in app.results]))
    check("originals unchanged", all(sha(c) == before[c] for c in copies))
    expected = {"quiet.wav": "quiet.normalized.m4a", "quiet.mp3": "quiet.normalized.m4a",
                "video.mkv": "video.normalized.mkv", "loud.wav": "loud.normalized.m4a"}
    # quiet.wav and quiet.mp3 share a stem: the second must have got a different name
    names_out = sorted(os.path.basename(r[1]) for r in app.results)
    check("result names do not collide", len(set(names_out)) == 4, ", ".join(names_out))
    good = True
    for src, out, ok in app.results:
        loud = measure(out) if ok else 0
        if abs(loud + 23) > 1.0:
            good = False
        print("      %s -> %s  %.1f LUFS" % (os.path.basename(src), os.path.basename(out), loud))
    check("every result is at -23 LUFS (+/- 1)", good)
    vid = [r for r in app.results if r[0].endswith("video.mkv")][0][1]
    p = probe(vid)
    check("video result keeps the picture", "Video: mpeg4" in p and "Audio: aac" in p and "48000 Hz" in p)

    # second run: names get (2), existing results stay
    old = {r[1]: sha(r[1]) for r in app.results}
    app.start()
    pump(300)
    check("second run adds new files and keeps the first results",
          all(sha(k) == v for k, v in old.items()) and len(app.results) == 4
          and not any(r[1] in old for r in app.results))

    # FLAC from a video file: no video stream
    app.clear()
    app.add_paths([copies[2]])
    app.fmt.set(ffn_gui.FORMATS[1][0])
    app.start()
    pump(300)
    flac = app.results[0][1]
    check("FLAC from a video: audio only", app.results[0][2] and flac.endswith(".flac") and "Video:" not in probe(flac))

    # cancel on a long file
    long_wav = os.path.join(folder, "long.wav")
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=8000:duration=3600",
                    "-ac", "1", long_wav], capture_output=True)
    if os.path.exists(long_wav):
        app.clear()
        app.add_paths([long_wav])
        app.fmt.set(ffn_gui.FORMATS[0][0])
        h = sha(long_wav)
        before_files = set(os.listdir(folder))
        app.start()
        pump(1.0)
        app.cancel()
        pump(60)
        leftover = [x for x in os.listdir(folder) if x not in before_files]
        check("cancel stops the work and removes the unfinished result",
              not app.running and app.cancelled and not leftover and sha(long_wav) == h,
              "leftover: %s" % leftover)
    else:
        check("cancel test could not make a long file", False)

    root.destroy()
    print("\n%d check(s) failed" % len(failures) if failures else "\nall checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
