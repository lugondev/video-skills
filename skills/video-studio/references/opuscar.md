# Lemo-Opuscar: 99 code-made film styles and a fast page renderer

This library gives two things: **99 named film styles** (one `STYLE.md` each: look, colour, type, motion, camera,
sound palette, native moves, pitfalls), and a set of tools (`core/render/`): a `render(t)` page renderer, stills, contact sheets, a reading-time check and a
−14 LUFS mux. The renderer is **not** faster than HyperFrames on this machine (§2); the styles are the main value.

Distilled from **Lemo-Opuscar** (`lemomo-ai/lemo-opuscar`, read 2026-12-21 at `439b98a`):
`OC=$V/lemomo-ai_lemo-opuscar` is a sparse clone made by `scripts/update-repos.sh` (~32 MB: guides, `core/`, every `STYLE.md`;
no demo sources, posters or gallery). When this page is not enough, open the source documents: `$OC/TECHNIQUE.md` (how to build),
`$OC/DIRECTOR.md` (directing), `$OC/core/README.md` (every command and flag), `$OC/styles/README.md` (style index).

## 1. When to take this route

| Situation | Route |
|---|---|
| The user names an Opuscar style (English, Chinese or folder name: "watercolor", "Ukiyo-e", "产品拆解", `teardown`) or describes one from §4 | Opuscar style. Build it as a `render(t)` page (§3); render with the Opuscar tools, or wrap the same draw function in a HyperFrames `hf-seek` canvas |
| Speed alone | **not a reason.** Measured here, HyperFrames renders faster (§2) |
| Registry blocks, GSAP, `<video>` footage, mascots, editing in HyperFrames Studio | HyperFrames |
| Footage edits | ffmpeg-skill as before; a code-made layer goes on top with `overlay.py` |

## 2. Render speed: measured, not assumed

Opuscar against HyperFrames only. A faster last step for HyperFrames films is in `fast-render.md`.

Measured on this Mac (8 cores, 16 GB, ffmpeg 9.1) on 2026-12-21, 1080×1920 at 30 fps:

| Test | Opuscar `video.mjs` | HyperFrames `render` |
|---|---|---|
| 15 s canvas 2D scene (2,500 particles, rings, text), the same `draw(t)` in both | 3 workers 24.8 s · 6 workers 22.6 s | draft 14.3 s · looks 29.7 s · high 23.3 s |
| `zorva-ironing-fuzzy` (68 s, DOM + GSAP, mascot, 3 audio tracks) | (would need porting) | high 61 s · draft 51 s · high without audio 52 s · `--gpu` 50 s (file 2.5× larger) · `--workers 6` 62 s · fast capture forced 56–64 s |

What it means:
- HyperFrames captures ~55–65 frames/s on this machine, about 2–3× faster than Opuscar's JPEG screenshot loop. A 68 s film takes about a minute, close to the floor: capture ~30 s plus encode 10–20 s.
- In the HyperFrames summary, `audio` (~40 s for three WAVs) runs **alongside** capture. Leaving `<audio>` out of the composition and mixing with ffmpeg afterwards (1 s) saves about 10 s. Extra workers, forced `drawelement` fast capture and `--gpu` gain little or nothing.
- What saves real time is **rendering less**: `snapshot` and stills while iterating, `--start/--end` for the section that changed, and one full `high` render at the end.
- Opuscar's ideas that still hold: grain added in ffmpeg (never drawn in the page), heavy visuals in one canvas instead of hundreds of DOM nodes, 24/30 fps rather than 60, and a contact sheet before the full render.

## 3. The page contract (any film, any style)

A folder with an `index.html` that sets:

```js
window.DUR = 42.0;                 // seconds
window.render = (t) => { … };      // draws frame t; pure function of t
window.READY = true;               // after fonts and images are loaded
window.EV = [{t, type, …}];        // optional: sound cues → events.mjs → events.json → SFX track
window.TEXTS = (t) => [{id, text, x0, y0, x1, y1}];   // optional: readcheck.mjs (reading time)
```

- **Deterministic**: no `Date.now()`, no unseeded `Math.random()` (`/core/lib.js` has `mulberry`, `hash`, `vnoise`, eases and
  `seg(t,a,b)`), and no state carried over from the previous frame, because workers render any range in any order.
- **Paths**: library files by absolute URL (`/core/lib.js`, `/node_modules/three/build/three.module.js`). A project folder
  outside `$OC` is served at `/@film/`, so everything the page loads (fonts, `voice.timing.json`, images) has to live **inside
  that folder**: copy it in, never `../..`.
- **Lay out from `innerWidth` × `innerHeight`**; the size comes from `--size WxH` (9:16 = `1080x1920`).
- Anything that follows a subject (zoom, spotlight, iris) goes through one world → screen function. Animate on twos only where the
  style asks for it; camera and light stay smooth on every frame.
