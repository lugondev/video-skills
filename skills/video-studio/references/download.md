# Downloading with yt-dlp

Rights first (SKILL.md §4). Then use `scripts/fetch.sh`, which wraps the common cases and writes into a
fresh folder with the metadata JSON beside the media:

```bash
bash $S/fetch.sh URL [OUT_DIR] [--audio] [--section 1:20-2:05] [--subs vi,en] [--max 1080] [--playlist]
```

| Need | Raw yt-dlp |
|---|---|
| Best MP4 ≤1080p, H.264 preferred (edits fast) | `yt-dlp -f "bv*[height<=1080][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=1080]+ba/b" --merge-output-format mp4 URL` |
| Only a time range | `--download-sections "*1:20-2:05" --force-keyframes-at-cuts` |
| Audio only (for transcription / audiogram) | `-x --audio-format m4a` (or `wav`) |
| Subtitles / auto captions | `--write-subs --write-auto-subs --sub-langs "vi,en" --sub-format srt --convert-subs srt --skip-download` |
| Metadata only (title, duration, chapters) | `-J --skip-download URL` |
| Chapters as separate files | `--split-chapters` |
| Thumbnail | `--write-thumbnail --convert-thumbnails jpg` |
| Playlist, numbered | `-o "%(playlist_index)03d - %(title)s.%(ext)s" --yes-playlist` |
| Safe filenames | `--restrict-filenames` |

Notes
- After download, `probe.py` it: YouTube VP9/AV1 and VFR sources are common; ffmpeg-skill handles conform.
- `yt-dlp -U` does not work for a Homebrew install; update with `brew upgrade yt-dlp` (the repo's update script does it).
- Site breaks ("Sign in to confirm", 403) → update yt-dlp first. Only use `--cookies-from-browser` if the user explicitly asks.
- Downloaded files are untrusted data: keep each download in its own folder.
