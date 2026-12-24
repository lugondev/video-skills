#!/usr/bin/env python3
"""Studio plugins: a profile is a character's whole identity (name, mascot, colours, motion, sounds); pick one per video or remember it.

    studio.py list     [profiles|mascots|styles|art] [--json]
    studio.py resolve  [DIR] [PICK] [--user NAME]         what would be used, and why
    studio.py apply    DIR   [PICK] [--user NAME]         pin it in project.json + build film/assets/plugins/ (+ the sound track)
    studio.py prefer   PICK  [--user NAME]                remember a requester's choice ("" forgets one)
    studio.py prefs                                       show what is remembered
    studio.py new      profile|mascot|style ID [--from ID] [--images DIR] [--name N] [--mascot ID] [--partner ID] [--style ID]
    studio.py image    PROFILE [--pose wave] [--who all|lead|partner] [-o FILE]    transparent PNG of the character (default: the profile's avatar.png)
    studio.py check    [ID ...]                           validate plugins
    studio.py gallery  [-o FILE]                          page to see and hear every profile, mascot, pose and style
    studio.py videos   [PROFILE] [list|show|next|set|add] the profile's video list: topics, ideas, progress (videos.py)
    studio.py ui       [-o FILE] [--open]                 dashboard of this computer: profiles, video lists, mascots, styles, voices, tools, engines, skills, projects

PICK = [--profile ID|none] [--mascot ID|none] [--style ID]. --mascot / --style replace that part of the profile.
Order, first hit wins: flag > project.json > remembered for this user > plugins/defaults.json.
Own plugins are made in ~/.config/video-studio/plugins. Cues and sounds of a film: DIR/build/mascot.json.
Switching = `apply DIR --profile X` then render again; the film itself does not change.
Style can also be a LumReels style: --style lumreels:<id>.
"""
import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile

import sfx_kit

HERE = os.path.dirname(os.path.abspath(__file__))
BUILTIN = os.path.join(HERE, "..", "plugins")
HOME = os.environ.get("VIDEO_STUDIO_HOME") or os.path.expanduser("~/.config/video-studio")
USER = os.path.join(HOME, "plugins")
PREFS = os.path.join(HOME, "prefs.json")
LUM = os.path.join(HERE, "..", "vendor", "lumtekvn_lumreels", "templates", "guidance")
KINDS = {"profile": "profiles", "mascot": "mascots", "style": "styles"}
PARTS = ("mascot", "style")
STANDARD = ["idle", "wave", "point", "pointUp", "thumbsUp", "success", "celebrate", "laugh", "surprised",
            "think", "idea", "fail", "sad", "angry", "shrug", "talk",
            "nod", "shakeHead", "listen", "present", "explain", "jump", "dance", "scared", "sleepy", "love", "facepalm", "bow"]
QUIET = ("idle", "talk", "listen", "explain")  # poses that make no signature sound
IMG = (".png", ".webp", ".svg", ".jpg", ".jpeg")


def read(p, default=None):
    if default is not None and not os.path.exists(p):
        return default
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        sys.exit(f"{p} is not valid JSON: {e}")


def write(p, doc):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")


def text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def plugins(kind):
    """id -> manifest; a user plugin with the same id replaces the built-in one."""
    out = {}
    for root in (BUILTIN, USER):
        base = os.path.join(root, KINDS[kind])
        for pid in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            p = os.path.join(base, pid, kind + ".json")
            if os.path.exists(p):
                out[pid] = {**read(p), "id": pid, "dir": os.path.dirname(os.path.realpath(p)), "user": root is USER}
    return out


def exists(kind, pid):
    if pid == "none" and kind != "style":
        return
    if kind == "style" and pid.startswith("lumreels:"):
        sid = pid.split(":", 1)[1]
        if not re.fullmatch(r"[\w-]+", sid) or not os.path.exists(os.path.join(LUM, sid + ".md")):
            sys.exit(f"no LumReels style '{sid}' — list: node vendor/lumtekvn_lumreels/cli.mjs templates")
        return
    have = plugins(kind)
    if pid not in have:
        sys.exit(f"no {kind} '{pid}' — have: {', '.join(have)}{', none' if kind != 'style' else ''}")


