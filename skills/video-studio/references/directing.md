# Directing: decide the film before building it

The engines make pixels. This page is the director's job that comes **before** them and the checks that come
**after**: what the film says, how it is told, what is on screen at each word, which pictures, footage and music
earn a place, and what leaves the building with it. Read it at stage 1 (brief) and again at stage 8 (preview).

Distilled from: **shorts-kit** (`SK=$V/howznguyen_shorts-kit`: rules from a Vietnamese knowledge channel that went 0 → 120k
views in two months, each rule kept with the failure that produced it), **video-shotcraft** aesthetic rules,
**OpenMontage** taste / cinematic / b-roll / stock skills, **rea-video** breakdowns. Full sources, when a rule here is
not enough: `$SK/docs/soul/*.md`, `$SK/docs/flows/`, `$SK/docs/promo/`, `$SK/docs/shots/`,
`$V/OpenMontageInc_OpenMontage/skills/{meta,creative}/`.

**Read by stage** (do not load it all at once when a stage needs one part):
brief → §0–2 and §7 for promos · script → §3–4 · storyboard → §5 · building → §6, §8 · finish → §9, §11 · after posting → §10.

Tags: **[hard]** platform, law or licence · **[craft]** a lesson paid for by a broken video · **[default]** a taste, change it per channel.

## 0. Three orderings that are rules [craft]

1. **Facts before words.** No sentence is written before its claim has a source (§4). Writing first and sourcing later
   is how a good-sounding sentence survives with nothing behind it.
2. **Visual language before words.** For every claim decide *what is on screen* when it is said, and check the licence
   of that picture, before scripting. A claim with no picture (a word, a year, a ratio) needs a visual type
   (§6) or the topic is not buildable yet.
3. **Script final → voice → storyboard → scenes.** Scene length comes from the real voice (`build/voice.timing.json`),
   never set by hand. Editing text after TTS means TTS again.

**A step is done when there is evidence on disk, not when a command exits 0.** Open the file, look at the frame,
read the transcript of the voice.

## 1. Brief: the decisions, written down

`brief.md` (made by `project.py init`) carries, before any build:

| Decision | Good | Weak |
|---|---|---|
| **One sentence** the viewer can repeat after watching | "Sợi tơ là nhựa rỉ ra khi đầu phun đi qua chỗ trống; hạ nhiệt và rút nhựa sẽ chặn nó." | "video về stringing" |
| **Flow** (§2) and the shape you rejected, with why | "H. Explain it; rejected A (the three causes are not independent)" | none |
| **Design read** + three dials 1–10 | "Workshop explainer, calm authority, warm; variance 4, motion 5, density 4" | "modern, clean, cinematic" |
| **Visual language** per claim (§6) | "temp → macro of nozzle ooze (3D kit); retraction → cut-away hot end" | "nice visuals" |
| Promo only: **objective, one measure, CTA in exact words, mandatories, placement** (§7) | "Feed ad: pain in 2 s, ZORVA mark by 5 s, CTA 'Xem bảng màu ở zorva3d.com'" | "make an ad" |
| **Deliverables** matrix | master 9:16 60 s + 15 s cutdown + cover + caption + pinned comment | "a video" |

Mood words do not constrain pixels: translate them. "Epic" = wide frames, 8 s+ shots, score with a crescendo;
"moody" = dark grade, low fill, 6 s+ holds, ambient bed; "intimate" = 40–50 mm, shallow depth, no music under dialogue.
The word "cinematic" alone is banned in a brief. Test of the design read: could this film belong to any other topic
after swapping the title? Then it is too generic.

Dials: high motion + low density → short kinetic beats; low motion + high density → stable frames, long readable
holds; high variance → each scene family needs an anchor (recurring type, palette, framing or sound motif).

## 2. Story shape (flow)

Skeleton of every short [craft]: **Hook** (a question + one concrete number or image in the first 2–3 s, no greeting)
→ **Body** (the flow's beats) → **Payoff** (adds one new thing: a consequence, a reversal, or the hook's answer; never
a recap) → **Share/CTA** (one line, fixed wording per channel) → **Hold** 3–4 s on the last frame, music already at 0.

