---
name: video-360
description: 'Turn 360° footage (Insta360 X6, X5, X4 .insv, or any stitched 2:1 video) into a good flat film: understand what happens and find the story in it, pick the moments worth keeping, compare camera angles, follow a face or an object, and film it again with a virtual camera: tiny planet, dive, whip pan, orbit, crash zoom, horizon roll, frozen time with the camera flying round. Use whenever 360 footage is involved, even if only the camera is named: reframe, best angle, highlights, "video 360", "insta360", "insv", "bắt khoảnh khắc", "hiểu câu chuyện trong video", "chọn góc đẹp", "góc máy", "hiệu ứng 360", "tiny planet", "hành tinh nhỏ", "dựng video 360". Not for ordinary flat footage, and not for captions, music or the final export (video-studio).'
---

# video-360

A 360 camera records every direction, so the shot is chosen afterwards: **what story**, then **when**, **where to look** and **how the camera
moves**. The tool measures and shows; understanding is your job, and you can do it: read the words, look at the pictures, decide. Reply in the user's language.

`T` = this skill's `scripts/v360.py`, `I` = `../video-studio/scripts/insv.py`, `D` = a work folder (`media/content/<name>/360` in this repo).
Check with `python3 $T doctor`. Missing parts: `$T install` (OpenCV, small) and `$I install` (.insv reader, about 2.5 min): say so and ask first.

## Steps

1. **Is it 360?** `python3 $I info FILE`. An Insta360 `VID_*.mp4` is usually flat single-lens video: send it to video-studio.
2. **Story:** read `references/story.md` and follow it. `python3 $T log FILE -o $D --lang vi` writes what is said and seen (`log.md`, `log-NN.jpg`);
   read all of it, write `$D/story.md` (cast, scenes, one sentence, order, paper edit). Skip only for a clip of a few seconds or a pure effect request.
   Flat footage: do story.md sections 1-4 here, then video-studio edits it.
   `python3 $T moments FILE -o $D --count 8` adds a ranking by sound, movement and faces: a check that you missed nothing, never the choice itself.
3. **Angles:** for each scene you keep, `python3 $T angles FILE --at SECONDS -o $D` and open `angles.jpg`. Pick by eye, copy its yaw/pitch/fov.
   Faces score highest, so look at the lower rows for the place itself: what the person is looking at is often the best second shot.
4. **Plan:** `python3 $T plan FILE -o $D` writes a draft `plan.json`; replace its shots with your paper edit
   (it only knows the ranking). Fill `story` and every `why`, then `python3 $T check $D/plan.json`.
5. **Draft:** `python3 $T render $D/plan.json -o $D/draft.mp4 --draft`, make a contact sheet
   (`ffmpeg -i draft.mp4 -vf "fps=2,scale=150:-1,tile=13x4" -frames:v 1 sheet.jpg`) and look. Fix shots one at a time with `--only N`. Then the blind test (story.md §6).
6. **Final:** the same without `--draft`. Then video-studio for music, sound effects, captions, colour match and `finish.py`.

## Plan

```json
{"src": "/path/clip.insv", "size": "1080x1920", "fps": 30, "shots": [
 {"at": 0.0, "dur": 3.0, "move": "planet-in", "yaw": 5, "pitch": -20, "track": "face"},
 {"at": 2.5, "dur": 1.8, "move": "hold", "yaw": 20, "pitch": -30, "track": "face", "join": "whip"},
 {"at": 3.0, "dur": 2.2, "move": "pan", "yaw": -130, "pitch": -5, "fov": 70, "amount": 40}]}
```

- `at`: second in the source; `dur`: seconds in the film. yaw + right, 180 behind; pitch + up. `fov` default 58 vertical, 85 wide.
- `track`: `"face"` (the one nearest yaw/pitch, kept above the middle) or `[yaw, pitch, size in degrees]` for any object, seen at `at`.
  Object tracking can drift a few degrees over 4 s: keep those shots short or the fov wide, and look at the end of the shot.
- `join`: `"whip"` spins into the next shot with real motion blur; otherwise a cut.
- `sound`: source second of the sound, when a voice should run on over another picture; `false` = silent. Neighbouring shots whose sound follows on join without a gap.
- `speed`: 0.5 to 2 keeps the sound. Slow motion needs 60-100 fps footage; the tool warns when pictures would repeat.
- Own camera move: `"keys": [[0, 0,0,58,0], [1, 90,-10,70,0]]` = [0..1 of the shot, yaw, pitch, fov, roll], replaces `move`.

| Move | For |
|---|---|
| `hold` `push` `pull` | most shots: faces, talking / attention / showing the place |
| `pan` | a reveal that lands on the subject |
| `crash` | surprise, punchline |
| `orbit` | a place worth seeing all round |
| `freeze` | time stops while the camera flies round: the one big moment |
| `planet-in` `planet-out` `planet` `tunnel` | opening / ending / bridge / opening under trees, arches, ceilings |
| `roll` | fast action only |

## Taste

- **One big effect in about three shots, each big move once per film.** Effects work by contrast with calm shots; a film of only effects tires.
- **Start with the best thing in the first second**: a planet dive outdoors, or simply the strongest reaction. Short films: 1.5-3 s per shot.
- **Person, then what they see, then the person.** 360 has both sides of the same instant: use the same `at` with opposite yaw for a real
  shot/reverse shot. Moving between them with `whip` in the direction they look feels natural.
- **Change something real at each cut**: at least 30° of yaw or a clearly different fov, otherwise it looks like a glitch.
- **Do not show the same second twice** by accident: check that `at` + used time of neighbours does not overlap, unless it is a reverse shot.
- Faces: eyes in the upper third, fov 45-65 vertical. Under 40 goes soft (4K source: 11 px per degree, 8K: 21).
- Tiny planets need open sky and a clean horizon; under a low ceiling they look messy, use `tunnel` or `pan`. The hand or stick is in the middle.
- Avoid close things at the join of the two lenses (yaw about ±90 from the lens at the start): fingers and arms get doubled there.
- `freeze` shows everything around, also what is behind the camera: check the whole circle for private things and passers-by first.

## Good to know

- `.insv` is stitched once per part and kept in `$D/cache`; delete it when the film is done. The whole clip is first stitched small for the
  scan: about 6 s for 11 s of 4K, 8 s for 8 s of 8K (M3 Max). For a long clip, say how long the scan takes before starting.
- A 12 s vertical film from 8K took 49 s, stitching included.
- Sound: each shot keeps its own; frozen time is silent. Where the sound jumps in time the cut is audible: use `sound` or music.
- Story step tested on one flat 6:26 Vietnamese clip (log 2:13 on M3 Max): a helper with no background found the cast, the failed part and the turn;
  children's words were partly misheard. Not yet tried on a real 360 recording with a story in it.
- 360 rendering tested on two short public clips (X6 4K, X4 Air 8K), both one person indoors or on a balcony. Not yet tried: long clips, sport, crowds, night.