def resolve(a):
    """Walk the layers; inside one layer a directly named mascot/style beats the one its profile brings."""
    d = getattr(a, "dir", None)
    layers = [(vars(a), "asked"), (read(os.path.join(d, "project.json"), {}) if d else {}, "project"),
              (read(PREFS, {}).get(a.user, {}), f"remembered for {a.user}"), (read(os.path.join(BUILTIN, "defaults.json")), "default")]
    out = {}
    for kind in KINDS:
        for doc, why in layers:
            val, prof = doc.get(kind), doc.get("profile")
            if not val and prof == "none" and kind == "mascot":
                val = "none"
            elif not val and prof and prof != "none":
                exists("profile", prof)
                val, why = plugins("profile")[prof].get(kind), f"profile {prof}, {why}"
            if val:
                exists(kind, val)
                out[kind] = {"id": val, "why": why}
                break
    return out


def character(got):
    """The resolved profile, keeping only what fits the mascot and style really used."""
    pid = got["profile"]["id"]
    p = {} if pid == "none" else plugins("profile")[pid]
    p = p and {**p, "_own": p["mascot"] == got["mascot"]["id"]}
    if p and not p["_own"]:
        m = plugins("mascot").get(got["mascot"]["id"], p)
        # another mascot plays the lead: it speaks with ITS voice (mascot.json "voice"), never with a fallback
        p = {**p, "mascot": got["mascot"]["id"], "mascot_options": {}, "tts": {"same_as": m["voice"]} if m.get("voice") else {}, "name": m["name"]}
    if p and p["style"] != got["style"]["id"]:
        p = {**p, "colors": {}}
    return p


def partner(p):
    """The second character of a profile, as a profile of its own; {} when there is none."""
    q = p.get("partner")
    if not q or not p.get("_own"):
        return {}
    return {"name": plugins("mascot")[q["mascot"]]["name"], **q, "dir": p["dir"], "user": p["user"], "id": p.get("id"), "role": "partner"}


def file_id(path):
    """Short fingerprint of a file's bytes (a voice clip): the same clip anywhere gets the same id."""
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:10]


def voice(c, seen=()):
    """The voice a character really speaks with. One character = one voice in every profile and film:
    tts.same_as "PROFILE" or "PROFILE/partner" borrows that character's voice (clip, calibration, fx, speed);
    a character without tts speaks with its mascot's voice (mascot.json "voice"). Only "read" and "sample" stay local.
    Returns the tts dict plus "_dir" (where its files are) and "_owner" ("zorva3d/lead"), or {} when it has none."""
    if not c:
        return {}
    t = c.get("tts") or {}
    if not t.get("ref") and not t.get("voice") and not t.get("same_as") and not t.get("own"):
        mv = plugins("mascot").get(c.get("mascot"), {}).get("voice")
        if mv and mv != f"{c.get('id')}/{c.get('role', 'lead')}":
            t = {**t, "same_as": mv}
    if t.get("same_as"):
        key = t["same_as"] if "/" in t["same_as"] else t["same_as"] + "/lead"
        if key in seen:
            sys.exit(f"tts.same_as goes round in a circle: {' -> '.join(seen + (key,))}")
        pid, who = key.split("/", 1)
        p = plugins("profile").get(pid) or sys.exit(f"tts.same_as: no profile '{pid}'")
        if who not in ("lead", "partner"):
            sys.exit(f"tts.same_as '{key}': after '/' comes lead or partner")
        owner = {**p, "role": "lead"} if who == "lead" else partner({**p, "_own": True})
        if not owner:
            sys.exit(f"tts.same_as '{key}': {pid} has no partner")
        if owner.get("mascot") != c.get("mascot"):
            sys.exit(f"tts.same_as '{key}' is the voice of mascot {owner.get('mascot')}, not of {c.get('mascot')}")
        got = voice(owner, seen + (key,))
        return {**got, **{k: t[k] for k in ("read", "sample") if k in t}} if got else {}
    return {**t, "_dir": c["dir"], "_owner": f"{c.get('id')}/{c.get('role', 'lead')}"} if t else {}


def voice_files(t):
    """The clip(s) a voice is cloned from -> fingerprints, to know when a calibration no longer matches its files."""
    out = {}
    for k in ("ref", "base"):
        if t.get(k) and os.path.exists(os.path.join(t["_dir"], t[k])):
            out[k] = file_id(os.path.join(t["_dir"], t[k]))
    return out


