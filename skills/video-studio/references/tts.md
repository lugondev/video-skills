# Vietnamese voice on this computer (Qwen3-TTS Vi, VieNeu-TTS)

`S` = this skill's scripts. `tts.py` installs and runs two engines: offline, no key, cloning, Apache-2.0. VieNeu also brings 25 voices (north, central, south).

**Which engine.** The default is in `tts.py doctor`; `use qwen|vieneu` changes it, `--engine` (or `"engine"` in `voice.json`) changes one film. A film made before keeps its engine.

| | Qwen3-TTS 1.7B Vi (`beyoru`, community tuning) | VieNeu v3 Turbo |
|---|---|---|
| Whisper read back wrong, 188 words | 1.1 % | 2.7 % |
| Speed on an M1 | about 0.35x real time: 90 s of voice ≈ 5 min | 2.2x |
| Needs | Apple Silicon, 16 GB RAM (peak 8.3 GB), 5 GB disk, VieNeu installed | any computer, 0.9 GB |
| Use for | the final voice | drafts, quick tries, other computers |

Qwen has no voices of its own: it copies a clip. A built-in name gets its clip from VieNeu, a profile or clone uses its own; give the words in the clip (`tts.ref_text`, `--text`) or the copy is looser. The original Qwen3-TTS lists 10 languages without Vietnamese: use the tuned model. For an English or Chinese film use HyperFrames `media-use` or explainroo. VieNeu v4 is a paid cloud service: only when the user asks, with their key.

```bash
python3 $S/tts.py doctor || python3 $S/tts.py install     # ~0.9 GB in ~/.local/share/video-studio/tts; say so before the first install
python3 $S/tts.py install --engine qwen                   # ~5 GB more, then it is the default; say so first
python3 $S/tts.py voices [--samples DIR]                  # let the user hear them before choosing
python3 $S/tts.py say "Nhựa PLA dễ in." -o a.wav --voice "Mai Anh"
python3 $S/tts.py script P                                # a whole film, see below
```

`install` measures the machine and keeps the fastest thread count. Apple M1 16 GB: fp32 about 2.2x real time (default); `--fast` (int8) about 3.4x, slightly less clear (Whisper read back 37 wrong words of 324 against 33). It runs on the CPU: there is no CUDA here, and the model has no Metal build.

## A film with voices

`P/build/voice.json`:
```json
{"start": 0.6, "gap": 0.4, "tail": 2, "lines": [
  {"who": "lead", "text": "Bản in bong khỏi bàn rồi!"},
  {"who": "partner", "text": "Lau sạch bàn in, rồi cân lại đầu phun.", "gap": 0.6}]}
```
`tts.py script P` → `film/assets/audio/voice.wav`, `mouth-lead.js` + `mouth-partner.js` (`VS_MOUTH.lead`, `VS_MOUTH.partner`), and `build/voice.timing.json` with `at` and `dur` of every line. **Time the film from that file**: titles, captions, `mascot.json` cues and `duration`, drawings. Unchanged lines are not spoken again; `--redo 3` gives line 3 another take (each take differs a little).

