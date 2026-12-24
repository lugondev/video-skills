---
name: zorva-content
description: 'Send ZORVA 3D content to the ZORVA Telegram channel through @zorva3d_bot: a finished video project (film, cover, caption), a text post, pictures, videos or files. Use when the user wants something sent, posted or pushed to Telegram, the channel or the bot, e.g. "gửi về channel", "gửi video này lên tele", "đăng lên kênh", "bắn content qua bot", "gửi telegram", "post to the channel". Not for making the video (video-studio), and not for the order notifications of the zorva3d.com website.'
---

# zorva-content

`T` = this skill's `scripts/tg.py`. Reply in the user's language. Post content is Vietnamese unless asked otherwise.

```bash
python3 $T check                                  # bot, chat and right to post; sends nothing
python3 $T post ~/claude/video-skills/media/content/<slug> --dry-run
python3 $T post ~/claude/video-skills/media/content/<slug> [--comment]
python3 $T send --text-file post.txt a.png b.mp4  # or --text "…"; files optional
```

## Steps

1. Find the content. "Video mới nhất" = the newest `media/content/*/out/film.mp4` in `~/claude/video-skills`.
2. Run with `--dry-run` and read the text and file list.
3. The user asked to send this exact content → send it. You wrote or changed the text, or it is unclear which video is meant → show the text and wait for an OK. A sent post reaches everyone in that chat at once.
4. Report the link the script prints. On an error, say what it says; do not claim it was sent.

## What the script does

- `post` takes `out/film-final.mp4` if it exists, else `out/film.mp4`, with `cover.png` as the cover and `caption.txt` as the text. `--comment` adds `pinned-comment.txt` as a reply.
- Bots can upload 50 MB at most: a larger video is compressed to a temporary copy, and the original stays as it is. `--as-file` skips this, so it refuses files over 50 MB.
- Text over 1024 characters does not fit in a caption, so it goes out as a separate message after the media.
- Several files go out as separate messages, the text on the first one.
- The same content is not sent twice unless `--again`. History: `~/.config/zorva-content/sent.jsonl`.
- A network error can come after the message has arrived: look at the channel before sending again.

## Settings

`~/.config/zorva-content/telegram.env` (mode 600, outside the repo): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. Never print the token, or put it in the repo or a post.

The active chat is the group "Zrv3d Content"; "channel" from the user means this group. `check` shows which chat is active. If Telegram upgrades the group to a supergroup, its id changes to `-100…`: update `TELEGRAM_CHAT_ID`.

`chat not found` → the bot is not in the channel: channel > Administrators > add @zorva3d_bot with "Post messages". `bot can't initiate conversation` → private chat: that person opens https://t.me/zorva3d_bot and presses Start. The script tries the id as written, then with `-100` in front (the form channels use).

Sending to Telegram does not mean the video is up on TikTok or YouTube: leave its status in `studio.py videos` alone unless the user says it is posted.