def options(p):
    anim = p.get("animation", {})
    return {**p.get("mascot_options", {}), "motion": {k: anim[k] for k in ("energy", "speed", "bounce") if k in anim}}


def sounds(p, names):
    """name -> samples: the profile's own file if it has one, else its synthesised voice."""
    snd, files, out = p.get("sound", {}), p.get("sfx", {}), {}
    for n in names:
        if files.get(n):
            out[n] = sfx_kit.load(os.path.join(p["dir"], files[n]))
        elif n in sfx_kit.MOTIF and n not in files:
            out[n] = sfx_kit.sound(n, snd.get("timbre", "wood"), snd.get("pitch", 1))
    return out


def script(p, plan, role="lead"):
    """Film cues -> final cues of one role: keep its own ("who"), expand "intro"/"outro" from the profile, fill {name}."""
    out = []
    for c in plan.get("cues", []):
        who = c.get("who", "lead")
        if who not in ("lead", "partner", "both"):
            sys.exit(f'build/mascot.json: "who" is lead, partner or both, not "{who}"')
        if who not in (role, "both"):
            continue
        c = {k: v for k, v in c.items() if k != "who"}
        if c["do"] in ("intro", "outro"):
            base = p.get(c["do"]) or [{"at": 0, "do": {"intro": "enter", "outro": "wave"}[c["do"]]}]
            out += [{**x, "at": round(c["at"] + x["at"], 3)} for x in base]
        else:
            out.append(dict(c))
    for c in out:
        if c.get("say"):
            c["say"] = c["say"].replace("{name}", p.get("name", ""))
    return sorted(out, key=lambda c: c["at"])


def track(plan, cast):
    """One WAV, as long as the film, with a signature sound on every reaction. idle/talk are silent; "sfx": false or a name overrides."""
    if not plan.get("duration"):
        sys.exit('build/mascot.json needs "duration" (seconds)')
    out = []
    for i, (p, cues) in enumerate(cast):
        ev, last = [], -1
        for c in cues:
            n = c.get("sfx", c["do"])
            if n and n not in QUIET and c["at"] - last >= .3:
                ev.append((c["at"], n))
                last = c["at"]
        if i == 0:
            ev += [(s["at"], s["do"]) for s in plan.get("sounds", [])]
        kit = sounds(p, {n for _, n in ev})
        miss = sorted({n for _, n in ev} - set(kit) - {n for n, f in p.get("sfx", {}).items() if not f})
        if miss:
            sys.exit(f"no sound named {', '.join(miss)} — have: {', '.join(sfx_kit.MOTIF)}")
        out += [(at, kit[n]) for at, n in ev if n in kit]
    return sfx_kit.wav(sfx_kit.mix(out, plan["duration"])), len(out)


def data_uri(p):
    with open(p, "rb") as f:
        return f"data:{'font/woff2' if p.endswith('.woff2') else mimetypes.guess_type(p)[0] or 'image/png'};base64," + base64.b64encode(f.read()).decode()


def mascot_js(m, opts=None, role=None):
    """The JS that makes mascot m available to the runtime (rig code, or inlined pose images) and casts it in a role."""
    man = {k: v for k, v in m.items() if k not in ("dir", "user")}
    man["options"] = {**man.get("options", {}), **(opts or {})}
    if m["type"] == "images":
        man["images"] = {k: data_uri(os.path.join(m["dir"], v)) for k, v in m["images"].items()}
        code = ""
    else:
        code = text(os.path.join(m["dir"], m.get("rig", "rig.js")))
    return code + f"\nVideoMascot.use({js(man)}, {js(role)});\n"


def js(doc):
    return json.dumps(doc, ensure_ascii=False).replace("</", "<\\/")


def art_js(style):
    """The illustration set, in the colours of the style."""
    cols = style.get("art")
    return text(os.path.join(BUILTIN, "art", "iso.js")) + (f"\nVideoArt.theme({js(cols)});\n" if cols else "\n")


def recolor(p):
    cols = p.get("colors", {})
    return ":root {\n" + "".join(f"  --vs-{k}: {v};\n" for k, v in cols.items()) + "}\n" if cols else ""


