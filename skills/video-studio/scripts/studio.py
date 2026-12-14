#!/usr/bin/env python3
"""Studio plugins: pick the mascot and the video style, per video, with remembered defaults.

    studio.py list     [mascots|styles] [--json]
    studio.py resolve  [DIR] [--mascot ID|none] [--style ID] [--user NAME]    what would be used, and why
    studio.py apply    DIR   [--mascot ID|none] [--style ID] [--user NAME]    pin it in project.json + build film/assets/plugins/
    studio.py prefer   [--mascot ID|none] [--style ID] [--user NAME]          remember a requester's choice ("" forgets one)
    studio.py prefs                                                           show what is remembered
    studio.py new      mascot|style ID [--from ID] [--images DIR] [--name N]  make a plugin in ~/.config/video-studio/plugins
    studio.py check    [ID ...]                                               validate plugins
    studio.py gallery  [-o FILE]                                              page to try every mascot, pose and style live

Order, first hit wins: flag > project.json > remembered for this user > plugins/defaults.json.
Switching = `apply DIR --mascot X` then render again; the film itself does not change.
Style can also be a LumReels style: --style lumreels:<id>.
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILTIN = os.path.join(HERE, "..", "plugins")
HOME = os.environ.get("VIDEO_STUDIO_HOME") or os.path.expanduser("~/.config/video-studio")
USER = os.path.join(HOME, "plugins")
PREFS = os.path.join(HOME, "prefs.json")
LUM = os.path.join(HERE, "..", "vendor", "lumtekvn_lumreels", "templates", "guidance")
KINDS = {"mascot": "mascots", "style": "styles"}
STANDARD = ["idle", "wave", "point", "pointUp", "thumbsUp", "success", "celebrate", "laugh", "surprised",
            "think", "idea", "fail", "sad", "angry", "shrug", "talk"]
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
    if pid == "none" and kind == "mascot":
        return
    if kind == "style" and pid.startswith("lumreels:"):
        sid = pid.split(":", 1)[1]
        if not re.fullmatch(r"[\w-]+", sid) or not os.path.exists(os.path.join(LUM, sid + ".md")):
            sys.exit(f"no LumReels style '{sid}' — list: node vendor/lumtekvn_lumreels/cli.mjs templates")
        return
    have = plugins(kind)
    if pid not in have:
        sys.exit(f"no {kind} '{pid}' — have: {', '.join(have)}{', none' if kind == 'mascot' else ''}")


def resolve(a):
    d = getattr(a, "dir", None)
    pj = read(os.path.join(d, "project.json"), {}) if d else {}
    mem = read(PREFS, {}).get(a.user, {})
    base = read(os.path.join(BUILTIN, "defaults.json"))
    out = {}
    for kind in KINDS:
        for val, why in ((getattr(a, kind), "asked"), (pj.get(kind), "project"), (mem.get(kind), f"remembered for {a.user}"), (base[kind], "default")):
            if val:
                exists(kind, val)
                out[kind] = {"id": val, "why": why}
                break
    return out


def data_uri(p):
    with open(p, "rb") as f:
        return f"data:{'font/woff2' if p.endswith('.woff2') else mimetypes.guess_type(p)[0] or 'image/png'};base64," + base64.b64encode(f.read()).decode()


def mascot_js(m, options=None):
    """The JS that makes mascot m available to the runtime (rig code, or inlined pose images)."""
    man = {k: v for k, v in m.items() if k not in ("dir", "user")}
    man["options"] = {**man.get("options", {}), **(options or {})}
    if m["type"] == "images":
        man["images"] = {k: data_uri(os.path.join(m["dir"], v)) for k, v in m["images"].items()}
        code = ""
    else:
        code = text(os.path.join(m["dir"], m.get("rig", "rig.js")))
    return code + f"\nVideoMascot.use({js(man)});\n"


def js(doc):
    return json.dumps(doc, ensure_ascii=False).replace("</", "<\\/")


def style_css(m):
    """style.css with its fonts inlined: the film needs no network and every Vietnamese accent is there."""
    out = ""
    for f in m.get("fonts", []):
        p = next((q for q in (os.path.join(m["dir"], "fonts", f + ".css"), os.path.join(BUILTIN, "fonts", f + ".css")) if os.path.exists(q)), None)
        if not p:
            sys.exit(f"style {m['id']}: no fonts/{f}.css")
        out += re.sub(r"url\(['\"]?(?!data:|http)([^)'\"]+)['\"]?\)", lambda x: f"url({data_uri(os.path.join(os.path.dirname(p), x[1]))})", text(p))
    return out + text(os.path.join(m["dir"], "style.css"))


def cmd_list(a):
    res = {}
    for kind, plural in KINDS.items():
        if a.what in (None, plural, kind):
            res[plural] = [{"id": k, "name": v["name"], "about": v.get("about", ""), "from": "user" if v["user"] else "built-in"} for k, v in plugins(kind).items()]
    if a.json:
        return print(json.dumps(res, ensure_ascii=False, indent=1))
    for k, rows in res.items():
        print(k)
        for r in rows:
            print(f"  {r['id']:<14} {r['name']} — {r['about']}" + ("  [user]" if r["from"] == "user" else ""))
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
    mid, sid = got["mascot"]["id"], got["style"]["id"]
    out = os.path.join(a.dir, "film", "assets", "plugins")
    lum = sid.startswith("lumreels:")
    st = {} if lum else plugins("style")[sid]
    code = text(os.path.join(BUILTIN, "runtime.js"))
    code += "\nVideoMascot.use(null);\n" if mid == "none" else mascot_js(plugins("mascot")[mid], read(pp).get("mascot_options"))
    code += f"window.VS_STYLE = {js({'id': sid, **st.get('motion', {})})};\n"
    css = "/* LumReels owns the look of this film */\n" if lum else style_css(st)
    os.makedirs(out, exist_ok=True)
    for name, body in (("plugins.js", code), ("plugins.css", css)):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(f"/* generated by studio.py apply: mascot={mid} style={sid}. Do not edit. */\n" + body)
    write(pp, {**read(pp), "mascot": mid, "style": sid})
    for kind in KINDS:
        print(f"{kind}: {got[kind]['id']}  ({got[kind]['why']})")
    print(f"ok {out}/plugins.js, plugins.css")
    if lum:
        print(f"route: LumReels, guidance {os.path.realpath(os.path.join(LUM, sid.split(':', 1)[1] + '.md'))}")
    elif st.get("guide"):
        print("style guide: " + st["guide"])


def cmd_prefer(a):
    if a.mascot is None and a.style is None:
        sys.exit("nothing to remember: pass --mascot and/or --style")
    doc = read(PREFS, {})
    me = doc.setdefault(a.user, {})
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
    if a.images:
        if a.kind != "mascot":
            sys.exit("--images is for mascots")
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
    bad = 0
    for kind in KINDS:
        for pid, m in plugins(kind).items():
            if a.ids and pid not in a.ids:
                continue
            err, note = [], ""
            if not m.get("name"):
                err.append("name missing")
            if kind == "style":
                css = os.path.join(m["dir"], "style.css")
                body = text(css) if os.path.exists(css) else err.append("style.css missing") or ""
                err += [f"{v} missing in style.css" for v in ("--vs-bg", "--vs-ink", "--vs-accent", ".vs-bg", ".vs-title", ".vs-text", ".vs-card", ".vs-caption") if v not in body]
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
                note = f"no {', '.join(miss)} (nearest pose is used)" if miss else "all 16 standard poses"
            else:
                err.append('type must be "rig" or "images"')
            bad += bool(err)
            print(f"{'FAIL' if err else 'ok  '} {kind} {pid}  " + ("; ".join(err) or note))
    sys.exit(1 if bad else 0)


def cmd_gallery(a):
    ms, ss = plugins("mascot"), plugins("style")
    styles = {k: {"name": v["name"], "about": v.get("about", ""), "css": style_css(v)} for k, v in ss.items()}
    page = text(os.path.join(BUILTIN, "gallery.html"))
    code = text(os.path.join(BUILTIN, "runtime.js")) + "".join(mascot_js(m) for m in ms.values())
    start = resolve(argparse.Namespace(mascot=None, style=None, user=a.user))
    info = {"mascots": {k: {"name": v["name"], "about": v.get("about", "")} for k, v in ms.items()}, "styles": styles, "start": {k: v["id"] for k, v in start.items()}}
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
            p.add_argument("--mascot")
            p.add_argument("--style")
        p.add_argument("--user", default="me", help="whose remembered choices (default: me)")
        return p

    p = cmd("list", cmd_list)
    p.add_argument("what", nargs="?", choices=["mascots", "styles", "mascot", "style"])
    p.add_argument("--json", action="store_true")
    cmd("resolve", cmd_resolve, True).add_argument("dir", nargs="?")
    cmd("apply", cmd_apply, True).add_argument("dir")
    cmd("prefer", cmd_prefer, True)
    cmd("prefs", cmd_prefs)
    p = cmd("new", cmd_new)
    p.add_argument("kind", choices=list(KINDS))
    p.add_argument("id")
    p.add_argument("--from", dest="source")
    p.add_argument("--images", help="folder of idle.png, wave.png, … (mascot)")
    p.add_argument("--name")
    cmd("check", cmd_check).add_argument("ids", nargs="*")
    cmd("gallery", cmd_gallery).add_argument("-o", "--output")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()