Pick a flow; do not default to "3 reasons" (one channel ran it seven videos in a row and it became a mould).
Each has a file with beats, when to use, traps: `$SK/docs/flows/<letter>-*.md`.

| Flow | Shape | Use when |
|---|---|---|
| A Three reasons | hook → 1/2/3 → payoff | three truly independent causes |
| B Trace back | a repeated claim → who said it first → link by link → measurement or nothing | a viral claim |
| C One journey | one move A → B, facts arrive as you pass them | a route, a process (filament: spool → nozzle → layer) |
| D Side by side | two things at true scale, belief vs measurement | a comparison (PLA vs PETG, H3C vs U1) |
| E The picture lies | the depiction contradicts the measurement | marketing photos, "rendered" prints |
| H Explain it | problem → build layer by layer → hardest part explained → what to remember | a mechanism (why layers, why stringing) |
| K Argument | a sentence everyone says → how many holes → each named → verdict | a wrong common belief |
| M Change one word | a sentence in the viewer's head → the label is the fault → change it → limits | a technique viewers can apply |
| O Reading a graph | a character feels it → name it → place it on ONE chart | a phenomenon on a curve (temperature vs strings) |
| S Name the feeling | familiar scene → its name → why → origin | a feeling viewers lack a word for |
| Chain of fixes | impossible fact → "Nhưng… Thế là bạn…" × 10–14 → one reversal → "Chúc mừng bạn, bạn đã … X" | how something was invented, built, fixed, designed or made (`formats/the-la-ban.md`) |

Also in the folder: F crossing the border, G recurring deadline, I record changed, J what was lost, L news explainer,
N talking to one person, P empty world late reveal, Q line and two clocks, R one moment then pull out, T old story new face.
You may invent a shape: write **two candidates**, pick one, record why the other lost. A flow without spoken
numbering needs another "where am I" marker: a visible destination, a countable chain, years on an axis, the order
of questions.

**Tension: a correct script can still be flat** [craft]
1. The hook asks; the answer of the **whole film** is held until the evidence is in. Small questions between scenes are answered at once (viewers leave at "lát nữa sẽ rõ").
2. Every scene ends with a pull (a question, an unexplained detail, a consequence not yet told). Test: read only the last sentence of each scene; if the viewer swiped now, would they lose anything?
3. Evidence first, name after. A scene that opens with its own conclusion turns the rest into illustration.
4. The payoff never recaps; summary cards are the frame's job.
5. Every film has at least one **moment**: a person, a place, a time, an action, told slower than the rest.
6. Rhythm needs contrast: one long sentence that builds, then a short one that hits.

**The viewer knows nothing** [craft]: a term is defined *aloud* in plain words at first use (or not used); a proper
noun says what it is at first use ("PETG, loại nhựa dẻo dai hơn PLA"); at most 2 dates per scene; no three sentences
in a row opening with the same word; no abstract-noun endings ("Điều còn lại là niềm tin.") that carry nothing.

## 3. Writing for the ear (and for a Vietnamese TTS)

- **The full stop is the editing tool.** Pauses, caption breaks and cuts land on `.` `!` `?`. Commas, colons and dashes make **no pause** in most engines, so rhythm is the distance between full stops. Split a long sentence; do not lean on commas.
- **No colon, dash or "v.v." in spoken text.** It shows in the captions and sounds like reading an outline ("Lỗi thứ nhất: nhiệt độ." → "Lỗi đầu tiên là nhiệt độ.").
- **One idea, one sentence; a beat is two sentences**: what you look at, then what it does. Every number gets a sentence that makes it visible ("Cứ 100 cuộn bán ra thì 38 cuộn là PLA.").
- **Banned wrappers**: hype adjectives next to a number ("đỉnh của chóp", "không thể tin nổi"), essay joints ("hơn nữa", "bên cạnh đó"), trailer wrappers ("bạn có biết", "hãy cùng tìm hiểu", "trong video hôm nay"). Greetings and "follow/like" are banned **in the hook only**.
- **Sentence length (Vietnamese, word = syllable, measured on 1,266 sentences of six large knowledge channels)**: median about 16 syllables, mechanism sentences up to about 25, sentences of ≤ 7 syllables about 1 in 8. Your own p90 is not a ceiling. "Talking to one person" (flow N) and mascot banter run much shorter (median ~8): set the register per film.
- **Two maps, never hand-edited text**: `read`/`pronounce.json` changes only what is spoken; the caption keeps the real spelling ("Stringing"). Write numbers the way the engine reads them right, and test dates, decimals, ranges, units once per engine.
- **Read the whole script with one voice setting**; non-deterministic engines give a different reading per request. Unchanged lines are not re-spoken (`tts.py script` already caches).
- **Tempo scales do not convert between engines.** Change engine → reset speed to 1.0 and listen. One speed knob only. Tempo follows what the eye must read: slower when photos, tables or dense text are on screen.
- **Check the voice for loops**: a local engine can repeat a phrase ("lãnh sự Anh lãnh sự Anh") and pass every numeric check. `script_check.py P --audio` transcribes and flags 1–3 word runs repeated 3×. Fix by **rewriting the line**, not re-rolling.
- **Voice identity**: changing the voice changes the channel; never two voices for one role, old films pin their engine and voice.