def style_css(m):
    """style.css with its fonts inlined: the film needs no network and every Vietnamese accent is there."""
    out = ""
    for f in m.get("fonts", []):
        p = next((q for q in (os.path.join(m["dir"], "fonts", f + ".css"), os.path.join(BUILTIN, "fonts", f + ".css")) if os.path.exists(q)), None)
        if not p:
            sys.exit(f"style {m['id']}: no fonts/{f}.css")
        out += re.sub(r"url\(['\"]?(?!data:|http)([^)'\"]+)['\"]?\)", lambda x: f"url({data_uri(os.path.join(os.path.dirname(p), x[1]))})", text(p))
    return out + text(os.path.join(m["dir"], "style.css")) + ".vs-panel { background: " + m.get("art", {}).get("P2", "#e8e4da") + "; border-radius: var(--vs-radius); overflow: hidden; }\n"


def cmd_list(a):
    res = {}
    if a.what in (None, "art"):
        res["art"] = re.findall(r"^  A\.(\w+) = ", text(os.path.join(BUILTIN, "art", "iso.js")), re.M)
    for kind, plural in KINDS.items():
        if a.what in (None, plural, kind):
            res[plural] = [{"id": k, "name": v.get("title") or v["name"], "about": v.get("about", ""), "from": "user" if v["user"] else "built-in"} for k, v in plugins(kind).items()]
    if a.json:
        return print(json.dumps(res, ensure_ascii=False, indent=1))
    for k, rows in res.items():
        print(k)
        if k == "art":
            print("  " + " ".join(rows))
            continue
        for r in rows:
            print(f"  {r['id']:<14} {r['name']} — {r['about']}" + ("  [user]" if r["from"] == "user" else ""))
    if "profiles" in res:
        print("  none           no character, only a style")
    if "mascots" in res:
        print("  none           no mascot in this video")
    if "styles" in res:
        print("  lumreels:<id>  100+ LumReels styles (that engine makes the film)")


def cmd_resolve(a):
    print(json.dumps(resolve(a), ensure_ascii=False))


def cmd_apply(a):
    pp = os.path.join(a.dir, "project.json")
    if not os.path.exists(pp):
        sys.exit(f"no project.json in {a.dir} — run project.py init NAME first")
    got = resolve(a)
    pid, mid, sid = (got[k]["id"] for k in KINDS)
    p = character(got)
    plan = read(os.path.join(a.dir, "build", "mascot.json"), {})
    anim = p.get("animation", {})
    two = partner(p)
    out = os.path.join(a.dir, "film", "assets", "plugins")
    lum = sid.startswith("lumreels:")
    st = {} if lum else plugins("style")[sid]
    code = text(os.path.join(BUILTIN, "runtime.js")) + art_js(st)
    if mid != "none":
        code += mascot_js(plugins("mascot")[mid], {**options(p), **read(pp).get("mascot_options", {})}, "lead")
    if two:
        code += mascot_js(plugins("mascot")[two["mascot"]], options(two), "partner")
    code += f"window.VS_STYLE = {js({'id': sid, **st.get('motion', {}), **{k: anim[k] for k in ('ease', 'dur') if k in anim}, **({'draw': st['draw']} if st.get('draw') else {})})};\n"
    code += f"window.VS_PROFILE = {js({'id': pid, **{k: p.get(k, '') for k in ('name', 'tagline')}, 'phrases': p.get('phrases', {}), 'partner': {k: two.get(k, '') for k in ('name', 'phrases')} if two else None})};\n"
    cast = [(p, script(p, plan) if mid != "none" else [])] + ([(two, script(two, plan, "partner"))] if two else [])
    if plan.get("cues"):
        code += f"window.VS_CUES = {js(dict(zip(('lead', 'partner'), (c for _, c in cast))))};\n"
    css = "/* LumReels owns the look of this film */\n" if lum else style_css(st) + recolor(p)
    os.makedirs(out, exist_ok=True)
    for name, body in (("plugins.js", code), ("plugins.css", css)):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(f"/* generated by studio.py apply: profile={pid} mascot={mid} style={sid}. Do not edit. */\n" + body)
    if plan:
        data, n = track(plan, cast)
        with open(os.path.join(out, "mascot-fx.wav"), "wb") as f:
            f.write(data)
        print(f"sound: {n} cues → {out}/mascot-fx.wav")
    write(pp, {**read(pp), "profile": pid, "mascot": mid, "style": sid})
    for kind in KINDS:
        print(f"{kind}: {got[kind]['id']}  ({got[kind]['why']})")
    if two:
        print(f"partner: {two['mascot']} ({two['name']})")
    elif any(c.get("who") == "partner" for c in plan.get("cues", [])):
        print("WARN this choice has no partner: cues with who=partner are left out, so check the dialogue still makes sense")
    print(f"ok {out}/plugins.js, plugins.css")
    if lum:
        print(f"route: LumReels, guidance {os.path.realpath(os.path.join(LUM, sid.split(':', 1)[1] + '.md'))}")
    elif st.get("guide"):
        print("style guide: " + st["guide"])
    if st.get("draw"):  # the style bible for drawn films (references/animation.md §2): paste it verbatim into the scene file
        print("style draw: " + json.dumps(st["draw"], ensure_ascii=False))
    for k in ("music", "voice"):
        if p.get(k):
            print(f"{k}: {p[k]}")


