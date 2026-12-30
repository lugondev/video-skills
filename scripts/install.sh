#!/usr/bin/env bash
# Cài video-studio vào ~/.claude/skills (symlink, gỡ bằng --uninstall).
#   install.sh               chỉ video-studio (router; đọc các engine trong vendor/)
#   install.sh --engines     thêm symlink các engine chính để gọi trực tiếp (/ffmpeg-skill, /hyperframes, /remotion-*, /ghost-editor, /shorts, /capcut-edit)
#   install.sh --uninstall   gỡ mọi symlink do script này tạo
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"; V="$ROOT/vendor"; DEST="$HOME/.claude/skills"; mkdir -p "$DEST"
link(){ # name target
  local l="$DEST/$1"
  if [ -e "$l" ] && [ ! -L "$l" ]; then echo "  skip $1 (đã có thư mục thật, không ghi đè)"; return; fi
  ln -sfn "$2" "$l"; echo "  link $1 -> $2"
}
ENGINES=(
  "ffmpeg-skill:$V/kajisho5_ffmpeg-skill"
  "ghost-editor:$V/kurbaitaev_ghost-editor"
  "shorts:$V/AgriciDaniel_claude-shorts"
  "capcut-edit:$V/renezander030_capcut-cli/skills/capcut-edit"
)
for d in "$V"/heygen-com_hyperframes/skills/*/ "$V"/remotion-dev_skills/skills/*/; do d="${d%/}"; ENGINES+=("$(basename "$d"):$d"); done
if [ "${1:-}" = "--uninstall" ]; then
  for e in "video-studio:" "video-360:" "${ENGINES[@]}"; do n="${e%%:*}"; l="$DEST/$n"
    if [ -L "$l" ] && [[ "$(readlink "$l")" == "$ROOT"* ]]; then rm "$l"; echo "  removed $n"; fi; done; exit 0
fi
[ -d "$V/kajisho5_ffmpeg-skill" ] || "$ROOT/scripts/update-repos.sh"
link video-studio "$ROOT/skills/video-studio"
link video-360 "$ROOT/skills/video-360"
if [ "${1:-}" = "--engines" ]; then for e in "${ENGINES[@]}"; do link "${e%%:*}" "${e#*:}"; done; fi
echo "Xong. Khởi động lại Claude Code để nạp skill."