`python3 $S/script_check.py P` lints `build/voice.json` for all of the above (exit 1 on errors, warnings explained).

## 4. Facts: a ledger, not a feeling [craft]

Every number or claim said or shown must be checkable. Per project, `build/facts.json`:
`[{"id":"f1","claim":"PLA in ở 190–220 °C","value":"190–220 °C","status":"verified","source":"https://…","checked":"2026-12-16"}]`.

- `verified` = the source page itself was opened and the value read there (not a search summary, not a listicle). `contested` = real but sources disagree: on screen only with its `caveat`. `unverified` = not on screen, not in the voice.
- Superlatives carry their definition ("bền nhất" in what test?). Hypotheses say so. Statements about the present carry a date.
- Brand claims (±0.02 mm, "kiểm định", "giao toàn quốc") are claims too: if the user has not confirmed them, they are `unverified` and stay out, or the user confirms in writing (`"source": "user, 2026-12-16"`).
- A contrast ("một cái để khoe, một cái để đếm") needs both sides **named aloud earlier** and a record that supports the relationship, not just the numbers.
- Moving a candidate to `verified` is the user's step or a checked source, never the agent's own promotion. Lines cite ids: `{"text": "...", "facts": ["f1"]}`; `script_check.py` warns on a line with a number and no fact, and fails on a cited fact that is not `verified`.

## 5. Storyboard: one row per camera shot, approved before scene code

Written **after** the voice exists, against `voice.timing.json`. In `build/storyboard.json` (or the EDL `note`):
`{"id":"s03","line":4,"anchor":"rỉ ra","size":"CU","angle":"eye","camera":"slow push 1.00→1.06","onScreen":"nozzle oozing over gap","text":null,"transition":"continuous","sfx":null}`

- **Shot size** `WS` (where, how big) · `MS` (the thing in its place: explaining) · `CU` (this detail: the number, the button) · `ECU` (the one thing; once per film). Never three shots in a row at one size; neighbours differ by a step. **Escalate** WS→MS→CU as the claim sharpens; **punch** MS→ECU on the naming word; **release** CU→WS for the turn or the end. Open on WS or CU, never MS; end at a different size than the opening. 9:16 is narrow: make a WS taller (stack, tilt down) rather than zooming out.
- **Angle**: eye (honest, default) · high (under review, a list from above) · low (power, reveal, product as hero) · top (a decision on a table) · tilt (tension before a turn). Text close-ups stay frontal and level.
- **Every shot moves** ("static" is not a camera value); a held image still gets a push or drift.
- **Anchor the change to the word that names it** ("phân tử fade in on *phân tử*"), never to a typed second. Shots join end to end; 1–1.5 s per shot is the densest that still reads.
- **What must be read gets time**: one image one idea ≥ 5 s, two images to compare ≥ 8 s, a table or timeline ≥ 6 s, a brand mark holds still ≥ 1 s. Declare the hold, do not stretch by hand.
- **One world, many framings**: when two shots show the same place, prefer `continuous` over `cut`.
- Named motion recipes with frame parameters: `$SK/docs/shots/<group>/<card>.md` (camera, typography, ui-entrance, rhythm, transition, effects, opening, outro, data, interaction, sfx) and `$SC/references/shots/`. Name the card in the row when a shot is one.