- With more than 16 WebGL canvases, Chrome drops the oldest and frames go blank; the renderer stops with an error.
- A page error or a missing script stops every tool with exit 1, so no broken film comes out.

## 4. The styles

`$OC/styles/README.md` maps English, Chinese and former names to a folder. Read `$OC/styles/<slug>/STYLE.md` before writing
anything: its invariants are fixed, while story, shots, timing and language belong to the film. **✦** means the style needs an image
generator (`style.json` `"needs": ["image-generation"]`): either the user's own tool with prompts written per `image-prompts.md`, or no film in that
style. Never draw stand-in characters in code. The gallery with every demo is at https://lemomo-ai.github.io/lemo-opuscar/

| Category | Folders |
|---|---|
| Edit & Documentary | `caption-news` `newsreel` `countdown` `city-symphony` `visual-investigation` `kino-montage` `telestrator` `news-package` |
| Painting & Illustration | `crayon-book` `watercolor` `impasto` `urban-sketch` `colored-pencil` |
| Sketch & Board | `one-line` `whiteboard` `chalkboard` `sketchnote` `stick-explainer` `ipad-sketch` `marker-paper` |
| Traditional Crafts | `ink-wash` `shadow-puppet` `ukiyoe` `papercut-red` `paper-lantern` `stained-glass` `gilded-illumination` |
| Print & Printmaking | `risograph` `halftone-dossier` `woodcut` `engraving` `silkscreen-poster` `printed-long-take` `pop-art` `vintage-collage` |
| Graphic & Type | `swiss-motion` `spy-titles` `art-deco` `pictogram-motion` `bauhaus-shapes` `flat-space-explainer` `text-flash-cuts`✦ `silhouette-rhythm` |
| Line Diagrams | `blueprint` `iso-infographic` `teardown` `hardcore-info` `precise-mechanism` `instruction-manual` `pen-plotter` `assembly-line-diagram` |
| Cartoons | `rubber-hose` `cel-anime-80s` `scifi-toon` `midcentury-toon` `comic-history`✦ `manga-panels`✦ |
| Games | `pixel-rpg` `hd-2d` `microgame` `game-show` |
| Film & Tape | `ascii-crt` `silent-film` `backrooms` `scratch-film` `double-exposure` |
| Screens & Interfaces | `dark-keynote` `living-screencast` `hologram-hud` `desktop-flythrough` `spreadsheet` `one-bit-dither` |
| Light & Lines | `circuit-board` `firefly-pointillism` `flow-field` `oscilloscope-math` `neon-tubes` |
| 3D & Miniature | `brick-toy` `paper-popup` `tilt-shift` `lowpoly-island` `glass-product` `memphis-diorama` `isometric-picture-book` `crayon-world` |
| Instruments & Evidence | `satellite-briefing` `briefing-board` `lidar-survey` `microscope` `archive-lighttable` `security-xray` `dark-documentary` `thermal-camera` |
| Data & Maps | `dataviz` `white-model` `data-physical` `transit-map` `map-explainer` `pip-simulation` |

For a 3D-printing or product brand (ZORVA 3D), the closest fits are usually `teardown`, `blueprint`, `precise-mechanism`,
`hardcore-info`, `glass-product`, `assembly-line-diagram`, `instruction-manual`, `white-model` and `brick-toy`. With a z3d model,
the page loads its `model.glb` with three.js; z3d still owns the model.

Fetch a style's demo source only after the treatment is written, to learn a technique, never to copy its story:
`LEMO_OPUSCAR_HOME=$OC sh $OC/plugin/skills/lemo-opuscar/scripts/setup.sh demo <slug>` → `$OC/styles/<slug>/demo/`.

## 5. Setup (ask first, and say the size)

```bash
bash <repo>/scripts/update-repos.sh                                              # the library (sparse, ~32 MB)
LEMO_OPUSCAR_HOME=$OC sh $OC/plugin/skills/lemo-opuscar/scripts/setup.sh         # checks Node 20+, ffmpeg, Python
LEMO_OPUSCAR_HOME=$OC sh $OC/plugin/skills/lemo-opuscar/scripts/setup.sh deps    # core ≈ 350 MB: playwright-core +
                                                     # chromium-headless-shell, three, .venv (numpy, scipy, pillow…)
```

- Always set `LEMO_OPUSCAR_HOME=$OC`; without it, `setup.sh` makes a second copy in `~/lemo-opuscar`.
- Do **not** install `deps voice` for Vietnamese films: its Kokoro and edge-tts voices are English and Chinese, and the voice
  comes from our `tts.py`. Install `deps music` (numba, plucked strings) and `tools/fetch.sh instruments` only when the score needs them.
- `mux.sh` needs **ffmpeg 7+**. With 6.x, skip it and mix with ffmpeg-skill `audio.py` (§6).

## 6. Workflow inside video-studio (the project contract wins)

