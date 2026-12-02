#!/usr/bin/env python3
"""End-to-end tests of ffmpeg-normalize with the bundled minimal ffmpeg, on synthetic audio.

usage: run_tests.py --ffmpeg PATH_TO_FFMPEG --data DIR --work DIR -- COMMAND [ARGS...]
  COMMAND is how to start the program under test (the finished .exe on Windows; in the
  Linux checks it is  python packaging/ffn_cli.py ).
Prints only file names, measured loudness numbers and PASS/FAIL lines. Exit code 1 if
anything failed.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

failures = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ((" - " + detail) if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def sha(path):
    if not os.path.isfile(path):
        return "missing"
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = [c for c in args.cmd if c != "--"]
    ffmpeg, data, work = args.ffmpeg, args.data, args.work
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    env = dict(os.environ, PYTHONUTF8="1")
    env.pop("FFMPEG_PATH", None)          # the program must find its own ffmpeg
    # a copy with spaces and non-English characters in its name (made here, so it works on any system)
    shutil.copy(os.path.join(data, "quiet.wav"), os.path.join(data, "sauti ya mchana \u00e9 \u4e0d.wav"))
    originals = {n: sha(os.path.join(data, n)) for n in os.listdir(data)}

    def run(*a):
        p = subprocess.run(cmd + list(a), capture_output=True, env=env, cwd=work)
        return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")

    def probe(path):
        p = subprocess.run([ffmpeg, "-hide_banner", "-i", path], capture_output=True)
        return p.stderr.decode("utf-8", "replace")

    def measure(path):
        p = subprocess.run([ffmpeg, "-nostats", "-hide_banner", "-i", path, "-vn",
                            "-af", "ebur128=peak=sample,volumedetect", "-f", "null", "-"],
                           capture_output=True)
        t = p.stderr.decode("utf-8", "replace")
        g = lambda rx: float(re.findall(rx, t)[-1])
        return {"I": g(r"I:\s+(-?\d+\.\d) LUFS"), "max": g(r"max_volume: (-?\d+\.\d) dB"),
                "mean": g(r"mean_volume: (-?\d+\.\d) dB")}

    def out(n):
        return os.path.join(work, n)

    def src(n):
        return os.path.join(data, n)

    # 0. the program starts and finds its own ffmpeg
    rc, txt = run("--version")
    check("starts and prints its version", rc == 0 and "ffmpeg-normalize" in txt, txt.strip()[:60])

    # 1. the three normalization types hit their targets
    rc, _ = run(src("quiet.wav"), "-c:a", "pcm_s16le", "-o", out("ebu_quiet.wav"))
    m = measure(out("ebu_quiet.wav")) if rc == 0 else {"I": 0}
    check("EBU R128 quiet file to -23 LUFS", rc == 0 and abs(m["I"] + 23) <= 0.5, "I=%s" % m["I"])
    rc, _ = run(src("loud.wav"), "-t", "-16", "-c:a", "pcm_s16le", "-o", out("ebu_loud.wav"))
    m = measure(out("ebu_loud.wav")) if rc == 0 else {"I": 0}
    check("EBU R128 loud stereo file to -16 LUFS", rc == 0 and abs(m["I"] + 16) <= 0.5, "I=%s" % m["I"])
    rc, _ = run(src("quiet.wav"), "-nt", "peak", "-t", "-1", "-c:a", "pcm_s16le", "-o", out("peak.wav"))
    m = measure(out("peak.wav")) if rc == 0 else {"max": 0}
    check("peak normalization to -1 dB", rc == 0 and abs(m["max"] + 1) <= 0.1, "max=%s" % m["max"])
    rc, _ = run(src("quiet.wav"), "-nt", "rms", "-t", "-20", "-c:a", "pcm_s16le", "-o", out("rms.wav"))
    m = measure(out("rms.wav")) if rc == 0 else {"mean": 0}
    check("RMS normalization to -20 dB", rc == 0 and abs(m["mean"] + 20) <= 0.3, "mean=%s" % m["mean"])

    # 2. output formats (encoder name that ffmpeg prints, file name)
    formats = [("flac", "flac", "flac", []), ("aac", "m4a", "aac", ["-b:a", "128k"]),
               ("ac3", "mkv", "ac3", ["-b:a", "192k"]),
               ("pcm_s24le", "wav", "pcm_s24le", []), ("alac", "m4a", "alac", [])]
    for enc, ext, shown, extra in formats:
        name = "fmt_%s.%s" % (enc, ext)
        rc, txt = run(src("quiet.wav"), "-c:a", enc, *extra, "-o", out(name))
        ok = rc == 0 and os.path.isfile(out(name))
        m = measure(out(name)) if ok else {"I": 0}
        got = ("Audio: " + shown) in probe(out(name)) if ok else False
        check("output format %s (%s)" % (enc, ext), ok and got and abs(m["I"] + 23) <= 1.0,
              "I=%s codec-shown=%s%s" % (m["I"], got, "" if ok else " | " + txt.strip()[-200:]))

    # 3. input formats
    for n in ("quiet.mp3", "quiet.m4a", "quiet.flac"):
        rc, txt = run(src(n), "-c:a", "pcm_s16le", "-o", out("in_" + n + ".wav"))
        m = measure(out("in_" + n + ".wav")) if rc == 0 else {"I": 0}
        check("input format " + n, rc == 0 and abs(m["I"] + 23) <= 1.0, "I=%s" % m["I"])

    # 4. a video file: video stream copied, audio normalized
    rc, txt = run(src("video.mkv"), "-c:a", "aac", "-b:a", "128k", "-o", out("video_out.mkv"))
    p = probe(out("video_out.mkv")) if rc == 0 else ""
    m = measure(out("video_out.mkv")) if rc == 0 else {"I": 0}
    dur = lambda t: (lambda g: int(g[0]) * 3600 + int(g[1]) * 60 + float(g[2]))(
        re.search(r"Duration: (\d+):(\d+):([\d.]+)", t).groups()) if "Duration" in t else -1
    check("video file: video kept, audio normalized", rc == 0 and "Video: mpeg4" in p and "Audio: aac" in p
          and abs(m["I"] + 23) <= 1.0 and abs(dur(p) - dur(probe(src("video.mkv")))) < 0.4, "I=%s" % m["I"])

    rc, txt = run(src("video.mkv"), "-c:a", "aac", "-b:a", "128k", "-o", out("video_out.mp4"))
    p = probe(out("video_out.mp4")) if rc == 0 else ""
    m = measure(out("video_out.mp4")) if rc == 0 else {"I": 0}
    check("video file written as MP4", rc == 0 and "Video: mpeg4" in p and "Audio: aac" in p
          and abs(m["I"] + 23) <= 1.0, "I=%s%s" % (m["I"], "" if rc == 0 else " | " + txt.strip()[-200:]))

    # 5. paths with spaces and non-English characters, default output folder option
    uni = "sauti ya mchana \u00e9 \u4e0d.wav"
    rc, txt = run(src(uni), "-c:a", "pcm_s16le", "-of", out("folder \u00e9 out"))
    expect = os.path.join(out("folder \u00e9 out"), os.path.splitext(uni)[0] + ".mkv")
    found = os.listdir(out("folder \u00e9 out")) if os.path.isdir(out("folder \u00e9 out")) else []
    check("non-English file name and output folder", rc == 0 and len(found) == 1 and "\u4e0d" in found[0],
          "output files: %d" % len(found))

    # 6. existing output is not overwritten without -f; originals are never touched
    before = sha(out("fmt_flac.flac"))
    rc, txt = run(src("quiet.wav"), "-c:a", "flac", "-t", "-30", "-o", out("fmt_flac.flac"))
    check("existing output kept without -f", sha(out("fmt_flac.flac")) == before, "exit code %d" % rc)
    after = {n: sha(os.path.join(data, n)) for n in os.listdir(data)}
    check("original files unchanged", after == originals)

    # 7. statistics only (no output file)
    rc, txt = run(src("quiet.wav"), "-p", "-n", "-f")
    jtext = txt[txt.find("["):txt.rfind("]") + 1]
    try:
        stats = json.loads(jtext)
        ok = rc == 0 and "ebu" in stats[0] or "input_i" in json.dumps(stats)
    except Exception:
        ok = False
    check("statistics-only mode prints JSON", ok)

    # 8. the GPL-free build says so instead of crashing when ReplayGain is asked for
    rc, txt = run(src("quiet.wav"), "--replaygain", "-f", "-o", out("rg.wav"))
    check("--replaygain gives a clear message", rc != 0 and "not included" in txt and "Traceback" not in txt,
          "exit code %d" % rc)

    print("\n%d check(s) failed" % len(failures) if failures else "\nall checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
