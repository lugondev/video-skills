# Animation craft: drawn characters, acting, timing, game feel

What makes an animated film read as *drawn and acted* instead of "flat shapes sliding around": a beat sheet with
end states, a detail vocabulary (every surface base → texture → edge), rigs with anatomy, snap-then-hold timing,
exposure on ones/twos, hit-stop, and sound placed from the picture's own timeline. Each rule below came from a
failed render of a real film.

Distilled from **claude-animation** (`buildwithhanif/claude-animation-skill`, MIT; read 2026-12-17 at `4ddb8c8`):
`CA=$V/buildwithhanif_claude-animation-skill/plugins/claude-animation/skills/claude-animation`. Its own files when a
rule here is not enough: `$CA/references/{detail,motion,characters,styles,sound,traps}.md`, `$CA/templates/beat-sheet.md`.
This page applies to **any** engine (HyperFrames canvas/GSAP, Remotion, three.js, line-art-animation); §9 is the
engine itself.

**Read by stage**: storyboard → §1–2 · building → §3–7 · sound → §8 · preview → §10, traps §11.
Where a rule here meets `directing.md`, the scope is written down: directing.md wins for graphics, text and camera;
this page wins for characters acting and for action/game beats.

## 1. Beat sheet: one change the viewer could point at, then a hold [hard]

Fill it before drawing code (it extends `directing.md` §5; for a project it lives in `build/storyboard.json` rows).

| # | start | dur | the viewer notices | action → **end state** | camera | exposure | sound cue (t) |
|---|---|---|---|---|---|---|---|
| 1 | 0.00 | 0.95 | an ant tugging a seed out of a melon | lean, tug ×2 → the seed pops free | locked (melon must not move) | twos | pop 0.93 |
| 2 | 0.95 | 0.90 | the melon is huge, the ant tiny | seed overhead → zoom-out, slice flies off | pull back + roll | ones | whoosh 1.08 |

- A row with no end state is not a beat yet. Designing inside the code makes slides.
- The **key beat sits mid-shot**, not at the end where the cut eats it.
- **A cut must add information**; the same thing bigger is a camera move, not a cut.
- State the camera for every row; for a locked shot, name what must NOT move.
- **Feeling as behaviour**: "antenna droops, body sinks 6 px", never "the ant is sad".
- Narrated: lock each beat to the **start of the word that names the thing** (`voice.timing.json`), not a stopwatch.

## 2. Style bible: pasted verbatim, not paraphrased [hard]

Write it once (bottom of the beat sheet / `brief.md`), paste it **verbatim** at the top of the scene file and into every
build session or subagent prompt; paraphrase is how the look drifts between sessions.
- Paper/background · ink colour and width · palette **≤ 6 colours + ink** · which surface gets which texture.
- Line weight by depth (§3) · **boil: none / only on X at N fps** · cast: rig name + scale per shot.
- **A channel's style bible is config, not prose in a chat**: it lives in its style plugin, `style.json` → `draw`
  (`preset` editorial|brush|doodle|lowpoly|flat, `paper`, `ink`, `palette` ≤ 6, `line` {hero, mid, back}, `exposure`
  1|2|3, `boil` fps or 0, `finish` {grain, flicker, vignette}, `note`). `studio.py apply` prints it and exposes
  `window.VS_STYLE.draw`; read the numbers from there, never hard-code a channel's look in the film. Example: `maker-paper`.
  A new channel look = a new style plugin (`studio.py new style …`), not an edit to this page.
- One preset per film; mixing looks inside a film reads as a mistake. Presets with numbers: `$CA/references/styles.md`
  (textured editorial storybook · brush ink + watercolour · line doodle · 3D type around live action · faceted low-poly loop).
  A brand style plugin (`plugins/styles/*`) supplies the palette and fonts; the preset supplies the drawing recipe.
- Matching a reference: make a **swatch sheet** first (background, ink at 3 weights, each material's 3 layers, one
  character pose) next to crops of the reference; adjust until your crop could sit in their frame; write the numbers down.

## 3. Detail: why it looks cheap even when the timing is right

