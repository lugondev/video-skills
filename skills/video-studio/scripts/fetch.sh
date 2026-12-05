#!/usr/bin/env bash
# yt-dlp wrapper. Usage:
#   fetch.sh URL [OUT_DIR] [--audio] [--section 1:20-2:05] [--subs vi,en] [--max 1080] [--playlist] [--info]
# Writes media + .info.json into OUT_DIR (default ./media/sources/<timestamp> if that folder exists, else ./downloads/<timestamp>); prints the output paths.
set -euo pipefail
[ $# -ge 1 ] || { sed -n 2,4p "$0"; exit 2; }
URL="$1"; shift
OUT=""; [ $# -ge 1 ] && [[ "$1" != --* ]] && { OUT="$1"; shift; }
if [ -z "$OUT" ]; then [ -d media/sources ] && OUT="media/sources/$(date +%Y%m%d-%H%M%S)" || OUT="downloads/$(date +%Y%m%d-%H%M%S)"; fi
AUDIO=0; SECTION=""; SUBS=""; MAX=1080; PLAYLIST=0; INFO=0
while [ $# -gt 0 ]; do case "$1" in
  --audio) AUDIO=1;; --section) SECTION="$2"; shift;; --subs) SUBS="$2"; shift;;
  --max) MAX="$2"; shift;; --playlist) PLAYLIST=1;; --info) INFO=1;;
  *) echo "unknown option $1" >&2; exit 2;; esac; shift; done
command -v yt-dlp >/dev/null || { echo "yt-dlp missing: brew install yt-dlp" >&2; exit 3; }
if [ $INFO = 1 ]; then
  yt-dlp -J --skip-download --no-playlist "$URL" | python3 -c 'import json,sys;d=json.load(sys.stdin);print(json.dumps({k:d.get(k) for k in ["title","uploader","duration","width","height","fps","license","webpage_url","chapters"]},ensure_ascii=False,indent=1))'
  exit 0
fi
mkdir -p "$OUT"
args=(--restrict-filenames --write-info-json --no-mtime -P "$OUT" --print after_move:filepath)
if [ $PLAYLIST = 1 ]; then args+=(--yes-playlist -o "%(playlist_index)03d-%(title).80B-%(id)s.%(ext)s"); else args+=(--no-playlist -o "%(title).80B-%(id)s.%(ext)s"); fi
if [ $AUDIO = 1 ]; then args+=(-x --audio-format m4a)
else args+=(-f "bv*[height<=${MAX}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=${MAX}]+ba/b[height<=${MAX}]/b" --merge-output-format mp4); fi
[ -n "$SECTION" ] && args+=(--download-sections "*${SECTION}" --force-keyframes-at-cuts)
[ -n "$SUBS" ] && args+=(--write-subs --write-auto-subs --sub-langs "$SUBS" --convert-subs srt)
yt-dlp "${args[@]}" "$URL"
echo "OUT_DIR=$OUT"
