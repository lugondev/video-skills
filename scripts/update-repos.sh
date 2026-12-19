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
  "greensock/gsap-skills"                 # GSAP chính chủ: core, timeline, plugins, utils
  "Vincentwei1021/video-shotcraft"        # promo sản phẩm (Remotion): 124 thẻ shot, aesthetic rules
  "lumtekvn/lumreels"                     # chữ → reel dọc theo 100+ mẫu phong cách (HyperFrames), font/giọng tiếng Việt
  "Vibha-Ramprakash/claude-video-effects" # 56 hiệu ứng talking-head (face track, chữ sau đầu, orbit, spotlight…)
  "artemnovitckii/claude-animation-skills" # 11 style hoạt hình reel: stick-figure, zach-3d, low-poly, voxel, kurzgesagt, map-route…
  "buildwithhanif/claude-animation-skill" # hoạt hình vẽ tay 2D bằng code (node canvas): rig nhân vật, cọ/màu nước, hit-stop, SFX tổng hợp (luật đã chưng cất vào references/animation.md)
  "JDhruv14/line-art-animation"           # nhân vật & cảnh vẽ nét mực SVG/TS chuyển động, xuất video
  "Tejashmakwana/motionmaxxing"           # motion director + gate đo (look.py, lint.mjs) chống AI slop cho HyperFrames
  "diffusionstudio/lottie"                # tạo animation Lottie/Bodymovin JSON chuẩn Skia Skottie
  "heygen-com/skills"                     # HeyGen AI avatar, video agent & dịch/lồng tiếng video (cần HEYGEN_API_KEY)
  "vincentsch/explainroo"                 # explainer nhanh có giọng local Kokoro + word timing Whisper (không cần API key)
  "OpenMontageInc/OpenMontage"            # route chuyên biệt: AI video gen (Veo/Sora/Kling/Seedance/ComfyUI), stock montage, Blender 3D world
  "JuneYaooo/rea-video"                   # mổ xẻ video tham khảo từng shot: quay thật / AI / code, vì sao hút, cách làm lại (VIDEO.md)
  "howznguyen/shorts-kit"                 # short kể chuyện kiến thức (Remotion): SOUL rules, 20 flow, sổ fact, 160+ thẻ shot, bản đồ VN
  # 19 pack của iart-ai/motion-skills (mỗi pack là repo riêng)
  iart-ai/{tiktok,text-message,youtube,ecommerce,ad,explainer}-video-skills
  iart-ai/{data-animation,map-animation,web-animation,motion-design,kinetic-typography,freelance-motion,webgl-animation,manim,generative-illustration,javascript-animation,lower-thirds,b-roll,talking-head}-skills
)
for r in "${REPOS[@]}"; do
  d="$VENDOR/$(echo "$r" | tr '/' '__')"
  if [ -d "$d/.git" ]; then
    echo "↻ update $r"
    # shallow clone: pull --ff-only vỡ khi upstream đi xa (lịch sử bị cắt) → fetch tip mới rồi nhảy tới,
    # nhưng chỉ khi repo sạch (vendor không sửa tay; có thay đổi cục bộ thì bỏ qua, không xoá)
    if [ -n "$(git -C "$d" status --porcelain)" ]; then echo "  ! có thay đổi cục bộ, bỏ qua: $r"
    elif git -C "$d" fetch --depth 1 -q origin HEAD; then git -C "$d" reset -q --hard FETCH_HEAD
    else echo "  ! fetch lỗi: $r"; fi
  else
    echo "⬇ clone  $r"; git clone --depth 1 -q "https://github.com/$r.git" "$d" || echo "  ! clone lỗi: $r"
  fi
  [ -d "$d/.git" ] && echo "  @ $(git -C "$d" log -1 --format='%h %cs')"
done
# LumReels: đã cài deps thì đồng bộ lại theo package-lock (npm ci không sửa lockfile → vendor vẫn sạch)
LR="$VENDOR/lumtekvn_lumreels"
if [ -d "$LR/node_modules" ]; then echo "↻ npm ci lumreels"; (cd "$LR" && npm ci --no-audit --no-fund --loglevel=error) || echo "  ! npm ci lỗi: lumreels"; fi
# yt-dlp: cài/cập nhật binary (không cần source)
if command -v brew >/dev/null; then
  export HOMEBREW_NO_INSTALL_CLEANUP=1
  if brew list yt-dlp >/dev/null 2>&1; then brew upgrade yt-dlp 2>/dev/null || true; else brew install yt-dlp; fi
fi
command -v yt-dlp >/dev/null && echo "yt-dlp $(yt-dlp --version)"
# Dựng lại catalog các skill sau khi update
bash "$ROOT/skills/video-studio/scripts/catalog.sh"
