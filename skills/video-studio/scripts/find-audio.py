#!/usr/bin/env python3
"""Find and fetch royalty-free music and sound effects for a video, with licence + credits.

    find-audio.py search "whoosh" [--kind sfx|music] [--src local,openverse,mixkit,freesound,jamendo]
                  [--min 0] [--max 15] [--n 8] [--json]
    find-audio.py get <ID>[=name] [<ID>[=name] ...] [--out film/assets/sfx]
    find-audio.py mixkit-tags [--kind sfx|music]     # category slugs Mixkit search understands

IDs printed by `search` (pass them to `get`):
    local-ge-sfx:<key> local-ge-music:<key> local-hf-sfx:<key>   bundled with ghost-editor / HyperFrames
    ov:<uuid>      Openverse (Freesound, Jamendo, ccMixter, Wikimedia) — no key, CC0 + CC BY only
    mk-sfx:<id>    Mixkit SFX         mk-music:<id>   Mixkit music  — free licence, no attribution
    fs:<id>        Freesound (needs $FREESOUND_API_KEY) — CC0 + CC BY only
    jm:<id>        Jamendo   (needs $JAMENDO_CLIENT_ID) — CC BY only

Licence policy: only licences that allow commercial use and editing are returned
(CC0, CC BY, Mixkit free licence). NonCommercial, NoDerivatives and ShareAlike are filtered out.
`get` downloads into --out, never overwrites (adds -2, -3…), and appends to <out>/CREDITS.md and
<out>/sources.json. CC BY items MUST be credited where the video is published: print CREDITS.md.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.realpath(os.path.join(HERE, "..", "vendor"))
GE = os.path.join(V, "kurbaitaev_ghost-editor", "library")
HF = os.path.join(V, "heygen-com_hyperframes", "skills", "media-use", "audio", "assets", "sfx")
UA = "Mozilla/5.0 (video-studio find-audio)"
OK_LIC = {"cc0", "by", "pdm"}
MIXKIT_LIC = {
    "sfx": "Mixkit Free Sound Effects License (commercial OK, no attribution; don't redistribute as-is)",
    "music": "Mixkit Free Music License (commercial OK, no attribution; can't register in Content ID)",
}
# Mixkit category slugs (verified pages). Music: genre slugs at /free-stock-music/<g>/, moods at /mood/<m>/, tags at /tag/<t>/.
MIXKIT_SFX = ("whoosh transition swoosh click pop notification game magic alarm applause bell boom cartoon "
              "crowd door drum explosion glitch hit horror human impact laugh nature rain riser scream "
              "sci-fi slide sport suspense swipe technology thunder typing water wind win woosh").split()
MIXKIT_MUSIC = {"genre": "ambient cinematic classical corporate electronic funk hip-hop jazz pop rock "
                         "quirky christmas".split(),
                "mood": "happy sad romantic dramatic energetic peaceful playful mysterious uplifting".split(),
                "tag": "lo-fi chill trap acoustic piano guitar beat travel".split()}
ALIAS = {"lofi": "lo-fi", "lo fi": "lo-fi", "hiphop": "hip-hop", "edm": "electronic", "epic": "cinematic",
         "calm": "peaceful", "relaxing": "peaceful", "fun": "playful", "funny": "quirky", "inspiring": "uplifting",
         "motivational": "uplifting", "tense": "mysterious", "suspense": "mysterious", "vlog": "travel"}
LIC_NAME = {"cc0": "CC0 1.0", "pdm": "Public Domain Mark", "by": "CC BY"}


def alias(q):
    t = q.lower()
    for k, v in ALIAS.items():
        t = re.sub(rf"\b{re.escape(k)}\b", v, t)
    return t


def http(url, headers=None, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def jget(url, headers=None):
    return json.loads(http(url, headers))


def fmt_dur(s):
    return "?" if s is None else f"{int(s // 60)}:{s % 60:04.1f}"


# ---------- sources ----------

def src_local(q, kind, n, lo, hi):
    words = [w for w in re.split(r"[^\w-]+", alias(q)) if w]
    out = []

    def score(text):
        t = text.lower()
        return sum(w in t for w in words)

    if kind == "sfx":
        for lib, base, tag in ((GE + "/sfx", GE + "/sfx", "ge"), (HF, HF, "hf")):
            mp = os.path.join(lib, "manifest.json")
            if not os.path.exists(mp):
                continue
            for k, m in json.load(open(mp, encoding="utf-8")).items():
                text = " ".join([k, m.get("role", ""), " ".join(m.get("tags", [])), m.get("description", ""), m.get("source", "")])
                s = score(text)
                if s:
                    p = os.path.join(base, m["file"])
                    lic = m.get("licence") or ("Pixabay Content License (via HyperFrames; no attribution)" if tag == "hf" else "?")
                    have = os.path.exists(p)
                    out.append(dict(id=f"local-{tag}-sfx:{k}", title=k, creator="", dur=m.get("duration"),
                                    license=lic, src=f"local/{tag}" + ("" if have else " (fetch)"),
                                    page=m.get("source", ""), _s=s + (0.5 if have else 0)))
    else:
        mp = os.path.join(GE, "music", "manifest.json")
        if os.path.exists(mp):
            for k, m in json.load(open(mp, encoding="utf-8")).items():
                s = score(" ".join([k, " ".join(m.get("mood", [])), " ".join(m.get("styles", [])), m.get("source", "")]))
                if s:
                    out.append(dict(id=f"local-ge-music:{k}", title=k, creator="", dur=m.get("duration"),
                                    license=m.get("licence", "?"), src="local/ge (Mixkit)", page=m.get("source", ""),
                                    mood=",".join(m.get("mood", [])), _s=s))
    out = [o for o in out if o["dur"] is None or lo <= o["dur"] <= hi]
    out.sort(key=lambda o: -o["_s"])
    return out[:n]


def src_openverse(q, kind, n, lo, hi):
    p = {"q": q, "license": "cc0,by,pdm", "page_size": min(50, n * 4), "filter_dead": "true"}
    if kind == "sfx":
        p["length"] = "shortest" if hi <= 30 else "shortest,short"
    else:
        p["source"] = "jamendo,ccmixter,wikimedia_audio,freesound"
        p["length"] = "short,medium,long" if hi > 120 else "short,medium"
    tok = os.environ.get("OPENVERSE_TOKEN")
    d = jget("https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode(p),
             {"Authorization": f"Bearer {tok}"} if tok else None)
    out = []
    for r in d.get("results", []):
        if r.get("license") not in OK_LIC:
            continue
        dur = (r.get("duration") or 0) / 1000 or None
        if dur is not None and not (lo <= dur <= hi):
            continue
        if re.search(r"elevenlabs|suno|udio|\bai[- ]generated\b", (r.get("title") or ""), re.I):
            continue  # AI-generated uploads: unclear rights
        out.append(dict(id="ov:" + r["id"], title=r.get("title") or "", creator=r.get("creator") or "", dur=dur,
                        license=f"{LIC_NAME[r['license']]} {r.get('license_version') or ''}".strip() if r['license'] == "by" else LIC_NAME[r['license']],
                        src=f"openverse/{r.get('source')}", page=r.get("foreign_landing_url") or "",
                        url=r.get("url"), credit=r.get("attribution") or "", ext=r.get("filetype") or ""))
    return out[:n]


def mixkit_slug(q, kind):
    s = re.sub(r"[^a-z0-9]+", "-", alias(q) if kind == "music" else q.lower()).strip("-")
    if kind == "sfx":
        return [f"https://mixkit.co/free-sound-effects/{s}/"]
    urls = []
    for k, vals in MIXKIT_MUSIC.items():
        for v in vals:
            if v in s.split("-") or v == s or (len(s) > 3 and s in v):
                urls.append(f"https://mixkit.co/free-stock-music/{v}/" if k == "genre" else f"https://mixkit.co/free-stock-music/{k}/{v}/")
    return urls or [f"https://mixkit.co/free-stock-music/tag/{s}/", f"https://mixkit.co/free-stock-music/mood/{s}/"]


def src_mixkit(q, kind, n, lo, hi):
    out, seen = [], set()
    for page in mixkit_slug(q, kind):
        try:
            h = http(page).decode("utf-8", "replace")
        except Exception:
            continue
        for blk in h.split('data-test-id="audio-player"')[1:]:
            m_id = re.search(r'data-audio-player-item-id-value="(\d+)"', blk)
            m_url = re.search(r'data-audio-player-preview-url-value="([^"]+)"', blk)
            m_t = re.search(r'item-grid-card__title[^>]*>\s*([^<]+?)\s*<', blk)
            m_d = re.search(r'(\d+):(\d\d)\s*<', blk)
            if not (m_id and m_url) or m_id.group(1) in seen:
                continue
            seen.add(m_id.group(1))
            dur = int(m_d.group(1)) * 60 + int(m_d.group(2)) if m_d else None
            if dur is not None and not (lo <= dur <= hi + 1):
                continue
            out.append(dict(id=f"mk-{kind}:{m_id.group(1)}", title=html.unescape(m_t.group(1)) if m_t else "",
                            creator="Mixkit", dur=dur, license=MIXKIT_LIC[kind], src="mixkit", page=page,
                            url=m_url.group(1)))
        if len(out) >= n:
            break
    return out[:n]


def src_freesound(q, kind, n, lo, hi):
    key = os.environ.get("FREESOUND_API_KEY")
    if not key:
        raise RuntimeError("set FREESOUND_API_KEY (free: https://freesound.org/apiv2/apply)")
    flt = f'(license:"Creative Commons 0" OR license:"Attribution") duration:[{lo} TO {hi}]'
    p = {"query": q, "filter": flt, "page_size": n, "token": key, "sort": "score",
         "fields": "id,name,username,license,duration,previews,url"}
    d = jget("https://freesound.org/apiv2/search/text/?" + urllib.parse.urlencode(p))
    out = []
    for r in d.get("results", []):
        lic = "CC0 1.0" if "zero" in r["license"] or "publicdomain" in r["license"] else "CC BY " + (re.search(r"/by/([\d.]+)", r["license"]) or [None, ""])[1]
        if "nc" in r["license"].split("/") or "by-nc" in r["license"]:
            continue
        out.append(dict(id=f"fs:{r['id']}", title=r["name"], creator=r["username"], dur=r["duration"], license=lic,
                        src="freesound", page=r["url"], url=r["previews"]["preview-hq-mp3"],
                        credit=f"\"{r['name']}\" by {r['username']} ({r['url']}) — {lic}"))
    return out


def src_jamendo(q, kind, n, lo, hi):
    cid = os.environ.get("JAMENDO_CLIENT_ID")
    if not cid:
        raise RuntimeError("set JAMENDO_CLIENT_ID (free: https://devportal.jamendo.com)")
    if kind != "music":
        return []
    p = {"client_id": cid, "format": "json", "limit": min(200, n * 5), "search": q, "include": "licenses musicinfo",
         "audioformat": "mp32", "durationbetween": f"{int(lo)}_{int(hi)}"}
    d = jget("https://api.jamendo.com/v3.0/tracks/?" + urllib.parse.urlencode(p))
    out = []
    for r in d.get("results", []):
        lu = r.get("license_ccurl", "")
        if not re.search(r"/licenses/by/", lu) or not r.get("audiodownload_allowed", True):
            continue  # only plain CC BY
        out.append(dict(id=f"jm:{r['id']}", title=r["name"], creator=r["artist_name"], dur=r["duration"],
                        license="CC BY " + (re.search(r"/by/([\d.]+)", lu) or [None, ""])[1], src="jamendo",
                        page=r.get("shareurl", ""), url=r.get("audiodownload") or r.get("audio"),
                        credit=f"\"{r['name']}\" by {r['artist_name']} ({r.get('shareurl','')}) — {lu}"))
    return out[:n]


SOURCES = {"local": src_local, "openverse": src_openverse, "mixkit": src_mixkit,
           "freesound": src_freesound, "jamendo": src_jamendo}


def cmd_search(a):
    lo = a.min if a.min is not None else 0
    hi = a.max if a.max is not None else (15 if a.kind == "sfx" else 600)
    srcs = a.src.split(",") if a.src else ["local", "openverse", "mixkit"] + \
        (["freesound"] if os.environ.get("FREESOUND_API_KEY") else []) + \
        (["jamendo"] if os.environ.get("JAMENDO_CLIENT_ID") and a.kind == "music" else [])
    rows, notes = [], []
    for s in srcs:
        try:
            rows += SOURCES[s](a.query, a.kind, a.n, lo, hi)
        except Exception as e:
            notes.append(f"{s}: {e}")
    for r in rows:
        r.pop("_s", None)
    if a.json:
        print(json.dumps({"results": rows, "notes": notes}, ensure_ascii=False, indent=1))
        return
    for r in rows:
        print(f"{r['id']:<48} {fmt_dur(r['dur']):>7}  {r['license'][:28]:<28} {r['src']:<22} {r['title'][:50]}"
              + (f" — {r['creator'][:24]}" if r.get("creator") and r["creator"] != "Mixkit" else ""))
    for n_ in notes:
        print("note", n_, file=sys.stderr)
    if not rows:
        print("no results — try a concrete word (\"glass shatter\", not \"dramatic\"), or `mixkit-tags`", file=sys.stderr)


# ---------- get ----------

def resolve(i):
    """ID -> dict(url|path, title, creator, license, page, credit, ext)."""
    kind_, _, key = i.partition(":")
    if kind_ == "local-ge-sfx" or kind_ == "local-hf-sfx" or kind_ == "local-ge-music":
        lib = {"local-ge-sfx": GE + "/sfx", "local-hf-sfx": HF, "local-ge-music": GE + "/music"}[kind_]
        man = json.load(open(os.path.join(lib, "manifest.json"), encoding="utf-8"))
        if key not in man:
            raise RuntimeError(f"no '{key}' in {kind_}; run `search` to see the keys")
        m = man[key]
        p = os.path.join(lib, m["file"])
        url = m.get("url")
        if not url and m.get("mixkit_id"):
            url = f"https://assets.mixkit.co/active_storage/sfx/{m['mixkit_id']}/{m['mixkit_id']}-preview.mp3"
        lic = m.get("licence") or "Pixabay Content License (via HyperFrames; no attribution)"
        return dict(path=p if os.path.exists(p) else None, url=url, title=key, creator="", license=lic,
                    page=m.get("source") or ("https://pixabay.com/sound-effects/" if kind_ == "local-hf-sfx" else ""), credit="" if re.search(r"CC0|Mixkit|Pixabay", lic) else m.get("source", ""),
                    ext=os.path.splitext(m["file"] if os.path.exists(p) or not url else urllib.parse.urlparse(url).path)[1][1:])
    if kind_ == "ov":
        r = jget(f"https://api.openverse.org/v1/audio/{key}/")
        if r.get("license") not in OK_LIC:
            raise RuntimeError(f"licence {r.get('license')} not allowed")
        return dict(url=r["url"], title=r.get("title", ""), creator=r.get("creator", ""),
                    license=f"{LIC_NAME[r['license']]} {r.get('license_version') or ''}".strip() if r['license'] == "by" else LIC_NAME[r['license']],
                    page=r.get("foreign_landing_url", ""), credit="" if r["license"] in ("cc0", "pdm") else r.get("attribution", ""),
                    ext=(r.get("filetype") or "mp3").replace("mp32", "mp3"))
    if kind_ in ("mk-sfx", "mk-music"):
        k = kind_[3:]
        url = (f"https://assets.mixkit.co/active_storage/sfx/{key}/{key}-preview.mp3" if k == "sfx"
               else f"https://assets.mixkit.co/music/{key}/{key}.mp3")
        page = f"https://mixkit.co/free-sound-effects/" if k == "sfx" else "https://mixkit.co/free-stock-music/"
        return dict(url=url, title=f"mixkit-{k}-{key}", creator="Mixkit", license=MIXKIT_LIC[k], page=page + f" #{key}",
                    credit="", ext="mp3")
    if kind_ in ("fs", "jm"):
        a = argparse.Namespace(query="", kind="sfx" if kind_ == "fs" else "music", n=1)
        if kind_ == "fs":
            key_ = os.environ.get("FREESOUND_API_KEY") or sys.exit("FREESOUND_API_KEY not set")
            r = jget(f"https://freesound.org/apiv2/sounds/{key}/?token={key_}&fields=id,name,username,license,previews,url")
            if "nc" in r["license"]:
                raise RuntimeError("NonCommercial licence")
            zero = "zero" in r["license"]
            return dict(url=r["previews"]["preview-hq-mp3"], title=r["name"], creator=r["username"],
                        license="CC0 1.0" if zero else r["license"], page=r["url"],
                        credit="" if zero else f"\"{r['name']}\" by {r['username']} ({r['url']}) — {r['license']}", ext="mp3")
        cid = os.environ.get("JAMENDO_CLIENT_ID") or sys.exit("JAMENDO_CLIENT_ID not set")
        r = jget(f"https://api.jamendo.com/v3.0/tracks/?client_id={cid}&format=json&id={key}&audioformat=mp32")["results"][0]
        if not re.search(r"/licenses/by/", r.get("license_ccurl", "")):
            raise RuntimeError("not plain CC BY")
        return dict(url=r.get("audiodownload") or r["audio"], title=r["name"], creator=r["artist_name"],
                    license=r["license_ccurl"], page=r.get("shareurl", ""),
                    credit=f"\"{r['name']}\" by {r['artist_name']} ({r.get('shareurl','')}) — {r['license_ccurl']}", ext="mp3")
    raise RuntimeError(f"unknown id {i}")


def slugify(s):
    s = re.sub(r"\.(wav|mp3|ogg|flac|aiff?|m4a)\b", "", s, flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48] or "audio"


def probe_dur(p):
    if not shutil.which("ffprobe"):
        return None
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def cmd_get(a):
    os.makedirs(a.out, exist_ok=True)
    ledger_p = os.path.join(a.out, "sources.json")
    ledger = json.load(open(ledger_p, encoding="utf-8")) if os.path.exists(ledger_p) else {}
    bad = 0
    for i in a.ids:
        i, _, want = i.partition("=")  # ID=name picks the file name
        try:
            r = resolve(i)
            base = slugify(want or (a.name if (a.name and len(a.ids) == 1) else r["title"]))
            ext = (r.get("ext") or "mp3").lower()
            if ext in ("ogx", "oga"):
                ext = "ogg"
            dst = os.path.join(a.out, f"{base}.{ext}")
            k = 2
            while os.path.exists(dst):
                dst = os.path.join(a.out, f"{base}-{k}.{ext}"); k += 1
            if r.get("path"):
                shutil.copy2(r["path"], dst)
            else:
                if not r.get("url"):
                    raise RuntimeError("no download url")
                data = http(r["url"], timeout=120)
                if len(data) < 2000 or data[:15].lstrip().lower().startswith((b"<!doctype", b"<html")):
                    raise RuntimeError("download is not audio")
                open(dst, "wb").write(data)
            dur = probe_dur(dst)
            if shutil.which("ffprobe") and dur is None:
                os.remove(dst)
                raise RuntimeError("ffprobe cannot read the file")
            rec = {"id": i, "title": r["title"], "creator": r["creator"], "license": r["license"],
                   "page": r["page"], "credit": r["credit"], "duration": dur}
            ledger[os.path.basename(dst)] = rec
            with open(os.path.join(a.out, "CREDITS.md"), "a", encoding="utf-8") as f:
                if f.tell() == 0:
                    f.write("# Audio credits\n\nPaste the CC BY lines into the video description.\n\n")
                f.write(f"- `{os.path.basename(dst)}` — {r['title']}" + (f" by {r['creator']}" if r["creator"] else "")
                        + f" · {r['license']} · {r['page']}" + (f"\n  - Credit: {r['credit']}" if r["credit"] else "") + "\n")
            print(f"ok   {dst}  {fmt_dur(dur)}  {r['license'][:40]}" + ("  [CREDIT REQUIRED]" if r["credit"] else ""))
        except Exception as e:
            bad += 1
            print(f"FAIL {i}: {e}", file=sys.stderr)
    json.dump(ledger, open(ledger_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if bad else 0)


def cmd_tags(a):
    if a.kind == "sfx":
        print("sfx  (/free-sound-effects/<slug>/; any noun often works):", " ".join(MIXKIT_SFX))
    else:
        for k, v in MIXKIT_MUSIC.items():
            print(f"{k:<6}", " ".join(v))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("query")
    s.add_argument("--kind", choices=["sfx", "music"], default="sfx")
    s.add_argument("--src", help="comma list: " + ",".join(SOURCES))
    s.add_argument("--min", type=float)
    s.add_argument("--max", type=float, help="seconds (default 15 for sfx, 600 for music)")
    s.add_argument("--n", type=int, default=8, help="results per source")
    s.add_argument("--json", action="store_true")
    g = sp.add_parser("get")
    g.add_argument("ids", nargs="+")
    g.add_argument("--out", default="assets/audio")
    g.add_argument("--name", help="file name (single id only)")
    t = sp.add_parser("mixkit-tags")
    t.add_argument("--kind", choices=["sfx", "music"], default="sfx")
    a = ap.parse_args()
    {"search": cmd_search, "get": cmd_get, "mixkit-tags": cmd_tags}[a.cmd](a)


if __name__ == "__main__":
    main()
