# Picture style: "Zero-G Dive" (floating product + exploded view + FPV fly-through)

Our own name (2026-12-23), not an industry term. When briefing someone else write the three terms next to it.
The object hangs in the air, takes itself apart, and the camera dives inside it. Nobody on screen: no hands, no mascot,
only the object, a few tools that move by themselves, the camera and a narrator. 45-70 s, 9:16.
Use it for "what is inside / where exactly does it go wrong" (infill, support, tolerances, nozzle, seam).
Not for opinions, software walkthroughs, or anything where a real print must be shown as proof.

## The rules that make it this style

1. **Floats from frame 1.** The object flies in and settles within 1.2 s; after that it only breathes (about 1° and 1-2 mm).
   In a close-up the breathing almost stops, or macro shots swim.
2. **It opens by itself.** Slabs drift apart along the build direction (back-ease out, smooth close). Nothing pushes them.
3. **One dive per point, one big one per film.** Wide view → fall to the exact place the voice names → back out. The big dive goes
   *through* something (a hole, a gap between layers) and hides the only cut on the way out.
4. **One continuous camera path.** Position and target are keys on monotone splines (no overshoot into the object); bank ≤ 7°.
   Keys for close-ups are in the object's own space, wide keys in world space.
5. **The inside is real.** Slice the model, sweep the G-code into beads; never a stock infill texture.
6. **Lime = the design, or the fix.** A lime wire frame shows the drawn size, the print moves against it. Infill orange, walls cream,
   dark blurred printer behind. Lime is used for nothing else.
7. **Honest scale.** Anything enlarged gets a "Minh hoạ, … được phóng to" line. At least one shot at true scale when the film is about a number.
8. **Screen zones (1080x1920)**: numbers and terms y 260-560, object y 560-1250, captions y 1290, notes y 1490. Leave the lower third of the 3D frame empty.

## Making one

- Starting files: `zero-g-dive/` next to this page. `stl.py` (object) → `slice.py` (Bambu Studio CLI; ABS needs
  `curr_bed_type` Textured PEI) → `toolpath.py` + `blockmesh.py` (G-code → slabs, with shape keys for faults) → `film.py` with `scene.py` (world, camera, light) → `overlay.html` (HyperFrames text and sound). Put the files in the folders named in the brief of the worked example.
- `film.py`: `KW` / `K2` camera keys, `parts(t)` explode, `pose(t)` object, `upd(t)` everything else. Voice first, then keys on the word times.
- Look before rendering: `film.py -- DIR --only 1,3,5.2 --pct 40 --samples 12` gives stills in about a second each. Then a still for every
  second at 45 %, laid out at 1 fps as the background video, to place the text while the full frames render.
- Render time is samples x visible vertices (measured, 1080x1920, M3 Max): infill hidden while the block is closed and 12 samples instead of 24 took a closed frame
  from 2.7 to 0.7 s and an open one to 1.0-1.6 s, with no visible difference. Ray tracing off or motion blur off save about 5 %; three Blenders at once are slower than one.
- Encode the JPEG frames with `scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709`, or orange turns red. Readouts (caliper) need a larger `aperture_fstop`, or they blur.
- Do not run previews during the full render: both use the GPU.
- Checks: does the caption cover the object? Does an enlarged side face make a true-scale gap look thicker (put the camera in line with the gap)?
  Do emissive colours turn pink (keep emission under 0.6 on orange, 0.15 on cream)?

Worked example: `media/content/zorva-zerog-kich-thuoc` (dimension errors; caliper, elephant foot, shrinkage, flow, tight hole).
