# Vietnamese voice on this computer (VieNeu-TTS v3 Turbo)

`S` = this skill's scripts. `tts.py` installs and runs it: offline, no key, 48 kHz, 25 voices (north, central, south), cloning. Code and model are Apache-2.0.

**Which engine.** VieNeu for Vietnamese, also with English words inside. **Qwen3-TTS does not speak Vietnamese** (10 languages: zh en ja ko de fr ru pt es it), so it is not installed; for an English or Chinese film use HyperFrames `media-use` or explainroo. VieNeu v4 is a paid cloud service: only when the user asks, with their key.

```bash
python3 $S/tts.py doctor || python3 $S/tts.py install     # ~0.9 GB in ~/.local/share/video-studio/tts; say so before the first install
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

- The profile holds each character's voice, also inside `partner`: `"tts": {"ref": "voices/lead.wav", "fx": "robot-metal", "speed": 1.05, "read": {"Tegu": "Te Gu", "Nozzle": "Nô Dồ"}, "sample": "…"}`. `ref` is a 3–8 s clip in the profile's own folder that every line is cloned from, so the voice travels with the profile and is the same in every film. `voice` (a built-in name) is used only without a `ref`. `fx`: `robot-clear` (a robot that stays easy to understand: the default choice), `robot`, `robot-metal`, `robot-radio`, `soft` (takes the edge off a shrill voice). `pitch` moves the finished voice a little (0.91 = lower), without making a new clip. `sample` is the line for `hear`.
- The caption keeps `text`; `"read"` on a line is what is spoken. Letters like PLA, PETG, TPU are misread as one syllable, so `plugins/pronounce.json` spells them; add a word there when one sounds wrong. Digits and units are read correctly.
- Short sentences with punctuation sound best. `[cười]` `[thở dài]` `[hắng giọng]` work, sparingly.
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
