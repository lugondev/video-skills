#!/usr/bin/env python3
"""Send ZORVA content to Telegram through the bot. Standard library + ffmpeg only.

  tg.py check                          bot, chat, right to post
  tg.py post P [--dry-run]             a video project: out/film.mp4 + cover.png + caption.txt
  tg.py send [--text T | --text-file F] [FILES...]   text, pictures, videos, documents
"""
import argparse, hashlib, json, mimetypes, os, subprocess, sys, tempfile, time
import urllib.error, urllib.request, uuid
from pathlib import Path

CONF = Path(os.environ.get("ZORVA_TG_DIR", Path.home() / ".config/zorva-content"))
ENV, LOG = CONF / "telegram.env", CONF / "sent.jsonl"
API = os.environ.get("ZORVA_TG_API", "https://api.telegram.org")
MAX_UPLOAD, MAX_PHOTO, TARGET = 50_000_000, 10_000_000, 45_000_000
CAPTION, MESSAGE = 1024, 4096
VIDEO, PHOTO = {".mp4", ".mov", ".m4v"}, {".png", ".jpg", ".jpeg", ".webp"}


def die(msg):
    sys.exit(f"ERROR: {msg}")


def config():
    c = {}
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                c[k.strip()] = v.strip()
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        if not c.get(k):
            die(f"{k} missing in {ENV}")
    return c


def call(token, method, fields=None, files=None, soft=False):
    """One API call. Errors never contain the URL, because it holds the token."""
    b, body = uuid.uuid4().hex, bytearray()
    for k, v in (fields or {}).items():
        if v is None:
            continue
        v = v if isinstance(v, str) else json.dumps(v)
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, p in (files or {}).items():
        name = Path(p).name.replace('"', "_")
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        body += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\n'
                 f"Content-Type: {kind}\r\n\r\n").encode() + Path(p).read_bytes() + b"\r\n"
    if body:        # Telegram answers 400 to a multipart body without parts (getMe)
        body += f"--{b}--\r\n".encode()
    for attempt in range(3):
        req = urllib.request.Request(f"{API}/bot{token}/{method}", bytes(body) or None,
                                     {"Content-Type": f"multipart/form-data; boundary={b}"} if body else {})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)["result"]
        except urllib.error.HTTPError as e:
            try:
                err = json.load(e)
            except ValueError:
                err = {"description": f"HTTP {e.code}"}
            wait = err.get("parameters", {}).get("retry_after")
            if wait and wait <= 60 and attempt < 2:
                time.sleep(wait + 1)
                continue
            if soft:
                return None
            die(f"{method}: {err.get('description')}")
        except (urllib.error.URLError, OSError) as e:
            # No retry: the message may already have arrived.
            die(f"{method}: network: {getattr(e, 'reason', e)}. Look at the channel before sending again.")


def find_chat(c):
    """A channel id is -100<id>; people often copy it without the prefix."""
    raw = c["TELEGRAM_CHAT_ID"]
    tries = [raw] + ([f"-100{raw}", f"-{raw}"] if raw.isdigit() else [])
    for cid in tries:
        chat = call(c["TELEGRAM_BOT_TOKEN"], "getChat", {"chat_id": cid}, soft=True)
        if chat:
            return chat
    die(f"chat {raw} not found (tried {', '.join(tries)}). Channel: add the bot as admin with "
        "'Post messages'. Private chat: that person must press Start on the bot. Then run check again.")


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(p)],
                       capture_output=True, text=True)
    if r.returncode:
        die(f"cannot read video {p}: {r.stderr.strip()}")
    d = json.loads(r.stdout)
    s = d["streams"][0]
    return s["width"], s["height"], float(d["format"]["duration"])


