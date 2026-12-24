# Fast render: seek2mp4 for HyperFrames films

`python3 $S/fast_render.py FILM_DIR -o out.mp4` renders the picture of a HyperFrames film with **seek2mp4**
(`TongDucThanhNam/seek2mp4`, Apache-2.0, npm; read 2026-12-22 at `a6ed0ce`, pinned to 0.2.9). HyperFrames stays the
authoring tool, the checker and the fallback; only the last step changes.

Why it is faster: no screenshot per frame. The page is composited off screen and the raw frames go straight to x264,
with up to 8 workers on 1–2 s pieces. On a Mac it uses its CPU path; WebGL still runs on the GPU (Metal).

## Measured

Apple M3 Max, 64 GB, macOS, 2026-12-22. HyperFrames 0.10.60, seek2mp4 0.2.9, 1080×1920 at 30 fps, start-up included:

| Film | HyperFrames draft / looks / high | seek2mp4 balanced / quality |
|---|---|---|
| 15 s, DOM + GSAP, 36 cards with shadows | 6.8–7.7 / 6.9 / 7.0 s | **2.9** / 4.2 s |
| 15 s, canvas 2D, 2,500 particles | 5.6 / 7.7 / 8.2 s | **3.8** / 7.1 s |
| 15 s, three.js printed dome, shadows, DOM label | 7.0 / 9.1 / 9.8 s | **4.1** / 7.3 s |
| 60 s, the same three.js film | – / – / 29 s | **12** / 22 s |
| 10 s, Tegu + Nozzle, GSAP title | – / – / 5.1 s | **1.9** / 2.6 s |
| 15 s three.js with real motion blur (`--blur 8`) | – | 12.1 s |

`balanced` is about 2–2.5x faster than `high`; `quality` about 1.2–2x. `fast` saves nothing more and makes files 2–3x bigger:
do not use it. Not measured: other Macs, films with much text at small sizes, encoder quality side by side.

## When

| Situation | Use |
|---|---|
| Final or preview render of one self-contained `index.html`: GSAP, `.clip` windows, mascots, `VideoArt`, canvas, three.js | `fast_render.py` |
| Motion blur like a camera | `fast_render.py --blur 8` |
| Sub-compositions (`data-composition-src`), `<video>` clips, Lottie, variables, colour grading, `waitUntil` / `buildReady` | `hyperframes render` (the script stops with exit 2) |
| Alpha (WebM/MOV), HDR, GIF, a section with `--start/--end` | `hyperframes render` |
| Only one part changed | `hyperframes render --start --end`, or snapshots: rendering less still wins |

**Security:** pages run without Chromium's sandbox. Only films we wrote, never a page from the web.

## Use

```bash
python3 $S/fast_render.py --install                       # once, about 400 MB: say so and ask first
python3 $S/fast_render.py P/film -o P/out/film.mp4 --audio P/build/mix.wav --preset quality
python3 $S/finish.py P/out/film.mp4 --project P
```

- **Sound is not rendered.** Mix voice, music and SFX to one file from 0 s (`sound.md`), pass it with `--audio`. A film with `<audio>` is refused without `--audio` or `--silent`.
- **Open `<out>-check.png` every time** (top HyperFrames, bottom this file, four instants). A missing element or a frozen mascot shows there and nowhere else: the exit code is 0. A PSNR limit was tried and dropped: right film 21.8 dB, film with a frozen canvas 21.9 dB.
- **Embed the fonts** (`@font-face` with local files, as the studio styles do). With system font names the two engines pick different fonts, and text moves by a few pixels.

## What goes wrong without the script

seek2mp4 has its own small HyperFrames adapter: it moves the timelines in `window.__timelines` and applies `.clip` windows,
nothing else. Tested by hand on a film with all parts, exit code 0 and no warning:

- `hf-seek` never fires → canvas, three.js and mascots stay at 0 s. The script adds a fake timeline that dispatches it.
- `data-composition-src` scenes are missing.
- Rendering the `hyperframes preview` URL instead (full runtime) stalls: "stream stalled waiting for subframe".

## Lessons worth keeping, whatever the renderer (from its 60 rounds of measurements)

- Draw from `t` alone, in any order: workers start in the middle of the film.
- Thousands of canvas 2D strokes or particles: Chromium builds the paths on one CPU thread and more workers barely help. Draw them with WebGL (their reel: 14.4 → 7.4 s).
- Size the page with `100%` or absolute boxes, not `100vh`: capture windows can be a pixel taller.
- Canvas text: whole-pixel positions for emoji, and no variable-font weight that changes on every frame.
- Judge a speed-up on a heavy, real page. Many of their early conclusions held only on light test pages.
- More workers than the default, more raster threads and GPU flags mostly measured as noise or slower.