## 6. Picture rules

**Visual types** (pick per claim, several per film; rules per type in `$SK/docs/visuals/<type>.md`): `text-as-image`
(one sentence fills the frame, the camera moves inside it) · `timeline` (the stage is years, axis to scale) ·
`archive-plate` (a real artefact, still, provenance on frame) · `news-photo` · `b-roll` (anchored to sentences) ·
`illustrated-scene` (one drawn world, stay in it) · `satellite-map` / `globe` (the claim lives on the ground) ·
`talking-head` (words as said, effects off the face) · `3d-explainer` (one low-poly world, moving camera, labels pinned
to objects) · `gif`. Our own: the profile's isometric art (`plugins/art/iso.js`), the z3d model turntable.

**Motion** [craft] (with `$SC/references/aesthetic-rules.md`, read before building a generated film)
- **Breathe**: key information holds still ≥ 1 s after it lands; a batch entrance ends with 0.5 s of stillness; the opening hero move gets ≥ 3 s. First drafts are almost always too fast: budget holds when timing.
- **Acceleration, not speed**: no linear moves; batch entrances speed up, tied to a physical metaphor (dealing cards), never uniform staggers.
- **One move per shot**; each technique (fly-in, stack, flip) is the hero only once per film; cut repeated shots and taglines.
- **The look grows from the product**: fonts, sizes, spacing, radii and colours from the brand's own system (the profile/style plugin); templates and cards lend motion and rhythm, never their skin.
- **Speed floor**: no move lands at zero speed (a plain ease-in-out does); blend a linear tail (GSAP `power1.out` or a custom ease; Remotion `camEase(t, 0.34)` in `$SK/src/shared/motion`). After landing, keep **coasting slowly in the same direction**.
- Drift needs one monotonic axis; sine on both axes stops twice per cycle.
- **Cut on motion**: the next shot opens in the same direction the last one moved. Zoom-in → zoom-out across a cut is a jolt.
- Voice-tied moves use exact interpolation that lands on the word; springs only for things that appear on their own (chips, a red X).
- No flash on every cut; save it for big beats. Whole-frame beat hits ≤ 3 per film, ≥ 16 beats apart.
- Continuous values (camera, background) are one function of the **cumulative** time; the background stays **outside** the per-scene fade or the frame dims at every seam.
- Cheap depth: film grain + vignette, parallax factors per layer (e.g. 0.18 / 0.45 / 0.9). No full-frame blur at 1080×1920.
- **Drawn characters and acting** (mascots, illustrated worlds, action beats): `animation.md` — beat end states, base → texture → edge on every surface, snap-then-hold pops, exposure on twos, hit-stop. Its scope note says which rule wins where.

**On-frame text never repeats the running caption** [craft]. It carries only what the voice does not: a label
(`1904`, `BƯỚC 2`), a fact cut from the voice for length (`0,4 mm · 220 °C`), a whole-film count, or nothing. At most
**half the scenes** carry on-frame text; kicker ≤ 25 characters, headline ≤ 6 words; a headline that is a sentence goes.
Ask: can the ear catch this? Ears miss decimals, negatives, opposing pairs, years, foreign names, units.
Counting markers carry a name in the viewer's words (`BƯỚC 2 · HẠ NHIỆT`), never the builder's metaphor.

**Truth in pictures** [hard]: graphics drawn *onto* the subject (an arrow with a measurement, a red X at the spot),
not floated as cards. Scale is true or labelled "không theo tỉ lệ". Evidence is cropped and brightened evenly, nothing
more. No fake headlines, documents or interfaces standing in for a point (a UI mock of the user's own site is fine when
it copies the real one). If you reframe a shot a third time, it has nothing in it: drop it. Check the darkest and
blandest frame, not the prettiest. A layer must be sharp along the whole move (source pixels ≥ screen pixels at the
deepest zoom; capture UI at 2×, hero elements at 4×).

