# Studio plugins: profile, mascot, video style

`S` = this skill's scripts. A **profile** is one character's whole identity; a mascot and a style are the parts it is made of.
All three are plugins and switch without touching the film.

| | Built-in | The user's own (wins on the same id) |
|---|---|---|
| Profile | `plugins/profiles/<id>/` (`zorva3d` = Tegu & Nozzle in the zorva3d.com brand; solo: `tegu-maker`, `nozzle-lab`) | `~/.config/video-studio/plugins/profiles/<id>/` |
| Mascot | `plugins/mascots/<id>/` (`tegu`, `nozzle`) | `…/plugins/mascots/<id>/` |
| Style | `plugins/styles/<id>/` (`zorva`, `zorva-dark`, `maker-paper`, `clean-dark`, `pop-color`) | `…/plugins/styles/<id>/` |

`none` = no profile or no mascot. `lumreels:<id>` = a LumReels style (that engine then makes the film, see `engines.md`).

## What is in a profile (`profile.json`)

| Field | Gives the character |
|---|---|
| `title` | the profile's own label in lists (brand or channel) |
| `name`, `tagline`, `phrases` {hello, win, oops, bye} | its name and the lines it always says; `{name}` is filled in |
| `image` | `avatar.png`, transparent, for thumbnails, cards, channel icon (`studio.py image ID [--pose success]`) |
| `mascot`, `mascot_options` | the body; `wear`, and `colors` of the body: tegu `skin belly crest stripes spots line`, nozzle `accent body eyes brass` |
| `style`, `colors` | look of the whole frame; `colors` overrides single style colours: `bg ink accent accent2 muted card cap-ink cap-bg` |
| `animation` | `energy` (size of gestures), `speed` (how fast it changes pose), `bounce` (0 = exact, 1 = normal, 2 = rubbery); `ease`, `dur` for titles |
| `sound` {timbre, pitch}, `sfx` | its voice in sounds: `wood`, `bell`, `robot` or `soft` gives a full set, one sound per reaction, synthesised (no licence). `sfx: {"fail": "sfx/trombone.wav"}` replaces one with a file of the profile, `"fail": ""` silences it |
| `tts` | the spoken voice: `ref` (a clip in the profile's `voices/`), `fx`, `speed`, `read`, `sample` (see `tts.md`). **One mascot = one voice**: a second profile with the same character writes `"tts": {"same_as": "zorva3d"}` (or `"zorva3d/partner"`) instead of copying clips; `mascot.json` `"voice"` says whose voice a mascot has when a profile gives none. `studio.py check` fails when one mascot has two voices (`"own": true` = on purpose, another character on the same rig) |
| `music`, `voice` | direction for the bed (`find-audio.py`) and the narration: follow them |
| `intro`, `outro` | signature entrance and goodbye: cues counted from where the film puts them |

| `partner` | an optional second character: `name`, `mascot`, `mascot_options`, `animation`, `sound`, `sfx`, `phrases`, `intro`, `outro` of its own. `mascot_options.look` (−1…1) turns the eyes, so the two face each other |

| `videos.json` (own file next to it) | the profile's video list, see §Video list |

Keep a profile recognisable: the same intro, outro, phrases, colours and sounds in every video. Change `cues`, not the profile, for one film.

## Choosing

First hit wins: **asked now** (flag) > **`project.json`** > **remembered for this requester** (`~/.config/video-studio/prefs.json`) > **`plugins/defaults.json`**.
In one place, a directly named mascot or style replaces that part of the profile.

```bash
python3 $S/studio.py list
python3 $S/studio.py resolve [P]                        # what would be used, and why
python3 $S/studio.py list art                           # names of the illustrations
python3 $S/studio.py gallery                            # writes a page to see and hear everything; open it for the user
python3 $S/studio.py apply P --profile nozzle-lab       # pin in project.json, (re)build P/film/assets/plugins/
python3 $S/studio.py prefer --profile tegu-maker        # remember; --user lan for another requester
```

- The request names one ("dùng Nozzle", "không cần mascot", "nền tối") → pass it as a flag, don't ask.
- Your own memory or the user's instructions state a preference that `studio.py prefs` lacks → pass it as a flag and say where it came from.
- `resolve` answers `default` for something the film will show → ask once, in one question: the profiles (default first, plus none). `remembered`, `project` or "you pick" → use it and say which in one line.
- Save with `prefer` only when the user says it is standing ("từ giờ", "luôn dùng", "nhớ"). One video's choice stays in its `project.json`.
- Memorials, formal or customer work, footage that stands by itself: propose `none`.
- After editing a profile, or the cues, run `apply P` again (`--profile ID` too when its mascot or style changed).

## Using it in a HyperFrames film

1. Write the performance in `P/build/mascot.json`; never name the character in it:

```json
{"duration": 20,
 "cues": [{"at": 0.1, "do": "intro"}, {"at": 3, "do": "talk"}, {"at": 5, "do": "surprised"}, {"at": 18, "do": "outro"}],
 "sounds": [{"at": 4.9, "do": "title"}]}
```

2. `studio.py apply P` → `plugins.css`, `plugins.js` (with the cues) and `mascot-fx.wav` (every signature sound on one track, as long as the film).
3. In the film, once:

```html
<link rel="stylesheet" href="assets/plugins/plugins.css" />
<script src="assets/plugins/plugins.js"></script>
<script src="assets/plugins/mouth-voice.js"></script>        <!-- only with a voice -->
…
<div id="mascot" style="position:absolute;left:0;bottom:700px;width:1080px;height:800px"></div>
<audio id="mascot-fx" src="assets/plugins/mascot-fx.wav" data-start="0" data-duration="20" data-volume="0.5" data-track-index="8"></audio>
<script>
  VideoMascot.mount(document.getElementById("mascot"), { mouth: window.VS_MOUTH && VS_MOUTH.voice });
</script>
```

- **Two characters** (profile with `partner`): give each its own element, `VideoMascot.mount(el)` and `VideoMascot.mount(el2, { role: "partner" })`. In the cues add `"who": "partner"` or `"both"` (no `who` = the lead). Both share `mascot-fx.wav`. One speaks, the other listens (`idle`, `think`, a nod of a reaction): never both at full energy except at the payoff. Make one voice file and one mouth track per character (`mouth.py lead.wav … --name lead`), and put the caption on the speaker's side.
- On 1080x1920, two characters fit at: lead `left:-50px;top:385px;width:800px;height:685px`, partner `left:520px;top:445px;width:560px;height:625px`, title from 296 px (two lines of 84 px), captions from 1096 px.
- A profile without a partner hides that element and drops its cues (`apply` warns): `<html data-cast="duo|solo|none">` lets the CSS re-centre the lead.
- It follows `hf-seek` by itself: no GSAP tween on the mascot's inside. Moving or scaling the host `#mascot` with GSAP is fine. In a scene that starts later, pass `at: <scene start>` (cues then count from there).
- Remotion: `VideoMascot.mount(el, { autoSeek: false })` once, then `.seek(frame / fps)` in an effect; play `mascot-fx.wav` with `<Audio>`.
- Standard poses, the same for every mascot (28): `idle wave point pointUp thumbsUp success celebrate laugh surprised think idea fail sad angry shrug talk`, and for dialogue `nod` (agrees), `shakeHead` (no, finger wagging), `listen` (leans in while the other speaks), `present` (open palm toward the screen: "xem này"), `explain` (both hands, for long lines), `jump` (one hop, lands at ~0.7 s), `dance` (loop, notes), `scared` (shivers), `sleepy` (zzz, boring/slow), `love` (hearts), `facepalm` ("ôi trời"), `bow` (thanks, end card); plus `enter` / `exit` with `side: left|right|bottom`, and the profile's `intro` / `outro`. A mascot without a pose uses its nearest one (`nod`→`thumbsUp`, `present`→`point`, `explain`→`talk`, `jump`/`dance`→`celebrate`, `scared`→`surprised`, `sleepy`→`sad`, `love`→`laugh`, `facepalm`→`fail`, `bow`→`wave`).
- The listener's poses: `listen`, `nod`, `think`; the speaker's: `talk`, `explain`, `present`, `point`. Swap them on the line changes from `voice.timing.json`.
- `say` = speech bubble, `\n` breaks a line, about 14 characters per line. Skip bubbles when captions show the same words.
- Sound: each reaction plays its own; `idle`, `talk`, `listen` and `explain` are silent; `"sfx": false` on a cue mutes it, `"sfx": "idea"` swaps it. `sounds` adds `title` and `cut` (or any other name) anywhere. Two sounds closer than 0.3 s become one. Keep them under the voice (`data-volume` 0.35–0.5).
- `window.VS_PROFILE` has `name`, `tagline`, `phrases` for titles and end cards.
- Framing, the same for every mascot: the figure stands on the host's bottom edge and fills about its lower 80%; the top 20% is for `?`, `!`, bulb and bubble. Put titles above that 80% line, and the next mascot will not cover them either.
- Timing: land a reaction 0.1–0.2 s after the word that causes it; hold a pose ≥ 1 s; `idle` or `talk` between reactions. One strong reaction (`celebrate`, `surprised`) per beat of the story.
- The mascot never covers captions, faces or the product. Keep it inside the platform safe zone.
- One video only: `"mascot_options": {"wear": ["glasses", "belt"]}` in `project.json`, then `apply` again (tegu: `glasses`, `goggles`, `belt`). `shadow: false` when it stands over footage.
- Overlay on footage edited elsewhere: a film with only the mascot on a transparent root, `hyperframes render --format webm` (or `mov`), then ffmpeg-skill `overlay.py`.

### Lip sync

```bash
python3 $S/mouth.py P/film/assets/audio/voice.wav -o P/film/assets/plugins/mouth-voice.js [--at 0.5]
```
Reads the sound (loudness, vowel colour), so Vietnamese works; it needs the voice alone, not the mix. Poses still play while it talks.

## Using the style

`plugins.css` gives `--vs-bg --vs-ink --vs-accent --vs-accent2 --vs-muted --vs-card --vs-radius --vs-font-head --vs-font-body` and the classes `vs-bg vs-title vs-text vs-card vs-caption`. `zorva` / `zorva-dark` add `vs-data` (mono: settings, materials, URL), `vs-logo` (signature; box about 4.4 : 1; add `on-dark` / `on-paper` when it sits on a card of the other surface) and `--vs-lime`: these two styles share everything but the surface, so one film can be rendered on either. `window.VS_STYLE` gives `ease` and `dur` for entrances. Take every colour, font and entrance ease from these, so `apply --style` restyles the whole film. Fonts are inlined from `plugins/fonts/` (Archivo, Be Vietnam Pro, IBM Plex Mono, Montserrat, Inter, all with Vietnamese; OFL); a style can add its own in `<style>/fonts/<name>.css` and name it in `style.json` → `fonts`. `style.json` → `guide` describes mood, motion and sound: follow it. `style.json` → `draw` (optional) is the style bible for drawn films: preset, paper, ink, palette, line weight by depth, exposure, boil, film finish; `apply` prints it and puts it in `VS_STYLE.draw` (fields and meaning: `animation.md` §2).

## Illustrations (`VideoArt`)

28 animated drawings in the hand of zorva3d.com: isometric parts that print upward with a lime top layer, spools that turn, flat signs. They are in `plugins.js` for every style and take the style's colours; `zorva` uses the site's own.

```html
<div id="art1" style="position:absolute;left:130px;top:500px;width:720px;height:450px"></div>   <!-- 8 : 5 -->
<script>VideoArt.mount(document.getElementById("art1"), { name: "warp", at: 4.5, out: 7.2 });</script>
```

| For | Names |
|---|---|
| materials | `pla petg compare length drying` |
| what the part must do | `prototype load outdoor flex detail force gears` |
| printing and its faults | `printing warp stringing shift clean level measure batch` |
| buying, sending a file | `cart call delivery file quote cost unbox ask` |

- `rate: 2` plays a drawing twice as fast when the sentence is short.
- One drawing per idea, for as long as that idea is spoken (≥ 1.5 s; `printing` needs about 4 s, `level` and `clean` 2.5 s). Pick the drawing that shows what the sentence says, else none.
- It sits on its light panel (`.vs-panel`) on both surfaces, as on the site; `panel: false` only on paper. No shadow or frame around it.
- A missing subject: `VideoArt.define("name", (k, t, p) => …)` in the film, in the same box (160 × 100) and from the pen's parts only: `p.iso`, `p.box(at,x,y,z,w,d,h,p.orange|lime|paper|graphite,k(i))`, `p.spool`, `p.file`, `p.nozzle`, `p.path`, `p.pop`, `p.check`, `p.cross`, `p.text`. Outlines graphite 2.5–4, orange = the part, lime = the finished or second thing, a P3 ellipse as ground shadow. Reused twice → add it to `plugins/art/iso.js`.
- 1080x1920 with two characters and a drawing: title from 296 px, drawing 500–950 px, caption from 968 px, characters from 1010 px (lead `left:-30px;top:1010px;width:800px;height:640px`, partner `left:540px;top:1060px;width:540px;height:590px`).

## Adding plugins

```bash
python3 $S/studio.py new profile bee --name "Bee" --images ~/Desktop/bee   # pictures → mascot + profile in one go
python3 $S/studio.py new profile lava --from tegu-maker --style pop-color   # same body, new identity: edit profile.json, then `image lava`
python3 $S/studio.py new mascot bee --images ~/Desktop/bee     # idle.png, wave.png, … (transparent, square, same scale and feet position)
python3 $S/studio.py new mascot cat --from nozzle              # code rig to redraw: full motion and lip sync
python3 $S/studio.py new style my-brand --from clean-dark      # then edit style.css + style.json
python3 $S/studio.py new profile duo --mascot tegu --partner nozzle --style zorva   # two characters
python3 $S/studio.py check
```

| Type | From | Motion |
|---|---|---|
| `images` | one picture per pose | pops, breathes, hops between pictures; no lip sync. Ready in minutes |
| `rig` | SVG drawn in `rig.js` from a character sheet | joints, blinking, lip sync. `VideoMascot.register(id, { POSES, mount(svg, opts) })`, where `mount` returns `{ duration, seek(t) }` |

A new profile: ask for the name, the picture(s), 1–2 colours and three words of character, then fill every field from those; change at least body or body colours, `sound` and `intro` so it is not a twin of the one it was copied from. Show the gallery before using it.
Rigs get `options.motion` {energy, speed, bounce} and `options.colors`; image mascots use `energy` only.
A rig's `seek(t)` depends on `t` only: no clock, no `Math.random`, no state from the previous frame. After drawing one, look at all 28 poses in the gallery next to the reference sheet.
User plugins and prefs live outside the repo, so `update-repos.sh` and reinstalls never touch them.

## Video list

`videos.json` in the profile's active folder (the user's own profile wins over the built-in one, so ZORVA's list is `~/.config/video-studio/plugins/profiles/zorva3d/videos.json`, outside the repo; keep one copy): topics > videos, made one by one. A video has `id`, `title`, `questions` (the user's own wording and numbers), `flow` (`directing.md` §2), `say` (the one sentence), `show` (the picture or test), `status` (idea > script > making > done > posted), `first` (make early), `project`, `link`, `note`.

