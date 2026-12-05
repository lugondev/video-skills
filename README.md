# video-skills

Skill **`video-studio`** cho Claude Code: một điểm vào duy nhất cho mọi việc về video, điều phối các skill/công cụ mã nguồn mở tốt nhất:

| Thành phần | Repo | Dùng cho |
|---|---|---|
| yt-dlp | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) (cài qua Homebrew) | Tải video/audio/phụ đề |
| ffmpeg skill | [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | 41 công cụ FFmpeg: cắt, ghép, 9:16, phụ đề, âm thanh, xuất & kiểm tra theo nền tảng |
| Remotion | [remotion-dev/skills](https://github.com/remotion-dev/skills) | Video bằng React |
| HyperFrames | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Video bằng HTML + GSAP, remake video, registry hiệu ứng |
| Ghost Editor | [kurbaitaev/ghost-editor](https://github.com/kurbaitaev/ghost-editor) | Talking-head thô → reel dọc hoàn chỉnh |
| claude-shorts | [AgriciDaniel/claude-shorts](https://github.com/AgriciDaniel/claude-shorts) | Video dài → nhiều Shorts/TikTok/Reels có phụ đề động |
| three.js skills | [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | 3D, shader, hậu kỳ |
| Motion skills | [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills) + 19 pack | 56 skill motion graphics theo định dạng |
| motionclone | [codename-zen/motionclone](https://github.com/codename-zen/motionclone) | Đo & tái tạo chuyển động web |
| MotionClone | [LPengYang/MotionClone](https://github.com/LPengYang/MotionClone) | Nghiên cứu: chuyển motion vào video AI (cần GPU NVIDIA) |
| Danh mục | [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) | 600+ repo video skill đã chấm điểm |

## Cấu trúc

```
scripts/update-repos.sh      clone/pull mọi repo vào vendor/ + nâng cấp yt-dlp + dựng lại catalog
scripts/install.sh           symlink skill vào ~/.claude/skills  (--engines, --uninstall)
skills/video-studio/
  SKILL.md                   router: yêu cầu → engine → pipeline → kiểm tra
  references/engines.md      so sánh engine, cheat sheet lệnh
  references/pipelines.md    9 pipeline dựng sẵn (link YouTube → Shorts, talking head → reel, launch film…)
  references/download.md     công thức yt-dlp
  references/catalog.md      danh sách mọi SKILL.md trong vendor/ (tự sinh)
  scripts/doctor.sh          kiểm tra toolchain
  scripts/fetch.sh           wrapper yt-dlp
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
```

Trong Claude Code: “tải video này rồi cắt thành 3 shorts có phụ đề”, “làm video launch 20s cho app X”, “thêm lower third vào clip.mp4”… — `video-studio` sẽ chọn engine.

Một số engine cần cài thêm khi dùng lần đầu (skill sẽ hỏi trước): venv faster-whisper cho claude-shorts (`setup.sh`), `doctor.sh` + thư viện SFX cho ghost-editor (khóa Gemini tùy chọn), build motionclone bằng pnpm, `manim` cho skill toán.