**Every surface gets three layers** [hard]. A flat fill is unfinished.

| layer | what | how |
|---|---|---|
| base | local colour, a gentle gradient (light top-left → dark bottom-right) | linear/radial gradient, or a watercolour wash |
| texture | the material's own pattern: grain, hatch, cells, fibre, bands, veins | hatch lines clipped to the shape, multiplied grain, cells |
| edge | outline **+ one** edge effect: rim light, specular streak, pooled pigment, hairs | a light arc inside the outline, a white streak |

**Line weight and detail fall off with depth** (1080-wide frame; scale with width):

| depth | outline | texture |
|---|---|---|
| hero (what the beat is about) | 2.6–3.4 px, near-black (`#1E1612`, never pure black) | full: gradient + texture + highlight + hairs |
| midground | 1.6–2.4 px | one texture |
| background | 1–1.4 px or none, 40–60 % opacity | grain only |
| construction guides (a style device) | 1.2–2 px blue `#5E80CC`, dashed when "projected" | none; fade as the real thing takes over |

The hero must be the most detailed thing on screen. Short of time: simplify the background, never the hero.

**Materials that were cheap until fixed**: a smooth disc sun reads as clip-art (fibre strokes in two oranges + a pale
yellow, thin rays) · sky: diagonal light bands (40°, wide, low contrast, drifting ~14 px/s) · soil: hatch + wavy
strata + pebbles + a 2.5–3 px horizon with grass · glossy shell/chitin: radial gradient from upper-left, form hatch on
the shadow half, specular streak + dot, warm rim light along the bottom (bounce), short hairs · leaves: never plain
ellipses (midrib + side veins + hatch; real leaves have lobes and serrated edges) · water drop: teardrop + white highlight.
**Light** is a source, not a grade: darken the plate with a multiply radial, then paint the glow over it.

**Character checklist** before it appears on screen [hard]:
- Anatomy in **segments**, each its own shape; limbs as upper + lower + foot with a visible joint, thicker near the body.
- **Far limbs drawn first, lighter and thinner**; near limbs over the body.
- **Eyes with two highlights** (big upper-left, small lower-right). One highlight = a dead eye.
- Hands/mouth parts that can act (hold, carry, open); hair/antennae/tail as **secondary motion** that lags turns.
- A **contact shadow**: flat dark ellipse at ~20 % under the feet.
- **Scale per shot**: hero close-up ~45 % of frame width, working shot 15–25 %, world shot 5–9 % (then it needs company:
  other characters, traffic, props). In action at 1×, a 130 px hero on 1920 reads as a UI icon: zoom the world ~1.3.
- A setting is layers (sky, far, mid, ground, foreground passing the camera) with inhabitants doing things.

## 4. Rigs: pose parameters, one local space

For mascots (`plugins/mascots/*`) and any character drawn in code:
- **Origin = the ground point under the centre of mass**, facing +x. The caller passes the ground line; **no per-call
  "ground offset" parameter** (it produced stilt legs for two passes, and old call sites kept passing it).
- **Pose = a handful of named numbers** (`gait`, `lean`, `headDip`, `jaw`, `blink`, `rear`…), defaults = neutral stand;
  the film animates the numbers, never stores keyframed state.
- Parts drawn back to front: far limbs → body → near limbs → head → face.
- Legs: explicit knee offsets (inverted V) read cleaner in side view than 2-bone IK, which picks knees that cross the
  body; if IK, give it a preferred knee *direction*.
- Rotating a standing character: **pivot on the contact point that stays put** (heel, bottom of the body), not the waist.
- Walk: feet must not skate — tune stride to travel speed. Body bobs ~3 px at twice the step rate.
- Anything random in a character (fur, spots) is **seeded from its name**, never from the frame.
- **Test sheet before any film**: stand, 4 walk phases, each special pose, flipped, a 2× zoom crop next to the model
  sheet. Fix the zoom crop until you would show it full screen. (`$CA/scripts/rig-sheet.mjs`; model-sheet → rig:
  `$CA/references/characters.md` §chibi.)