def shrink(p, seconds, tmp):
    """Bots upload at most 50 MB: make a smaller copy, same frame size; the original is untouched."""
    out = Path(tmp) / Path(p).with_suffix(".mp4").name
    rate = min(int(TARGET * 8 / seconds) - 160_000, 12_000_000)
    if rate < 800_000:
        die(f"{p} is too long to fit in 50 MB at decent quality; cut it or send a link")
    base = ["ffmpeg", "-v", "error", "-y", "-i", str(p), "-map", "0:v:0", "-c:v", "libx264",
            "-preset", "medium", "-pix_fmt", "yuv420p", "-b:v", str(rate), "-passlogfile", str(Path(tmp) / "pass")]
    for extra in (["-pass", "1", "-an", "-f", "null", os.devnull],
                  ["-pass", "2", "-map", "0:a:0?", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]):
        if subprocess.run(base + extra).returncode:
            die(f"ffmpeg failed on {p}")
    if out.stat().st_size >= MAX_UPLOAD:
        die(f"{p} is still over 50 MB after compression")
    print(f"Compressed {Path(p).stat().st_size/1e6:.0f} MB -> {out.stat().st_size/1e6:.0f} MB (original kept)")
    return out


def split(text, limit=MESSAGE):
    parts = []
    while len(text.encode("utf-16-le")) // 2 > limit:
        cut = limit // 2 if len(text) <= limit else limit
        while len(text[:cut].encode("utf-16-le")) // 2 > limit:
            cut -= 1
        at = max(text.rfind("\n", 0, cut), text.rfind(" ", 0, cut))
        at = at if at > 0 else cut
        parts.append(text[:at].rstrip())
        text = text[at:].lstrip()
    return parts + ([text] if text else [])


def deliver(args, files, text, cover=None, comment=None):
    for f in filter(None, [*files, cover]):
        if not Path(f).is_file():
            die(f"no such file: {f}")
    if not files and not text:
        die("nothing to send")
    digest = hashlib.sha256(text.encode())
    for f in files:
        digest.update(Path(f).read_bytes())
    key = digest.hexdigest()[:16]
    before = [json.loads(x) for x in LOG.read_text().splitlines()] if LOG.exists() else []
    same = next((x for x in before if x["key"] == key), None)
    fits = len(text.encode("utf-16-le")) // 2 <= CAPTION
    for f in files:
        print(f"File: {f} ({Path(f).stat().st_size/1e6:.1f} MB)")
    print(f"Cover: {cover or '-'}\nText ({'caption' if fits and files else 'separate message'}):\n{text or '-'}")
    if comment:
        print(f"Reply under it:\n{comment}")
    if same:
        print(f"NOTE: already sent {same['at']} {same['links']}")
    if args.dry_run:
        return print("Dry run: nothing sent.")
    if same and not args.again:
        die("same content was already sent; use --again to repeat")

    c = config()
    token, chat = c["TELEGRAM_BOT_TOKEN"], find_chat(c)
    cid, sent = str(chat["id"]), []
    quiet = {"chat_id": cid, "disable_notification": args.silent}
    with tempfile.TemporaryDirectory() as tmp:
        ready = []      # prepare everything before the first message goes out
        for i, f in enumerate(files):
            p, ext = Path(f), Path(f).suffix.lower()
            info = None
            if ext in VIDEO and not args.as_file:
                info = probe(p)
                if p.stat().st_size >= MAX_UPLOAD:
                    d = Path(tmp) / str(i)
                    d.mkdir()
                    p = shrink(p, info[2], d)
            if p.stat().st_size >= MAX_UPLOAD:
                die(f"{p} is over the 50 MB bot limit")
            ready.append((p, ext, info))
        for i, (p, ext, info) in enumerate(ready):
            fields = dict(quiet, caption=text if i == 0 and text and fits else None)
            if info:
                up = {"video": p}
                fields.update(width=info[0], height=info[1], duration=round(info[2]), supports_streaming=True)
                if cover and i == 0:
                    jpg = Path(tmp) / "cover.jpg"
                    if subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(cover), "-q:v", "2", str(jpg)]).returncode:
                        die(f"cannot read cover {cover}")
                    up["coverfile"], fields["cover"] = jpg, "attach://coverfile"
                sent.append(call(token, "sendVideo", fields, up))
            elif ext in PHOTO and not args.as_file and p.stat().st_size < MAX_PHOTO:
                sent.append(call(token, "sendPhoto", fields, {"photo": p}))
            else:
                if args.as_file:    # without this Telegram may turn an MP4 back into a video message
                    fields["disable_content_type_detection"] = "true"
                sent.append(call(token, "sendDocument", fields, {"document": p}))
    if text and not (files and fits):
        for part in split(text):
            sent.append(call(token, "sendMessage", dict(quiet, text=part)))
    if comment:
        sent.append(call(token, "sendMessage", dict(
            quiet, text=comment, reply_parameters={"message_id": sent[0]["message_id"]})))
    links = []
    for m in sent:
        if chat.get("username") and chat["type"] != "private":
            links.append(f"https://t.me/{chat['username']}/{m['message_id']}")
        elif cid.startswith("-100"):
            links.append(f"https://t.me/c/{cid[4:]}/{m['message_id']}")
        else:
            links.append(f"message {m['message_id']}")
    CONF.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"key": key, "at": time.strftime("%Y-%m-%d %H:%M"), "chat": cid,
                            "files": [str(Path(x).resolve()) for x in files], "links": links}, ensure_ascii=False) + "\n")
    print(f"Sent to {chat.get('title') or chat.get('first_name') or cid}: " + " ".join(links))


