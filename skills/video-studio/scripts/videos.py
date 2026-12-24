"""Video list of a profile: videos.json next to the active profile.json (own profile before built-in), topics > videos, worked through one by one.

    studio.py videos [PROFILE]                            topics with progress, then what to make next
    studio.py videos [PROFILE] list [--topic T] [--status S]
    studio.py videos [PROFILE] show ID                    everything known about one video
    studio.py videos [PROFILE] next [--topic T]           started ones first, then "first" picks, then list order
    studio.py videos [PROFILE] set ID [--status S] [--project NAME] [--link URL] [--title T] [--say T] [--show T] [--flow F] [--note N] [--first yes|no]
    studio.py videos [PROFILE] add ID --topic T --title T [same options]     a new topic: --topic ID --topic-title "…"

PROFILE defaults to the remembered one. Status: idea > script > making > done (film finished) > posted.
"""
import os
import re
import sys

import studio

STATUS = ["idea", "script", "making", "done", "posted"]
FIELDS = ["title", "flow", "say", "show", "status", "project", "link", "note"]
ACTIONS = ["list", "show", "next", "set", "add"]


def path(p):
    return os.path.join(p["dir"], "videos.json")


def load(p):
    return studio.read(path(p), {"topics": []})


def rows(doc):
    return [(t, v) for t in doc["topics"] for v in t["videos"]]


def upcoming(doc, topic=None):
    """What to work on: started (furthest along first), then the picks marked "first", then the order of the list."""
    todo = [(t, v) for t, v in rows(doc) if v["status"] in STATUS[:3] and topic in (None, t["id"])]
    return sorted(todo, key=lambda r: (-STATUS.index(r[1]["status"]), not r[1].get("first")))


def problems(doc):
    err, seen = [], set()
    for t, v in rows(doc):
        if v["id"] in seen:
            err.append(f"videos.json: id '{v['id']}' is used twice")
        seen.add(v["id"])
        if v.get("status") not in STATUS:
            err.append(f"videos.json: {v['id']}: status must be one of {', '.join(STATUS)}")
        if not v.get("title"):
            err.append(f"videos.json: {v['id']}: title missing")
    return err


def line(v):
    return f"  {v['status']:<7} {v['id']:<24} {v['title']}" + ("  *" if v.get("first") else "") + (f"  → {v['project']}" if v.get("project") else "")


def detail(t, v):
    print(f"{v['title']}  ({v['id']}, {t['title']}, {v['status']})")
    for q in v.get("questions", []):
        print(f"  question: {q}")
    for k in ("flow", "say", "show", "project", "link", "note"):
        if v.get(k):
            print(f"  {k}: {v[k]}")


def run(a):
    args = list(a.args)
    have = studio.plugins("profile")
    pid = args.pop(0) if args and args[0] in have else None
    if args and args[0] not in ACTIONS:
        sys.exit(f"'{args[0]}' is neither a profile ({', '.join(have)}) nor an action ({', '.join(ACTIONS)})")
    pid = pid or studio.read(studio.PREFS, {}).get(a.user, {}).get("profile") or studio.read(os.path.join(studio.BUILTIN, "defaults.json"), {}).get("profile")
    if pid not in have:
        sys.exit(f"no profile '{pid}': name one of {', '.join(have)}")
    act, vid = (args + [None, None])[:2]
    if len(args) > 2 or (vid and act in ("list", "next")):
        sys.exit("too many arguments; quote texts that contain spaces")
    p = have[pid]
    doc = load(p)
    find = {v["id"]: (t, v) for t, v in rows(doc)}
    topic = next((t for t in doc["topics"] if t["id"] == a.topic), None)
    if a.topic and not topic and not (act == "add" and a.topic_title):
        sys.exit(f"no topic '{a.topic}': have {', '.join(t['id'] for t in doc['topics']) or 'none'}" + (' (new one: add --topic-title "…")' if act == "add" else ""))
    if act in ("show", "set") and vid not in find:
        sys.exit(f"no video '{vid}' in {pid}: see studio.py videos {pid} list")

    if act in ("set", "add"):
        new = {k: getattr(a, k) for k in FIELDS if getattr(a, k) is not None}
        if act == "add":
            if not vid or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", vid) or vid in find:
                sys.exit("add needs a new ID: lowercase letters, digits and '-'")
            if not a.topic or not a.title:
                sys.exit("add needs --topic and --title")
            if not topic:
                topic = {"id": a.topic, "title": a.topic_title, "about": "", "videos": []}
                doc["topics"].append(topic)
            v = {"id": vid, "title": a.title, "status": "idea"}
            topic["videos"].append(v)
            t = topic
        else:
            if not new and a.first is None:
                sys.exit("nothing to change: pass --status, --project, --link, --title, --say, --show, --flow, --note or --first")
            t, v = find[vid]
        for k, x in new.items():  # "" clears a field
            if x:
                v[k] = x
            elif k in ("title", "status"):
                sys.exit(f"--{k} cannot be empty")
            else:
                v.pop(k, None)
        if a.first == "yes":
            v["first"] = True
        elif a.first == "no":
            v.pop("first", None)
        studio.write(path(p), doc)
        return detail(t, v)
    if act == "show":
        return detail(*find[vid])
    if not doc["topics"]:
        return print(f"{pid} has no video list yet: studio.py videos {pid} add ID --topic T --topic-title \"…\" --title \"…\"")
    if act == "next":
        up = upcoming(doc, a.topic)
        return detail(*up[0]) if up else print("nothing left to make here")
    if act == "list":
        for t in doc["topics"]:
            vs = [v for v in t["videos"] if a.status in (None, v["status"])]
            if vs and a.topic in (None, t["id"]):
                print(f"{t['title']}  ({t['id']})")
                print("\n".join(line(v) for v in vs))
        return
    al = rows(doc)
    made = lambda vs: sum(v["status"] in STATUS[3:] for v in vs)
    print(f"{pid}: {made([v for _, v in al])}/{len(al)} videos made, {len(doc['topics'])} topics")
    for t in doc["topics"]:
        print(f"  {made(t['videos']):>2}/{len(t['videos']):<3} {t['id']:<18} {t['title']}")
    print("next:")
    print("\n".join(line(v) for _, v in upcoming(doc)[:5]))
