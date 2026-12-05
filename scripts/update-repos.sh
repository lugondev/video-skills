#!/usr/bin/env bash
# Clone hoặc cập nhật (git pull) các repo nguồn vào vendor/. Chạy lại bất cứ lúc nào để update.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENDOR="$ROOT/vendor"; mkdir -p "$VENDOR"
REPOS=(
  "kajisho5/ffmpeg-skill"                 # ffmpeg skill (41 tools)
  "remotion-dev/skills"                   # Remotion official agent skills
  "heygen-com/hyperframes"                # HyperFrames HTML->video
  "kurbaitaev/ghost-editor"               # Ghost Editor: talking-head -> reel
  "AgriciDaniel/claude-shorts"            # longform -> shorts (Remotion)
  "CloudAI-X/threejs-skills"              # three.js skills
  "iart-ai/motion-skills"                 # 56 motion graphics skills
  "LPengYang/MotionClone"                 # MotionClone (ICLR 2025, research)
  "codename-zen/motionclone"              # motionclone: đo & tái tạo web motion
  "zhuyansen/awesome-claude-video-skills" # danh sách claude video skills
  # 19 pack của iart-ai/motion-skills (mỗi pack là repo riêng)
  iart-ai/{tiktok,text-message,youtube,ecommerce,ad,explainer}-video-skills
  iart-ai/{data-animation,map-animation,web-animation,motion-design,kinetic-typography,freelance-motion,webgl-animation,manim,generative-illustration,javascript-animation,lower-thirds,b-roll,talking-head}-skills
)
for r in "${REPOS[@]}"; do
  d="$VENDOR/$(echo "$r" | tr '/' '__')"
  if [ -d "$d/.git" ]; then
    echo "↻ update $r"; git -C "$d" pull --ff-only --depth 1 -q || echo "  ! pull lỗi: $r"
  else
    echo "⬇ clone  $r"; git clone --depth 1 -q "https://github.com/$r.git" "$d" || echo "  ! clone lỗi: $r"
  fi
  [ -d "$d/.git" ] && echo "  @ $(git -C "$d" log -1 --format='%h %cs')"
done
# yt-dlp: cài/cập nhật binary (không cần source)
if command -v brew >/dev/null; then
  export HOMEBREW_NO_INSTALL_CLEANUP=1
  if brew list yt-dlp >/dev/null 2>&1; then brew upgrade yt-dlp 2>/dev/null || true; else brew install yt-dlp; fi
fi
command -v yt-dlp >/dev/null && echo "yt-dlp $(yt-dlp --version)"
# Dựng lại catalog các skill sau khi update
bash "$ROOT/skills/video-studio/scripts/catalog.sh"
