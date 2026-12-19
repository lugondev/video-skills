# Reverse a reference video: how it was made, why it works, how to remake it

`RV=$V/JuneYaooo_rea-video` (Apache-2.0; skill `$RV/skills/rea-video/SKILL.md`, docs in Chinese: reply in the user's
language). rea-video cuts a video into shots and, **per shot**, decides how the picture was made (live footage, film clip,
AI video, avatar, 3D render, 2D animation, stop-motion, code/template render, screen recording, still push-in, still),
whether live footage was AI-edited (face swap, lip sync, restyle), what sits on top (captions with timing and style,
styled text, stickers, PiP), the sound (voice: human or TTS; music: library or AI, BPM, key; SFX: when and on which
event), the editing rhythm (cuts per minute, change curve, keyframes with source frame numbers), the shooting setup for
live shots (framing, camera position, lighting setup with a gear list, grade), and a remake plan. Every call has a
confidence and the report lists what it is unsure about.

Output: `report.html` / `report.md` for people, and a **VIDEO.md** package (open format, videomd.github.io) for agents,
read layer by layer so a 3-minute video costs ~2–4k tokens instead of ~190k.

## When to use it (route)

| The user wants… | Do |
|---|---|
| "Video này làm thế nào?", "có phải AI không?", "quay hay dựng bằng code?", "dùng nhạc gì, bao nhiêu BPM?" | rea-video breakdown, answer from the package |
| "Vì sao video này viral / hút view?" | breakdown + the **why** reading below |
| "Làm một cái giống vậy cho ZORVA" (restyle / remake) | breakdown → map onto our project (below) → normal stages. HyperFrames `reverse-any-video` + `style-sampling` stay for a pure *look* transfer of a code-made film |
| Recreate a web animation | `motionclone` (not this) |

Fetch the reference with `fetch.sh` for analysis only (rights rule in SKILL.md §4). **Never reuse its footage, music,
logo or text**: copy the structure, timing and technique.

## Setup (ask first: it installs a Python CLI and downloads ~216 MB of audio-separation models on the first run)

```bash
pipx install --python python3.12 "rea-video[ocr] @ git+https://github.com/JuneYaooo/rea-video"   # isolated; or: PYTHON_BIN=python3.12 bash $RV/scripts/install_skill.sh
rea-video --help
```

Optional local speech recognition (`[ocr,asr]`, SenseVoice zh/en/ja/ko/yue, ~160 MB): it does **not** cover Vietnamese.
For Vietnamese speech, transcribe with `hyperframes transcribe` / whisper (`$S/script_check.py --audio` uses the local
`whisper-cli`) and read the lines yourself.

A VLM is optional. **You can see images: you are the VLM.** Do the agent review (`rea-video review` → fill
`review_answers.json` → `apply-review`); its measured accuracy beats Gemini alone. Gemini (`GEMINI_API_KEY`) uploads the
clip to Google: only with the user's OK. Never open `.env` files or paste keys.

## Run

```bash
cd media/content/<project>/build       # or a scratch folder for a one-off question
rea-video memory
rea-video survey ref.mp4 -o rea/ref     # look at the printed images, answer into the waiting file, rerun until status done
rea-video decompose ref.mp4 -o rea/ref --lang en     # en or zh only; reply in Vietnamese yourself
rea-video review rea/ref  → fill review_answers.json (label_probs, evidence, narrative, story, cast, performance) → rea-video apply-review rea/ref --by claude
rea-video summary rea/ref/breakdown.json
```

Read in this order and stop when the question is answered: `VIDEO.md` (card + overview + map) → `video/timeline.md`
(one line per shot; keys with `~` are inferred) → the topic file (`video/rhythm.md`, `sound.md`, `packaging.md`,
`look.md`, `remake.md`, `content.md`, `cast.md`) → `video/shots/<n>.md` and its frames. Never read `breakdown.json` or
paste it. Platform downloads are re-encoded: the noise evidence is gone, so the visual review decides live vs AI.

## Why it works (the viral reading)

Fill `story` in `review_answers.json` (summary, **hook**: what the first seconds do, **highlights**: 2–4 techniques with
the second and why they work) and `narrative` per shot (role: hook / context / info / evidence / turn / conclusion /
call to action / mood). Then judge it against `references/directing.md`, and say which of these carry it:

| Lever | What to measure in the package |
|---|---|
| Hook ≤ 2 s | what moves and what is said/shown at 0–2 s (`timeline.md` first rows, `packaging.md` first text) |
| Curiosity held | is the film's question answered late? does each segment end on a pull? (`content.md` narrative line) |
| Rhythm | cuts per minute, shot lengths, change curve; cuts on beat? (`rhythm.md`, `sound.md` BPM) |
| Say it twice | styled text duplicating the key words for muted viewing (`packaging.md`) |
| One real moment | a person, hands, a product reacting, filmed (`look.md`, `cast.md`) |
| Production cost | how much is code or one camera position: cheap to repeat as a series (`made_mix` in the card) |
| Sound | voice type, SFX on events, silence at the reveal (`sound.md`) |

Separate what the package **measured** from what you **infer** about virality; views also depend on niche, timing
and the account (`directing.md` §10). Say so.

## From breakdown to our project

1. `project.py init <name>`; put the summary of the breakdown in `brief.md` (the reference, its flow, the hook, what is kept, what is swapped: product, characters, language, brand).
2. Keep the **narrative line** and replace the content with the user's own case (rea-video's own advice: keep the line, rewrite with your examples, not just swap the lead).
3. Per shot, the route rea-video gives maps to our engines:

| rea-video says | Our route |
|---|---|
| code / template render, kinetic type, UI demo, chart | HyperFrames film timed from `video/rhythm.md` (frame numbers `@N` at the same fps), keyframes per shot, colours from the report |
| screen recording | a real capture of the user's site/app (`hyperframes capture`, shotcraft captures) |
| live footage | a shooting plan from `video/look.md` (setup, framing, light, gear) for the user to film; then `project.py shots` |
| AI video / avatar | OpenMontage route or HeyGen, **paid**: estimate and ask first; the remake plan (`rea-video plan`) batches shots into the fewest generations for the chosen model |
| 3D render | three.js in HyperFrames, z3d model, or Blender |
| still push-in | `insert.py` Ken Burns / EDL image shot |

4. Sound: take BPM and mood from `video/sound.md` and find our own bed (`find-audio.py`); SFX times from the same file. Voice: our TTS (`tts.py`).
5. Captions/styled text: timing and style from `packaging/timeline.json`, words from our script.
6. Normal stages from there (storyline WAIT, preview WAIT, `finish.py`).

Paid generation (`rea-video remake-run`, capsule-cinema, ChatCut) only after `--dry-run` and the user's OK.