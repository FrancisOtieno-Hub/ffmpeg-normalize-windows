#!/usr/bin/env bash
# Builds a minimal, LGPL-only ffmpeg.exe for Windows x64 (cross-compiled on Linux).
#
#   bash scripts/build_ffmpeg.sh /absolute/output/dir
#
# Needs: git, make, nasm, gcc-mingw-w64-x86-64, binutils-mingw-w64-x86-64
# Output: OUT/ffmpeg/    ffmpeg.exe, licence texts, BUILD-INFO.txt
#         OUT/source/    ffmpeg-<tag>-source.tar.gz (the exact source that was built)
#
# Test mode (not used by the release build): NATIVE_TEST=1 builds the SAME component list
# for Linux so the tests can run it in the Linux sandbox/CI.
#
# What ffmpeg-normalize asks of ffmpeg: read audio/video files, measure loudness
# (loudnorm, astats), apply a gain, encode audio (pcm/flac/aac/ac3/alac), copy
# video and subtitle streams unchanged into a new file. No video decoding, no network,
# no external libraries, no GPL code. NOT included: MP3 (needs LAME), Opus and Vorbis encoders (Vorbis is experimental in ffmpeg).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FFMPEG_TAG="n8.1.3"
FFMPEG_COMMIT="1041abdc962f4cc4f394aa8de9dc5236c0c3b9e7"   # commit the tag points to
OUT="${1:?usage: build_ffmpeg.sh /absolute/output/dir}"
case "$OUT" in /*) ;; *) echo "OUT must be an absolute path"; exit 1;; esac

if [ "${NATIVE_TEST:-0}" = "1" ]; then
  CROSS=""; PLATFORM_FLAGS=""; EXE=""
else
  CROSS="x86_64-w64-mingw32-"; PLATFORM_FLAGS="--arch=x86_64 --target-os=mingw32 --cross-prefix=$CROSS"; EXE=".exe"
fi

# ---- components (configure names, NOT always the public names; every one is verified
#      below against config_components.h because configure silently ignores bad names)
PROTOCOLS="file,pipe"
DEMUXERS="matroska,mov,avi,mpegts,mpegps,flv,asf,ogg,mp3,wav,flac,aac,ac3,eac3,dts,dtshd,truehd,mlp,amr,caf,aiff,ape,wv,w64"
MUXERS="null,matroska,mp4,mov,ipod,wav,flac,adts,aiff,ac3,eac3"
DECODERS="aac,aac_latm,ac3,eac3,mp1,mp1float,mp2,mp2float,mp3,mp3float,flac,vorbis,opus,alac,dca,truehd,mlp,wmav1,wmav2,wmapro,wmalossless,amrnb,amrwb,ape,wavpack,adpcm_ima_wav,adpcm_ima_qt,adpcm_ms,adpcm_swf,pcm_s16le,pcm_s16be,pcm_s24le,pcm_s24be,pcm_s32le,pcm_s32be,pcm_u8,pcm_s8,pcm_f32le,pcm_f32be,pcm_f64le,pcm_alaw,pcm_mulaw,pcm_bluray,pcm_dvd"
ENCODERS="pcm_s16le,pcm_s24le,pcm_s32le,pcm_f32le,flac,aac,ac3,alac"
PARSERS="aac,aac_latm,ac3,mpegaudio,dca,flac,vorbis,opus,mlp,amr,h264,hevc,mpeg4video,mpegvideo,vc1,av1,vp9,vp8"
BSFS="aac_adtstoasc,extract_extradata"
FILTERS="aresample,aformat,anull,loudnorm,astats,volume,volumedetect,ebur128,dynaudnorm,highpass,lowpass,alimiter,acompressor"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT/ffmpeg" "$OUT/source"

echo "== fetch FFmpeg $FFMPEG_TAG ($FFMPEG_COMMIT)"
git init -q "$WORK/src"
cd "$WORK/src"
git remote add origin https://github.com/FFmpeg/FFmpeg.git
git fetch -q --depth 1 origin "$FFMPEG_COMMIT"
git checkout -q FETCH_HEAD
if [ "$(git rev-parse HEAD)" != "$FFMPEG_COMMIT" ]; then
  echo "ERROR: fetched commit $(git rev-parse HEAD) is not the pinned $FFMPEG_COMMIT"; exit 1
fi
git archive --format=tar --prefix="ffmpeg-$FFMPEG_TAG/" HEAD | gzip -n -9 > "$OUT/source/ffmpeg-$FFMPEG_TAG-source.tar.gz"

echo "== configure"
# shellcheck disable=SC2086
./configure $PLATFORM_FLAGS \
  --disable-gpl --disable-nonfree --disable-autodetect --disable-debug --disable-doc \
  --disable-network --disable-iconv --disable-ffplay --disable-ffprobe --disable-avdevice \
  --disable-everything --enable-ffmpeg \
  --enable-protocol="$PROTOCOLS" --enable-demuxer="$DEMUXERS" --enable-muxer="$MUXERS" \
  --enable-decoder="$DECODERS" --enable-encoder="$ENCODERS" --enable-parser="$PARSERS" \
  --enable-bsf="$BSFS" --enable-filter="$FILTERS" > "$WORK/configure.log" 2>&1 || { tail -30 "$WORK/configure.log"; exit 1; }

echo "== check: licence is LGPL and every requested component was really enabled"
grep -q '#define FFMPEG_LICENSE "LGPL version 2.1 or later"' config.h \
  || { echo "ERROR: build is not plain LGPL 2.1+"; grep FFMPEG_LICENSE config.h; exit 1; }
missing=0
check_kind() {  # KIND comma-separated-list
  local kind="$1" list="$2" n up
  for n in ${list//,/ }; do
    up="$(echo "$n" | tr 'a-z' 'A-Z')"
    if ! grep -q "^#define CONFIG_${up}_${kind} 1\$" config_components.h; then
      echo "ERROR: $kind '$n' was requested but is not enabled (misspelled configure name?)"; missing=1
    fi
  done
}
check_kind PROTOCOL "$PROTOCOLS"; check_kind DEMUXER "$DEMUXERS"; check_kind MUXER "$MUXERS"
check_kind DECODER "$DECODERS"; check_kind ENCODER "$ENCODERS"; check_kind PARSER "$PARSERS"
check_kind BSF "$BSFS"; check_kind FILTER "$FILTERS"
[ "$missing" = 0 ] || exit 1

echo "== build"
make -j"$(nproc)" "ffmpeg$EXE" > "$WORK/make.log" 2>&1 || { tail -30 "$WORK/make.log"; exit 1; }

if [ -n "$CROSS" ]; then
  echo "== check: the program only imports Windows system DLLs"
  for dll in $("${CROSS}objdump" -p "ffmpeg$EXE" | awk '/DLL Name/ {print tolower($3)}' | sort -u); do
    case "$dll" in
      kernel32.dll|shell32.dll|bcrypt.dll|msvcrt.dll|advapi32.dll|user32.dll|ws2_32.dll|ole32.dll|api-ms-win-crt-*.dll) ;;
      *) echo "ERROR: ffmpeg$EXE imports unexpected library $dll"; exit 1;;
    esac
  done
  "${CROSS}strip" -o "$OUT/ffmpeg/ffmpeg$EXE" "ffmpeg$EXE"
  GCCV="$("${CROSS}gcc" --version | head -1)"
else
  cp "ffmpeg$EXE" "$OUT/ffmpeg/ffmpeg$EXE"; GCCV="$(gcc --version | head -1) (NATIVE TEST BUILD)"
fi

echo "== collect"
cp COPYING.LGPLv2.1 LICENSE.md "$OUT/ffmpeg/"
{
  echo "FFmpeg $FFMPEG_TAG, commit $FFMPEG_COMMIT"
  echo "Built with: $GCCV"
  echo "License: LGPL version 2.1 or later (no GPL code, no external libraries)"
  echo "Source: the file ffmpeg-$FFMPEG_TAG-source.tar.gz that ships with this program,"
  echo "        also https://github.com/FFmpeg/FFmpeg/commit/$FFMPEG_COMMIT"
  echo "Build script: scripts/build_ffmpeg.sh in the ffmpeg-normalize-windows repository"
  echo
  grep '#define FFMPEG_CONFIGURATION' config.h | sed 's/^#define FFMPEG_CONFIGURATION //'
} > "$OUT/ffmpeg/BUILD-INFO.txt"
cp "$SCRIPT_DIR/build_ffmpeg.sh" "$OUT/source/build_ffmpeg.sh"
ls -la "$OUT/ffmpeg" "$OUT/source"
echo "== done"