```bash
python3 $S/studio.py videos zorva3d                     # progress per topic + the next five
python3 $S/studio.py videos zorva3d next [--topic filament]
python3 $S/studio.py videos zorva3d show giau-seam
python3 $S/studio.py videos zorva3d set giau-seam --status making --project zorva-giau-seam
python3 $S/studio.py videos zorva3d add ID --topic thiet-ke --title "…" --say "…" --show "…"
```

- "Làm video tiếp theo" → `next`; "làm video <id>" → `show`. It fills the brief's one sentence, flow and visual language; the stages and approvals of SKILL.md §3 stay.
- `say` and `show` are drafts, not facts: every claim goes through `build/facts.json`, and is corrected here with `set` when it proves wrong.
- Keep it current yourself: `script` when the script is being written, `making` + `--project` after `project.py init`, `done` after `handoff.py` PASS, `posted` + `--link` when the user says it is up.
- New ideas from the user: into a fitting topic with `add`; same question as an existing video → add it to that video's `questions`.

## Dashboard

`studio.py ui [--open] [-o FILE] [--projects DIR]` writes `~/.config/video-studio/dashboard.html` (`scripts/dashboard.py`, template `plugins/dashboard.html`): every profile with its characters, voice (owner, linked or own, f0, factor, calibration, stale clip) and motion; the video lists, filtered by status; mascots animated with all poses clickable; styles rendered with their own CSS; LumReels list; installed tools with the command to fix what is missing; SKILL.md §2 routes and the vendored repos (git commit, sub-skills); other skills on the machine; film projects (cover/sheet, length, render state) and the reference docs. Search box filters everything. It reads the machine when built: run it again after a change. It also rebuilds `gallery.html` when a plugin is newer.
