# Format family: "Thế là bạn…" (chain of fixes)

A reusable script format for voiced knowledge shorts (60–130 s, 9:16). The viewer is the one doing it: they meet a
problem, take the obvious fix, the fix causes the next problem, and so on until the finished result is on screen and
the narrator says "Chúc mừng bạn, bạn đã … X". A lazy sidekick breaks the tension every few beats.

The engine is always the same loop: **"Nhưng** [problem]. **Thế là bạn** [fix]." Only the subject, the start, the
numbers and the end line change with the variant (§1). Distilled from two reference shorts (a mountain tunnel, a
20-storey building taken down from the bottom): only the structure is kept; never reuse their text, their sidekick's
name or their pictures (`SKILL.md` §5).

## 1. Variants

| Variant | Subject | Start | Reversal is usually | End line |
|---|---|---|---|---|
| **Phát minh** | a large real work of engineering (hầm, cầu, cao ốc, đập, tàu) | "Nếu bạn muốn…" / "Bạn phải…" + a constraint | the structure holds itself, or do it backwards | "Chúc mừng bạn, bạn đã phát minh ra X." |
| **Tự làm** | a device built up from a household tool (máy in 3D, tủ lạnh, loa, máy hàn) | "Cái … nhà bạn hư, ra tiệm không ai bán…" → "Thế là bạn tự làm." | stop doing the obvious thing (don't print solid) | "Chúc mừng bạn, bạn vừa tự làm ra X." + it builds the next thing |
| **Sửa lỗi** | one fault, chased to its real cause (stringing, warping, lệch lớp, máy kêu) | the fault as a picture + what it ruined | the cause was somewhere else (not the machine: the filament, the room, the file) | "Chúc mừng bạn, bạn đã sửa xong lỗi X." |
| **Tạo model** | one object designed to be printed and used (móc treo, hộp có nắp, kẹp, giá đỡ điện thoại) | the need + why buying fails ("không ai bán đúng cỡ") | change the direction, not the size (print it lying down, a 45° slope instead of support) | "Chúc mừng bạn, bạn vừa thiết kế xong X." |
| **Quy trình** | how a product is made at scale (cuộn filament, viên nén, lon nước) | the raw material in your hand + "làm sao thành…" | one step that seems wasteful is what makes it work | "Chúc mừng bạn, bạn vừa mở xưởng làm X." |

Pick the variant from the question asked: "cái này ra đời thế nào" → Phát minh / Tự làm; "lỗi này sửa sao" → Sửa lỗi;
"model này làm sao ra được" → Tạo model; "cái này sản xuất ra sao" → Quy trình.

**Numbers by variant**: Phát minh: of one named real project (length, tonnes, days). Tự làm: working values (°C, mm,
%). Sửa lỗi: the settings that change, before → after. Tạo model: dimensions and tolerances. Quy trình: rates and
quantities of one named process. Every one in `build/facts.json`.

## 2. Skeleton (timing for ~110 s; Sửa lỗi and Tạo model run 60–90 s with 7–10 loops)

| Part | s | What it does | Model line |
|---|---|---|---|
| **Hook** | 0–5 | an impossible-looking fact or a ruined result + one question; no greeting | "Trên đầu là cả ngàn mét núi, mà trong hầm không có một cây cột nào. Vậy cái gì đỡ?" |
| **Setup** | 5–12 | the need and the obvious bad option, with one number | "Đường đèo quanh co 20 cây số. Xe bò cả tiếng mới tới." |
| **First move** | 12–18 | "Thế là bạn…" the bold, simple decision | "Thế là bạn đào thẳng luôn, xuyên qua bụng núi." |
| **Chain** | 18–95 | 7–14 loops of **"Nhưng** [problem]. **Thế là bạn** [fix]." | see §3 |
| **The reversal** | inside the chain, ~55–65 % | the counter-intuitive fix that answers the hook | "Thế là bạn không chống nữa." … "Đá tự đỡ đá." |
| **Grow-up line** | last 15 s | from the first small act to the result, with its final size or setting | "Từ một lỗ khoan, giờ là con đường hơn 6 cây số." |
| **Payoff** | | the variant's fixed end line | "Chúc mừng bạn, bạn đã phát minh ra hầm xuyên núi." |
| **Sidekick tag** | last 5 s | the last laugh, a callback to the sidekick's first gag | the sidekick slept through it all, and is better off |
| **Hold** | 3–4 | last frame, music at 0 | |

## 3. Rules of the chain (what makes it work)

1. **Every "Nhưng" is caused by the previous fix**, or by the world reacting to it (nổ mìn → khói; khói tan → đá nứt;
   chống cột → xe chạy chỗ nào; hạ nhiệt độ → lớp không dính). A problem from nowhere breaks the chain; at most 2 per film.
2. **One loop = 2–4 short sentences**: the problem as a picture, then the fix as an action. A full stop after each
   clause (`directing.md` §3: commas do not pause).
3. **Rejected fix first, sometimes.** 2–3 times per film, name the obvious fix and kill it in the same breath
   ("Bạn tính dựng cột chống. Nhưng dựng cột giữa đường thì xe chạy chỗ nào?"). This sets up the reversal.
4. **One reversal per film**: "Thế là bạn **không** … nữa" / "Thế là bạn làm ngược lại". It is the film's answer to the
   hook; tell it slower, then one short sentence that hits ("Đá tự đỡ đá.").
5. **A number every 2–3 loops**, made visible by an everyday object: "4 bình nước 20 lít mỗi giây", "mỏng cỡ hai tờ
   giấy", "con đội như con đội thay bánh xe, mà nặng tới 3 tấn".
6. **One image per hard idea**, from daily life: áo mưa cho cái hầm, lỗ mũi để hầm hít thở, rã ra như bánh in,
   bóp tuýp kem đánh răng, cắt khoanh chả lụa. Never two images for one idea.
7. **Terms are said as what they do**, never by name first: "cây thép cắm sâu vô đá" (not "neo"), "lưới tổ ong bên
   trong" (not "infill"), "rút sợi nhựa lui lại một chút" (not "retraction"). The real name may show as a label.
8. **Register**: spoken southern Vietnamese, second person "bạn", short (median ~8–10 syllables, `script_check.py P
   --register talk`). Colloquial words are the voice of the format: ngó vô, cứng ngắc, ngọt xớt, y chang, chút xíu.
9. **"Where am I" marker**: the result grows or heals on screen (the tunnel gets longer, the building lower, the machine
   gets parts, the strings get fewer, the model gets features). No spoken numbering of steps.
10. **Banned**: "bạn có biết", "hãy cùng", a summary before the payoff, hype adjectives, more than one "Chúc mừng".
11. **Sửa lỗi must be true to the order a real person would try**: cheapest and most likely first; every setting
    change is a real one with real values, and the final fix is the documented cause, not a guess.

## 4. The sidekick

A lazy friend who does nothing useful, never explains, and always ends better off than "bạn".

- **Our own character, never the reference's.** For ZORVA films: Tegu (a lizard that sleeps in the sun) is the natural
  sidekick; on other channels pick a short name and keep it the same in every episode, across all variants.
- **Appears every 3–4 loops** (3–5 times per film), one line each, always about the current step: props a loose rock
  with a broom, picks up the supports to use as toothpicks, collects the plastic strings as a bird's nest.
- **The running trait** (sleep, eat, refuse to move) gets a callback in the last line.
- **The tag** turns the result into the sidekick's small win: "Hồi trước ở sân thượng, giờ thành nhà mặt tiền."
- On screen: the mascot's `sleepy`, `shrug`, `laugh` poses; one cue per gag, `listen`/`idle` otherwise (`plugins.md`).

## 5. Choosing a subject

A subject fits when all are true:
- [ ] The naive way obviously fails, and the hook can say why in one sentence.
- [ ] There are enough problems that each come from the previous fix (draft the chain as a bare list first:
      10–14 for Phát minh / Tự làm / Quy trình, 7–10 for Sửa lỗi / Tạo model).
- [ ] There is one counter-intuitive trick at its heart (the reversal).
- [ ] Real numbers exist and can be sourced (§1 Numbers by variant).
- [ ] Every step can be drawn simply (side cut-away, isometric, or the real print on a turntable).

Subject bank:
- Phát minh: hầm dưới đáy sông (đốt hầm đúc trên bờ rồi dìm xuống), dời nguyên căn nhà, cầu dây văng, cầu quay, âu thuyền, thang máy.
- Tự làm: máy in 3D, tủ lạnh, máy hàn, cái loa, máy sấy filament.
- Sửa lỗi: stringing, cong mép (warping), lệch lớp, lớp đầu không dính, nghẹt đầu phun, bề mặt sọc (ringing).
- Tạo model: móc treo tường, hộp có nắp khớp, bản lề in liền, kẹp dây, giá đỡ điện thoại, bánh răng thay thế.
- Quy trình: cuộn filament, nhựa PLA từ bắp, kính cường lực, lon nước, viên gạch.

## 6. In the project

Follow pipeline O in `pipelines.md`:
- Brief: flow = **"Chain of fixes"** (`directing.md` §2), the variant, hook = §2 Hook, payoff = the variant's end line,
  no spoken CTA (pinned comment only), the sidekick and its trait.
- `build/facts.json`: one entry per number and per claim of how it is really done; for Phát minh / Quy trình name the
  project or factory the numbers come from (and show it on screen, small, at the end); for Sửa lỗi and Tạo model the
  printer, filament and slicer the values were tested on.
- `build/voice.json`: one narrator (`who: "lead"`); the sidekick's lines are told by the narrator; one line = one
  sentence. Pauses: `gap` 0.15 inside a loop, 0.35 between loops, 0.6 before the reversal and before "Chúc mừng".
- Storyboard: one shot per loop; problem frame (red mark on what fails) → fix frame (the new part builds in, or the
  setting changes on a slicer card in `vs-data`); the sidekick in a corner with its gag. Mascot `surprised` on the
  reversal, `celebrate` on the payoff. Sửa lỗi / Tạo model: real prints or `VideoArt` drawings (`warp`, `stringing`,
  `shift`, `level`, `drying`, `detail`, `load`…) beat generic pictures.
- Music: light, curious, steady bed; a small "pop" SFX on each "Thế là bạn" fix, one bigger hit on the reversal.
  ≤ 5 kinds of SFX.

```json
{"start": 0.3, "tail": 3, "lines": [
  {"who": "lead", "text": "Trên đầu là cả ngàn mét núi, mà trong hầm không có một cây cột nào.", "gap": 0.2},
  {"who": "lead", "text": "Vậy cái gì đỡ?", "gap": 0.5},
  {"who": "lead", "text": "Nhưng khói vừa tan, bạn ngước lên.", "gap": 0.15},
  {"who": "lead", "text": "Đá trên nóc nứt thành từng cục.", "gap": 0.35}
]}
```

## 7. Worked examples

All numbers below are typical values to verify in `facts.json` before use.

### 7a. Tự làm: "Bạn vừa tự làm ra máy in 3D" (full script, ≈ 118 s, `script_check` PASS)

> Một cuộn dây nhựa, mà in ra được cái bánh răng chạy ngon lành. Vậy ai đúc?
> Cái móc treo đồ nhà bạn gãy. Ra tiệm thì không ai bán đúng cỡ.
> Thế là bạn tự làm. Lấy cây súng keo, nặn đại một cái.
> Nhưng tay bạn run. Keo chảy tùm lum, chỗ dày chỗ mỏng.
> Thế là bạn gắn súng keo lên một cái khung. Cho động cơ kéo qua kéo lại, trái phải, trước sau. Mỗi bước nhích còn nhỏ hơn sợi tóc.
> Vẽ được một lớp phẳng lì. Nhưng muốn cao lên thì sao?
> Thế là bạn hạ bàn xuống chút xíu, mỏng cỡ hai tờ giấy. Rồi vẽ lớp kế chồng lên. Cứ vậy chồng cả trăm lớp.
> Con Tegu ngồi coi máy in. Coi được ba lớp là ngủ.
> Nhưng keo súng mềm èo. Treo cái áo lên là cong.
> Thế là bạn đổi qua sợi nhựa PLA làm từ tinh bột bắp. Nấu chảy hơn 200 độ, nguội lại là cứng.
> Nhưng đầu phun to quá. Nét in như con sâu.
> Thế là bạn khoét lỗ còn 0,4 mi-li-mét, nhỏ hơn đầu bút bi.
> Nhưng lỗ nhỏ thì nhựa ra không kịp.
> Thế là bạn gắn bánh răng kẹp sợi nhựa, đẩy vô như bóp tuýp kem đánh răng.
> Nhưng nhựa nóng chảy ngược lên trên. Nghẹt cứng cái ống.
> Thế là bạn gắn quạt cho khúc trên luôn mát. Chỉ cái đầu dưới là nóng.
> Nhưng lớp đầu tiên cứ bong ra, cong mép như bánh tráng nướng.
> Thế là bạn hâm nóng cái bàn lên 60 độ. Nhựa bám chặt.
> Nhưng chỗ cái móc chìa ra ngoài thì không có gì đỡ. Nhựa rớt lòng thòng như sợi mì.
> Thế là bạn in thêm mấy cây chống tạm. In xong bẻ bỏ.
> Con Tegu lượm mấy cây chống về làm tăm.
> Nhưng in đặc ruột thì tốn nhựa, chạy cả ngày.
> Thế là bạn không in đặc nữa. Chỉ in vỏ ngoài, bên trong là lưới tổ ong. Chừng 15 phần trăm nhựa mà vẫn cứng.
> Nhưng ai mà chỉ cho máy từng đường đi?
> Thế là bạn viết phần mềm cắt mô hình ra từng lớp, như cắt khoanh chả lụa. Lớp nào cũng thành một đường đi cho đầu phun.
> Từ một cây súng keo, giờ máy tự in ra cái móc, cái bánh răng. Rồi in luôn linh kiện cho cái máy in khác.
> Chúc mừng bạn, bạn vừa tự làm ra máy in 3D.
> Còn con Tegu thì in đúng một món. Cái gối. Cứng ngắc, mà nó vẫn ngủ ngon.

### 7b. Sửa lỗi: "Bạn đã sửa xong lỗi kéo tơ" (chain, write it out per §3)

Hook: "Cái tượng in đẹp như hình. Mà phủ một lớp tơ nhện từ đầu tới chân. Ai giăng?"
1. Đầu phun đi qua khoảng trống, nhựa còn chảy, kéo theo sợi tơ → **Thế là bạn** rút sợi nhựa lui lại một chút trước khi đi qua.
2. Tơ bớt, vẫn còn → rút lui nhiều hơn.
3. Rút lui quá nhiều, nhựa nguội nghẹt trong ống, lớp kế bị thiếu → trả lại mức cũ, **Thế là bạn** hạ nhiệt độ đầu phun 10 độ.
4. Nhiệt thấp, các lớp dính yếu, bẻ cái là tách → tăng lại 5 độ, cho đầu phun chạy nhanh hơn ở khoảng trống.
5. Vẫn tơ. Sidekick lượm tơ về làm tổ.
6. **Reversal**: lỗi không nằm ở máy. Cuộn nhựa để ngoài trời ẩm, hút nước; nước sôi trong đầu phun thành bọt, đẩy nhựa ra → **Thế là bạn** sấy cuộn nhựa (PETG khoảng 65 độ, 4–6 giờ: verify).
7. Sấy xong lại để ngoài, hai ngày sau tơ quay lại → **Thế là bạn** cất vào hộp kín với gói hút ẩm, in thẳng từ hộp.
Grow-up: "Từ một cái tượng giăng tơ, giờ in ra trơn láng." → "Chúc mừng bạn, bạn đã sửa xong lỗi kéo tơ." → tag.

### 7c. Tạo model: "Bạn vừa thiết kế xong cái móc treo tường" (chain)

Hook: "Cái móc nhựa mỏng hơn ngón tay, mà treo được cái balo. Sao không gãy?"
1. Vẽ cái móc chữ J, in đứng → treo lên là gãy ngang, đúng chỗ hai lớp dính nhau.
2. **Reversal**: không làm dày, **Thế là bạn** in nằm ngang, cho các lớp chạy dọc theo cái móc. Gãy là phải gãy cả sợi nhựa.
3. In nằm thì đầu móc cong chìa ra, không có gì đỡ → bo dốc 45 độ thay vì in cây chống.
4. Lỗ bắt vít vừa khít trên máy tính, in ra vít không lọt → nới lỗ thêm 0,2 mi-li-mét (verify).
5. Đầu vít lồi, cấn đồ → khoét loe miệng lỗ cho đầu vít chìm.
6. Góc trong vuông, lực dồn một chỗ, nứt → bo tròn góc trong.
7. Sidekick treo mình lên thử, móc không gãy, nó ngủ luôn trên đó.
Grow-up: "Từ một nét chữ J, giờ là cái móc treo được cái balo." → "Chúc mừng bạn, bạn vừa thiết kế xong cái móc treo tường." → tag.

## 8. Check before showing the script

- [ ] Hook = fact or ruined result + question in ≤ 5 s; the reversal answers it.
- [ ] Loop count fits the variant; each "Nhưng" follows from the fix before it (≤ 2 exceptions).
- [ ] One reversal, told slower, followed by a short hit line.
- [ ] A number every 2–3 loops, each with an everyday comparison, each in `facts.json`.
- [ ] Sidekick 3–5 times, always tied to the current step, callback in the tag; not the reference's character.
- [ ] Grow-up line → the variant's "Chúc mừng bạn…" → tag; nothing after.
- [ ] `script_check.py P --register talk` clean.