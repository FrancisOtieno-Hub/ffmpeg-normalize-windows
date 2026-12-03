# ffmpeg-normalize for Windows (unofficial build)

Builds a portable Windows version of [ffmpeg-normalize](https://github.com/slhck/ffmpeg-normalize) (MIT), a batch audio loudness normalizer, that needs no installation: `ffmpeg-normalize-window.exe` (a small drag-and-drop window), `ffmpeg-normalize.exe` (command line) and a minimal LGPL build of FFmpeg in the `ffmpeg` folder next to them, so nobody has to install Python or FFmpeg.

Unofficial: not made or endorsed by the ffmpeg-normalize project or by FFmpeg.

## How it is built (GitHub Actions, `.github/workflows/build.yml`)

1. **Linux job**: `scripts/build_ffmpeg.sh` fetches FFmpeg at a pinned commit, cross-compiles a minimal `ffmpeg.exe` (LGPL only, no external libraries), and fails if a requested component is missing or the licence is not plain LGPL. `tests/make_testdata.py` makes synthetic test audio and video.
2. **Windows job**: installs the pinned packages from `packaging/requirements.txt`, installs ffmpeg-normalize with `--no-deps`, **removes its use of the GPL-2.0+ library mutagen** (`scripts/patch_ffmpeg_normalize.py`; the patch fails the build if the upstream text is not exactly what it expects), freezes both programs with PyInstaller (`packaging/ffn.spec`), adds ffmpeg and licence notices, then **runs `tests/run_tests.py` against the finished `ffmpeg-normalize.exe`** (loudness targets measured with ffmpeg's own `ebur128` filter) and **runs the finished window program in its `--selftest` mode** (`gui/ffn_gui.py`) before zipping. `tests/test_gui.py` tests the window code on Linux under a virtual display (not part of the Windows job).

## What is different from upstream

- No ReplayGain tag writing (`--replaygain` stops with a message), and old ReplayGain tags are not removed from outputs: both needed mutagen (GPL).
- The bundled ffmpeg can *write* WAV/PCM, FLAC, AAC (`.m4a`, `.mp4`, `.mkv`), AC-3 and ALAC; not MP3, Opus or Vorbis (those need external libraries). It can *read* the common audio and video formats.

## Make a release (GitHub website only)

1. Open **Actions → Build ffmpeg-normalize for Windows → Run workflow** to test a build; download the zip from the run's **Artifacts**.
2. To publish: **Releases → Draft a new release**, type a new tag such as `v1.0.0-beta.1`, choose **Create new tag on publish**, and publish. The workflow attaches the zip, the sources zip and checksums. Tags containing a dash become pre-releases.

## Update a pinned version

- FFmpeg: change `FFMPEG_TAG` and `FFMPEG_COMMIT` at the top of `scripts/build_ffmpeg.sh` (`git ls-remote https://github.com/FFmpeg/FFmpeg refs/tags/TAG^{}` shows the commit).
- Python packages: edit `packaging/requirements.txt`; every pin needs a Windows 64-bit wheel (or be pure Python) for Python 3.12.
- ffmpeg-normalize: change `FFN_VERSION` at the top of the workflow. The patch script is written for exactly 1.45.4 and must be re-checked for any other version.

## Licences

The scripts here are MIT (see `LICENSE`). Everything packaged keeps its own licence; the download contains the texts and a sources file.
