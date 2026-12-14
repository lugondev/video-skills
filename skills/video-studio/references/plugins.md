# Studio plugins: mascot and video style

`S` = this skill's scripts. Two independent choices per video, both plugins, both switchable without touching the film.

| | Built-in | The user's own (wins on the same id) |
|---|---|---|
| Mascot | `plugins/mascots/<id>/` (`tegu`, `nozzle`) | `~/.config/video-studio/plugins/mascots/<id>/` |
| Style | `plugins/styles/<id>/` (`maker-paper`, `clean-dark`, `pop-color`) | `~/.config/video-studio/plugins/styles/<id>/` |

`none` = no mascot. `lumreels:<id>` = a LumReels style (that engine then makes the film, see `engines.md`).

## Choosing

First hit wins: **asked now** (flag) > **`project.json`** > **remembered for this requester** (`~/.config/video-studio/prefs.json`) > **`plugins/defaults.json`**.

```bash
python3 $S/studio.py list
python3 $S/studio.py resolve [P]                              # what would be used, and why
python3 $S/studio.py gallery                                  # writes a live picker page; open it for the user
python3 $S/studio.py apply P --mascot nozzle --style clean-dark   # pin in project.json, (re)build P/film/assets/plugins/
python3 $S/studio.py prefer --mascot tegu --style maker-paper     # remember; --user lan for another requester
```

- The request names one ("dùng Nozzle", "không cần mascot", "nền tối") → pass it as a flag, don't ask.
- Your own memory or the user's instructions state a preference that `studio.py prefs` lacks → pass it as a flag and say where it came from.
- `resolve` answers `default` for something the film will show → ask once, in one question: the mascots (default first, plus none) and the styles. `remembered`, `project` or "you pick" → use it and say which in one line.
- Save with `prefer` only when the user says it is standing ("từ giờ", "luôn dùng", "nhớ"). One video's choice stays in its `project.json`.
- Memorials, formal or customer work, footage that stands by itself: propose `none`.

## Using the mascot in a HyperFrames film

```html
<link rel="stylesheet" href="assets/plugins/plugins.css" />
<script src="assets/plugins/plugins.js"></script>
<script src="assets/plugins/mouth-voice.js"></script>        <!-- only with a voice -->
…
<div id="mascot" style="position:absolute;left:0;bottom:300px;width:1080px;height:925px"></div>
<script>
  VideoMascot.mount(document.getElementById("mascot"), {
    cues: [
      { at: 0, do: "enter", side: "bottom", pose: "wave" },
      { at: 0.8, do: "wave", say: "Xin chào!" },
      { at: 3, do: "point" },
      { at: 9, do: "exit", side: "right" },
    ],
    mouth: window.VS_MOUTH && VS_MOUTH.voice,
  });
</script>
```

- It follows `hf-seek` by itself: no GSAP tween on the mascot's inside. Moving or scaling the host `#mascot` with GSAP is fine. In a scene that starts later, pass `at: <scene start>` (cues then count from there).
- Remotion: `VideoMascot.mount(el, { autoSeek: false, cues })` once, then `.seek(frame / fps)` in an effect.
- Standard poses, the same for every mascot: `idle wave point pointUp thumbsUp success celebrate laugh surprised think idea fail sad angry shrug talk`, plus `enter` / `exit` with `side: left|right|bottom`. A mascot without a pose uses its nearest one, so write cues with these names only and never name the character in code.
- `say` = speech bubble, `\n` breaks a line, about 14 characters per line. Leave free room above the head, or skip bubbles when captions show the same words.
- Framing, the same for every mascot: the figure stands on the host's bottom edge and fills about its lower 80%; the top 20% is for `?`, `!`, bulb and bubble. Put titles above that 80% line, and the next mascot will not cover them either.
- Timing: land a reaction 0.1–0.2 s after the word that causes it; hold a pose ≥ 1 s; `idle` or `talk` between reactions. One strong reaction (`celebrate`, `surprised`) per beat of the story.
- The mascot never covers captions, faces or the product. Keep it inside the platform safe zone.
- Options for one video go in `project.json`, then `apply` again: `"mascot_options": {"wear": ["glasses", "belt"]}` (tegu: `glasses`, `goggles`, `belt`). `shadow: false` when it stands over footage.
- Overlay on footage edited elsewhere: a film with only the mascot on a transparent root, `hyperframes render --format webm` (or `mov`), then ffmpeg-skill `overlay.py`.

### Lip sync

```bash
python3 $S/mouth.py P/film/assets/audio/voice.wav -o P/film/assets/plugins/mouth-voice.js [--at 0.5]
```
Reads the sound (loudness, vowel colour), so Vietnamese works; it needs the voice alone, not the mix. Poses still play while it talks.

## Using the style

`plugins.css` gives `--vs-bg --vs-ink --vs-accent --vs-accent2 --vs-muted --vs-card --vs-radius --vs-font-head --vs-font-body` and the classes `vs-bg vs-title vs-text vs-card vs-caption`. `window.VS_STYLE` gives `ease` and `dur` for entrances. Take every colour, font and entrance ease from these, so `apply --style` restyles the whole film. Fonts are inlined from `plugins/fonts/` (Montserrat, Inter, with Vietnamese; OFL); a style can add its own in `<style>/fonts/<name>.css` and name it in `style.json` → `fonts`. `style.json` → `guide` describes mood, motion and sound: follow it.

## Adding plugins

```bash
python3 $S/studio.py new mascot bee --images ~/Desktop/bee     # idle.png, wave.png, … (transparent, square, same scale and feet position)
python3 $S/studio.py new mascot cat --from nozzle              # code rig to redraw: full motion and lip sync
python3 $S/studio.py new style my-brand --from clean-dark      # then edit style.css + style.json
python3 $S/studio.py check
```

| Type | From | Motion |
|---|---|---|
| `images` | one picture per pose | pops, breathes, hops between pictures; no lip sync. Ready in minutes |
| `rig` | SVG drawn in `rig.js` from a character sheet | joints, blinking, lip sync. `VideoMascot.register(id, { POSES, mount(svg, opts) })`, where `mount` returns `{ duration, seek(t) }` |

A rig's `seek(t)` depends on `t` only: no clock, no `Math.random`, no state from the previous frame. After drawing one, look at all 16 poses in the gallery next to the reference sheet.
User plugins and prefs live outside the repo, so `update-repos.sh` and reinstalls never touch them.