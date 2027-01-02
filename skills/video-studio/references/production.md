# Production: combining engines into one best final video

The quality of a combined job is lost at the **handoffs** between engines (wrong size or fps, drifting timing,
audio fixed after export, credits forgotten), not inside any single engine. So every multi-engine job runs as
**one project with one contract**, through fixed stages with gates.

`P` = the project folder (`media/content/<name>`), `S` = this skill's scripts, `F` = ffmpeg-skill scripts,
`H` = `$V/heygen-com_hyperframes/skills`.

## The contract (made once, read by every stage)

```bash
python3 $S/project.py init <name> --aspect 9:16 --fps 30 [--platform reels]   # → P/project.json, brief.md, build/edl.json
python3 $S/project.py status P                                                # what is done, what is next
```

| File | Owner | Read by |
|---|---|---|
| `project.json`: width, height, fps, platform, LUFS, source dir | `init` (change only with the user) | every stage, `finish.py` |
| `project.json` → `profile`, `mascot`, `style`; `build/mascot.json` (cues) → `film/assets/plugins/` | `studio.py apply` (see `plugins.md`) | the film: character, colours, fonts, entrance ease, reaction sounds |
| `brief.md`: goal, hook, message, tone, brand, music mood, approvals | you + the user | storyline, look, music choice |
| `build/edl.json`: ordered shots `{id, src, in, dur, crop_x/y, zoom, note, sfx}` | the edit stage | `project.py shots/rough/cues`, the HyperFrames/Remotion film |
| `build/tx/`: transcript + word timings | transcription | EDL picks, captions, overlay timing |
| `film/assets/{shots,music,sfx,audio,photos}` + `CREDITS.md` | shots / find-audio / TTS | the film, the mix, `finish.py` |
| `out/<name>-<platform>.mp4`, `-report.md`, `-sheet.png` | render + `finish.py` | the user |

Timeline truth = the EDL. Shot *n* starts at the sum of the previous `dur`s. Overlays, captions and SFX are timed
from it (or from transcript words), **never by eye**.

## Stages and gates

| # | Stage | Do | Gate before the next stage |
|---|---|---|---|
| 1 | **Brief** | Fill `brief.md` from the request with the decisions of `directing.md` §1 (one sentence, flow, design read, visual language per claim, deliverables; promo gates §7). A reference video → `reverse.md` first. Ask only what changes the result | User agrees with the brief (one short message) |
| 1b | **Script** (voiced films) | Written by Codex through `codex_script.py` (`codex-script.md`), with the brief and the storyboard as intent; Claude reviews it. Facts first (`build/facts.json`, `directing.md` §4), then `build/voice.json` written for the ear (§3); `script_check.py P` | **WAIT**: the user approves script + facts; then `tts.py script P` and `script_check.py P --audio` (no loops) |
| 2 | **Sources** | `fetch.sh` / user files → the source dir; `probe.py` every file (fps, VFR, HDR, rotation, audio) | Every file probes; VFR/HDR noted |
| 3 | **Transcript** | `caption.py --transcribe` or `hyperframes transcribe` → `build/tx/` | Words have timings; the language is right |
| 4 | **Storyline → EDL / storyboard** | Generated films: take Codex's `storyboard.json` and time each `anchor` from `voice.timing.json`. Hook ≤ 2 s; one idea per shot; cut on words, not mid-word; shot length fits the platform (reels 0.8–3 s, YouTube longer); shot size and angle per row, no three alike, reading holds declared (`directing.md` §5). Write `edl.json` (footage) or `build/storyboard.json` (generated) with a `note` per shot | **WAIT**: the user approves the EDL/storyline (show notes + durations) |
| 5 | **Shots** | `project.py shots P`: frame-accurate cut + fit to the project size and fps, cached per shot, then colour match | Every shot `ok`, no `WARN length`; `color_match.py P --sheet` viewed |
| 6 | **Generate** | HyperFrames film in `P/film` laying `assets/shots/<id>.mp4` back to back + titles, captions and overlays from the registry/iart skills. Remotion if asked. ffmpeg-only route: `project.py rough P` | `hyperframes check --json` clean; `snapshot` frames viewed |
| 7 | **Sound** | Music bed + SFX: `find-audio.py` → `film/assets/{music,sfx}`; `sfx` in EDL shots or `project.py cues P --on-cuts whoosh`; in HyperFrames paste `cues --html` clips, else `cues --track` + `audio.py --music --duck --effects build/fx.wav` | Voice always on top; music ducked; no SFX on every single cut |
| 8 | **Preview** | `hyperframes preview --background` or `look.py` sheets of the rough | **WAIT**: the user approves the preview |
| 9 | **Render + export** | Render at the project size/fps → `export.py --preset <platform>` → `out/` | — |
| 10 | **Finish** | `python3 $S/finish.py P/out/<file>.mp4` (format, loudness fixed if off, platform + content checks, sheet, credits, report) | Exit 0; **open the sheet and look**; then report |
| 11 | **Hand-off** | Cover as its own composition (render a still), `caption.txt`, `pinned-comment.txt` (`directing.md` §9); `handoff.py P [--draft]` | Exit 0; open the 200 px cover test; the user posts |

