# Sound: mix, effects, choosing and generating music

The numbers to set and the reasons behind them. Sources: OpenMontage `skills/creative/{sound-design,music-gen-usage}.md`
(W3C, BBC, platform specs), shorts-kit SOUL §8 and promo sound rules (measured on a real channel), this repo's films.
Where they disagree, the choice and the reason are written down. Where to **find** music and SFX and their licences:
`references/audio-sources.md`. The final loudness is always set by `finish.py`, last.

## Levels

| Element | Target | Why |
|---|---|---|
| Voice (TTS or recorded) | about −17 LUFS before the mix (`tts.py` does it), peaks ≤ −6 dBFS | the reference everything else sits under |
| Music bed under speech | **18–22 dB below the voice** (W3C asks 20 dB); for dense explanations up to 22 dB | a bed that is "fine" on a laptop eats consonants on a phone. BBC habit: once it sounds right, lower it 4 dB more |
| SFX | 6 dB or more below the voice; impacts may peak higher (−9 dBFS) | an accent, never louder than a word |
| Ambient / room tone | −30…−24 dB | presence in the pauses, unnoticed |
| Final file | **−14 LUFS**, true peak ≤ −1 dBTP (TikTok/Reels/Shorts), ≤ −1.5 for YouTube long-form | platforms normalise down, not up; AAC overshoots 0.2–0.6 dB after encoding, hence the margin |

- Measure the bed on **the part that plays**, not the whole song, and set its level per track (a pad sounds quieter than a plucked track at the same LUFS). `directing.md` §8.
- In this repo: the ZORVA films put the bed at about −36 LUFS under a −17 LUFS voice (≈ 19 dB), music `data-volume` 1 on a pre-levelled `bed.wav`.
- shorts-kit masters at −13 LUFS: one channel's choice; this repo uses −14 (`project.json`).

### Measure the gap (voice track vs music track, before mixing)

```bash
L(){ ffmpeg -hide_banner -nostats -t <film seconds> -i "$1" -af "$2ebur128" -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}'; }
L film/assets/audio/voice.wav ''; L film/assets/music/bed.wav ''                       # whole band: aim 18–22 dB apart
B='bandpass=f=3000:width_type=h:w=2000,'; L film/assets/audio/voice.wav "$B"; L film/assets/music/bed.wav "$B"   # speech band
```
`width_type=h` matters: without it `w=2000` is read as a Q factor and measures a sliver, not 2–4 kHz (a wrong reading
cost a round once). zorva-5-thoi-quen: 17.7 → 19.4 dB whole band, 19.7 → 22.6 dB in the speech band after the cut below and −1.5 dB.

## EQ and dynamics: make room for the words

The ear reads speech in the **2–4 kHz** band, and phone speakers play little below 200 Hz.
- **Cut 2–4 kHz on the music bed** by about 3 dB (wide): `equalizer=f=3000:t=q:w=1:g=-3`. It clears the voice without lowering the whole bed.
- Avoid beds with bright hi-hats, busy cymbals or vocals: they sit in the same band as the voice.
- **TTS narrator polish** (opt-in, `fx: "polish"` in a profile or a line): high-pass 80 Hz, −2 dB at 500 Hz (boxiness), +2.5 dB around 3 kHz (presence), de-ess 6–8 kHz, compression 3:1 (fast attack, 20 ms release). AI voices have uneven dynamics, so compression matters more than for a person. Do not stack it on a mascot whose approved voice already has an effect (`robot-clear`, `soft`) unless the user listens and approves.
- Test on a phone speaker when the user can: if the voice disappears, cut the bed more at 2–4 kHz before raising the voice.

## Sound effects

**How many** (the two sources disagree; the film type decides):
- **Story or knowledge short** (explainer, ZORVA LAB episode): **4–6 accents** in the film, where the situation is funny or a reveal lands, anchored to a word, never over a sentence (shorts-kit, measured: a sound on every element turns it into a meme video and loses authority).
- **Promo, UI demo, kinetic type**: one sound per cut or per element entrance is allowed, never two on one cut; repeated sounds alternate two samples (shorts-kit promo S2, shotcraft).
- **Character animation, action, game short**: every contact sounds, small and pitch-varied, one frame (~0.03 s) before the contact; under narration keep contacts, drop steps and ticks under sentences (`animation.md` §8, which also has licence-free synthesised SFX and beds).

**Timing and shape** (OpenMontage):

| SFX | Use | Length | Level |
|---|---|---|---|
| whoosh / swish | scene change, slide | 400–500 ms | −18…−12 dB |
| subtle whoosh | element slides in | 200–400 ms | −20…−15 dB |
| pop / pluck | text or icon appears | < 200 ms | −15…−12 dB |
| click / tap | UI press | < 100 ms | −20…−15 dB |
| riser | build to a reveal | 1–3 s, ends on the hit | −18…−12 dB |
| impact / hit | key reveal, key number | < 300 ms | −12…−6 dB |

- Start a whoosh **10–20 ms before** the visual change; its loudest point lands on the frame of greatest change. Adjust by single frames.
- A riser starts at `hit − its length` (HyperFrames' bundled `riser` is 10 s: trim it or start it 10 s early).
- Sound phrase for the key reveal: riser → impact → sparkle; stacked whooshes sit in different frequency bands.
- Drop the music for 3–5 s at the biggest reveal: silence is the loudest effect.

## Choosing music

| Film | BPM | Feel |
|---|---|---|
| calm tutorial, trust | 60–80 | contemplative, focused |
| explainer / education (ZORVA LAB) | 80–110 | steady, light; lo-fi, ambient, light acoustic |
| upbeat promo | 110–130 | warm, approachable |
| product demo, launch | 120–140 | driving, but no drops under speech |
| cinematic | 60–90 | dynamic, orchestral or ambient, silence at the reveal |

- **Instrumental only** under any voice; dynamically **even** under speech (no crescendo or beat drop mid-sentence).
- One track per film unless the story turns; a change of music is a change of chapter.
- The profile's style may name a mood (zorva: "light workshop groove, percussion and clicks, 100–115 BPM, no vocals"): that wins.
- Longer film than track: loop on whole bars (measure BPM, crossfade 2 s, seam at a bar line) as in `directing.md` §8; write the seam time in `CREDITS.md`.

## Generating music (when no library track fits)

Tools: HyperFrames `media-use` (local MusicGen, slow on this M1; Lyria/HeyGen paid) or the ElevenLabs Music API (paid, about $0.05 per 30 s, up to 10 min, `force_instrumental`). **Paid calls only after the user OKs the tool and the cost.** Generated music has no attribution, but say in the report that it is AI-generated.

Prompt shape: `[genre/style], [BPM], [key/mood], [instruments], [energy], [purpose]`, and always the purpose words
**"background underscore for narration"** (they keep it even) and instrumental on.

```
Light lo-fi workshop groove, 105 BPM, C major, soft Rhodes, brushed snare and small percussive clicks,
steady even energy, background underscore for narration
```

| Mood | Key |
|---|---|
| happy, upbeat | C or G major |
| serious, professional | D or A minor |
| curious, mysterious | E or B minor |
| triumphant | D or B♭ major |
| reflective | F or C minor |
| neutral background | C major / A minor, no strong key |

- Generate **at the film's exact length** rather than looping; for films with clear acts, generate sections (hook 8–10 s soft and building, body steady, reveal fuller, outro fading) and crossfade them.
- Name the energy direction ("steady", "building gradually"); never "bright hi-hats" or "prominent vocals".
- Listen before placing: the user listens, you check length, loudness and that there is no vocal (transcribe it: a generated "instrumental" sometimes sings).