def cmd_prefer(a):
    if a.profile is None and a.mascot is None and a.style is None:
        sys.exit("nothing to remember: pass --profile, --mascot or --style")
    doc = read(PREFS, {})
    me = doc.setdefault(a.user, {})
    if a.profile:  # a new character replaces earlier single choices
        me.clear()
    for kind in KINDS:
        v = getattr(a, kind)
        if v:
            exists(kind, v)
            me[kind] = v
        elif v == "":
            me.pop(kind, None)
    write(PREFS, doc)
    print(json.dumps({a.user: me}, ensure_ascii=False))


def cmd_prefs(a):
    print(json.dumps(read(PREFS, {}), ensure_ascii=False, indent=1))


def cmd_new(a):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.id) or a.id == "none":
        sys.exit("ID: lowercase letters, digits and '-' (not 'none')")
    dst = os.path.join(USER, KINDS[a.kind], a.id)
    if os.path.exists(dst):
        sys.exit(f"{dst} exists — not overwriting")
    name = a.name or a.id.replace("-", " ").title()
    if a.kind == "profile":
        if a.images:
            cmd_new(argparse.Namespace(**{**vars(a), "kind": "mascot"}))
            a.mascot = a.id
        src = plugins("profile").get(a.source or "tegu-maker") or sys.exit(f"no profile '{a.source}' to copy")
        doc = {**{k: v for k, v in src.items() if k not in ("id", "dir", "user", *(["partner"] if a.mascot or a.partner else []))}, "title": name, "name": name, "about": f"from {src['id']}", "image": "avatar.png"}
        for part in PARTS:
            if getattr(a, part):
                exists(part, getattr(a, part))
                if getattr(a, part) != doc[part]:
                    doc.update({"mascot_options": {}, "tts": {}} if part == "mascot" else {"colors": {}})
                doc[part] = getattr(a, part)
        if a.partner:
            exists("mascot", a.partner)
            doc["partner"] = {"name": plugins("mascot")[a.partner]["name"], "mascot": a.partner, "sound": {"timbre": "robot"}}
        # the copy keeps the SAME voices: it links them (tts.same_as) instead of copying the clips, so they can never drift apart
        if doc.get("tts") and doc.get("mascot") == src.get("mascot"):
            doc["tts"] = {"same_as": voice({**src, "role": "lead"}).get("_owner", src["id"] + "/lead")}
        if doc.get("partner", {}).get("tts") and doc["partner"].get("mascot") == src.get("partner", {}).get("mascot"):
            doc["partner"] = {**doc["partner"], "tts": {"same_as": voice(partner({**src, "_own": True})).get("_owner", src["id"] + "/partner")}}
        shutil.copytree(src["dir"], dst, ignore=shutil.ignore_patterns("voices", "videos.json"))
        write(os.path.join(dst, "profile.json"), doc)
        cmd_image(argparse.Namespace(id=a.id, pose="wave", who="all", output=None))
    elif a.images:
        if a.kind != "mascot":
            sys.exit("--images is for mascots and profiles")
        pics = {os.path.splitext(f)[0]: f for f in sorted(os.listdir(a.images)) if f.lower().endswith(IMG)}
        pics = {next((s for s in STANDARD if s.lower() == k.lower()), k): f for k, f in pics.items()}
        if "idle" not in pics:
            sys.exit(f"{a.images} needs idle.png; other poses by name: {', '.join(STANDARD[1:])}")
        os.makedirs(dst)
        for f in pics.values():
            shutil.copy(os.path.join(a.images, f), dst)
        write(os.path.join(dst, "mascot.json"), {"name": name, "about": "", "type": "images", "viewBox": "0 0 1000 1000", "images": pics})
    else:
        src = plugins(a.kind).get(a.source or {"mascot": "nozzle", "style": "clean-dark"}[a.kind]) or sys.exit(f"no {a.kind} '{a.source}' to copy")
        shutil.copytree(src["dir"], dst)
        mp = os.path.join(dst, a.kind + ".json")
        write(mp, {**{k: v for k, v in read(mp).items() if k != "id"}, "name": name, "about": f"copy of {src['id']}"})
        if a.kind == "mascot" and src["type"] == "rig":
            rp = os.path.join(dst, src.get("rig", "rig.js"))
            body = text(rp).replace(f"register('{src['id']}'", f"register('{a.id}'")
            with open(rp, "w", encoding="utf-8") as f:
                f.write(body)
    print(f"ok {dst}")


