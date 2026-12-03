ffmpeg-normalize for Windows (unofficial build)
===============================================

ffmpeg-normalize makes the loudness of audio and video files consistent. This is an
unofficial Windows build of ffmpeg-normalize (https://github.com/slhck/ffmpeg-normalize).
It is not made or endorsed by the ffmpeg-normalize project or by FFmpeg. No installation
is needed: unzip and run.

HOW TO USE (window)
  1. Double-click  ffmpeg-normalize-window.exe
  2. Drag your audio or video files onto the window, or click "Add files".
  3. Check the target loudness (-23 is the EBU R128 standard; -16 is common for podcasts and
     speech) and the output format, then click "Normalize".
  Each result is saved next to its original as NAME.normalized.m4a (or .mkv / .mp4 for video,
  .flac, .wav). Your own files are never changed and never replaced.

HOW TO USE (command line)  (your original files are not changed; the results get new names)
  .\ffmpeg-normalize.exe talk.wav -c:a flac -ar 48000 -o talk-normalized.flac
  .\ffmpeg-normalize.exe lesson.mp4 -c:a aac -b:a 192k -ar 48000 -o lesson-normalized.mp4
  .\ffmpeg-normalize.exe talk.wav -nt peak -t -1 -c:a pcm_s16le -o talk-peak.wav
  Set the sample rate with -ar 48000 (or 44100): without it, real recordings can come out at
  96 kHz, which is unusual.
  .\ffmpeg-normalize.exe --help       (all options)
  The bundled ffmpeg is found automatically.

WHAT TO KNOW
  * Default target is EBU R128, -23 LUFS. Use -t to change it (for example -t -16).
  * In the command line the output format must be named: this build can WRITE audio as pcm_s16le / pcm_s24le
    (WAV), flac, aac, ac3 and alac. It cannot write MP3, Opus or Vorbis (they need extra
    libraries). It can READ the common audio and video formats (MP3, M4A/AAC, FLAC, WAV,
    OGG, Opus, WMA, MP4, MKV, AVI, MOV and others).
  * Video files: the picture is copied unchanged, only the sound is changed.
  * Careful: "-o" with the same name as the input file together with "-f" overwrites the
    input file. Do not do that.
  * ReplayGain tags (--replaygain) are not supported in this build, and old ReplayGain tags
    are not removed from the result.
  * Check the result by listening before you rely on it.
  * Nothing is sent over the internet by these programs.
  * Windows may warn about an unknown publisher (the files are not code-signed). Check the
    SHA-256 on the download page before you click "Run anyway".

LICENSES AND SOURCE
  ffmpeg-normalize is MIT-licensed. ffmpeg.exe is a separate program under the LGPL 2.1 or
  later (folder "ffmpeg": licence text and build information). The other libraries have their
  own licences: see the THIRD-PARTY folder. The matching source code is in the
  "-sources.zip" file next to this download.
