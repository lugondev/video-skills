# Engines: what each is for, what it needs

| Engine | Kind | Strength | Needs | Avoid when |
|---|---|---|---|---|
| **ffmpeg-skill** (kajisho5) | 41 Python scripts over FFmpeg, JSON contract, self-verifying | Deterministic edits of real footage, platform export/check, captions, audio, sync | FFmpeg 6.1+, Python 3.10+ (stdlib) | You need designed motion graphics (generate them elsewhere, composite here) |
| **HyperFrames** (HeyGen) | HTML + GSAP compositions rendered frame-by-frame by headless Chrome | Any generated film; registry of blocks/transitions; Studio/desktop app for the user to edit; reverse-any-video; media-use (TTS, transcribe, bg removal) | Node 22.19+, FFmpeg, Chrome (`npx hyperframes browser ensure`) | User asked for React/Remotion. Slow on long films (minutes per 15 s at high quality) |
| **Remotion** | React components → video | Programmatic/data-driven video, input props, batch, Lambda; huge ecosystem | Node, `npx create-video`; company license for orgs above the free tier | Quick one-off edit of footage |
| **ghost-editor** | Opinionated pipeline for one talking-head take → 1080x1920 reel | Take selection, face-aware captions, SFX mix, B-roll QA, 19 named styles | Python, ffmpeg, whisper; optional GEMINI_API_KEY (B-roll checks), ElevenLabs; `scripts/doctor.sh`, `library_restore.py` (~60 MB) | Landscape screen recordings |
| **claude-shorts** | Long video → scored short clips, Remotion captions | Interactive picking, audio-snapped cuts, Bold/Bounce/Clean captions, platform exports | faster-whisper venv (`setup.sh`), Node for Remotion | Single short clip with no transcript work |
| **three.js skills** (CloudAI-X) | Reference skills for three.js r186 (WebGL/WebGPU/TSL) | Correct 3D code: geometry, materials, lights, shaders, post, animation, loaders | Used inside a HyperFrames/Remotion composition (seeded, time-driven — no free-running RAF loops) | — |
| **iart motion skills** (19 packs, 56 skills) | Format-specific craft skills with render→screenshot→check loop | TikTok captions, lower thirds, audiogram, whiteboard, isometric, chart race, logo sting, manim, Lottie, kinetic type… | Depends on skill (most: Node + headless browser + ffmpeg; manim: Python manim) | — |
| **motionclone** (codename-zen) | Measure web motion → spec → rebuild → `verify` diff | Matching a hover/scroll/load animation numerically | Node 24, pnpm, Playwright Chromium; not on npm: build from `$V/codename-zen_motionclone` | Video-to-video generation |
| **MotionClone** (LPengYang, ICLR'25) | Diffusion motion transfer (AnimateDiff-based) | Clone camera/object motion into a generated video | CUDA GPU, model weights, PyTorch | Macs / no GPU (say so; suggest reverse-any-video instead) |
| **yt-dlp** | Downloader | 1000+ sites, sections, subs, metadata | `brew install yt-dlp` (done by update script) | Content without rights |

## HyperFrames vs Remotion (quick pick)

- No preference stated → HyperFrames (plain HTML, registry, user can keep editing in its app).
- Data → many variants (CSV rows, personalised videos) → either; Remotion `--props` or HyperFrames `render --batch rows.json`.
- Existing React codebase / components to reuse → Remotion.
- User wants to tweak the video themselves without code → HyperFrames desktop app / Remotion Studio (both offer a preview; open it).

## Determinism rules shared by both renderers

Everything visible must be a function of the frame/time: no `Date.now()`, unseeded `Math.random()`,
network fetches, timers, or free-running `requestAnimationFrame`. three.js inside a composition:
drive `mixer.setTime(t)` / uniforms from timeline time and render once per seeked frame.

## Cheat sheet

```bash
# ffmpeg-skill
F=$V/kajisho5_ffmpeg-skill/scripts
python3 $F/probe.py in.mp4 --json-brief
python3 $F/cut.py in.mp4 --start 1:20 --end 2:05 --json-brief
python3 $F/fit.py in.mp4 --aspect 9:16 --width 1080 --fit crop --json-brief
python3 $F/caption.py in.mp4 --transcribe --animate pop --karaoke --json-brief
python3 $F/overlay.py base.mp4 --video overlay_alpha.mov --position center --json-brief
python3 $F/export.py in.mp4 --preset reels --json-brief
python3 $F/check.py out.mp4 --platform reels
python3 $F/look.py out.mp4 --tiles 3x2

# HyperFrames (run the CLI through the skill's launcher, see its SKILL.md)
H="node $V/heygen-com_hyperframes/skills/hyperframes/scripts/plugin-cli.mjs"
$H init my-film --skip-skills --skill=hyperframes
$H check --json ; $H snapshot ; $H preview --background
$H render --quality looks -o out.mp4

# Remotion
npx create-video@latest --yes --blank --no-tailwind my-video
npx remotion studio --no-open
npx remotion render <CompId> out/video.mp4 --props=./props.json
npx remotion render <CompId> out/overlay.mov --codec=prores --prores-profile=4444 --pixel-format=yuva444p10le
```