## 5. Motion: timing, acting, exposure, camera

| thing | value (24–30 fps) |
|---|---|
| shot length (storybook) | 0.8–2.7 s |
| a pop (reveal, stamp, seed out) | the change in **1–2 frames**, then a hold |
| overshoot on pop-ins | back-out ease, s ≈ 1.8–2.2, over 0.3–0.4 s (GSAP `back.out(2)`) |
| stagger inside a group | 0.05–0.14 s |
| zoom-out transition | 0.55 s in-out, slight roll that reverses, subject shrinks to ~15 % |
| tilt following a climb | ~220 px in 0.3 s, hold, 0.25 s out |
| growth (root, vine) | 0.7–2 s per segment; leaves pop as the tip passes |
| blink | every ~3.3 s; breathing ±2 % |

- **Snap, then hold** [craft]: a change in 0.07 s that then holds reads as intentional; one eased over 0.5 s reads
  as a slideshow. Put the ease on the **settle**, not the change. (Scope: pops and acting. Camera and graphic moves
  keep `directing.md` §6: speed floor, coast, land on the word.)
- **Anticipation** (a small move the other way first: lean back before the tug, sink before the pop), **overlap**
  (body first, antennae/hair 2–3 frames later), **one thing moves at a time** unless it is a group.
- **Loops never in phase**: each repeat gets its own phase (`i * 1.1`); start loops mid-cycle so frame 0 isn't empty.
- **Holds need life**: breathing, blinks, sway, drifting light. A dead hold reads as a frozen frame (and `finish.py` flags it).
- **Exposure**: acting on **twos** (12 drawings/s) gives the hand-drawn cadence; fast flights, zooms and anything the
  camera tracks on **ones** or they strobe; a read gets a **hold**. **Camera stays on ones** even when drawings are on twos.
- **Boil** (linework redrawn with new jitter a few times/s) is a decision with a meaning (alive, nervous, hand-made),
  written in the style bible. Storybook: none, stills perfectly still. Brush-watercolour: ~10 fps.
- **Camera** is one transform on the scene layer: locked, slow push (+5–10 % per shot), pan (±30 px at ≥ 105 % so
  edges never show), tilt to follow, zoom-out as transition. Captions, mascot overlays, counters stay **outside** it.
- Transitions only when they mean something: zoom-out = "the world is bigger", iris = "the end", whip = "meanwhile".
  Otherwise hard cuts on the beat.

## 6. Action and game feel (action shorts, game-style reveals, mascot fights)

- **Hit-stop**: write choreography in *game time*, render in real time; game time **freezes 2–3 frames** on each
  contact (0.083 s; 0.125 big hit; 0.3 finisher) while sparks, rings and words keep moving in real time. Convert
  every sound cue with `real(g)` so the sound lands on the freeze (and music sections after hit-stop too).
- **Squash & stretch**: landing 1.35 → 1 over 0.18 s; in the air 0.8; anticipation before a jump 1.22 for ~2 frames;
  a dash = 0.72 stretch + 0.12 lean + afterimages + speed lines.
- **Every hit = five things on one frame**: target flash (cap ~0.6 or it becomes a white hole), sparks, a ring,
  a comic word or damage number, screen shake (decaying, ~0.45 s) — plus a sound pair (thump + crack).
- **Knockback** reads only with a hurt face, a back-spin and invulnerability flicker afterwards.
- Boss/climax beats: warning bars → drop with squash + ring + debris → a readable attack the hero dodges → combo →
  a charge (darken screen, embers) → finisher → K.O. card.
- Shake is for action films only; story/knowledge films keep `directing.md` §11 "no shake".

