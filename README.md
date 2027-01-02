# video-skills

Skill **`video-studio`** cho Claude Code: một điểm vào duy nhất cho mọi việc về video, điều phối các skill/công cụ mã nguồn mở tốt nhất:

| Thành phần | Repo | Dùng cho |
|---|---|---|
| yt-dlp | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) (cài qua Homebrew) | Tải video/audio/phụ đề |
| ffmpeg skill | [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) | 41 công cụ FFmpeg: cắt, ghép, 9:16, phụ đề, âm thanh, xuất & kiểm tra theo nền tảng |
| Remotion | [remotion-dev/skills](https://github.com/remotion-dev/skills) | Video bằng React |
| HyperFrames | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Video bằng HTML + GSAP, remake video, registry ~450 block, media-use (TTS, nhạc, ảnh), Figma, slideshow trình chiếu |
| Ghost Editor | [kurbaitaev/ghost-editor](https://github.com/kurbaitaev/ghost-editor) | Talking-head thô → reel dọc hoàn chỉnh |
| claude-video-effects | [Vibha-Ramprakash/claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects) | 56 hiệu ứng talking-head (face tracking, chữ sau đầu, orbit, glass widgets…) |
| claude-shorts | [AgriciDaniel/claude-shorts](https://github.com/AgriciDaniel/claude-shorts) | Video dài → nhiều Shorts/TikTok/Reels có phụ đề động |
| GSAP skills | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) | Skill GSAP chính chủ (core, timeline, plugins, utils) — tra API khi viết HyperFrames, theo luật render của HyperFrames |
| video-shotcraft | [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | Promo sản phẩm web/app bằng Remotion: 124 thẻ shot + demo, template Ink Press, khớp nhịp, aesthetic rules & final review (dùng cho mọi phim) |
| motionmaxxing | [Tejashmakwana/motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) | Đạo diễn motion & gate đo (`look.py`, `lint.mjs`) chống "AI slop" cho phim HyperFrames/HTML |
| LumReels | [lumtekvn/lumreels](https://github.com/lumtekvn/lumreels) | Chữ → video dọc theo 100+ mẫu phong cách (AI viết cảnh HTML/WebGL, render HyperFrames), font + giọng tiếng Việt, nhạc/SFX sẵn |
| claude-animation-skills | [artemnovitckii/claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) | 11 style hoạt hình reel: stick-figure, zach-3d-films, low-poly, minecraft voxel, kurzgesagt, dan-koe, map-route, breakdown, graph |
| claude-animation | [buildwithhanif/claude-animation-skill](https://github.com/buildwithhanif/claude-animation-skill) | Hoạt hình vẽ tay 2D bằng code (node canvas → MP4): storybook, cọ + màu nước, nhân vật có rig, game/action có hit-stop, low-poly loop, SFX/nhạc tổng hợp không bản quyền (luật đã chưng cất vào `references/animation.md`) |
| line-art-animation | [JDhruv14/line-art-animation](https://github.com/JDhruv14/line-art-animation) | Hoạt hình nét mực SVG/TS (nhân vật đi/chạy/phản ứng, cảnh phố/quán, ngày/đêm, xuất video) |
| Lottie (text-to-lottie) | [diffusionstudio/lottie](https://github.com/diffusionstudio/lottie) | Tạo animation Lottie/Bodymovin JSON chuẩn Skia Skottie (logo, icon, UI microinteraction, lower third) |
| HeyGen Skills | [heygen-com/skills](https://github.com/heygen-com/skills) | AI Avatar, v3 Video Agent & dịch/lồng tiếng video khớp khẩu hình (cần `HEYGEN_API_KEY`) |
| explainroo | [vincentsch/explainroo](https://github.com/vincentsch/explainroo) | Explainer nhanh không cần API key (Kokoro TTS local + Whisper word timing + Canvas) |
| OpenMontage | [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | Route chuyên biệt: tạo clip bằng AI video gen (Veo/Sora/Kling/Seedance/ComfyUI), ghép stock footage (Pexels/Pixabay), dựng cảnh 3D Blender & storyboard Backlot (`AGPL-3.0`) |
| rea-video | [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video) | Mổ xẻ video tham khảo từng shot: quay thật / AI / code, nhịp dựng, âm thanh, vì sao hút, kế hoạch làm lại (VIDEO.md) |
| shorts-kit | [howznguyen/shorts-kit](https://github.com/howznguyen/shorts-kit) | Short kể chuyện kiến thức bằng Remotion: luật SOUL, 20 flow kể chuyện, sổ fact, bản đồ VN/globe, 160+ thẻ shot (luật đã chưng cất vào `references/directing.md`) |
| Luật đạo diễn | chưng cất từ shorts-kit, video-shotcraft, OpenMontage, rea-video, image-studio, imagine, claude-animation | `references/directing.md` (kịch bản, flow, storyboard, chọn ảnh/footage/nhạc, bìa + caption), `references/animation.md` (nhân vật diễn, chi tiết nét vẽ, nhịp on twos, hit-stop, SFX theo va chạm), `references/image-prompts.md`, `scripts/script_check.py`, `scripts/handoff.py` |
| Lemo-Opuscar | [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) (clone thưa ~32 MB) | 99 phong cách phim làm bằng code (màu nước, phù thế hội, bản vẽ kỹ thuật, tháo rời sản phẩm, ảnh vệ tinh…) + bộ công cụ render(t)/still/contact sheet/mux; đã đo: renderer của nó chậm hơn HyperFrames 2–3× trên máy này, nên dùng vì phong cách, không vì tốc độ (đã chưng cất vào `references/opuscar.md`; docs CC BY-NC: được dùng làm phim của mình, kể cả thương mại, không chép vào repo) |
| capcut-cli | [renezander030/capcut-cli](https://github.com/renezander030/capcut-cli) (`npm install -g capcut-cli`) | Tạo/sửa project CapCut/JianYing từ terminal: phụ đề, timing, speed, volume, fade, cắt dài → shorts; mở lại trong CapCut mọi track vẫn sửa được (skill `capcut-edit`) |
| seek2mp4 | [TongDucThanhNam/seek2mp4](https://github.com/TongDucThanhNam/seek2mp4) (npm, cài bằng `scripts/fast_render.py --install`) | Render phim HyperFrames nhanh hơn ~2 lần trên Apple Silicon, có motion blur thật; script tự chặn phim không hợp và xuất ảnh so với HyperFrames (`references/fast-render.md`) |
| three.js skills | [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | 3D, shader, hậu kỳ |
| Motion skills | [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills) + 19 pack | 56 skill motion graphics theo định dạng |
| motionclone | [codename-zen/motionclone](https://github.com/codename-zen/motionclone) | Đo & tái tạo chuyển động web |
| MotionClone | [LPengYang/MotionClone](https://github.com/LPengYang/MotionClone) | Nghiên cứu: chuyển motion vào video AI (cần GPU NVIDIA) |
| Nhạc & SFX miễn phí bản quyền | [Openverse](https://openverse.org), [Mixkit](https://mixkit.co), thư viện ghost-editor/HyperFrames, tuỳ chọn [Freesound](https://freesound.org)/[Jamendo](https://jamendo.com) | Tìm & tải nhạc nền, hiệu ứng âm thanh kèm giấy phép + CREDITS.md |
| Danh mục | [zhuyansen/awesome-claude-video-skills](https://github.com/zhuyansen/awesome-claude-video-skills) | 600+ repo video skill đã chấm điểm |

Skill **`video-360`**: dựng phim phẳng từ video 360 (Insta360 `.insv` hoặc video 2:1): đọc lời và hình để tìm câu chuyện (cả video phẳng), dò khoảnh khắc, so góc máy, bám mặt / vật thể, tiny planet, whip, freeze, orbit…

Skill **`zorva-content`**: gửi nội dung ZORVA 3D (dự án video xong gồm phim + bìa + caption, bài viết, ảnh, video, file) lên Telegram qua @zorva3d_bot.

## Cấu trúc

```
.claude/agents/codex-scriptwriter.md   subagent viết kịch bản: giao Codex viết, soát lại, trả về để duyệt (.opencode/agents/ link tới cùng file)
scripts/update-repos.sh      clone/pull mọi repo vào vendor/ + nâng cấp yt-dlp + dựng lại catalog
scripts/install.sh           symlink skill vào ~/.claude/skills  (--engines, --uninstall)
skills/video-studio/
  SKILL.md                   router: yêu cầu → engine → pipeline → kiểm tra
  references/engines.md      so sánh engine, cheat sheet lệnh
  references/directing.md    tư duy đạo diễn: brief, flow kể chuyện, viết cho giọng đọc, sổ fact, storyboard, chọn ảnh/footage/nhạc, bìa + caption, phân phối
  references/reverse.md      mổ xẻ video tham khảo (rea-video): làm thế nào, vì sao hút, làm lại bằng engine của mình
  references/animation.md    nghề hoạt hình: beat có trạng thái cuối, chi tiết base→texture→edge, rig, nhịp on twos, hit-stop, SFX theo va chạm, engine claude-animation
  references/sound.md        mix (mức âm lượng, EQ cho giọng), canh SFX, chọn BPM/tông, prompt tạo nhạc
  references/video-prompts.md  prompt video AI: 5 ô bắt buộc, từ vựng camera, cách viết riêng cho Seedance/Veo/Sora/Kling/Runway/LTX/Hunyuan/Grok
  references/image-prompts.md  viết prompt ảnh AI (ảnh mới / sửa ảnh), ảnh khung đầu cho video AI, thói quen chi phí
  references/pipelines.md    13 pipeline dựng sẵn (link YouTube → Shorts, talking head → reel, launch film, phân tích video viral, tập series có lồng tiếng…)
  references/codex-script.md  phân vai Codex viết / Claude dựng, và bản hướng dẫn gửi cho Codex
  references/production.md   quy trình kết hợp engine: hợp đồng dự án, các bước & cổng duyệt, chuẩn bàn giao, tiêu chí chất lượng
  references/plugins.md      profile nhân vật (tên, hình, màu, chuyển động, âm thanh), mascot, style: chọn, đổi, ghi nhớ, tự tạo
  references/tts.md          giọng đọc tiếng Việt: cài, chọn giọng, lồng tiếng theo kịch bản
  references/download.md     công thức yt-dlp
  references/audio-sources.md  nguồn nhạc/SFX miễn phí bản quyền, quy tắc giấy phép
  references/catalog.md      danh sách mọi SKILL.md trong vendor/ (tự sinh)
  scripts/doctor.sh          kiểm tra toolchain
  scripts/project.py         dự án: init / status / shots (cắt chuẩn khung, tự khớp màu) / rough / cues (SFX theo EDL)
  scripts/insv.py            đọc video 360 .insv của Insta360 (X6, X5, X4): xem nhanh, ghép, xuất góc phẳng
  scripts/color_match.py     đồng bộ màu mọi cảnh quay trong phim (project.py shots tự gọi)
  scripts/script_check.py    soát kịch bản tiếng Việt trước TTS (dấu hai chấm, câu dài, câu sáo, số chưa có nguồn) + nghe lại giọng bằng whisper tìm đoạn lặp
  scripts/codex_script.py    Codex viết kịch bản (brief, facts, lời thoại, storyboard), kiểm tra; Claude dựng video + effect
  scripts/handoff.py         bàn giao: thử bìa ở cỡ lưới 200 px, caption.txt, pinned-comment.txt có đủ credit
  scripts/finish.py          cổng cuối: định dạng, loudness (tự sửa), check nội dung, contact sheet, credits, báo cáo
  scripts/studio.py          chọn profile / mascot / style cho từng video, nhớ theo người yêu cầu, trang xem thử, tạo plugin mới
  scripts/mouth.py           file giọng nói → khẩu hình mascot (mọi ngôn ngữ, có tiếng Việt)
  scripts/tts.py             cài & chạy giọng đọc tiếng Việt ngay trên máy: Qwen3-TTS Vi (rõ hơn, chậm hơn) hoặc VieNeu-TTS v3 Turbo (nhanh, 25 giọng); clone giọng
  scripts/videos.py          danh sách video của profile theo chủ đề: việc tiếp theo, trạng thái, thêm ý tưởng (studio.py videos)
  scripts/sfx_kit.py         tổng hợp bộ âm thanh riêng cho từng profile (không vướng bản quyền)
  plugins/art/iso.js         28 minh hoạ động theo nét vẽ zorva3d.com
  plugins/                   profile (zorva3d: Tegu + Nozzle theo branding zorva3d.com; tegu-maker, nozzle-lab), mascot (tegu, nozzle) và style (zorva, zorva-dark, maker-paper, clean-dark, pop-color) có sẵn
  scripts/fetch.sh           wrapper yt-dlp
  scripts/find-audio.py      tìm & tải nhạc nền / SFX (CC0, CC BY, Mixkit, Pixabay) + CREDITS.md
  scripts/sfx-track.py       ghép nhiều SFX đúng giây thành 1 track cho audio.py --effects
  scripts/catalog.sh         sinh catalog.md
  vendor -> ../../vendor
skills/video-360/
  SKILL.md                   các bước, bảng kiểu máy, nguyên tắc dựng
  scripts/v360.py            moments / angles / plan / render (cài: v360.py install)
skills/zorva-content/
  SKILL.md                   các bước gửi, quy tắc hỏi trước khi gửi, cài đặt
  scripts/tg.py              check / post (cả dự án video) / send (chữ, file); tự nén video trên 50 MB, không gửi trùng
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

Kịch bản do Codex viết, video và effect do Claude dựng (cần `codex login`). Nói “viết kịch bản cho video X” để gọi subagent `codex-scriptwriter`, hoặc chạy tay:

```bash
P=media/content/ten-du-an                                                       # đã project.py init
python3 skills/video-studio/scripts/codex_script.py write $P --task yeu-cau.md   # Codex viết, rồi tự kiểm tra
python3 skills/video-studio/scripts/codex_script.py revise $P "câu 4 dài quá, đổi hook"
```

Gửi lên Telegram (cần `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` trong `~/.config/zorva-content/telegram.env`, quyền 600, không để trong repo):

```bash
python3 skills/zorva-content/scripts/tg.py check                                   # kiểm tra bot và quyền đăng, không gửi gì
python3 skills/zorva-content/scripts/tg.py post media/content/ten-du-an --dry-run  # xem trước; bỏ --dry-run để gửi thật
```

Trong Claude Code: “tải video này rồi cắt thành 3 shorts có phụ đề”, “làm video launch 20s cho app X”, “thêm lower third vào clip.mp4”… — `video-studio` sẽ chọn engine.

Một số engine cần cài thêm khi dùng lần đầu (skill sẽ hỏi trước): venv faster-whisper cho claude-shorts (`setup.sh`), `doctor.sh` + thư viện SFX cho ghost-editor (khóa Gemini tùy chọn), `setup.sh` cho `claude-video-effects`, `./install.sh` trong `artemnovitckii_claude-animation-skills`, `npm install --no-package-lock` trong `buildwithhanif_claude-animation-skill/plugins/claude-animation/skills/claude-animation`, `npx explainroo doctor --fetch` cho explainroo, `HEYGEN_API_KEY` + CLI cho HeyGen skills, venv riêng (`requirements.txt`) + `.env` API key cho OpenMontage, build motionclone bằng pnpm, `npm ci` trong `vendor/lumtekvn_lumreels` cho LumReels, `manim` cho skill toán, `LEMO_OPUSCAR_HOME=vendor/lemomo-ai_lemo-opuscar sh vendor/lemomo-ai_lemo-opuscar/plugin/skills/lemo-opuscar/scripts/setup.sh deps` (~350 MB) cho Lemo-Opuscar.