The Opuscar guides (`AGENTS.md`, `DIRECTOR.md`) assume they run the whole session. Inside video-studio, `SKILL.md` §3 and
`directing.md` govern. Take the style, the treatment habits below and the tools from Opuscar; ignore its language question,
its English/Chinese voice defaults and its `films/` folder.

```bash
P=$PWD/media/content/<name>; F=$P/film                            # absolute paths: the tools run from $OC
python3 $S/project.py init <name> --aspect 9:16 --fps 30          # size and fps come from project.json
# BRIEF + SCRIPT per directing.md; voice from tts.py → copy voice.timing.json into $F/data/ for the page to fetch
cd $OC
node core/render/still.mjs "$F" 1.5 4 8 --size 1080x1920 --out "$P/build/stills"          # look frames; exits on page errors
node core/render/still.mjs "$F" --range 0:42:2 --size 1080x1920 --out "$P/build/sheet"     # contact frames
.venv/bin/python core/render/sheet.py "$P/build/sheet.jpg" $(ls "$P"/build/sheet/*.jpg | sort -V) --cols 6
node core/render/readcheck.mjs "$F" --size 1080x1920                  # every on-screen text stays long enough to read
node core/render/events.mjs "$F" --out "$P/build/events.json"         # EV → SFX cues (sfx-track.py or core/audio/sfx.py)
node core/render/video.mjs "$F" --fps 30 --size 1080x1920 --workers 6 --out "$P/build/picture.mp4"   # or the same draw(t) in a HyperFrames hf-seek canvas: faster here (§2)
sh core/render/mux.sh "$P/build/picture.mp4" "$P/build/mix.wav" "$P/out/<name>.mp4" 30 0   # grain 0 for flat/vector/pixel looks
python3 $S/finish.py "$P/out/<name>.mp4" --project "$P"               # always last
```

- **Fonts**: `core/fonts/` has no Vietnamese glyphs. Copy the Vietnamese subsets from `plugins/fonts/` (or an OFL Google Font
  with its `vietnamese` subset) into `$F/fonts/` and load them with `@font-face`. When a `STYLE.md` names a face without
  Vietnamese glyphs, pick an OFL face of the same kind (serif or sans, handwritten or printed, same weight) and keep the
  style's sizes and placement. A Chinese line stacked above an English one in a `STYLE.md` is only the demo's language:
  a Vietnamese film sets a single line in its place.
- **Audio**: voice from `tts.py`, bed from `find-audio.py`, SFX from `sfx-track.py` on `events.json` (or procedural foley with
  `core/audio/sfx.py`), mixed per `sound.md`. `mux.sh` normalises to −14 LUFS; `finish.py` still checks the platform target.
- **Mascots and profiles** (`plugins.md`): call the rig with `t` inside `render(t)`. A mascot over an Opuscar film can also
  be a separate transparent render placed with `overlay.py`.

Directing habits from `DIRECTOR.md` to add on top of `directing.md`:
- Write `P/build/TREATMENT.md` before opening any demo: three candidate structures and the choice, a benchmark (what to learn,
  what not to take), a shot list with a reason for every shot, a cue map, and a sound table (ambience, foley and music per section).
- Put one **native move** of the medium (a fold that becomes a transition, ink that blooms into the next scene) at the emotional peak.
- Use at least four camera moves, two near-silences before the turn, and sound as a transition (J- or L-cut) at least twice.
- After the treatment, read the style's `DEMO.md`: at least 4 of these 6 must differ from the demo: structure, opening, signature
  shot, camera path, score shape, ending.
- **Maps**: `DIRECTOR.md` §13 follows China's official map. Films here follow `directing.md` and shorts-kit instead:
  Vietnam's map with Hoàng Sa and Trường Sa, and no borders unless the film is about them.
- Before delivery, `grep -rniE "lemo ?lab|opuscar" "$P"` must find nothing outside CREDITS, because the films carry no LemoLab
  sign-off. Also watch the last seconds of the film.

## 7. Licence

- **Code** (`core/`, `plugin/`, demo code) is MIT: the renderer can be used for any film, commercial ones included.
- **Docs** (`STYLE.md`, guides) are CC BY-NC 4.0 plus a written extra permission. You may read, follow and adapt them to make
  your own films, **commercial and client films included**, and put adapted copies in that film's project files. You may **not**
  copy them into this repository (it is published) or into anything shared or sold. So read them from `$OC` and never paste
  `STYLE.md` text into `references/` or `plugins/styles/`. Anything beyond that needs a commercial licence from LemoLab.
- **The films you make are yours**: commercial use is fine and no credit is required. Third-party material (samples, fonts,
  HDRIs, data) keeps its own licence; list it in the project `CREDITS.md`.
- Not licensed at all: the Clawd character (Mascot Screencast), third-party UIs, logos and names in the demos, and six demo
  narration tracks. Never carry any of them into a film.