Small jobs skip stages, but never 1b's and 4's WAIT for anything longer than about 20 s, and never 10.

## Handoff specs (where quality is usually lost)

- **Size/fps:** everything is made at `project.json` size and fps, CFR. Never upscale in the last step. `finish.py` fails on a mismatch.
- **Cuts:** `cut.py --accurate` (`project.py shots` does this). A stream-copy cut snaps to keyframes and the timeline drifts (seen: +0.13 s per shot).
- **Footage into HyperFrames:** H.264 yuv420p shots from `project.py shots`. Phone HDR (HLG/PQ, 10-bit BT.2020) is tone-mapped to SDR BT.709 there (`color.py --to-sdr`): one HDR shot left in makes HyperFrames render HDR HEVC Main10, wrong for social. Use `data-has-audio="true"` only when the shot's own sound is wanted. One owner per audio source: VO track, music track, SFX tracks.
- **Overlays rendered separately:** ProRes 4444 / WebM VP9 with alpha at the exact size/fps; composite with `overlay.py`.
- **Audio:** 48 kHz. Levels: VO about −16 LUFS before mix; music −18…−22 dB under VO with `--duck` (HyperFrames `data-volume` ≈ 0.12–0.18); SFX `--effects-volume -10` dB (`data-volume` ≈ 0.3). **Loudness is finished last**, on the final file (`finish.py`), not by hand after export.
- **Captions:** words from the transcript, never rewritten. Keep them inside the platform's safe zone (`look.py --safe reels`). Max about 2 lines, about 32 characters per line on 9:16.
- **Colour match (user's standing rule, 2026-12-26: always, without being asked):** `project.py shots` ends with `color_match.py P`: every footage shot gets the same white balance and close brightness, capped so dark scenes stay dark and white walls stay white. A project with its own shot script calls `color_match.py P` after it and before joining. Then `--sheet` and **look at `out/color-sheet.jpg`**: skin alive, whites white, the product's own colours unchanged. EDL keys: `"wb": false` (a scene that is one colour: wood, neon, sunset), `"grade": false`, `"wb_shift": [a, b]`. `handoff.py` fails when a shot was not matched.
- **Colour look:** one look for the whole film, after the match (`hyperframes media-treatment` or ffmpeg-skill `color.py`), applied to shots, not per overlay.

## Quality bar (check before showing the user)

- Hook lands in the first 2 s: a moving picture plus the first words or title.
- No shot longer than its information needs; no jump in the middle of a word; no black or frozen frames (`check --content`).
- Text readable on a phone: at least 48 px on 1080-wide, contrast scrim behind it, nothing under the platform UI.
- Music fits the brief's mood, starts with the film, ends on a fade or a musical end; no SFX fighting the voice.
- Every licence in `CREDITS.md`; CC BY lines go in the report and the description.
- `finish.py` PASS (WARNs explained), and you looked at the sheet.

## Craft and review

Story, motion, picture, sound and hand-off rules: `directing.md` (one place; read it by stage). Before delivering a film
longer than ~20 s, run an **independent review** in a clean-context subagent against `directing.md` §11 +
`$SC/references/final-review.md` (inputs: the render, key frames, brief, EDL/storyboard, cards used); fix what it finds
with frame-number evidence, then `finish.py`.

## Lessons from earlier projects (h3c-unbox, sinhnhat)

- Each project re-wrote its own `make_shots.py` and `gen_film.py` → use `project.py` and keep only the film-specific generator (`build/gen_film.py` reading `edl.json`).
- Loudness was normalised after export into a separate `_loudnorm.mp4` → `finish.py` does it once, on the final file, and keeps the input.
- A `check.json` was written empty when the CLI wrote its report elsewhere → read the report path the CLI prints (`.hyperframes/artifacts/checks/*.json`).