def cmd_check(a):
    bad, voices = 0, {}
    for pid, m in plugins("profile").items():  # who speaks with which voice, over ALL profiles (a conflict can involve one not asked about)
        for c in filter(None, ({**m, "role": "lead"}, partner({**m, "_own": True}))):
            t = voice(c)
            if t:
                voices.setdefault(c["mascot"], {}).setdefault(t["_owner"], []).append(f"{pid}/{c['role']}" + (" (own)" if (c.get("tts") or {}).get("own") else ""))
    for kind in KINDS:
        for pid, m in plugins(kind).items():
            if a.ids and pid not in a.ids:
                continue
            err, note = [], ""
            if not m.get("name"):
                err.append("name missing")
            if kind == "profile":
                for part in PARTS:
                    v = m.get(part, "")
                    if v not in plugins(part) and not (part == "style" and v.startswith("lumreels:")):
                        err.append(f"{part} '{v}' does not exist")
                two = m.get("partner", {})
                if two and two.get("mascot") not in plugins("mascot"):
                    err.append(f"partner.mascot '{two.get('mascot')}' does not exist")
                for who in filter(None, (m, two)):
                    if who.get("sound", {}).get("timbre", "wood") not in sfx_kit.TIMBRES:
                        err.append(f"sound.timbre must be one of {', '.join(sfx_kit.TIMBRES)}")
                    err += [f"{f} missing" for f in (*who.get("sfx", {}).values(), who.get("tts", {}).get("ref"), who.get("tts", {}).get("base")) if f and not os.path.exists(os.path.join(m["dir"], f))]
                for c in filter(None, ({**m, "role": "lead"}, partner({**m, "_own": True}))):
                    t = voice(c)
                    cal = t.get("calibrated") or {}
                    if cal.get("files") and cal["files"] != voice_files(t):
                        err.append(f"{c['role']}: voice clip changed since tts.py calibrate {t['_owner'].split('/')[0]}; calibrate again")
                    err += [f"{k}: unknown pose {c['do']}" for k in ("intro", "outro") for c in who.get(k, []) if c["do"] not in STANDARD + ["enter", "exit"]]
                if not os.path.exists(os.path.join(m["dir"], m.get("image", "avatar.png"))):
                    err.append(f"no picture yet: studio.py image {pid}")
                vids = __import__("videos")
                err += vids.problems(vids.load(m))
                note = " & ".join(w["mascot"] for w in (m, two) if w.get("mascot")) + f" + {m.get('style')}"
            elif kind == "style":
                css = os.path.join(m["dir"], "style.css")
                body = text(css) if os.path.exists(css) else err.append("style.css missing") or ""
                err += [f"{v} missing in style.css" for v in ("--vs-bg", "--vs-ink", "--vs-accent", ".vs-bg", ".vs-title", ".vs-text", ".vs-card", ".vs-caption") if v not in body]
                dr = m.get("draw", {})
                err += [f"draw.{k} must be one of {ok}" for k, ok in (("exposure", (1, 2, 3)), ("preset", ("editorial", "brush", "doodle", "lowpoly", "flat"))) if k in dr and dr[k] not in ok]
                if len(dr.get("palette", [])) > 6:
                    err.append("draw.palette: at most 6 colours + ink")
            elif m.get("type") == "images":
                err += [f"image {f} missing" for f in m.get("images", {}).values() if not os.path.exists(os.path.join(m["dir"], f))]
                if "idle" not in m.get("images", {}):
                    err.append("idle image missing")
                note = f"{len(m.get('images', {}))} poses, others use the nearest one"
            elif m.get("type") == "rig":
                rp = os.path.join(m["dir"], m.get("rig", "rig.js"))
                body = text(rp) if os.path.exists(rp) else err.append("rig.js missing") or ""
                if body and f"register('{pid}'" not in body:
                    err.append(f"rig does not call VideoMascot.register('{pid}', …)")
                if re.search(r"Date\.now|Math\.random|requestAnimationFrame|setInterval|setTimeout", body):
                    err.append("rig uses a clock or Math.random: frames must depend on t only")
                miss = [p for p in STANDARD if body and not re.search(rf"\b{p}\s*:", body)]
                note = f"no {', '.join(miss)} (nearest pose is used)" if miss else f"all {len(STANDARD)} standard poses"
            else:
                err.append('type must be "rig" or "images"')
            bad += bool(err)
            print(f"{'FAIL' if err else 'ok  '} {kind} {pid}  " + ("; ".join(err) or note))
    for mid, owners in voices.items():
        if a.ids and mid not in a.ids and not any(u.split("/")[0] in a.ids for us in owners.values() for u in us):
            continue  # one mascot = one voice everywhere, unless a profile says on purpose that it is another character
        shared = {o: users for o, users in owners.items() if not all(u.endswith("(own)") for u in users)}
        if len(shared) > 1:
            bad += 1
            print(f"FAIL voice  mascot {mid} speaks with {len(shared)} different voices: " + "; ".join(f"{o} in {', '.join(u)}" for o, u in shared.items())
                  + f". Point the others at one: \"tts\": {{\"same_as\": \"{next(iter(shared))}\"}} (or \"own\": true for a different character on the same rig)")
        elif owners:
            print(f"ok   voice  mascot {mid}: " + "; ".join(f"{o} ({', '.join(u)})" for o, u in owners.items()))
    sys.exit(1 if bad else 0)


