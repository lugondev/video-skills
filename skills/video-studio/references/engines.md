# Engines: what each is for, what it needs

| Engine | Kind | Strength | Needs | Avoid when |
|---|---|---|---|---|
| **ffmpeg-skill** (kajisho5) | 41 Python scripts over FFmpeg, JSON contract, self-verifying | Deterministic edits of real footage, platform export/check, captions, audio, sync | FFmpeg 6.1+, Python 3.10+ (stdlib) | You need designed motion graphics (generate them elsewhere, composite here) |
| **HyperFrames** (HeyGen) | HTML + GSAP compositions rendered frame-by-frame by headless Chrome | Any generated film; registry of ~450 blocks (`hyperframes-registry`); Studio/desktop app for the user to edit; reverse-any-video; media-use (TTS, music, SFX, images, transcribe, cutouts, grades); figma import; live slideshow (`present`) | Node 22.19+, FFmpeg, Chrome (`npx hyperframes browser ensure`) | User asked for React/Remotion. Slow on long films (~1 min per 68 s film at `high` on this Mac): what speeds it up is measured in `opuscar.md` §2 |
| **Remotion** | React components → video | Programmatic/data-driven video, input props, batch, Lambda; huge ecosystem | Node, `npx create-video`; company license for orgs above the free tier | Quick one-off edit of footage |
| **ghost-editor** | Opinionated pipeline for one talking-head take → 1080x1920 reel | Take selection, face-aware captions, SFX mix, B-roll QA, 19 named styles | Python, ffmpeg, whisper; optional GEMINI_API_KEY (B-roll checks), ElevenLabs; `scripts/doctor.sh`, `library_restore.py` (~60 MB) | Landscape screen recordings |
| **claude-video-effects** (Vibha-Ramprakash) | 56 local Python/OpenCV VFX with bundled selfie segmentation & YuNet face models | Face-tracked & behind-head effects (`orbit`, `spotlight`, `backdrop-word`, `glass-widgets`, `checklist`, `liquid-glass-graph`, `locked-on`…); keeps original audio | Python 3.12+, ffmpeg, `bash scripts/setup.sh` once (venv + OpenCV/MediaPipe) | Full narrative editing or non-talking-head motion films |
| **claude-shorts** | Long video → scored short clips, Remotion captions | Interactive picking, audio-snapped cuts, Bold/Bounce/Clean captions, platform exports | faster-whisper venv (`setup.sh`), Node for Remotion | Single short clip with no transcript work |
| **claude-animation-skills** (artemnovitckii) | 11 faceless reel skills built on HyperFrames + three.js / canvas | `stick-figure`, `zach-d-films` / `zach-3d-films`, `low-poly`, `minecraft`, `kurzgesagt`, `dan-koe`, `minimalistic-graphics`, `map-route`, `breakdown`, `graph` | ffmpeg, Node 18+, Python 3.9+, `./install.sh` (or HyperFrames/Playwright); `--voice` optional (~1 GB local models, Python 3.10–3.13) | Real-footage edits |
| **claude-animation** (buildwithhanif) | Hand-drawn 2D films as code: `frame(ctx, t)` on node canvas → ffmpeg; lib of brush/pencil/watercolour pen, textures, rigs (ant, bean people, chibi from a model sheet, action critter, bug boss), fx (hit-stop, shake, particles), low-poly; synthesised SFX + music beds | Storybook / editorial texture, brush-watercolour explainers, action/game shorts, seamless loops; deterministic, no browser, fast (~1 s render per s of 1080p); `sheet` / `strip` / `verify` loop | Node 20+, ffmpeg, `npm install` in `$CA` once (only `@napi-rs/canvas`) | UI, footage, slides, 3D |
| **line-art-animation** (JDhruv14) | SVG + TypeScript ink line-art component & scene kit | Walking/cycling/reacting ink characters, living streets/parks, wind, day/night cycles, MP4 export | Node, TypeScript, browser/video export step per its SKILL.md | Photorealistic / 3D / live-action edits |
| **motionmaxxing** (Tejashmakwana) | Motion direction + measured craft gates (`look.py`, `lint.mjs`) for HyperFrames/HTML | Launch films, brand stings & promos without AI slop (HUD chrome, deck layouts, dead frames); captures brand URL via `brand.mjs` | HyperFrames, Node, Python, ffmpeg; optional ElevenLabs key for VO | Remotion-only repos (use `video-shotcraft` there) |
| **text-to-lottie** (diffusionstudio/lottie) | Lottie / Bodymovin JSON authoring & Skia Skottie verification | Lightweight vector UI microinteractions, animated logos, loaders, SVG-to-Lottie, lower thirds | Node + local Skottie player project | Raster footage or heavy 3D renders |
| **heygen-skills** (HeyGen) | Official HeyGen agent skills (`heygen-avatar`, `heygen-video`, `heygen-translate`) | AI talking avatars, v3 Video Agent production, lip-synced video translation/dubbing | `HEYGEN_API_KEY`, HeyGen CLI (ask user before setting up or running billable calls) | Local offline rendering without API keys |
| **explainroo** (vincentsch) | Local Canvas + Kokoro TTS + Whisper word-timing explainer CLI | Fast end-to-end narrated explainers (EN, ES, FR, IT, PT-BR, HI, JA, ZH; DE w/ paid voice) with zero API keys | Node 20.11+, ffmpeg, Chrome; `npx --yes explainroo doctor --fetch` (~860 MB EN voice/whisper models) | Vietnamese narration (use LumReels or HyperFrames) |
| **OpenMontage** (OpenMontageInc) | Full agentic studio (`pipeline_defs/*.yaml`, `tool_registry.py`, Backlot FastAPI UI, `AGPL-3.0`) | **Specialized route only**: AI video gen (Veo, Sora 2, Kling, Seedance, LTX-2, ComfyUI), free stock montage (Pexels/Pixabay), Blender 3D worlds & character rigging | Isolated Python venv (`requirements.txt`), own `.env` keys (`FAL_KEY` / `GOOGLE_API_KEY` / `OPENAI_API_KEY` / `PEXELS_API_KEY`…); confirm paid API cost first | Standard HyperFrames/Remotion/FFmpeg/talking-head jobs (avoid duplicate `.agents/skills/`) |
| **rea-video** (JuneYaooo) | Reference-video forensics: shot split, per-shot made-how call with confidence (live / AI / avatar / 3D / 2D / code / screen / still), packaging, stems + BPM + SFX events, rhythm with frame numbers, live-shoot setup, remake plan per target model; VIDEO.md package | "How was this made / is it AI / why does it hook / make one like it" | Python 3.10–3.14 CLI via pipx (`rea-video[ocr]`), ffmpeg, ~216 MB ONNX models on first run; VLM optional (you review the frames); ASR has no Vietnamese. Docs in Chinese, `--lang en\|zh` | Generating the video itself (it plans; our engines build) |
| **shorts-kit** (howznguyen) | Bun + Remotion kit for narrated vertical shorts and promos: SOUL rulebook, 20 story flows, fact ledger + lint, storyboard, word-timed captions, satellite map / Vietnam map / globe, illustrated world, 160+ shot cards with frame parameters, 8 CC0 SFX, cover + caption hand-off | Knowledge shorts with maps or an illustrated world; its rules are distilled in `references/directing.md` | Bun ≥ 1.3, ffmpeg; `bun install` in the vendor dir (ask first); voice `vieneu` or our `tts.py` output | Footage edits; mascot films (use HyperFrames + studio plugins) |
| **video-shotcraft** (Vincentwei1021) | Remotion product-promo kit: 124 shot recipe cards (intent, parameter table, known pitfalls) each with a tuned demo TSX; Ink Press template; 8-stage pipeline; judged aesthetic rules; independent final review | Cinematic promos of a real web/app UI (2.5D PageCam over 2x captures), beat sync (librosa grid, cuts ≤3 f), Freesound SFX, Motion Workbench editor (port 5198), JianYing (CapCut CN) export | Node + Remotion (company licence above the free tier); Playwright/headless browser for captures; Python + librosa for beat sync; optional `FREESOUND_API_KEY`. Docs in Chinese | Real footage edits; non-product films (use its cards as vocabulary only) |
| **GSAP skills** (greensock, official) | API reference: core, timeline, plugins, utils, performance (+ scrolltrigger/react/frameworks for web) | Correct GSAP: position parameter, labels, eases, SplitText/MorphSVG/DrawSVG/MotionPath/Flip — all plugins free | Used inside HyperFrames compositions under its render rules (below) | Web-only parts (ScrollTrigger, useGSAP) in a render |
| **LumReels** (lumtekvn) | Text + one of 100+ style templates (each a written style guide: palette, fonts, layout %, per-second timeline, self-check) → AI-written HTML/SVG/WebGL scene → HyperFrames MP4 | Fast styled reels from a sentence; 25 Vietnamese-safe fonts + font check; built-in DSP music/SFX from `audio.json`, VN (VieNeu) / EN (Kokoro) voice, −14 LUFS; batch one text × up to 12 styles; 9:16 · 16:9 · 4:3 · 3:4; 3 s – 10 min | Node 22+, ffmpeg, Chrome; `npm ci` in `$LR` once (~220 MB); optional `pip install vieneu` / `kokoro soundfile` / `edge-tts` for voice | Footage edits; a custom look outside its styles (plain HyperFrames) |
| **Lemo-Opuscar** (lemomo-ai) | 99 film styles (one `STYLE.md` each) + tools: a `render(t)` page renderer (JPEG frames piped to ffmpeg, N workers; measured 2–3× slower than HyperFrames here), stills, contact sheet, readcheck, mux | Crafted looks (painting, print, craft, diagrams, cartoons, 3D miniature, instruments, maps); stills, contact sheets, reading-time check, −14 LUFS mux | Node 20+, ffmpeg (7+ for `mux.sh`); `setup.sh deps` ≈ 350 MB (ask first); ✦ styles need an image generator. Docs CC BY-NC (own films OK, commercial included; never copy into this repo), code MIT | Speed alone (HyperFrames is faster); footage inside the timeline, registry blocks, editing in HyperFrames Studio |
| **three.js skills** (CloudAI-X) | Reference skills for three.js r186 (WebGL/WebGPU/TSL) | Correct 3D code: geometry, materials, lights, shaders, post, animation, loaders | Used inside a HyperFrames/Remotion composition (seeded, time-driven — no free-running RAF loops) | — |
| **iart motion skills** (19 packs, 56 skills) | Format-specific craft skills with render→screenshot→check loop | TikTok captions, lower thirds, audiogram, whiteboard, isometric, chart race, logo sting, manim, Lottie, kinetic type… | Depends on skill (most: Node + headless browser + ffmpeg; manim: Python manim) | — |
| **motionclone** (codename-zen) | Measure web motion → spec → rebuild → `verify` diff | Matching a hover/scroll/load animation numerically | Node 24, pnpm, Playwright Chromium; not on npm: build from `$V/codename-zen_motionclone` | Video-to-video generation |
| **MotionClone** (LPengYang, ICLR'25) | Diffusion motion transfer (AnimateDiff-based) | Clone camera/object motion into a generated video | CUDA GPU, model weights, PyTorch | Macs / no GPU (say so; suggest reverse-any-video instead) |
| **find-audio** + **sfx-track** (this skill) | Search/download royalty-free music & SFX with licence ledger; lay timed SFX into one track | Keyless Openverse + Mixkit + bundled libraries; CC0/CC BY/Mixkit/Pixabay only; `CREDITS.md` | Python 3, ffmpeg; optional `FREESOUND_API_KEY`, `JAMENDO_CLIENT_ID` | A track the user already owns (just use it) |
| **project.py** + **finish.py** (this skill) | Project contract (project.json + edl.json) shared by all engines; final gate | Frame-accurate shots at the project format, EDL-timed SFX, loudness fixed once, check + sheet + credits + report | Python 3, ffmpeg-skill | One-off single-engine edits |
| **capcut-cli** (renezander030) | Zero-dependency Node CLI over the local CapCut / JianYing draft store, JSON in/out; skill `capcut-edit` | Build a draft from scratch (`quickstart`, `compile spec.json`) or edit one (texts, segments, speed, volume, fades, Ken Burns, SRT import/export, `caption` via Whisper, long → shorts); the user keeps every track editable in CapCut and renders/publishes there | Node ≥ 18, `npm install -g capcut-cli` (installed: `capcut`); ffmpeg/ffprobe, whisper optional; `translate` needs `ANTHROPIC_API_KEY` | A finished MP4 is the deliverable (render with our engines + `finish.py`); CapCut has the project open |
| **yt-dlp** | Downloader | 1000+ sites, sections, subs, metadata | `brew install yt-dlp` (done by update script) | Content without rights |

## Route notes (the details behind each row of SKILL.md §1)

Read the engine's own SKILL.md first; these are the traps and local conventions on top of it.

- **ffmpeg-skill**: scripts at `$V/kajisho5_ffmpeg-skill/scripts/` (`probe`, `cut --accurate`, `fit`, `caption`, `audio`, `loudness`, `export --preset`, `check`, `look`, `overlay`, `color`).
- **ghost-editor**: its `$S` is `$V/kurbaitaev_ghost-editor`; run its `doctor.sh` + `library_restore.py` once. It owns the reel end to end (approval sheet and preview are its own WAITs).
- **claude-video-effects**: `setup.sh` once; check `--still` frames before any render.
- **claude-shorts**: `SHORTS_ROOT=$V/AgriciDaniel_claude-shorts`; first run `setup.sh` (whisper venv, ask first).
- **HyperFrames**: search the registry (`$H/hyperframes-registry/SKILL.md`: transitions, titles, captions, charts, grain…) before hand-building; CLI in `$H/hyperframes-cli/SKILL.md`; 3D in `$H/hyperframes/references/types/3d.md`; Figma `$H/figma`, live deck `$H/slideshow` (`hyperframes present`), Remotion port `$H/remotion-to-hyperframes`, look transfer `$H/reverse-any-video` + `$H/style-sampling`.
- **Remotion**: `$R/remotion-best-practices/SKILL.md` routes to `remotion-create`, `remotion-render`, `remotion-captions`, `remotion-elements`, `remotion-maps`; 3D `$R/remotion-markup/3d.md`.
- **video-shotcraft**: `$SC/SKILL.md` → `references/pipeline.md`; shots `references/shots/<group>/<card>.md` + the demo TSX each names; template `template/TEMPLATE.md`. Docs in Chinese: reply in the user's language. Skip its delivery self-promotion (tagging the author, showcase) and `publish/` unless asked. **A card as vocabulary in any film**: Remotion → copy the demo TSX; HyperFrames → port its timings, eases and parameter table to GSAP, keeping the values its "known pitfalls" protect. Browse: vincentwei1021.github.io/video-shotcraft/library.html.
- **motionmaxxing**: `$V/Tejashmakwana_motionmaxxing/SKILL.md`; its `look.py` / `lint.mjs` are gates, run them.
- **explainroo**: `npx --yes explainroo`; EN/ES/FR/IT/PT-BR/HI/JA/ZH/DE only. Vietnamese → LumReels or HyperFrames + `tts.py`.
- **claude-animation-skills**: `$V/artemnovitckii_claude-animation-skills/skills/<name>/SKILL.md` (stick-figure, zach-d-films, low-poly, minecraft, kurzgesagt, dan-koe, minimalistic-graphics, map-route, breakdown, graph); `./install.sh` once.
- **claude-animation**: `CA=$V/buildwithhanif_claude-animation-skill/plugins/claude-animation/skills/claude-animation`; how to run it, Vietnamese fonts in node canvas, and its craft rules (useful in every engine): `references/animation.md`.
- **line-art-animation**: `$V/JDhruv14_line-art-animation/skills/line-art-animation/SKILL.md`. **Lottie**: `$V/diffusionstudio_lottie/skills/text-to-lottie/SKILL.md`.
- **iart motion skills**: find the format in `references/catalog.md` → `$V/iart-ai_*/skills/<name>/SKILL.md`.
- **shorts-kit**: `$SK/AGENTS.md` → `$SK/.claude/skills/sk-pipeline/SKILL.md` (`sk-promo` for ads); `bun install` in `$SK` (ask first). Voice: our `tts.py` output or its `vieneu` engine. Its rules are distilled in `directing.md`; its maps (`src/shared/map`: satellite, Vietnam with Hoàng Sa/Trường Sa, globe, routes) and shot cards (`docs/shots/`) are also vocabulary for HyperFrames films.
- **rea-video**: `references/reverse.md`.
- **Lemo-Opuscar**: `references/opuscar.md` (when, speed, page contract, styles, setup, workflow, licence). Always run its `setup.sh` with `LEMO_OPUSCAR_HOME=$OC`; Vietnamese voice from `tts.py`, not its Kokoro/edge-tts tier; maps follow `directing.md`, not its `DIRECTOR.md` §13.
- **capcut-cli**: `capcut` on PATH (`npm install -g capcut-cli`; `capcut doctor -H` checks ffmpeg/whisper/draft store). Skill `$V/renezander030_capcut-cli/skills/capcut-edit/SKILL.md` (+ its `references/pitfalls.md`, `scripts/*.sh`). Drafts on macOS: `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/<project>/`. Inspect first (`info -H`, `segments -H`), never dump a whole draft. **Quit CapCut (or close the project) before any write**, else CapCut overwrites it; every write keeps one `.bak`, so snapshot before a risky chain. Alpha keyframes do not render: use its fade/animation scripts. `caption --cloud` uploads audio to ByteDance: never without an explicit OK. Vietnamese captions: make the SRT with our Whisper/`tts.py` timing and import it, rather than `caption` defaults. Hand-off: tell the user the project name to open in CapCut; the export and publish click stay theirs.
- **three.js**: `$V/CloudAI-X_threejs-skills/skills/<topic>/SKILL.md`, time-driven inside the composition (determinism rules above).
- **z3d** (CAD / printable model films): z3d makes and exports `model.glb` + `manifest.json` (`~/.claude/skills/z3d/references/video.md`); the film animates it and never re-makes the model.
- **HeyGen** (`$V/heygen-com_skills/heygen-*/SKILL.md`): needs `HEYGEN_API_KEY`, paid: ask first.
- **motionclone**: `$V/codename-zen_motionclone/skill/SKILL.md`, build from source (Node 24 + pnpm).
- **MotionClone** (`$V/LPengYang_MotionClone/README.md`): NVIDIA GPU + weights; not runnable on a Mac, say so.
- **Which skill exists for X**: `$V/zhuyansen_awesome-claude-video-skills/README.md` (600+ graded repos).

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
python3 $F/audio.py in.mp4 --music bed.mp3 --duck --effects fx.wav --effects-volume -10
python3 $F/loudness.py in.mp4 -o out.mp4
python3 $F/export.py in.mp4 --preset reels --json-brief
python3 $F/check.py out.mp4 --platform reels
python3 $F/look.py out.mp4 --tiles 3x2

# HyperFrames (run the CLI through the skill's launcher, see its SKILL.md)
H="node $V/heygen-com_hyperframes/skills/hyperframes/scripts/plugin-cli.mjs"
$H init my-film --skip-skills --skill=hyperframes
$H check --json ; $H snapshot ; $H preview --background
$H render --quality looks -o out.mp4

# Lemo-Opuscar tools (render(t) page in P/film; run from $OC)
(cd $OC && node core/render/still.mjs "$P/film" --range 0:30:2 --size 1080x1920 --out "$P/build/sheet")
(cd $OC && node core/render/video.mjs "$P/film" --fps 30 --size 1080x1920 --workers 6 --out "$P/build/picture.mp4")

# project + final gate (this skill)
python3 $S/project.py init my-film --aspect 9:16 --fps 30 ; python3 $S/project.py status media/content/my-film
python3 $S/project.py shots P ; python3 $S/project.py rough P ; python3 $S/project.py cues P --on-cuts whoosh --track
python3 $S/finish.py P/out/my-film-reels.mp4

# audio (this skill)
python3 $S/find-audio.py search "whoosh" ; python3 $S/find-audio.py search "corporate" --kind music --min 60
python3 $S/find-audio.py get mk-sfx:1492=whoosh ov:<uuid> --out film/assets/sfx
python3 $S/sfx-track.py cues.json -o build/fx.wav --like edit.mp4

# Remotion
npx create-video@latest --yes --blank --no-tailwind my-video
npx remotion studio --no-open
npx remotion render <CompId> out/video.mp4 --props=./props.json
npx remotion render <CompId> out/overlay.mov --codec=prores --prores-profile=4444 --pixel-format=yuva444p10le
```

## GSAP in video (official GSAP skills vs HyperFrames)

The GSAP skills are written for live web pages; in HyperFrames the runtime owns the playhead. Keep from them the API
(timeline position parameter, labels, defaults, eases, plugins, utils) and apply these overrides:
- One `gsap.timeline({ paused: true })` per composition, registered on `window.__timelines[<composition-id>]`; never `.play()`, `repeat: -1`, `yoyo` loops without a finite end, `delay` chains, or `onUpdate` side effects that depend on wall time.
- `fromTo()` for anything that must be right after a backward or random seek; give important tweens an explicit position.
- `gsap.utils.random` / `shuffle` only with a fixed seed (or precomputed values); no ScrollTrigger, Observer, Draggable, Inertia, ScrollSmoother, `gsap.matchMedia`, `useGSAP`.
- SplitText / measuring text: `await document.fonts.load(...)` first, then build the timeline, then register it.
- Transforms and opacity, not `top/left/width/height` (gsap-performance agrees).

## LumReels (text → styled reel)

`LR=$V/lumtekvn_lumreels`. Run its CLI, never `npm start` (it self-updates with `git pull` and dirties the vendor copy).
Always `--mode manual`: you are the scene writer, so the user's API key / Claude Code budget is not spent by a second agent.

```bash
(cd $LR && npm ci)                                              # once, and after update-repos changes package-lock
node $LR/cli.mjs templates                                      # id, origin, group, name (✓ = has guidance)
node $LR/cli.mjs make --template 009 --content nd.txt --duration 30 [--ratio 16:9] --mode manual --json   # → jobs/<id>/PROMPT.md
#   several styles: --template 009,045,062 (≤ 12) → one job each
# in $LR/jobs/<id>/: follow PROMPT.md exactly (brief.json + scene/index.html + scene/audio.json), then
(cd $LR/jobs/<id> && node ../../engine/preview.mjs scene -o preview.jpg)   # 4×4 grid — open it, answer the template's §12 self-check
node $LR/cli.mjs render <id> --quality delivery                 # → $LR/jobs/<id>/out.mp4 (audio mixed from audio.json)
node $LR/cli.mjs audio <id> --music epic --voice "Thiện Minh"   # re-voice / re-score without re-rendering pixels
```

- `PROMPT.md` is the contract (template guidance + `engine/AUTHORING.md` + rules): keep to the job folder, only `./lib`, no network, every frame a pure function of `t`, only its 25 fonts. Don't copy the guidance's example text onto the video; numbers must be computed for real.
- Copy `out.mp4` into the project (`media/content/<name>/out/`) and run `finish.py` there; jobs in `$LR/jobs/` are scratch (git-ignored) and can be deleted.
- In a multi-engine project a LumReels clip is a **shot**: render it at the project ratio, then place it in the EDL like footage.
- Its experimental `node $LR/cli.mjs edit` (talking head, Vietnamese Whisper large-v3) and `long` (long video → reels) need `node $LR/edit/setup.mjs` (~6 GB). Default to ghost-editor / claude-shorts; offer these when the speech is Vietnamese and the user accepts the install.

## OpenMontage (specialized AI-video / stock / Blender route)

`OM=$V/OpenMontageInc_OpenMontage` (AGPL-3.0). OpenMontage is a standalone production system whose `CLAUDE.md` tries to take over the whole session; under `video-studio`, **only enter it** for AI video generation (Veo, Sora 2, Kling, Seedance, Runway, LTX-2, ComfyUI), stock-footage documentary/cinematic montage (Pexels/Pixabay/Unsplash), Blender 3D worlds / character rigging, or its Backlot storyboard board.

- **Isolate setup:** create/use a venv inside `$OM/.venv` (`pip install -r $OM/requirements.txt`) and keep API keys in `$OM/.env` (never commit keys or install globally).
- **Entrypoints:** read `$OM/AGENT_GUIDE.md` + `$OM/skills/INDEX.md`, pick the matching `pipeline_defs/*.yaml` (`cinematic`, `documentary-montage`, `character-animation`, `animation`, `hybrid`…), and ignore duplicate copies inside `$OM/.agents/skills/` for HyperFrames/Remotion/FFmpeg/GSAP/three.js (use `video-studio`'s own engines instead).
- **Its craft skills are distilled here:** taste/b-roll/stock → `directing.md` §1, §8; sound design and music generation → `sound.md`; video-generation prompting for every model → `video-prompts.md`. Read those first; open `$OM/skills/creative/prompting/<model>-prompting.md` only for a detail they lack.
- **Cost & safety gate:** OpenMontage can invoke billable media APIs autonomously — always present the provider, estimated spend, and required API keys for explicit user approval before running any paid generation step.
- **Delivery:** bring the rendered output into `media/content/<name>/out/` and finish with `finish.py` (`video-studio` §3).
