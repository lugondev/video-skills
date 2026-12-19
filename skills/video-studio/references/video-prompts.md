# Prompts for AI video generation (Seedance, Veo, Sora, Kling, Runway, LTX, Hunyuan, Grok, Wan)

Distilled from OpenMontage `skills/creative/video-gen-prompting.md` and `prompting/*.md` (official guides of each model,
plus the CMU/Harvard "precise video language" findings). Generation runs through OpenMontage (`references/engines.md`
§OpenMontage), HeyGen, or a tool the user names. **Every call is paid: show the model, the number of clips, the length
and the estimated cost, and wait for an OK.** A remake from a reference: rea-video's `plan` batches shots per model and
`plan --rewrite-prompts` writes the first drafts (`references/reverse.md`); check them against this page.

## Before writing a prompt

- **Is AI video the right tool?** The user's real product, printer, shop and website are filmed or captured, never generated. UI, text, charts and mechanisms are code (HyperFrames). AI video is for what cannot be filmed or drawn: a mood shot, an impossible camera, a world. `directing.md` §8.
- **No readable text, logos or Vietnamese words inside a generated clip**: no model renders them reliably. Leave the space; set text as an overlay in the film. With Veo add a negative: "no subtitles, no captions, no text overlays".
- **Vietnamese speech**: by default the voice comes from `tts.py` (profile voices, consistent from film to film), not from the model's native audio. Use a model's lip-sync from quoted Vietnamese lines only after one test line proves it is intelligible (transcribe it with `script_check.py --audio`).
- **One reference image per character or product**, reused in every generation (`image-prompts.md`); write the first frames with the observer method there.

## The five slots (fill all five: the highest-leverage habit)

Vision models describe subject and scene well and fail on motion, space and camera; so do prompts. Always fill:

```
Subject   type + 3–6 visual attributes that tell it apart (the same words in every shot)
Motion    actions in time order; who touches what; what the group does
Scene     setting, time of day, weather, point of view; overlays are NOT part of the scene (list them apart, or not at all)
Spatial   shot size, where in frame, foreground / midground / background, camera height; and how these change
Camera    speed (real time, slow-mo…) → lens → height → angle → focus → steadiness → movement
```

Order: events in **time order**; otherwise people before objects, the largest or most central first.
Test: could someone who never saw the idea picture subject, place, motion and camera from the text alone? If not, the model will not render it either.

## Camera words are exact

| Family | Words | Not the same as |
|---|---|---|
| translation (the camera travels) | dolly in/out, truck left/right, pedestal up/down | **dolly ≠ zoom**, **truck ≠ pan** |
| rotation (turns in place) | pan, tilt, roll | |
| lens only (nothing moves) | zoom, rack focus (snap), pull focus (slow), focus tracking | |
| signature | arc/orbit, crane, tracking/follow, handheld, whip pan, dolly zoom (only at a revelation) | |
| still | **static = no move, no zoom, no focus change at all**; locked-off; micro-shake | write "static" only if all three hold |

- Height (aerial, eye level, hip, ground…) and angle (bird's-eye = strictly top-down; high, level, low, worm's-eye, Dutch fixed or rolling) are separate words.
- Describe what the move **reveals**: "pans left to reveal the workbench with three spools" (LTX and others land it better).
- When focus changes, name where it starts and where it ends.
- Subjects entering or leaving: say "revealed by camera move" or "by subject move", "disappears", "focus switches to…".
- Shot sizes and what they make the viewer feel: `directing.md` §5.

## Write causes, not adjectives

"Cinematic", "epic", "moody", "beautiful", "sad" constrain no pixel. Write the visual cause:
- sad → "shoulders slumped, staring at the empty chair, tears on the cheek";
- epic → "low angle, 24 mm wide, sun directly behind the subject, flare on the rim";
- moody → "low-key side light, crushed shadows, cold blue-grey palette, 6 s hold".
Name 3–5 palette colours ("amber, cream, walnut") rather than "warm tones". One lighting setup per shot: conflicting light ("bright noon" + "neon night") makes the model drop one.