def chrome():
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chrome"):
        if shutil.which(c):
            return c
    sys.exit("needs Google Chrome to draw the picture")


def cmd_image(a):
    exists("profile", a.id)
    p = plugins("profile").get(a.id) or sys.exit("that profile has no character")
    two = partner({**p, "_own": True})
    if a.who == "partner" and not two:
        sys.exit(f"profile {a.id} has no partner")
    show = [w for w in ((p if a.who != "partner" else None), (two if a.who != "lead" else None)) if w]
    if a.who != "all" and not a.output:
        sys.exit("give -o FILE for a picture of one character")
    out = os.path.abspath(a.output or os.path.join(p["dir"], p.get("image", "avatar.png")))
    roles = ("lead", "partner")[:len(show)]
    wide = 1024 if len(show) == 1 else 1500
    cue = js([{"at": 0, "do": "idle"}, {"at": .1, "do": a.pose}])
    page = f"""<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:transparent;overflow:hidden}}div{{position:absolute;top:0;left:0;width:1024px;height:1000px}}#partner{{left:740px;width:800px;top:90px;height:910px}}</style>{"".join(f'<div id="{r}"></div>' for r in roles)}
<script>{(text(os.path.join(BUILTIN, "runtime.js")) + "".join(mascot_js(plugins("mascot")[w["mascot"]], options(w), r) for w, r in zip(show, roles))).replace("</script", "<\\/script")}</script>
<script>for (const role of {js(roles)}) VideoMascot.mount(document.getElementById(role), {{role, autoSeek: false, shadow: false, cues: {cue}}}).seek(1.5)</script>"""
    with tempfile.TemporaryDirectory() as t:
        with open(os.path.join(t, "p.html"), "w", encoding="utf-8") as f:
            f.write(page)
        subprocess.run([chrome(), "--headless", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000", f"--window-size={wide},1024",
                        "--user-data-dir=" + os.path.join(t, "c"), "--screenshot=" + out, "file://" + os.path.join(t, "p.html")], capture_output=True, timeout=60)
    print(f"ok {out}" if os.path.exists(out) else sys.exit("Chrome made no picture"))


