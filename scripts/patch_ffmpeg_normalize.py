#!/usr/bin/env python3
"""Remove the GPL dependency 'mutagen' from the INSTALLED ffmpeg-normalize 1.45.4.

usage: patch_ffmpeg_normalize.py            (run with the Python that has it installed)

ffmpeg-normalize (MIT) imports mutagen (GPL-2.0-or-later) at the top of _media_file.py, but only
uses it to write ReplayGain tags (--replaygain) and to strip stale ReplayGain tags from the
output. This patch makes the import unnecessary:
  1. the five mutagen imports become placeholders,
  2. stripping stale ReplayGain tags is skipped (so an old ReplayGain tag in the input file
     can survive into the output),
  3. --replaygain stops with a clear message.
Every replacement must match exactly once; otherwise the build fails (the version is pinned).
"""
import importlib.util
import pathlib
import sys

spec = importlib.util.find_spec("ffmpeg_normalize")
if spec is None or not spec.submodule_search_locations:
    sys.exit("ffmpeg_normalize is not installed")
path = pathlib.Path(list(spec.submodule_search_locations)[0]) / "_media_file.py"
text = path.read_text(encoding="utf-8")

MSG = ("ReplayGain tag writing is not included in this Windows build "
       "(it needs mutagen, which is GPL-licensed).")

replacements = [
    (
        "from mutagen.id3 import ID3, TXXX\n"
        "from mutagen.mp3 import MP3\n"
        "from mutagen.mp4 import MP4\n"
        "from mutagen.oggopus import OggOpus\n"
        "from mutagen.oggvorbis import OggVorbis\n",
        "# mutagen (GPL) is NOT part of this build; see scripts/patch_ffmpeg_normalize.py\n"
        "ID3 = TXXX = MP3 = MP4 = OggOpus = OggVorbis = None\n",
    ),
    (
        '        _logger.debug(f"Stripping ReplayGain tags from {output_file}")\n',
        '        _logger.debug("Skipping the removal of old ReplayGain tags (not in this build)")\n'
        "        return\n",
    ),
    (
        '        _logger.debug(f"Running replaygain for {self.input_file}")\n',
        "        raise FFmpegNormalizeError(\n"
        '            "%s"\n'
        "        )\n" % MSG,
    ),
]
for old, new in replacements:
    if text.count(old) != 1:
        sys.exit("PATCH FAILED: expected exactly one match of:\n" + old)
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
if "from mutagen" in text or "import mutagen" in text:
    sys.exit("PATCH FAILED: a mutagen import is left")
print("patched", path)
