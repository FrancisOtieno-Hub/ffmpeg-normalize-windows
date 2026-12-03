## ffmpeg-normalize for Windows (unofficial build)

A portable Windows build of [ffmpeg-normalize](https://github.com/slhck/ffmpeg-normalize), which makes the loudness of audio and video files consistent (EBU R128, peak or RMS). Unzip it and run `ffmpeg-normalize-window.exe`: drag in audio or video files, choose a loudness target and a format, click **Normalize**. The command-line program `ffmpeg-normalize.exe` is in the same folder (see `README.txt`). No installation, no Python, no ffmpeg to set up.

**This is an experimental, unofficial build. It is not made or endorsed by the ffmpeg-normalize project or by FFmpeg.**

### Downloads

| File | What it is | SHA-256 |
|---|---|---|
| `__ZIP__` | the program (Windows, 64-bit) | `__SHA256__` |
| `__SOURCES_ZIP__` | corresponding source code (FFmpeg and the packages used) | `__SOURCES_SHA256__` |

### What was tested

For every build, an automatic test on Windows runs the finished `ffmpeg-normalize.exe` on synthetic audio and video and measures the result with ffmpeg's own loudness meter: EBU R128 to a target loudness, peak and RMS normalization, output as WAV, FLAC, AAC, AC-3 and ALAC, MP3/M4A/FLAC input, a video file (video kept, audio normalized, MKV and MP4), file names with spaces and non-English characters, that an existing output file is not overwritten and the input files are not changed, and that `--replaygain` gives a clear message. It also runs the finished window program in a built-in self-test mode on three files (WAV with a non-English name, MKV video, MP3) and measures the results.

Tested by hand on a Windows PC (command-line program only, one WhatsApp MP3 and one MP4): both finished and measured about -23 LUFS, the video kept its picture. Not tested yet by a person on a Windows PC: the window itself (clicking, dragging files in, Cancel), very long files, multi-track files, and everything not listed above. Please report what you find.

### What is different from the original

- Python 3.12, ffmpeg-normalize __FFN__, packed with PyInstaller.
- ffmpeg is a small custom build of FFmpeg `__FFMPEG_TAG__` (commit `__FFMPEG_COMMIT__`), LGPL 2.1+, no external libraries, no network code. It reads common audio and video formats but can only **write** WAV/PCM, FLAC, AAC, AC-3 and ALAC audio (not MP3, Opus or Vorbis).
- ReplayGain tag writing is left out because it needs the library mutagen, which is GPL-licensed; the program says so if you ask for it.
- Careful: like the original, `-o` with the same name as the input plus `-f` overwrites the input file. Do not do that.

### Verify your download (PowerShell)

```
Get-FileHash .\__ZIP__ -Algorithm SHA256
```
The result must match the SHA-256 in the table above.

### Windows warnings

The files are not code-signed, so Windows SmartScreen may show a warning. Click **More info**, then **Run anyway**, after checking the SHA-256 above. Antivirus programs sometimes flag programs packed with PyInstaller; the source and the build recipe are public.

### License and source

ffmpeg-normalize is MIT-licensed. FFmpeg is LGPL 2.1 or later. The other libraries have their own licenses; the license texts are in the `THIRD-PARTY` folder and in the `ffmpeg` folder of the download. The source code of FFmpeg as built, the build script and the source packages of the Python libraries are in the sources file above.