## Identity across shots and clips

Pronouns and "the same character" do not carry identity. **Repeat the same 3–6 attributes verbatim in every shot block and every clip** ("ZORVA spool: matte orange PLA, black hub with three holes, ZORVA-orange label without text"). Keep the same style/lighting/grade sentence in every clip of a film. Lock the **seed** once a composition reads, and vary from it.

## Length and shape per model

| Model | Prompt length | Shape and strengths | Watch out |
|---|---|---|---|
| **Seedance 2.0** (OpenMontage's premium default) | 200–400 words hero, 80–150 inserts | 8 parts: shot, camera, subject, action beats (one per sentence, or `Shot 1 (…) / Shot 2 (…)`), setting, lighting, style/grade, audio. Multi-shot in one call, native synced audio, lip-sync from `Name says: "…"` (≤ 6 words per line on fast cuts), reference-to-video (up to 9 images + 3 videos + 3 audio, named "Reference 1: …") | `fast` variant misses slow-mo, multi-shot and complex camera: use `standard`; ≥ 4 simultaneous actions collapse; keep its music direction textural, the score is mixed separately. About $1.2 (fast 5 s) to $3 (standard 10 s) per clip |
| **Sora 2 / Pro** | 100–250 words | a prose paragraph first, then blocks: Cinematography (shot, lens, lighting, mood), Actions (bullets), Dialogue, Background sound; responds to lens mm, filtration, grade, film stock, shutter; edits like "same shot, switch to 85 mm" | sizes 720×1280 / 1080×1920 / …; 4–20 s |
| **Veo 3 / 3.1** | 100–250 words | 14 parts incl. tone, temporal elements, cinematic terms (match cut, split diopter) and a **negative prompt**; native dialogue and audio; art-movement style anchors | adds subtitles to dialogue unless told "no subtitles" |
| **Kling 2.6** | short to medium | 4 parts; `++emphasis++` on the key element | |
| **Runway Gen-4** | ≤ 60 words | motion, not appearance; one scene per clip | |
| **LTX-2** (can run locally) | ≤ 80 words | shot → scene/light → action in order → people by physical cues → camera (and what it reveals) → audio | about 30 % of takes have artefacts: re-run with another seed; frames must be 8n+1 (97, 121…) |
| **HunyuanVideo 1.5** | 80–200 words | subject + motion + scene + shot + camera + lighting + style + atmosphere; lighting described in several dimensions | image-to-video: describe **only motion** (the image gives the look); motions in time order, one per clause |
| **Grok Imagine** | short | reference placeholders `<IMAGE_1>`, `<IMAGE_2>` with a role each; good at carrying a person, outfit or product | references influence, they do not lock frames |
| **Wan 2.x / CogVideoX** | 200–400 words (Wan) | no official guide: the five slots and the vocabulary above | |

Image-to-video vs reference-to-video: an image that must be the **first frame** → image-to-video (prompt only the motion); images that should **influence** content without fixing the frame → reference-to-video.

## What not to ask for

| Don't | Do |
|---|---|
| readable text, signs, logos | empty space, text as an overlay |
| complex physics (splashes, explosions, filament breaking apart) | simple motion; or draw it in code |
| several people talking in one clip | one speaker per clip, reaction shots |
| four things happening at once | split into shots |
| a long overloaded prompt on the first try | subject + action + setting first, then add camera, then light, then style, one at a time |

## Iterate, then record

1. Block the shot cheap (short duration, fast variant or LTX locally), one shot. Check the composition on a still.
2. Lock the seed, move to the quality variant, tighten camera and light words.
3. Extend to multi-shot only when the single shot is clean.
4. Record prompt, model, variant, seed, duration and cost per clip in `P/build/videos.jsonl` (same idea as `images.jsonl`), so a retake matches.
5. Bring the clips into the project at its size and fps (`project.py shots`), with the voice, captions and music from this skill; finish with `finish.py`.