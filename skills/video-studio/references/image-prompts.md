# Prompts for generated images (and stills for AI video)

Distilled from the two prompt enhancers of **image-studio** (Qwen-Image's own t2i and edit rewriters), **imagine**
(cost and library habits around a paid image API), **Portable-Local-Studio** (running local models on a small machine)
and OpenMontage `skills/creative/{image-gen-usage,video-gen-prompting}.md`. Generation itself goes through HyperFrames
`media-use`, OpenMontage, or a tool the user names. **Paid calls only after the user OKs model, count and estimated cost.**

## Before prompting

- **Real beats generated.** The user's product, printer, shop, packaging and website are their real photos or captures. Generate only what does not exist (a metaphor, an inside view, a background world). See `directing.md` §8.
- **No Vietnamese text inside a generated picture.** Most models break the diacritics. Leave the area empty in the prompt and set the words as a code layer (HyperFrames/Remotion) in the profile's fonts. Short Latin words (PLA, ZORVA) are fine if you check the result.
- **One reference still per scene family** before a batch, approved by the user; never one mood board for the whole film.
- On this M1 16 GB: local image models that need 64 GB (image-studio's Qwen-Image 2.1) do not run; SD 1.5 / SDXL Lightning class models do, slowly. Never load an image model while the Qwen TTS (8.3 GB peak) runs: one heavy model at a time.

## A new picture: describe it as an observer (text → image)

Write one long English paragraph (Vietnamese request or not) that **describes the finished image as if looking at it**,
not instructions to a renderer. About 20 sentences / 400–500 words, the same size for a three-word brief and a long one:
a short brief means you invent most of the frame.

1. **Split the brief**: what the user fixed (text strings verbatim, named objects, counts, colours, positions, ratio) survives unchanged; job instructions ("make it sharp") are obeyed silently, never echoed; everything else you decide.
2. **Frame**: the ratio goes in the model's size field, never in the prose. 2:3 vertical / 3:2 horizontal by default; 9:16 for a phone frame; 1:1 for a badge or icon; 16:9 wide.
3. **Opening sentence** (~20 words): medium + style + subject + background/palette. `The image is a vertical isometric 3D illustration of a filament spool on a workbench, against a warm off-white background.` The medium noun is never omitted.
4. **Inventory first**: every element with a place in the frame, 8–14 positional phrases reaching corners, edges and centre; every legible string in reading order.
5. **Walk the frame**: background first; then top band → left, centre, right → bottom band. For one subject: background falloff → pose and placement → head/face → body and each surface → what it holds → the edges. About a third of sentences open on the position ("In the lower-left corner, …").
6. **Text**: only if something is meant to be read. Place, look and exact string in double quotes, in its own script. Distant text is "blurred, too small to read". Chart axes and legends are text too.
7. **Lighting gets its own sentence**: source, direction, quality, shadows and highlights.
8. **Close** with one sentence on the whole frame: balance, palette, style, mood. Only one.

Throughout: present tense, third person; no "masterpiece / 8K / highly detailed"; hedge what is uncertain ("appears to
be", "a notebook or a tablet"); colours always with a modifier (deep navy, warm terracotta, never bare "blue"); give the
material (brushed metal, matte PLA with fine layer lines, frosted glass); enumerate, never "various items"; small counts
as words; people by observable surface (build, posture, gaze, hair, each garment) and age as a life stage, never years;
objects by class unless the user named the brand; everything physically coherent (shadows away from the light,
reflections match, scale consistent).

## An edit: change exactly what was named, at full strength (image → image)

Governing rule: **edit exactly the attribute(s) the user named, push each to an unmistakable degree, hold everything
else at input fidelity.** Two symmetric failures: *leakage* (a sharpen that re-grades colour, a background change that
"cleans up" something unmentioned) and *under-editing* (a result one could mistake for the input).

- Lead with the operation ("Replace the background with …"), written by someone holding only the input image(s).
- **Say what stays without repainting it**: one blanket clause by type and position ("keep the person, pose, clothing and framing unchanged"). Describing a kept thing in detail makes the model regenerate it and drift.
- **Identity is the hardest invariant**: a face and its accessories, a product's exact design, markings and count, the rendering medium (photo stays photo). When identity comes from a reference image, **point at that image** ("the spool from image 2"), do not describe it in words.
- **Several inputs**: image 1 is the canvas whose composition and size survive; the others supply material. Say each image's role and what is taken from it. Refer by position (`image 2`); describe each one individually.
- **Only what was asked**: do not fix unmentioned defects. When something is removed or moved, say what the newly exposed area shows so the result stays physically coherent. Canvas extension is named as outpainting, and the new ratio follows the direction (extend right → wider).
- **Text in the image is literal**: exact characters in quotes, monolingual, in the image's existing language unless the user named another; text you cannot commit to is not added.
- Before sending, check: every visible element is either the target or covered by the keep clause; the change is unmistakable; every quoted string is exactly what should be painted.
- A new picture **of** this subject (a photo shoot, a poster from a product shot) is construction, not an edit: design scene, light, layout to a publishing standard; scale the effort to what was asked.

## Stills for AI video (first frames, keyframes)

Same observer description; the motion prompt that animates it follows `references/video-prompts.md` (five slots:
subject, motion, scene, spatial framing, camera). Motion prompts describe **movement only** (the first frame
already carries the look). One character = one fixed reference image across every generation. rea-video's
`plan --rewrite-prompts` writes model-specific prompts from a breakdown (`references/reverse.md`).

## Cost and library habits

- **Shrink reference images before a paid edit API**: APIs bill reference images by pixel count; a 12 MP phone photo costs far more with no gain. Send a ~0.2–1 MP copy (EXIF rotation applied, never upscaled); keep the original.
- Default to the cheapest quality tier for drafts; raise only the chosen frame.
- **Log every generation** in `P/build/images.jsonl`: `{"file", "model", "prompt", "refs", "ratio", "quality", "seed", "cost_usd", "date"}`. Then any image can be regenerated or varied ("reuse"), the bill is known, and credits are complete. Real or stock images keep their licence lines in `film/assets/<kind>/CREDITS.md` as before.
- Write prompt and settings into the PNG too when the tool allows (text chunks), so the file explains itself.