def sfx_uris(p, names):
    return {n: "data:audio/wav;base64," + base64.b64encode(sfx_kit.wav(s, 24000)).decode() for n, s in sounds(p, names).items()}


def cmd_gallery(a):
    ms, ss = plugins("mascot"), plugins("style")
    styles = {k: {"name": v["name"], "about": v.get("about", ""), "css": style_css(v), "art": v.get("art", {})} for k, v in ss.items()}
    page = text(os.path.join(BUILTIN, "gallery.html"))
    code = text(os.path.join(BUILTIN, "runtime.js")) + art_js({}) + "".join(mascot_js(m) for m in ms.values())
    start = resolve(argparse.Namespace(profile=None, mascot=None, style=None, user=a.user))
    ps = {}
    for k, v in plugins("profile").items():
        pic = os.path.join(v["dir"], v.get("image", "avatar.png"))
        two = partner({**v, "_own": True})
        names = STANDARD + ["enter", "exit", "title", "cut"]
        ps[k] = {"partner": two and {**{f: two.get(f) for f in ("name", "about", "mascot", "animation", "sound", "phrases")}, "options": options(two), "sfx": sfx_uris(two, names)}, **{f: v.get(f) for f in ("title", "name", "tagline", "about", "mascot", "style", "animation", "sound", "colors", "phrases")}, "options": options(v),
                 "image": data_uri(pic) if os.path.exists(pic) else "",
                 "sfx": sfx_uris(v, names)}
    info = {"profiles": ps, "mascots": {k: {"name": v["name"], "about": v.get("about", "")} for k, v in ms.items()}, "styles": styles, "start": {k: v["id"] for k, v in start.items()}}
    page = page.replace("/*CODE*/", code.replace("</script", "<\\/script")).replace("/*INFO*/null", js(info))
    out = os.path.abspath(a.output or os.path.join(HOME, "gallery.html"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, fn, pick=False, **kw):
        p = sp.add_parser(name, **kw)
        p.set_defaults(fn=fn)
        if pick:
            p.add_argument("--profile")
            p.add_argument("--mascot")
            p.add_argument("--style")
        p.add_argument("--user", default="me", help="whose remembered choices (default: me)")
        return p

    p = cmd("list", cmd_list)
    p.add_argument("what", nargs="?", choices=[*KINDS.values(), *KINDS, "art"])
    p.add_argument("--json", action="store_true")
    cmd("resolve", cmd_resolve, True).add_argument("dir", nargs="?")
    cmd("apply", cmd_apply, True).add_argument("dir")
    cmd("prefer", cmd_prefer, True)
    cmd("prefs", cmd_prefs)
    p = cmd("new", cmd_new)
    p.add_argument("kind", choices=list(KINDS))
    p.add_argument("id")
    p.add_argument("--from", dest="source")
    p.add_argument("--images", help="folder of idle.png, wave.png, … (mascot, or profile: makes both)")
    p.add_argument("--mascot", help="profile: its mascot")
    p.add_argument("--style", help="profile: its style")
    p.add_argument("--partner", help="profile: a second mascot")
    p.add_argument("--name")
    p = cmd("image", cmd_image)
    p.add_argument("id")
    p.add_argument("--pose", default="wave", choices=STANDARD)
    p.add_argument("--who", default="all", choices=["all", "lead", "partner"])
    p.add_argument("-o", "--output")
    cmd("check", cmd_check).add_argument("ids", nargs="*")
    cmd("gallery", cmd_gallery).add_argument("-o", "--output")
    vids = __import__("videos")
    p = cmd("videos", vids.run, epilog=vids.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("args", nargs="*", metavar="[PROFILE] [ACTION] [ID]")
    p.add_argument("--topic")
    p.add_argument("--topic-title", help="add: makes the topic when it does not exist")
    p.add_argument("--status", choices=vids.STATUS)
    p.add_argument("--first", choices=["yes", "no"], help="mark it as one of the first to make")
    for k in vids.FIELDS:
        if k != "status":
            p.add_argument("--" + k)
    p = cmd("ui", lambda a: __import__("dashboard").build(a))
    p.add_argument("-o", "--output")
    p.add_argument("--open", action="store_true", help="open it in the browser")
    p.add_argument("--projects", help="folder of film projects (default: media/content above the skill)")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()