**Captions** [default]: 2–4 words at a time following the voice, the spoken word highlighted, bold with outline;
inside the safe zone (this repo: text ends at y 1248 on 9:16, right column clear from x 927); a max width so the last
word never sits under the buttons; size content for its **final** scale after a camera push. Layout traps: `opacity: 0`
still takes space; unmounting reflows in one frame (give alternating blocks their own absolute layer); two blocks in
one place transition in sequence, never crossfade; numbers never wrap.

## 7. Promos and ads (product, brand, launch)

Gates in order, each answered in the brief [craft] (a launch film was built three times without them):
1. **Objective + one measure + CTA in exact words + mandatories + placement.**
2. **Placement sets the opening**: a feed ad has ~2 s: the pain on screen in large type by 2 s, the brand mark visible by 5 s. A launch film the viewer chose to open may hold the pain longer.
3. **Start from the user's pain, then the product is the turn.** A tour of features in order is not a promo. Show the **same situation before and after**, not a claim.
4. **2–3 concept routes** (one sentence + its key frame each); the user picks; the rejected ones stay in the brief.
5. **Animatic before scenes**: full length, plain cards, the real music on a measured beat grid, scratch voice (VieNeu draft). A stranger watches it once and must say the pain, the product and the benefit. Write their answer down.
6. **Deliverables matrix at the brief**; a cutdown is re-edited, not chopped (6 s = pain line, product, CTA). Another aspect ratio is re-composed, never cropped.

Clarity [craft]: **say it twice** (every spoken line also in large type: the film works muted); **one idea per
scene, ≥ 4 s**; plain words before product words ("giữ cho cuộn nhựa khô" before "hộp sấy 4 khe"); every counter carries
a label; a repetition beat is felt only if the first repeat holds ≥ 1.5 s; type ≥ 80 px for the scene's point, ≥ 40 px
for mock UI on 1080 wide. Picture: real UI = real captures (`$SC` rules); one hero in the opening; glints at most once
per shot, hero only, clipped to the corner radius; no camera shake in a bright UI promo; end at the film's energy peak.
Sound: impacts ~9 dB under full scale, one sound per cut, sound design after picture lock (`$SK/docs/promo/sound.md`).

## 8. Choosing pictures, footage and music

**Real, stock or generated** (`$V/OpenMontageInc_OpenMontage/skills/creative/broll-planning.md`)

| Need | Prefer |
|---|---|
| The user's product, printer, shop, own UI | **their real files or a capture**; never generated in its place |
| Real-world establishing, people in real places, motion textures (waves, traffic) | stock (Pexels / Pixabay / Openverse) |
| An abstract mechanism, a metaphor, a world that does not exist | code (HyperFrames/three.js/iso art) or a generated image |
| Historical or archival | archives with a stated licence |

Stock query = **2–4 keywords, subject first, plus a POV word** (`drone`, `aerial`, `macro`, `top-down`, `OTS`,
`handheld`, `locked-off`, `timelapse`, `slow motion`). Score each hit 1–5 (relevance, POV match, resolution ≥ the deepest
zoom, composition, style fit); use ≥ 3, otherwise re-query with synonyms, switch provider, then generate. A wrong POV
costs more than a wrong grade: re-query, do not crop. Footage for a 9:16 film: search portrait first.

**Licence order** [hard]: PD / CC0 → CC BY (attribution verbatim, as text) → ask first for CC BY-SA → **never NC**.
A scan of an old painting carries the photographer's licence. Never use search-engine image results. Rejected items
are recorded with the reason. No released commercial music, no remix, no "it's only 10 s"; a platform's in-app library
is valid only inside that app (export without music, add it there). "Royalty-free" sites carry re-uploads: record the
track URL and licence, not just the title.

Levels, EQ that clears the voice, SFX timing and shapes, BPM/key choice and music-generation prompts: `references/sound.md`.

