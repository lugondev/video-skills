#!/bin/bash
# render.sh [FROM:TO ...] : full frames -> build/frames/f_####.jpg (film frame number, 0-1623); existing frames are kept, delete them to redo
cd "$(dirname "$0")"; [ $# = 0 ] && set -- 0:541 541:1082 1082:1624
for r in "$@"; do caffeinate -dimsu /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/film.py -- frames --range $r --samples 12 2>&1 | grep -E 'Error|line [0-9]|DONE'; echo "$r $(date +%T)"; done
