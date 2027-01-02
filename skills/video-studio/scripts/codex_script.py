#!/usr/bin/env python3
"""Codex writes the script, Claude builds the film (references/codex-script.md).

    codex_script.py write  P --task FILE|- [--format NAME] [--register explain|talk] [--model M] [--effort E]
    codex_script.py revise P "FEEDBACK"|-  [--register explain|talk] [--model M] [--effort E]
    codex_script.py check  P [--register explain|talk]

P = a project made by project.py init. --format = a file in references/formats/ (the-la-ban, zero-g-dive).
write starts a Codex session that fills brief.md, build/{facts,voice,storyboard}.json and build/script.md; revise continues
that session. Codex can write only inside P (workspace-write sandbox) and searches the web for sources.
After each run: the narration lint (script_check.py), the storyboard check, and a list of files changed outside the five.
While the checks fail, Codex is sent back with the errors (--rounds, default 3).
Nothing here approves the script: show build/script.md to the user and wait.
Logs: P/build/codex/{session,last.md,events.jsonl}. Exit 1 when Codex failed or a check has errors.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.normpath(os.path.join(HERE, "..", "references"))
OWNED = ["brief.md", "build/facts.json", "build/voice.json", "build/storyboard.json", "build/script.md"]
LOGS = "build/codex/"
SIZES = {"WS", "MS", "CU", "ECU"}
ANGLES = {"eye", "high", "low", "top", "tilt"}


def rel(P, *x):
    return os.path.join(P, *x)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def snapshot(P):
    """Content hash of every project file, to see what a Codex run touched."""
    out = {}
    for root, _, files in os.walk(P):
        for f in files:
            p = os.path.join(root, f)
            r = os.path.relpath(p, P)
            if r.startswith(LOGS) or f == ".DS_Store" or os.path.islink(p):
                continue
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for block in iter(lambda: fh.read(1 << 20), b""):
                    h.update(block)
            out[r] = h.hexdigest()
    return out


def ticks(P):
    p = rel(P, "brief.md")
    return sorted(re.findall(r"^- \[[xX]\] .*$", read(p), re.M)) if os.path.exists(p) else []


def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip().lower()


def check_storyboard(P):
    """Errors and warnings for build/storyboard.json against build/voice.json."""
    errors, warns = [], []
    try:
        lines = json.loads(read(rel(P, "build/voice.json")))["lines"]
        shots = json.loads(read(rel(P, "build/storyboard.json")))["shots"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [f"storyboard: cannot read voice.json / storyboard.json ({type(e).__name__}: {e})"], []
    if not shots:
        return ["storyboard: no shots"], []
    seen, covered, last = set(), set(), 0
    for i, s in enumerate(shots):
        sid = s.get("id") or f"#{i + 1}"
        if sid in seen:
            errors.append(f"{sid}: id used twice")
        seen.add(sid)
        n = s.get("line")
        if not isinstance(n, int) or not 1 <= n <= len(lines):
            errors.append(f"{sid}: line {n!r} is not a line of voice.json (1-{len(lines)})")
        else:
            covered.add(n)
            if n < last:
                errors.append(f"{sid}: line {n} comes after line {last}; shots must be in film order")
            last = n
            if not s.get("anchor") or norm(s["anchor"]) not in norm(lines[n - 1].get("text", "")):
                errors.append(f"{sid}: anchor {s.get('anchor')!r} is not in line {n}")
        if s.get("size") not in SIZES:
            errors.append(f"{sid}: size {s.get('size')!r}, use {'/'.join(sorted(SIZES))}")
        if s.get("angle") not in ANGLES:
            errors.append(f"{sid}: angle {s.get('angle')!r}, use {'/'.join(sorted(ANGLES))}")
        if not s.get("onScreen"):
            errors.append(f"{sid}: onScreen is empty")
        if not s.get("camera") or "static" in norm(s["camera"]):
            warns.append(f"{sid}: camera {s.get('camera')!r}; every shot moves, if only a slow push")
        if i >= 2 and s.get("size") and s.get("size") == shots[i - 1].get("size") == shots[i - 2].get("size"):
            warns.append(f"{sid}: third {s['size']} in a row")
    miss = [str(n) for n in range(1, len(lines) + 1) if n not in covered]
    if miss:
        errors.append("lines with no shot: " + ", ".join(miss))
    texts = sum(bool(s.get("text")) for s in shots)
    if texts * 2 > len(shots):
        warns.append(f"on-frame text in {texts} of {len(shots)} shots (at most half)")
    return errors, warns


def check(P, register):
    errors, warns, info = [], [], []
    for f in OWNED:
        if not os.path.exists(rel(P, f)):
            errors.append(f"missing {f}")
    if os.path.exists(rel(P, "build/voice.json")):
        r = subprocess.run([sys.executable, os.path.join(HERE, "script_check.py"), P, "--register", register, "--json"],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            errors += d["errors"]
            warns += d["warnings"]
            info += d["info"]
        except ValueError:
            errors.append("script_check.py: " + (r.stderr.strip().splitlines() or ["no output"])[-1])
    if os.path.exists(rel(P, "build/storyboard.json")):
        e, w = check_storyboard(P)
        errors += e
        warns += w
    if os.path.exists(rel(P, "build/voice.json")) and os.path.exists(rel(P, "build/script.md")):
        try:
            lines = json.loads(read(rel(P, "build/voice.json")))["lines"]
        except (ValueError, KeyError, TypeError):
            lines = []
        doc = norm(re.sub(r"[*_`]", "", read(rel(P, "build/script.md"))))
        old = [str(i) for i, ln in enumerate(lines, 1) if norm(re.sub(r"[*_`]", "", ln.get("text", ""))) not in doc]
        if old:
            errors.append("script.md does not have the current words of lines " + ", ".join(old))
    timing, voice = rel(P, "build/voice.timing.json"), rel(P, "build/voice.json")
    if os.path.exists(timing) and os.path.exists(voice) and os.path.getmtime(voice) > os.path.getmtime(timing):
        warns.append("voice.json is newer than voice.timing.json: run tts.py script again before building")
    for tag, rows in (("ERROR", errors), ("WARN ", warns), ("info ", info)):
        for x in rows:
            print(f"{tag} {x}")
    print(f"{'FAIL' if errors else 'PASS'}: {len(errors)} errors, {len(warns)} warnings")
    return errors


def task_prompt(P, a, task):
    contract = read(os.path.join(REFS, "codex-script.md")).split("\n---\n", 1)[1].strip()
    refs = [os.path.join(REFS, "directing.md") + " (§0-5; §7 for a promo)"]
    if a.format:
        f = os.path.join(REFS, "formats", a.format + ".md")
        if not os.path.exists(f):
            have = sorted(x[:-3] for x in os.listdir(os.path.join(REFS, "formats")) if x.endswith(".md"))
            sys.exit(f"no format {a.format!r} (have: {', '.join(have)})")
        refs.append(f + " (the script format of this film: follow it)")
    who = subprocess.run([sys.executable, os.path.join(HERE, "studio.py"), "resolve", P], capture_output=True, text=True)
    lint = f"PYTHONDONTWRITEBYTECODE=1 python3 '{os.path.abspath(__file__)}' check '{P}' --register {a.register}"
    return "\n\n".join([
        contract,
        "# This film",
        f"Today: {datetime.date.today()}. Project folder: {P}",
        "Format (project.json):\n" + read(rel(P, "project.json")).strip(),
        "Characters and style (studio.py resolve; the profile.json it names has the tone of each character):\n"
        + (who.stdout.strip() or "none"),
        "Read first:\n" + "\n".join("- " + r for r in refs),
        "Lint command:\n" + lint,
        "# Task from the user\n\n" + task,
    ]) + "\n"


def run_codex(P, a, prompt, session=None):
    if not shutil.which("codex"):
        sys.exit("codex is not installed (brew install --cask codex, then codex login)")
    logs = rel(P, LOGS)
    os.makedirs(logs, exist_ok=True)
    last = os.path.join(logs, "last.md")
    if os.path.exists(last):
        os.remove(last)
    # exec-level options come before "resume", so both modes get the same sandbox and folder
    cmd = ["codex", "exec", "-C", P, "-s", "workspace-write", "--skip-git-repo-check", "--web-search", "live",
           "--json", "-o", last]
    if a.model:
        cmd += ["-m", a.model]
    if a.effort:
        cmd += ["--effort", a.effort]
    cmd += ["resume", session, "-"] if session else ["-"]
    before, approved = snapshot(P), ticks(P)
    events = os.path.join(logs, "events.jsonl")
    with open(events, "w", encoding="utf-8") as out:
        code = subprocess.run(cmd, input=prompt, text=True, stdout=out, stderr=subprocess.STDOUT).returncode
    problems = []
    for row in read(events).splitlines():
        try:
            e = json.loads(row)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        if e.get("type") == "thread.started" and e.get("thread_id"):
            with open(os.path.join(logs, "session"), "w") as f:
                f.write(e["thread_id"] + "\n")
        if e.get("type") in ("error", "turn.failed"):
            problems.append(e.get("message") or json.dumps(e.get("error"), ensure_ascii=False))
    after = snapshot(P)
    changed = sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f))
    print("Codex changed: " + (", ".join(changed) or "nothing"))
    ok = True
    if code:
        tail = problems[-1:] or read(events).strip().splitlines()[-1:] or ["no output"]
        print(f"ERROR codex exit {code}: {tail[0]}  (log: {events})")
        ok = False
    elif not any(f in OWNED for f in changed):
        print("ERROR Codex finished without changing the script: read its message below, then run the same command again once")
        ok = False
    outside = [f for f in changed if f not in OWNED]
    if outside:
        print("ERROR Codex touched files it does not own, look at them before going on: " + ", ".join(outside))
        ok = False
    if ticks(P) != approved:
        print("ERROR Codex changed the ticked boxes under Approvals in brief.md: put them back, only the user approves")
        ok = False
    if os.path.exists(last):
        print("\n--- Codex ---\n" + read(last).strip() + "\n-------------\n")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("write", "revise", "check"):
        p = sp.add_parser(name)
        p.add_argument("dir")
        p.add_argument("--register", choices=["explain", "talk"], default="explain")
        if name == "write":
            p.add_argument("--task", required=True, help="file with the request and everything the user said, or - for stdin")
            p.add_argument("--format", help="references/formats/<name>.md")
        if name == "revise":
            p.add_argument("feedback", help="what to change, or - for stdin")
        if name != "check":
            p.add_argument("--rounds", type=int, default=3, help="times Codex is sent back while checks fail (default 3)")
            p.add_argument("--model")
            p.add_argument("--effort", help="low, medium, high… (default: Codex's own)")
    a = ap.parse_args()
    P = os.path.realpath(a.dir)
    if not os.path.exists(rel(P, "project.json")):
        sys.exit(f"no project.json in {P}: run project.py init first")
    ok = True
    if a.cmd == "write":
        if os.path.exists(rel(P, "build/voice.json")):
            sys.exit("build/voice.json exists: use revise, or move it away to start over")
        task = (sys.stdin.read() if a.task == "-" else read(a.task)).strip()
        if not task:
            sys.exit("the task is empty")
        ok = run_codex(P, a, task_prompt(P, a, task))
    elif a.cmd == "revise":
        sf = rel(P, LOGS, "session")
        if not os.path.exists(sf):
            sys.exit("no Codex session for this project: run write first")
        note = (sys.stdin.read() if a.feedback == "-" else a.feedback).strip()
        if not note:
            sys.exit("the feedback is empty")
        prompt = ("Revise the script. The same rules and the same five files apply; keep them consistent with each other, "
                  "change only what the feedback needs, run the lint command again.\n\n" + note + "\n")
        ok = run_codex(P, a, prompt, read(sf).strip())
    errors = check(P, a.register)
    # Codex often ends its turn with one file done: send it back with what is left
    for n in range(getattr(a, "rounds", 0)):
        sf = rel(P, LOGS, "session")
        if not errors or not ok or not os.path.exists(sf):
            break
        print(f"\n=== the job is not finished, Codex continues ({n + 1}/{a.rounds}) ===")
        ok = run_codex(P, a, "The job is not finished. Everything asked before still applies. The checks still report:\n- "
                       + "\n- ".join(errors)
                       + "\n\nbuild/voice.json is the reference for the words: change a line there only when an error names it, then make "
                       "build/storyboard.json, build/script.md and brief.md match it. Write one file per command, each one complete, "
                       "and run the lint command at the end.\n", read(sf).strip())
        errors = check(P, a.register)
    if not ok:
        print("FAIL: the Codex run had errors, see above")
    sys.exit(0 if ok and not errors else 1)


if __name__ == "__main__":
    main()