**Effects vocabulary**: burst lines (pop, realisation: 7–14 short strokes the frame *after* contact, gone in ~0.3 s) ·
speed lines (2–4 tapering, behind anything fast) · impact fan under a landing · flying clods/debris re-seeded every
2 frames · dashed arc (a thrown thing's path) · sweat drop · shine dots · construction guides (explain geometry) ·
tally marks + a day/night strip (time passing).

## 7. Porting the rules to our engines

Everything is a pure function of `t` (`engines.md` §Determinism). Helpers (from `$CA/lib`, MIT):

```js
// exposure: drawings on twos/threes, holds. Camera gets the raw t.
const onN = (t, n, fps) => Math.floor(t * fps / n + 1e-6) * n / fps;      // onN(t, 2, 24) → 12 drawings/s
// hit-stop: stops = [[gameTime, freezeDur], ...]
function timeWarp(stops) { const S = [...stops].sort((a, b) => a[0] - b[0]); return {
  game(t) { let acc = 0; for (const [s, d] of S) { if (t < s + acc) break; if (t < s + acc + d) return s; acc += d; } return t - acc; },
  real(g) { let acc = 0; for (const [s, d] of S) { if (s >= g) break; acc += d; } return g + acc; } }; }
// deterministic decaying shake: events = [[t0, amplitudePx], ...]
function shake(t, events, dur = .45) { let x = 0, y = 0; for (const [t0, a] of events) { const d = t - t0;
  if (d < 0 || d > dur) continue; const k = Math.exp(-d * 9) * a; x += Math.sin(d * 97 + t0) * k; y += Math.cos(d * 83 + t0 * 3) * k * .8; } return [x, y]; }
// stable seed from a name: marks of a held drawing never change
const seedOf = (name) => [...name].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619), 2166136261) >>> 0;
```

- **HyperFrames canvas composition**: draw in a function of the seeked time; pass `onN(t, 2, fps)` to the character
  drawing, raw `t` to the camera transform. **GSAP DOM/SVG**: a move on twos = `ease: "steps(" + Math.round(dur * 12) + ")"`
  on the drawing's tween, the camera tween keeps a smooth ease; pops = `back.out(2)` over 0.3–0.4 s after a 1–2 frame change.
- **Remotion**: `const t = frame / fps`; same helpers; `<Freeze>` is a hold, not hit-stop (hit-stop needs `timeWarp`).
- **three.js**: `mixer.setTime(onN(t, 2, fps))` for stepped acting; camera on `t`.
- **Film finish** (last layer): 3–4 precomputed grain tiles cycled with per-frame offsets + ±2.5 % flicker + vignette
  ~0.18 (HyperFrames registry has grain blocks; never fresh noise per frame from an unseeded RNG).
- Motion blur on fast flights only: temporal supersampling (6 samples inside the frame) — `$CA/lib/film.mjs` `blur`.

## 8. Sound for animation

- **Cues come from the picture's timeline**: cue = contact frame **− ~0.03 s** (one frame early). Late reads as broken,
  slightly early reads as synced. Write the cue in the beat sheet; generate `cues.json` from the same numbers.
- **Density by film type** (extends `sound.md` §Sound effects): character acting / action / game shorts sound **every
  contact** — the reference films carried 130–240 cues in 30 s — each small (vol 0.3–0.6), pitch varied 0.9–1.3 so
  repeats don't sound pasted; tiny footfalls about one per 0.1 s of walking sell a small character. Under narration:
  keep contacts, drop steps/ticks under sentences.
- **Draw-on is silent**; no continuous pencil-scratch bed (built, tested, rejected: it fights everything).
- A hook that plays on clicks and typing alone, then the bed lands with the first cut, hits harder than music from frame 0.
- **Licence-free synthesised SFX and beds**: `node $CA/scripts/sound.mjs cues.json picture.mp4 out.mp4 [--bed bed.wav]`
  (pop, tick, thump, crack, whoosh, whip, riser, scratch, sparkle, drip, boing, buzz, splash, click, step, fall, chime,
  chirp, burner; per cue `vol dur pan pitch`); beds: `music.mjs` (ukulele, `--dur --bpm --end --quiet`), `chiptune.mjs`
  (timed `--sections`), `ambient.mjs` (loops: `--dur --bar`). No credits needed. The final loudness is still `finish.py`'s.

## 9. The engine itself: claude-animation (node canvas → MP4)

Use it for hand-drawn 2D films: storybook / textured editorial, brush ink + watercolour, faceted low-poly loops,
action/game shorts, insect and nature explainers. No browser, deterministic, fast (32 s 1920×1080 in ~27 s on an M-series
Mac; 5 s 1080² in 8 s here). Not for UI, footage or slides.

```bash
CA=$V/buildwithhanif_claude-animation-skill/plugins/claude-animation/skills/claude-animation
(cd $CA && npm install --no-package-lock)           # once, ask first (only @napi-rs/canvas); a lockfile would dirty the vendor repo
cp $CA/templates/film-template.mjs P/build/film.mjs # set W, H, FPS, DUR from project.json (template is 1080² @ 24)
export CLAUDE_ANIMATION_LIB=$CA/lib
node P/build/film.mjs sheet 0,1,2,3                 # look at beat end states (new filename each pass: cached previews lie)
node P/build/film.mjs strip 1.9 12                  # 12 consecutive frames around each fast action / contact
node P/build/film.mjs verify                        # frames identical in and out of order
node P/build/film.mjs render                        # → out/<name>.mp4 + <name>.render.json (staged, never overwrites a good file with a failed encode)
```

- Library map: `$CA/SKILL.md` §The library (core easing/noise/hatch, `Pen` brush/pencil/watercolour/self-writing text,
  textures, nature, colony, lowpoly, fx, rigs: ant, bean people, chibi person from a model sheet, critter, bug).
- Worked films to copy structure from: `$V/buildwithhanif_claude-animation-skill/examples/{money-quest,claude-balloon,claude-game,ant-colony}/`
  (their orange hero is the author's character: replace it with the user's mascot or a new rig).
- In a project the render is a **shot**: render at the project size/fps, place it in the EDL, voice/music in the film
  or via `sound.mjs`, then `finish.py`.
- **Vietnamese text** in node canvas [hard]: our fonts are split into subsets (`plugins/fonts/*-{latin,latin-ext,vietnamese}.woff2`).
  Registering all subsets under **one** family name keeps only one subset (most letters vanish). Register each under
  its own alias and list them: `GlobalFonts.registerFromPath(f, "BVP-" + subset)` then `ctx.font = "700 56px BVP-latin, BVP-latin-ext, BVP-vietnamese"`.
  (Tested 2026-12-17.) `@napi-rs/canvas` comes from `$CA/node_modules` (use `createRequire($CA + "/package.json")`).

## 10. Look at pixels, every pass [hard]

`sheet` at every beat's end state before rendering → fix → **strip** (12 consecutive frames) around every contact and
fast action → **seek check** (a frame rendered in and out of order is identical; pick frames that straddle every
hand-off) → render → contact sheet of the **encoded master** (`look.py` or
`ffmpeg -i final.mp4 -vf "fps=2,scale=480:-2,tile=6x6" -frames:v 1 sheet.jpg`) read scene by scene. A render that exits
0 proves nothing. **Detail pass** on 3–6 key frames: does every visible thing have base, texture, edge? Hero the most
detailed? Two highlights per eye? Far limbs lighter? Contact shadow? Anything still a flat fill?

## 11. Traps (each cost a render)

| Trap | Fix |
|---|---|
| State carried between frames (a counter, a cached "last position") passed verify only because sample frames missed the hand-off | recompute from `t`; verify frames that straddle every hand-off |
| Frame 0 empty because everything pops in | open mid-action, something already on screen |
| A fix "doesn't take" | grep for overrides at the call sites (old offsets, duplicated constants) |
| Polygons with few points smoothed into blobs | smooth only > 6 points; sharp shapes stay sharp |
| Multiply washes on a dark shape go muddy | paint opaque (`source-over`) on dark |
| Preview image read back from cache showed the old version | new filename per sheet, or check mtime |
| zsh eats `$var:l` | brace every shell variable: `${e}` |
| ffmpeg without `drawtext` (Homebrew) | draw labels in canvas/PIL, `overlay` the PNG |
| Loud first SFX draft clipped against the bed | SFX 0.3–0.6, soft-clip, loudnorm last |
| Hit-stop added but sound/music cues computed in game time | convert with `real(g)` |