def check(args):
    c = config()
    me = call(c["TELEGRAM_BOT_TOKEN"], "getMe")
    print(f"Bot: @{me['username']}")
    chat = find_chat(c)
    print(f"Chat: {chat.get('title') or chat.get('first_name')} ({chat['type']}, {chat['id']})")
    if chat["type"] == "channel":
        m = call(c["TELEGRAM_BOT_TOKEN"], "getChatMember", {"chat_id": str(chat["id"]), "user_id": me["id"]})
        if not m.get("can_post_messages"):
            die("the bot is in the channel but may not post: give it 'Post messages'")
    elif call(c["TELEGRAM_BOT_TOKEN"], "sendChatAction", {"chat_id": str(chat["id"]), "action": "typing"}, soft=True) is None:
        # getChat can succeed for a person who never started the bot
        die(f"the bot may not write to this chat yet: open https://t.me/{me['username']} with that account and press Start")
    print("Ready. Nothing was sent.")


def post(args):
    out = Path(args.project) / "out"
    film = out / "film.mp4"
    if (out / "film-final.mp4").exists():       # finish.py writes this one when it had to fix loudness
        film = out / "film-final.mp4"
    film = Path(args.video) if args.video else film
    cap, cover, pin = out / "caption.txt", out / "cover.png", out / "pinned-comment.txt"
    if not cap.exists():
        die(f"{cap} is missing: write the caption first")
    comment = pin.read_text().strip() if args.comment and pin.exists() else None
    deliver(args, [film], cap.read_text().strip(), cover if cover.exists() else None, comment)


def send(args):
    text = Path(args.text_file).read_text().strip() if args.text_file else (args.text or "").strip()
    deliver(args, args.files, text, args.cover)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(run=check, as_file=False)
    p = sub.add_parser("post")
    p.add_argument("project")
    p.add_argument("--video", help="another video file than out/film.mp4")
    p.add_argument("--comment", action="store_true", help="also send pinned-comment.txt as a reply")
    p.set_defaults(run=post)
    s = sub.add_parser("send")
    s.add_argument("files", nargs="*")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--text")
    g.add_argument("--text-file")
    s.add_argument("--cover", help="cover picture of the first video")
    s.set_defaults(run=send)
    for x in (p, s):
        x.add_argument("--dry-run", action="store_true", help="show what would be sent")
        x.add_argument("--again", action="store_true", help="send even if the same content was sent before")
        x.add_argument("--silent", action="store_true", help="no notification sound")
        x.add_argument("--as-file", action="store_true", help="send as documents, no recompression by Telegram")
    args = ap.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()