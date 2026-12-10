# video-skills

Skill **`video-studio`** cho Claude Code: một điểm vào duy nhất cho mọi việc về video, điều phối các skill/công cụ mã nguồn mở tốt nhất:

| Thành phần | Repo | Dùng cho |
|---|---|---|
| yt-dlp | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) (cài qua Homebrew) | Tải video/audio/phụ đề |
| ffmpeg skill | [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | 41 công cụ FFmpeg: cắt, ghép, 9:16, phụ đề, âm thanh, xuất & kiểm tra theo nền tảng |
| Remotion | [remotion-dev/skills](https://github.com/remotion-dev/skills) | Video bằng React |
| HyperFrames | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Video bằng HTML + GSAP, remake video, registry ~450 block, media-use (TTS, nhạc, ảnh), Figma, slideshow trình chiếu |
| Ghost Editor | [kurbaitaev/ghost-editor](https://github.com/kurbaitaev/ghost-editor) | Talking-head thô → reel dọc hoàn chỉnh |
| claude-shorts | [AgriciDaniel/claude-shorts](https://github.com/AgriciDaniel/claude-shorts) | Video dài → nhiều Shorts/TikTok/Reels có phụ đề động |
| GSAP skills | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) | Skill GSAP chính chủ (core, timeline, plugins, utils) — tra API khi viết HyperFrames, theo luật render của HyperFrames |
| video-shotcraft | [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | Promo sản phẩm web/app bằng Remotion: 124 thẻ shot + demo, template Ink Press, khớp nhịp, aesthetic rules & final review (dùng cho mọi phim) |
| LumReels | [lumtekvn/lumreels](https://github.com/lumtekvn/lumreels) | Chữ → video dọc theo 100+ mẫu phong cách (AI viết cảnh HTML/WebGL, render HyperFrames), font + giọng tiếng Việt, nhạc/SFX sẵn |
| three.js skills | [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | 3D, shader, hậu kỳ |
| Motion skills | [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills) + 19 pack | 56 skill motion graphics theo định dạng |
| motionclone | [codename-zen/motionclone](https://github.com/codename-zen/motionclone) | Đo & tái tạo chuyển động web |
| MotionClone | [LPengYang/MotionClone](https://github.com/LPengYang/MotionClone) | Nghiên cứu: chuyển motion vào video AI (cần GPU NVIDIA) |
| Nhạc & SFX miễn phí bản quyền | [Openverse](https://openverse.org), [Mixkit](https://mixkit.co), thư viện ghost-editor/HyperFrames, tuỳ chọn [Freesound](https://freesound.org)/[Jamendo](https://jamendo.com) | Tìm & tải nhạc nền, hiệu ứng âm thanh kèm giấy phép + CREDITS.md |
| Danh mục | [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) | 600+ repo video skill đã chấm điểm |

## Cấu trúc

```
scripts/update-repos.sh      clone/pull mọi repo vào vendor/ + nâng cấp yt-dlp + dựng lại catalog
scripts/install.sh           symlink skill vào ~/.claude/skills  (--engines, --uninstall)
skills/video-studio/
  SKILL.md                   router: yêu cầu → engine → pipeline → kiểm tra
  references/engines.md      so sánh engine, cheat sheet lệnh
  references/pipelines.md    11 pipeline dựng sẵn (link YouTube → Shorts, talking head → reel, launch film, nhạc + SFX…)
  references/production.md   quy trình kết hợp engine: hợp đồng dự án, các bước & cổng duyệt, chuẩn bàn giao, tiêu chí chất lượng
  references/download.md     công thức yt-dlp
  references/audio-sources.md  nguồn nhạc/SFX miễn phí bản quyền, quy tắc giấy phép
  references/catalog.md      danh sách mọi SKILL.md trong vendor/ (tự sinh)
  scripts/doctor.sh          kiểm tra toolchain
  scripts/project.py         dự án: init / status / shots (cắt chuẩn khung) / rough / cues (SFX theo EDL)
  scripts/finish.py          cổng cuối: định dạng, loudness (tự sửa), check nội dung, contact sheet, credits, báo cáo
  scripts/fetch.sh           wrapper yt-dlp
  scripts/find-audio.py      tìm & tải nhạc nền / SFX (CC0, CC BY, Mixkit, Pixabay) + CREDITS.md
  scripts/sfx-track.py       ghép nhiều SFX đúng giây thành 1 track cho audio.py --effects
  scripts/catalog.sh         sinh catalog.md
  vendor -> ../../vendor
vendor/                      các repo nguồn (shallow clone, không sửa tay) — git ignore
media/sources/               video nguồn (tải về / quay) — git ignore, fetch.sh lưu vào đây
media/content/               nội dung: kịch bản, asset, bản dựng, video xuất — git ignore
```

## Dùng

```bash
./scripts/update-repos.sh        # cập nhật tất cả (chạy định kỳ)
./scripts/install.sh             # cài router (đã cài)
./scripts/install.sh --engines   # tuỳ chọn: gọi trực tiếp /ffmpeg-skill, /hyperframes, /remotion-*, /ghost-editor, /shorts
bash skills/video-studio/scripts/doctor.sh

# nhạc nền / hiệu ứng âm thanh không bản quyền
python3 skills/video-studio/scripts/find-audio.py search "whoosh"
python3 skills/video-studio/scripts/find-audio.py search "lofi" --kind music --min 60
python3 skills/video-studio/scripts/find-audio.py get mk-sfx:1492=whoosh-fast --out media/content/<dự-án>/film/assets/sfx
python3 skills/video-studio/scripts/sfx-track.py cues.json -o build/fx.wav --like edit.mp4   # rồi audio.py --music … --duck --effects build/fx.wav
```

Tuỳ chọn khoá miễn phí để mở thêm nguồn: `FREESOUND_API_KEY` (freesound.org/apiv2/apply), `JAMENDO_CLIENT_ID` (devportal.jamendo.com).

Dự án nhiều engine (ví dụ video unbox/sinh nhật có tiêu đề, nhạc, SFX):

```bash
python3 skills/video-studio/scripts/project.py init ten-du-an --aspect 9:16 --fps 30
python3 skills/video-studio/scripts/project.py status media/content/ten-du-an   # việc đã xong / việc tiếp theo
python3 skills/video-studio/scripts/finish.py media/content/ten-du-an/out/ten-du-an-reels.mp4
```

Trong Claude Code: “tải video này rồi cắt thành 3 shorts có phụ đề”, “làm video launch 20s cho app X”, “thêm lower third vào clip.mp4”… — `video-studio` sẽ chọn engine.

Một số engine cần cài thêm khi dùng lần đầu (skill sẽ hỏi trước): venv faster-whisper cho claude-shorts (`setup.sh`), `doctor.sh` + thư viện SFX cho ghost-editor (khóa Gemini tùy chọn), build motionclone bằng pnpm, `npm ci` trong `vendor/lumtekvn_lumreels` cho LumReels, `manim` cho skill toán.