**Music bed** [craft]: measure the loudness of **the segment that plays** (`ffmpeg -t <len> -i bed.mp3 -af ebur128 -f null -`),
not the whole song; the bed level belongs to a track, not to the channel. A flat pad sounds quieter than a plucked track
at the same LUFS. Lowering the bed makes the voice louder after normalisation: fix once. A play-once bed sets a hard
ceiling (`length − hold ≤ bed`); a loop must be a **whole number of bars** (measure BPM, 60–80 ms fades at the seam) and
a building track is looped from its first ~40 s with ~2 s crossfades. End with an even fade to 0, then the hold.
Cinematic: 60–90 BPM, dynamic, drop the music for 3–5 s at the key reveal. Ambient room tone under narration pauses
gives presence.

**SFX** [default]: 4–5 per short at most (a meme video loses authority), where the **situation** is funny or the reveal
lands, anchored to a word, never over a sentence or an exclamation; normalise each file (~−20 LUFS) before levels.
Sound phrase on the key reveal: riser → impact → sparkle. One sound per cut, never stacked; repeated sounds alternate
two samples. Foley before decoration: a real action gets its real sound.

**Generated images**: write the prompt as in `references/image-prompts.md` (observer description for a new picture;
attribute-disentangled instruction for an edit).

## 9. Hand-off: what leaves with the video

A short is done when `out/` holds: the upload file (`finish.py`), a **cover**, `caption.txt`, `pinned-comment.txt`.
`python3 $S/handoff.py P` checks them and makes the cover test.

- **Cover** is its own composition, never a frame with a running caption. The profile grid crops 9:16 to about 1:1.29 (263 px lost top and bottom on 1920) and shows it ~200 px wide: one **absurd** number (not the biggest) + about three words + a red line that opens a gap without the answer. No logo. A line with a quantifier ("nhất", "gần như") keeps it or stays off. Read it aloud and ask "meaning what?". Check at 200 px.
- **caption.txt**: line 1 = a debatable claim ≤ 100 characters (it is the YouTube title); then a mechanism line + an evidence line (date and number); 3–5 hashtags, channel tag first. Pre-empt any alternative number in the description.
- **pinned-comment.txt**: every CC BY attribution verbatim (generated from `CREDITS.md`, never retyped), modifications ("cut and looped"), facts that did not fit. Post it at publishing time.
- Encode: limited range yuv420p, BT.709 tags, 48 kHz AAC, faststart (`export.py`/`finish.py`). Never pipe an encode into `head`. Probe the final file.

## 10. Distribution notes (TikTok, one account, observed) [craft]

- Views were bimodal: posts either got the For You feed (94–100 % of their traffic) or ~0. The best explanation was the **account's share of feed-ineligible posts**, not each video's quality. Read **each video's** traffic-source split; above ~50 % For You = in the feed, below ~10 % = blocked. A post still at ~0 % For You after 24 h: delete it (and re-post if worth it).
- Re-posting works only if the original never reached the feed. Never post private "to flip later" (that is a duplicate upload). Upload from the web, not a phone transfer. TikTok does not autosave drafts.
- Topics close to the channel's niche carried it; off-niche topics got a few hundred views. No kit picks the topic.
- Full investigation, with the dead hypotheses: `$SK/docs/lessons/for-you-distribution.md`.

The assistant never uploads; the user posts. After posting, ask for the numbers (screenshots), compare with earlier
films of the same flow, and record what changed and why (project notes or memory), not by feel.

## 11. Review at stage 8 (before showing the user)

Go through, mark `✓` or `✗ (frame)`:
- Hook: moving picture + first words or title in ≤ 2 s; the film's question is not answered in the hook.
- Each scene's last line pulls; the payoff adds something; hold 3–4 s at the end.
- No on-frame text copies the caption; ≤ half the scenes carry text; type sizes by job.
- Shot sizes vary (no three alike); every move has a speed floor and lands on its word; no shake; beat hits ≤ 3.
- Every number on screen or in the voice has a `verified` fact; nothing invented about the user's brand.
- Bed measured on the played segment; SFX ≤ 5 and not over sentences; voice transcribed with no loops.
- Watch a 5 fps contact strip of the whole film and a 15 fps strip around each cut (`look.py`), not only single frames.
- Drawn films: the detail pass of `animation.md` §10 (base/texture/edge, two eye highlights, far limbs lighter, contact shadow, frame 0 not empty).
- For films > 20 s: an independent reviewer in a clean context against this list plus `$SC/references/final-review.md`.