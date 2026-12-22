# Ready-made pipelines

`V` = vendor dir, `S` = this skill's scripts, `F` = `$V/kajisho5_ffmpeg-skill/scripts`, `H` = `$V/heygen-com_hyperframes/skills`. Each step names its
owner; read that owner's SKILL.md before the step. Multi-engine pipelines (C, E, F, G, I, J, M, N) run inside a project
(`project.py init`, stages and gates in `production.md`). Every pipeline ends with `finish.py` (SKILL.md §4).

## A. YouTube link → 3–5 Shorts with animated captions
1. `bash $S/fetch.sh URL work/src --max 1080` (rights check first).
2. claude-shorts owns the rest: transcribe → Claude scores segments → user picks → snap cuts → Remotion captions → export
   (`$V/AgriciDaniel_claude-shorts/SKILL.md`, `SHORTS_ROOT=$V/AgriciDaniel_claude-shorts`; first run `setup.sh` for the whisper venv — ask before installing).
3. `python3 $F/check.py clip_N.mp4 --platform shorts` for each.

Lighter alternative (no venv): `scenes.py --highlights` + `cut.py --segments` + `fit.py --aspect 9:16` + `caption.py --transcribe --animate pop` + `export.py --preset shorts`.

## B. Phone talking-head take → finished Reel
ghost-editor end to end (`$V/kurbaitaev_ghost-editor/SKILL.md`): prep → transcribe → face track → takes → beats →
build → approval sheet (WAIT) → preview (WAIT) → render → qa. Run its `doctor.sh` + `library_restore.py` once.
Simple version without the full pipeline: `silence.py --speech-aware` → `fit.py --aspect 9:16` → `caption.py --transcribe --karaoke` → `audio.py --voice` → `export.py --preset reels`.

## C. Product launch / promo film (15–45 s) with real UI
1. HyperFrames: `capture <url> --json` for real screens/brand; `references/types/launch.md`; `story.md` → 3 storylines → user picks → `SPEC.md`.
2. Search registry before hand-writing effects (`hyperframes-registry`). 3D product moment → three.js skills.
3. `check --json` → `snapshot --review` → `preview --background` (link to user) → render on approval.
4. Optional, every platform: `for p in youtube reels tiktok shorts; do python3 $F/export.py out.mp4 --preset $p -o out/final_$p.mp4; done`.

## D. Data / chart video from a CSV
iart `chart-animation` or `animated-infographic` (`$V/iart-ai_data-animation-skills/skills/…`) **or** HyperFrames `references/types/data.md`;
many variants from rows → Remotion `--props` per row or `hyperframes render --batch rows.json`.

## K. Footage montage with titles, music and SFX (unboxing, event, birthday, travel recap): the h3c-unbox / sinhnhat pattern
1. `project.py init <name>` → sources into `media/sources/<name>` → `probe.py` each → transcribe the VO or the talking parts.
2. Write `build/edl.json` (hook first, one idea per shot, `note` + `sfx` per shot) → **user approves**.
3. `project.py shots` → HyperFrames film: `build/gen_film.py` reads `edl.json` and lays `assets/shots/<id>.mp4` back to back,
   plus text cards timed to transcript words, registry transitions, VO and music `<audio>` clips, and `project.py cues --html` SFX.
4. `hyperframes check` → `snapshot` → `preview` → **user approves** → render → `export.py --preset reels` → `finish.py`.

## E. Motion-graphics overlay on existing footage (title, lower third, callouts)
1. `probe.py base.mp4` → width, height, fps, duration.
2. Generate the overlay at exactly that size/fps with alpha: HyperFrames composition, Remotion `--codec=prores --prores-profile=4444`, or iart `lower-thirds`.
3. `overlay.py base.mp4 --video overlay.mov --position center` (alpha kept) → `look.py --tiles 3x2`.
Alternative in one render: put `base.mp4` as a `<video>` clip in the HyperFrames timeline (`data-has-audio="true"`).

## F. "Make one like this video" (restyle a viral/reference video)
1. Fetch the reference for analysis only (`fetch.sh`); never reuse its footage/music/logo.
2. rea-video breakdown (`references/reverse.md`): per shot filmed / AI / code, rhythm with frame numbers, packaging, sound (BPM, SFX on events), narrative line. You do the agent visual review.
3. Brief from it: keep the narrative line and the rhythm, swap the content for the user's own case; map each shot to our route (`reverse.md` §From breakdown) → normal stages.
4. Pure *look* of a code-made film → HyperFrames `reverse-any-video` + `style-sampling`. Web UI motion instead of a video → `motionclone capture/spec/verify`.

## L. "Why did this video go viral?" (analysis only, no film)
1. `fetch.sh` the video (rights: analysis only). rea-video `survey` → `decompose` → agent review with `story` (hook, highlights) and `narrative` per shot → `apply-review`.
2. Answer from `VIDEO.md` + `timeline.md` + `rhythm.md` + `sound.md` using the lever table in `reverse.md` §Why it works: what was measured vs what you infer; views also depend on niche and account.
3. Offer the remake route (pipeline F) only if the user wants one.

