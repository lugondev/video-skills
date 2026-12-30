#!/usr/bin/env bash
# Kiểm tra toolchain cho video-studio. Mỗi dòng MISS kèm lệnh sửa.
HERE="$(cd "$(dirname "$0")" && pwd -P)"; V="$(cd "$HERE/../vendor" 2>/dev/null && pwd -P)"
miss=0
ok(){ printf "  ok   %-12s %s\n" "$1" "$2"; }
no(){ printf "  MISS %-12s fix: %s\n" "$1" "$2"; miss=$((miss+1)); }
opt(){ printf "  opt  %-12s %s\n" "$1" "$2"; }
ver_ge(){ [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }

echo "== tools"
if command -v ffmpeg >/dev/null; then v=$(ffmpeg -version | head -1 | awk '{print $3}'); ver_ge "${v%%-*}" 6.1 && ok ffmpeg "$v" || no ffmpeg "brew upgrade ffmpeg (need 6.1+, have $v)"; else no ffmpeg "brew install ffmpeg"; fi
command -v ffprobe >/dev/null && ok ffprobe "" || no ffprobe "brew install ffmpeg"
command -v yt-dlp >/dev/null && ok yt-dlp "$(yt-dlp --version)" || no yt-dlp "brew install yt-dlp"
if command -v python3 >/dev/null; then v=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])'); ver_ge "$v" 3.10 && ok python3 "$v" || no python3 "need 3.10+"; else no python3 "brew install python"; fi
if command -v node >/dev/null; then v=$(node -v | tr -d v); ver_ge "$v" 22.19 && ok node "$v" || no node "need 22.19+ for HyperFrames (have $v)"; else no node "brew install node"; fi
command -v npx >/dev/null && ok npx "" || no npx "brew install node"
command -v pnpm >/dev/null && opt pnpm "$(pnpm -v) (motionclone build)" || opt pnpm "missing — only for motionclone: npm i -g pnpm"
command -v manim >/dev/null && opt manim "present" || opt manim "missing — only for iart manim skill: pip install manim"
python3 -c 'import faster_whisper' 2>/dev/null && opt whisper "faster-whisper" || opt whisper "missing — claude-shorts setup.sh / ghost-editor doctor install it"
[ -n "${FREESOUND_API_KEY:-}" ] && opt freesound "key set" || opt freesound "no key — find-audio uses Openverse/Mixkit (free key: freesound.org/apiv2/apply)"
[ -n "${JAMENDO_CLIENT_ID:-}" ] && opt jamendo "key set" || opt jamendo "no key — optional music source (devportal.jamendo.com)"
t=$(python3 "$HERE/tts.py" doctor 2>/dev/null) && opt vieneu-tts "${t#ok }" || opt vieneu-tts "not installed — Vietnamese voice: python3 $HERE/tts.py install"
[ -x "${VIDEO_STUDIO_SEEK2MP4:-$HOME/.local/share/video-studio/seek2mp4}/node_modules/.bin/seek2mp4" ] && opt seek2mp4 "installed (fast_render.py)" || opt seek2mp4 "missing — only for faster renders: python3 $HERE/fast_render.py --install"
i=$(python3 "$HERE/insv.py" doctor 2>/dev/null) && opt insta360 "${i#ok }" || opt insta360 "not installed — only for .insv 360 footage: python3 $HERE/insv.py install"
command -v capcut >/dev/null && opt capcut "$(capcut --version) (CapCut drafts; capcut doctor -H)" || opt capcut "missing — only for CapCut drafts: npm install -g capcut-cli"
[ -n "${HEYGEN_API_KEY:-}" ] && opt heygen "key set" || opt heygen "no key — only for heygen-skills (avatar/translate)"
nvidia-smi >/dev/null 2>&1 && opt cuda "present" || opt cuda "no NVIDIA GPU — MotionClone (diffusion) will not run here"

echo "== vendor ($V)"
for r in kajisho5_ffmpeg-skill heygen-com_hyperframes remotion-dev_skills kurbaitaev_ghost-editor AgriciDaniel_claude-shorts CloudAI-X_threejs-skills iart-ai_motion-skills codename-zen_motionclone LPengYang_MotionClone zhuyansen_awesome-claude-video-skills greensock_gsap-skills Vincentwei1021_video-shotcraft lumtekvn_lumreels Vibha-Ramprakash_claude-video-effects artemnovitckii_claude-animation-skills JDhruv14_line-art-animation Tejashmakwana_motionmaxxing diffusionstudio_lottie heygen-com_skills vincentsch_explainroo OpenMontageInc_OpenMontage renezander030_capcut-cli lemomo-ai_lemo-opuscar; do
  if [ -d "$V/$r/.git" ]; then ok "${r%%_*}" "${r#*_} @ $(git -C "$V/$r" log -1 --format='%h %cs')"; else no "${r#*_}" "scripts/update-repos.sh (repo root)"; fi
done
[ -d "$V/lumtekvn_lumreels/node_modules/hyperframes" ] && opt lumreels "npm deps installed" || opt lumreels "deps missing — only for LumReels: (cd $V/lumtekvn_lumreels && npm install)"
[ -d "$V/lemomo-ai_lemo-opuscar/node_modules/playwright-core" ] && opt opuscar "deps installed (fast render(t) renderer)" || opt opuscar "deps missing — only for Opuscar styles / fast render: LEMO_OPUSCAR_HOME=$V/lemomo-ai_lemo-opuscar sh $V/lemomo-ai_lemo-opuscar/plugin/skills/lemo-opuscar/scripts/setup.sh deps (~350 MB)"
n=$(ls -d "$V"/iart-ai_*-skills 2>/dev/null | grep -vc "_motion-skills$"); [ "$n" -ge 19 ] && ok iart-packs "$n packs" || no iart-packs "scripts/update-repos.sh ($n/19 packs)"
echo "== $miss missing"
