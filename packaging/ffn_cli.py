"""Entry point of ffmpeg-normalize.exe in the Windows bundle.

It runs ffmpeg-normalize exactly as upstream does, with one addition: unless FFMPEG_PATH is
already set, it uses the ffmpeg.exe in the "ffmpeg" folder next to the program, so nothing has
to be installed. (FFN_FFMPEG_DIR points somewhere else; the build's tests use it.)
"""
import multiprocessing
import os
import sys


def _program_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _set_default_ffmpeg():
    if os.environ.get("FFMPEG_PATH"):
        return
    folder = os.environ.get("FFN_FFMPEG_DIR") or os.path.join(_program_dir(), "ffmpeg")
    exe = os.path.join(folder, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if os.path.isfile(exe):
        os.environ["FFMPEG_PATH"] = exe


if __name__ == "__main__":
    multiprocessing.freeze_support()
    _set_default_ffmpeg()
    from ffmpeg_normalize.__main__ import main

    sys.exit(main())