## M. Narrated series episode (ZORVA LAB / Khóa 1001 style: mascots or narrator, explainer + CTA)
1. `project.py init` → brief per `directing.md` §1: one sentence, flow (H explain-it, K argument, D side by side…), hook as a question, the payoff that adds something, a fixed CTA line for the series.
2. `build/facts.json` (temperatures, settings, prices with their date; brand claims only when the user confirmed them) → `build/voice.json` written for the ear → `script_check.py P [--register talk]` → **user approves** the script.
3. `tts.py script P` → `script_check.py P --audio` (loops, transcript) → storyboard from `voice.timing.json` (sizes, anchors, holds) → **user approves**.
4. Film (HyperFrames + profile plugins + reusable scenes) → SFX ≤ 5, bed measured on the played segment → preview **WAIT** → render → `finish.py` → cover still + `caption.txt` + `pinned-comment.txt` → `handoff.py P`.

## G. 3D intro / logo sting
three.js skills (fundamentals, materials, lighting, postprocessing, animation) inside a HyperFrames composition
(`references/types/3d.md`, `references/runtimes.md`), time-driven; or iart `logo-animation` / `webgl-animation-skills`.
Add sound: `find-audio.py search "riser" / "impact" / "logo sting"` (pipeline J), HyperFrames `$H/hyperframes/references/sound.md`, or iart `soundtrack`.

## H. Podcast / audio → video
`render.py --template audiogram ep.m4a --image cover.png` (ffmpeg-skill), or iart `audiogram` for a designed one;
clips for social → pipeline A.

## I. Explainer with voiceover
Script per `directing.md` §2–4 (facts first, `script_check.py`) → TTS (`hyperframes tts`, or the user's own recording) → `transcribe` for word timings → HyperFrames
`references/types/explainer.md` (or iart `explainer-video` / `whiteboard-animation` / `isometric-animation`) → captions → music bed + SFX (pipeline J) → render → check.

## J. Music bed + sound effects on an edit
1. Plan cues from the edit, not by guess: cut points (`scenes.py`, or the HyperFrames/Remotion timeline), title
   in-times, the climax. Map: cut/zoom → whoosh, text in → pop/click, reveal → impact, build-up → riser (start it at `hit − riser length`), success → chime.
2. `python3 $S/find-audio.py search "<concrete word>"` per effect, plus `--kind music` for the bed (mood + length ≥ video), then
   `find-audio.py get <ID>=<name> … --out <project>/film/assets/{sfx,music}`. Licences + credits land in `CREDITS.md`.
3. `python3 $S/sfx-track.py cues.json -o build/fx.wav --like edit.mp4` (one track, every cue at its second, per-cue gain).
4. `python3 $F/audio.py edit.mp4 --music assets/music/bed.mp3 --duck --music-volume -18 --music-fade-out 2 --effects build/fx.wav --effects-volume -10 -o build/mixed.mp4`
   (`--music-loop` when the bed is shorter than the video).
5. `python3 $F/loudness.py build/mixed.mp4 -o build/final.mp4` (−14 LUFS for social) → `export.py --preset <platform>` → `check.py`.
   Inside a HyperFrames film, place the same files as `<audio>` clips instead (`$H/media-use/references/mixing.md`); ghost-editor reels mix their own SFX.

## N. Hand-drawn animated short (storybook, brush + watercolour, mascot adventure, game-style short)
1. `project.py init` → brief → `studio.py resolve/apply` (the style's `draw` block is the style bible) → beat sheet with end
   states, camera, exposure, sound cue per row (`animation.md` §1–2) → **user approves**.
2. Build: claude-animation (`animation.md` §9: copy the template, project W/H/fps) or a HyperFrames canvas composition
   using the §7 helpers. Rigs: test sheet before the film.
3. `sheet` at every end state → detail pass → `strip` around contacts → `verify` → render → **user approves the preview**.
4. Sound: `cues.json` from the beat sheet (contact − 0.03 s) → `$CA/scripts/sound.mjs` (+ `music.mjs` / `ambient.mjs` bed,
   or a `find-audio.py` bed) → `finish.py`.

## O. "Thế là bạn…" episode (phát minh, tự làm, sửa lỗi, tạo model, quy trình)
1. Pick the variant and subject with `formats/the-la-ban.md` §1 and §5; draft the chain as a bare list of problem → fix before any wording; mark the reversal.
2. Pipeline M from step 1: brief with flow "Chain of fixes" and the variant, `facts.json` for every number, `voice.json` per the format §6 → `script_check.py P --register talk` + the format's §8 checklist → **user approves**.
3. Storyboard one shot per loop (problem frame → fix builds in), the result visibly growing or healing; sidekick = the profile's mascot (Tegu for ZORVA) → film, SFX, finish as in M.