- The profile holds each character's voice, also inside `partner` (another profile with the same mascot links it: `"tts": {"same_as": "zorva3d/partner"}`; see below): `"tts": {"ref": "voices/lead.wav", "fx": "robot-metal", "speed": 1.05, "read": {"Tegu": "Te Gu", "Nozzle": "Nô Dồ"}, "sample": "…"}`. `ref` is a 3–8 s clip in the profile's own folder that every line is cloned from, so the voice travels with the profile and is the same in every film. `voice` (a built-in name) is used only without a `ref`. `fx`: `robot-clear` (a robot that stays easy to understand: the default choice), `robot`, `robot-metal`, `robot-radio`, `soft` (takes the edge off a shrill voice). `pitch` moves the finished voice a little (0.91 = lower), without making a new clip. `sample` is the line for `hear`.
- **English words stay English** (user's rule, 2026-12-22): write "Quality", "Variable Layer Height", "infill" as they are, in `text` and in `read`. Never respell a common English word in Vietnamese syllables: Qwen then reads nonsense ("qua li ti"), while the original word was read back correctly by whisper. `plugins/pronounce.json` is only for abbreviations read letter by letter and special names (PLA → "pê lờ a", PETG → "pét di", ZORVA).
- **Choppy voice** → write paragraphs of 5–10 s with joining words instead of many short lines, and set `"split": false` in `voice.json`. The 15 short lines of zorva-lop-thich-ung sounded jerky to the user; 7 paragraphs were accepted. Then transcribe line by line: one take had silently dropped half a sentence.
- The caption keeps `text`; `"read"` on a line is what is spoken. Letters like PLA, PETG, TPU are misread as one syllable, so `plugins/pronounce.json` spells them. Single digits and units usually read fine, but **Qwen garbled number ranges** ("45 đến 50 độ" came out as noise, 2026-12-16): write numbers in words in `read` ("bốn mươi lăm đến năm mươi độ"), and check every line with a number in the `script_check.py --audio` transcript.
- Short sentences with punctuation sound best; with Qwen keep a line under about 12 s. `[cười]` `[thở dài]` `[hắng giọng]` work with VieNeu only, sparingly.
- A fixed length (a 90 s script): speak once at `speed` 1, then set `speed` = speech / room. Up to about 1.25 stays clear; beyond that shorten the text.
- You cannot hear: check with a transcript (`hyperframes transcribe`), say that the sound was not listened to, and give the user the file.

## A character's voice

```bash
python3 $S/tts.py design my-profile --from "Hải Đăng" --pitch 1.42            # cartoon: smaller throat, higher voice
python3 $S/tts.py design my-profile --who partner --from "Minh Đức" --pitch 1.12 --fx robot-clear
python3 $S/tts.py design my-profile --ref clip.wav                             # or a real recording
python3 $S/tts.py hear my-profile -o DIR                                       # each one introduces itself + both together
```
Pitch 1.3–1.55 = small and lively, 0.85–0.95 = big and calm; keep two characters clearly apart (Tegu about 220 Hz, Nozzle about 195 Hz plus the robot effect; at 160 Hz the user found it muffled). `--text` sets the mood of the clip, and that mood stays in the voice. A copied profile brings its voices along: design new ones for a new character. Always give the user the `hear` files before filming.

## Cloning

`tts.py clone "Giọng shop" ref.wav` (3–8 s, one person, quiet room), then use that name as a voice. Only the user's own voice or one they have permission for; ask when it is not clear. Never a public figure. Clones stay in `~/.local/share/video-studio/tts/voices` and survive `uninstall`.

A film spoken by a clone (2026-12-26): **one clone for the whole film**. Mixing clones made for different moods jumped 6 semitones between lines and the user heard it as uneven. Lines are now pulled to the pitch of the clone's own clip (`clone_f0`); before, they had no target. Lines more than about 1.5 st off: `--redo N,M --takes 10` (spread 5.0 -> 2.2 st).

### A tuned voice (2026-12-27): the closest and most natural clone so far

`voices/NAME.npz` (`speaker_emb` + `codes`) with `voices/NAME.json` (`{"takes": 8, "rate": 4.2}`; rate = the person's own syllables a second, pauses included). Use NAME like any voice; the film then runs on VieNeu by itself and Qwen is refused. The worker speaks each line `takes` times and keeps the best (right words, likeness, pace, no drawn-out last syllable), then the line is sped up to `rate` if needed. About 3x the length of the voice on an M3 Max, plus whisper.

- Why: one person's clone was heard as flat with Qwen (likeness 0.92-0.94, real against real 0.995) and choppy with a plain VieNeu clone. Tuned: 0.985, accepted by ear.
- The recording decides. Read-aloud sentences (3.1-3.3 syllables/s) gave a halting voice; **a story told freely** (4.1) fixed it. Ask for about 1 min, told not read, slips allowed. Average `speaker_emb` over 5-6 clean cuts, take `codes` from one fluent 5-8 s cut, no denoise (denoise dropped likeness to 0.89).
- Write whole paragraphs (one line = one breath of story, under about 12 s), not one sentence per line. A "words differ" WARN is often only a number or PLA/PETG written differently by whisper: read the transcript before `--redo`.
- Joins (2026-12-27): the voice carries its room noise (about -38 dB), so silence between lines was heard as a hitch, and some takes end with a stray burst after the last word. `tidy` cuts the burst and `room_tone` fills the gaps, by themselves, when every line of the film uses a tuned voice.
- First words (2026-12-27): heard as distorted. Two changes: a tuned voice is never limited (peak 0.8, so about -20 LUFS; `finish.py` sets the film's loudness; do not run loudnorm on a listening file), and every line is spoken after a lead-in sentence (`LEAD`, cut off again; `"lead": ""` in voice.json or NAME.json turns it off).
- Breath (2026-12-27): heard as running out of breath. Measured: the second half of a paragraph faded 7-9 dB (the person's own recording: about 2) and one phrase ran 3.6 s without a pause (own: about 1, longest 2.3). Now takes are scored with `vm.breathless`, `steady` lifts the weak stretches by up to 5 dB, and `read` gets a comma wherever a phrase would run over about 2 s.
- Tongue-tied (2026-12-27): `rate` counts pauses, so adding breathing places squeezed the words to 5.8-6.3 syllables a second inside the phrases (the person: 4.8-5.3). Set `"art": 4.9` in NAME.json (syllables a second without pauses): takes are chosen near it, the stretch stays within 0.88-1.06, and takes are also scored on how clearly whisper hears the words.
- Likeness scores do not measure feeling: the user listens before a film is built.

## One character, one voice (from line to line and from film to film)

Each line is a separate generation. Two traps, both measured on 2026-12-16/17:
- A character clip that was **pitch-designed** (`design --pitch 1.55`) is not something Qwen can copy: it drifts back toward the natural voice, differently on each line (Tegu came out closer to Nozzle's clip than to its own; Nozzle's lines spread 127–211 Hz).
- Moving pitch **line by line** to even it out is worse: `asetrate` moves the timbre with the pitch, so each line becomes a slightly different person. Never do it.

The fix, once per profile: **`tts.py calibrate PROFILE`** (Qwen, ~5 min). For each character it speaks 5 sentences cloned from the clip (`ref`) and from the natural voice the clip was designed from (`base`, made from the profile's `voice` and `ref_text`), moves all of them by ONE factor so they land on the pitch of the clip as heard (`ref` × `pitch` + `fx`), and measures likeness to that clip and between lines with the model's own speaker encoder. It writes `clone`, `base`, `shift` (the one factor) and `f0` into the profile. zorva3d: Tegu clones `base` ×1.397 (the design recipe 1.55 × 0.91 = 1.41, confirmed), Nozzle clones `ref` ×1.214.

Then in every film:
- every line of a character gets the same `shift` and the same `fx`: identical timbre treatment;
- Qwen samples calmer (temperature 0.7, top-p 0.95) with a fixed seed per voice (same script → same voice), and keeps the best of `--takes` (default 2) by likeness to the clip and closeness to `f0`; a line still flagged (pitch > 3 st off the character, likeness low) gets `--redo N --takes 4`;
- speed = profile speed × `"pace"` (voice.json); lines keep their own pace (they are no longer evened out, see below); a line's own `"speed"` leaves the profile (WARN);
- every line gets the same active speech level, then one gain for the track (−17 LUFS).

After changing a clip, the model or the `pitch`/`fx` of a character: calibrate again. The calibration stores the fingerprint of the clips (`calibrated.files`): with another clip, `tts.py script` and `studio.py check` stop and say "calibrate again" instead of quietly using a wrong factor.

### The same voice everywhere (2026-12-19)

What made one mascot sound different, and what now prevents it:
- **Copies of a voice drift.** tegu-maker and nozzle-lab held their own copies of Tegu's and Nozzle's clips and calibration. Now a voice lives in ONE profile; the others say `"tts": {"same_as": "zorva3d"}` / `"zorva3d/partner"` (only `read` and `sample` stay local). `studio.py new profile --from X` links instead of copying. `mascot.json` `"voice"` (`tegu` → `zorva3d/lead`, `nozzle` → `zorva3d/partner`) is used when a mascot plays without its profile's voice (`--mascot nozzle` on zorva3d, `--profile none --mascot tegu`): it used to fall back to a built-in voice. `studio.py check` fails when one mascot speaks with two voices.
- **Another engine = another person.** A film's engine: `--engine` > `voice.json` > the film's last run > the engine the characters were calibrated on > the default. With VieNeu (drafts) a calibrated character speaks with its built-in `voice` × `f0` / pitch of `base`: the right pitch, not the same timbre (WARN).
- **Pitch is judged against the character, not the film.** The table shows semitones off the profile's `f0`, so films do not drift from each other; takes are chosen with a stronger pull to `f0` (worker `PITCH_WEIGHT` 0.03).
- **Drifting lines are retaken by themselves.** A line spoken in this run that is > 2 st off `f0` or sounds less like the character than its other lines is spoken 4 more times with another seed; the closer take wins (`--no-fix` turns it off). Lines from earlier runs are never touched.
- **Short exclamations** (< 4 syllables: "Chính xác!", "Đúng rồi!") come out 4–6 st higher whatever the punctuation, case or a lead-in sentence (measured): that is prosody, the voice is the same (same clip, same factor). They are not flagged or retaken.
- `voice.timing.json` `"voices"` records, per character, the owner, clip, factor, fx and engine; a later run says what changed.
- `tts.py refcheck PROFILE` transcribes each clip with whisper and compares it with `ref_text` (Qwen copies worse when they differ). One word apart is often whisper mishearing a tone: listen.
- A line's own `"voice"` in voice.json leaves the character (WARN). `hear` uses the same settings, so what is approved there is what films get. Film zorva-5-thoi-quen after the fix, measured independently: likeness to the profile clip Tegu 0.955 / Nozzle 0.951, line to line 0.975 / 0.980.

## Smooth and alive, not rushed or flat (2026-12-19)

The user heard words running together ("díu từ") and flat reads. Measured on zorva-top-z (23 lines, whisper medium, pitch tracking):
- **Sentences ran into each other.** In one generation Qwen leaves ~0.2 s between sentences. Now each sentence is spoken alone and joined with a set pause (. 0.34 s, ? 0.4, ! 0.38, … 0.5); sentences under 4 syllables stay with the next one ("Đúng. Nhưng…"). Sentence pauses 0.23 → 0.36 s. New films do this by default; a film voiced before keeps its approved takes unless `"split": true` in voice.json.
- **Lines were squeezed.** Evening every line toward the character's median rate sped lines with pauses inside by up to 12 %. Removed: only flagged when 25 % off.
- **ffmpeg atempo after the pitch factor bent tones** ("Hở"→"Hờ", "nhựa"→"nhợ", "Rẻ"→"Dẻ"). The time-stretch is now Rubber Band R3 (`brew install rubberband`, falls back to atempo). Same raw takes: word errors 10.2 % → 8.8 %.
- **Too fast.** Above 5.3 syllables/s a character sounds rushed: WARN. Tegu = profile speed 1.05 × pace 1.07 ≈ 5.5. Lower `pace` or cut words rather than speed up.
- **Flat takes.** Takes of one line differ ~0.005 in likeness but 4–6 st in pitch movement, and choosing on likeness alone sometimes kept the flattest. The choice now also rewards movement (0.002 per st, up to 16), and a line of 6+ syllables moving under 8 st ("reads flat", column `moves`) is retaken with 4 takes like a drifting line.
- Temperature is not the lever: 0.9 instead of 0.7 gave no more movement and more wrong words. The Vietnamese Qwen model is a "base" model: no emotion instruction. Expression comes from the clip it copies, punctuation (! ? …, short sentences) and the choice of takes: write the feeling into the text.
- Re-running `tts.py script` on an older film re-finishes its lines with these settings (same takes), so line lengths move a little: rebuild the timing from voice.timing.json.
