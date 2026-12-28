# Technical Review: Gambit Master vs EngineDChess (Evidence-Labeled)

> สถานะ: เอกสารโครงการ (project analysis) — เขียนเมื่อ 2026-12 · อัปเดต 2026-12-28 หลังตรวจคลิปเดสก์ท็อป + คลิปมือถือ iOS Safari และตรวจ PR #56 เทียบ `main` (`v0.4.0`)
> กฎของเอกสารนี้: **แยกหลักฐานออกจากข้อสันนิษฐานเสมอ** — ฝั่ง Gambit Master อ้างอิงจากโค้ดจริงบน `main`,
> ฝั่ง EngineDChess อ้างอิงเฉพาะวิดีโอตัวอย่าง 2 คลิป (เดสก์ท็อป 27.11 วินาที และมือถือ iPhone Safari 27.97 วินาที; ไม่มี trial, ไม่มีเอกสาร)
>
> ป้ายกำกับหลักฐาน:
> - ✓ **Confirmed** — มีหลักฐานยืนยัน
> - △ **Partially Confirmed** — เห็นบางส่วน ยังไม่ทราบรายละเอียด
> - ❓ **Unknown** — ไม่มีหลักฐานเพียงพอ (การไม่เห็นในวิดีโอ ≠ ไม่มีฟีเจอร์ — ห้ามใช้ ✕ แทน ❓)
> - ✕ **Not Available** — มีหลักฐานยืนยันว่าไม่มี

## 1. สิ่งที่ยืนยันได้จากวิดีโอ EngineDChess (27 วินาที)

| หลักฐาน | ป้าย |
|---|---|
| แท็บ MAIN / OPENINGS / VISUALS + หน้าต่างควบคุมการวิเคราะห์ | ✓ Confirmed |
| Chess Engine = Stockfish | ✓ Confirmed |
| Elo slider ~400–3200 | ✓ Confirmed (คลิปเดสก์ท็อปแสดง `698 Elo -> Inaccuracy chance 29.5%`, `1035 Elo -> 18.3%`, `3200 Elo -> 1.0%`; คลิปมือถือแสดง `1400 Elo -> 13.0%`; step/สูตรจริง = △) |
| Playing Style: Aggressive / Neutral / Defensive | ✓ Confirmed (ผลต่อการเดินจริง = △) |
| ช่อง Book + Inaccuracy Chance + Eval + สถานะ "In theory" | ✓ Confirmed (มี UI + ค่า Inaccuracy เปลี่ยนตาม Elo slider จริงในคลิป; semantics รายช่อง = △) |
| Analysis Lines หลายสี + AUTO + Opponent move + Opponent color + RND | ✓ Confirmed จากคลิปมือถือ: `LINES` แสดง 3 แนวเดินมีป้าย `book` + ปุ่ม `Hide` + บรรทัดคาดเดาตาตอบโต้ (`Reply to e2 → e4: e7 → e5 1400 Elo`); ความหมาย `RND` / วิธีคำนวณ Multi-PV ภายใน = ❓ |
| OPENINGS: King's/Queen's/Scotch/Smith-Morra/Vienna/Blackmar-Diemer/Danish/Evans/Göring Gambit + เลือกขาว/ดำ + Default/Gambit + ค้นหาชื่อ/ลำดับเดิน | ✓ Confirmed (คลิปมือถือแสดงรหัส ECO เช่น `B12`, `C02`, `B22`, `B09`, `A03`, `C24` และจำนวน `26 lines` ในหมวด White Default) |
| VISUALS: ไฮไลต์ช่อง + ลูกศรบนกระดาน + ตัวเลือกสไตล์ | ✓ Confirmed: คลิปเดสก์ท็อปเห็น 4 แบบ (`DASHED`, `GLOW`, `RIBBON`, `FOCUS`); คลิปมือถือเพิ่มแบบที่ 5 (`BOX`) และโชว์ตัวอย่างเส้นจุดเรืองแสง `GLOW` บนกระดานจริง |
| AUTO MOVE + ปุ่ม HALT + RND | ✓ Confirmed จากคลิปมือถือ: มีแท็บ `AUTO` แยก พร้อม `MOVE TIMING` (`FIXED` / `RANDOM` / `HUMAN`) และ `DELAY 0.7s` (ในคลิปสั่งเดิน `1. e4`, `2. Nf3` กับบอท `Grook (300)` จริง; Gambit Master ไม่ทำตาม) |
| ผู้ขายอ้าง: PC/Android ราคาเดียว, 2 นักพัฒนา, engine อัปเดตทุกวัน, iOS ตามหลัง | ❓ Unverified claim (คำพูดผู้ขาย ไม่ใช่หลักฐานวิดีโอ) |
| ทดลองใช้ก่อนซื้อ 30 นาที | ✕ Not Available (ผู้ขายยืนยันไม่เปิดทดลอง) |

### 1.1 หลักฐานเพิ่มเติมจากคลิปมือถือ (`VID_20261228_122717_598.mp4`, 27.97 วินาที, 576×1280)

| หลักฐาน | ป้าย | รายละเอียด |
|---|---|---|
| แพลตฟอร์มที่แสดงในคลิป | ✓ Confirmed | **iOS Safari** เปิดเว็บ `chess.com` (Dynamic Island + แถบ Safari ด้านล่าง) แข่งกับบอท `Grook (300)` (`Гость`/Guest) |
| ข้ออ้าง "ใช้ได้กับมือถือทุกรุ่น Android/iOS" | ❓ Unknown | คลิปแสดงเฉพาะ iOS Safari บนเว็บ ไม่ได้แสดง Android หรือแอป native Chess.com |
| แท็บควบคุม 4 แท็บ | ✓ Confirmed | `MAIN` / `AUTO` / `OPENINGS` / `VISUALS` พร้อมปุ่มไอคอนม้าลอยไว้พับ/เปิดเมนู |
| ตัวเปลี่ยนธีมสี (`THEMES`) | ✓ Confirmed | 5 สี: `Red`, `Blue`, `Green`, `Yellow`, `Purple` + ปุ่ม `Replay intro` |
| แท็บ `AUTO` | ✓ Confirmed | `AUTO MOVE` toggle + `MOVE TIMING` (`FIXED` / `RANDOM` / `HUMAN`) + `DELAY` (`0.7s`) |
| รหัส ECO ใน `OPENINGS` | ✓ Confirmed | `B12`, `C02`, `B22`, `B09`, `A03`, `C24` (`26 lines` ใน White Default) |
| สไตล์แสดงผล `BOX` ใน `VISUALS` | ✓ Confirmed | เพิ่มจาก 4 แบบบนเดสก์ท็อปเป็น 5 แบบ (`DASHED`, `GLOW`, `RIBBON`, `FOCUS`, `BOX`) + `LINK` toggle |

## 2. สิ่งที่ยังไม่ทราบ / ต้องทดสอบก่อนสรุป

| ประเด็น | ป้าย | วิธีแก้ความไม่ทราบ |
|---|---|---|
| Semantics ของ `RND` / `Opponent color` / `LINK` และอัลกอริทึมคำนวณ `Inaccuracy chance` | ❓ Unknown | ทดลองจริงหรือเอกสารผู้พัฒนา |
| ความลึก (depth) และวิธีจัดอันดับของ 3 แนวเดิน | ❓ Unknown | ทดสอบจริง |
| เวอร์ชัน Android: native? Floating overlay? MediaProjection vs Accessibility? ข้อจำกัดอุปกรณ์/perf | ❓ Unknown | **ห้ามนำคลิป iOS Safari หรือ PC ไปสรุปฝั่ง Android** |
| วิธีฉีด/รัน UI บน iOS Safari (Safari Extension vs userscript) | ❓ Unknown | คลิปไม่แสดงขั้นตอนติดตั้ง |
| Board recognition / สร้าง FEN จากหน้าจอบน Android | ❓ Unknown | วิดีโอทั้ง 2 คลิปไม่แสดงเลย |
| Engine รันในเครื่องหรือเรียกเซิร์ฟเวอร์ | ❓ Unknown (สันนิษฐาน "ในเครื่อง" เท่านั้น) | ทดสอบ offline/latency |
| Lifetime vs subscription / อัปเดตฟรีหรือคิดเงิน / Device limit / สิทธิ์ PC+Android / Refund | ❓ Unverified | ให้ผู้ขายยืนยันเป็นลายลักษณ์ |
| แอป iOS native ("iOS ตามมาภายหลัง") | ❓ Unverified promise | รอของจริง (คลิปเป็นเว็บใน Safari) |

## 3. สถานะ Gambit Master ฝั่งเรา (ยืนยันจากโค้ดบน main)

| ฟีเจอร์ | ป้าย | หมายเหตุ |
|---|---|---|
| Android Floating Overlay (SYSTEM_ALERT_WINDOW) + MediaProjection + Board calibration + Teach templates + FEN 64 ช่อง | ✓ Confirmed | ทดสอบบนเครื่องจริง v0.2.0 |
| Continuous analysis loop (~2 วิ, หยุดเมื่อกระดานนิ่ง ×2) | ✓ Confirmed | PR #55 |
| Overlay auto-resume one-shot + จำ bot/FEN/era/Elo | ✓ Confirmed | v0.3.0 (PR #63) |
| Elo dial: Maia-3 500–2600 / SF17 1320–2850 (Backend clamp + Android slider) | ✓ Confirmed | Backend มีมาแต่ v1.10/v1.14.2; slider v0.3.0 |
| In-theory badge (is_book + อ้างอิงเกมจริง) | ✓ Confirmed | v0.3.0 overlay |
| Multi-line analysis: SF17 Multi-PV + **Maia top-human shares** (`POST /api/analysis/lines`) | ✓ Confirmed | v0.3.1/v1.23 (PR #64); overlay แสดง 3 เส้น; เว็บยังไม่มี UI เรียก endpoint นี้ |
| Confidence grid 64 + tap-to-fix | ✓ Confirmed | v0.4.0 (PR #65 merge แล้วบน `main`) |
| Visual arrows/eval bar ใน overlay | ❓ ยังไม่ทำ (roadmap #4) | TextView panel อยู่; มี square mapping พร้อม |
| 7 บุคลิก + book จากเกมจริง 4 ตำนาน (Carlsen 2,466 / Kasparov 1,380 / Tal 1,562 ตำแหน่ง + Fischer 731 เกม) | ✓ Confirmed | เว็บ v1.19–1.22; Android โหลด dynamic |
| เว็บ PWA เล่นออฟไลน์ได้เต็มรูปแบบ | ✓ Confirmed | v1.22 |
| Auto Move | ✕ ไม่ทำโดยนโยบาย (Fair Play) | ต่างจาก EDC ชัดเจน |

## 4. ข้อเสนอแนะที่ทำได้ **โดยไม่ต้องรู้ Source Code ของ EngineDChess**

หลักการ: แผนพัฒนาผูกกับความต้องการของผลิตภัณฑ์เรา — ไม่ขึ้นกับสิ่งที่ยัง ❓ ฝั่ง EDC

1. ~~Elo sliders~~ ✓ เสร็จ v0.3.0
2. ~~Multi-line analysis~~ ✓ เสร็จ v0.3.1 (Backend + overlay)
3. ~~Confidence grid + tap-to-fix~~ ✓ เสร็จ v0.4.0 (PR #65) — แก้จุดเปราะสุดของ product (อ่านกระดานผิด)
4. **Visual arrows + eval bar ใน overlay & เว็บ** (roadmap #4 ถัดไป — เริ่มจากสไตล์ `FOCUS` / `GLOW` / `BOX` + ไอคอนหนังสือเมื่อ `In theory`)
5. **Adaptive launcher icon** (แอปยังใช้ default icon)
6. **Opening explorer (แท็บ `OPENINGS`)** — book เกมจริง 4 ตำนาน + รหัส ECO + ค้นหาชื่อ/ตาเดิน + กรองขาว/ดำ (asset เลียนไม่ได้)
7. **Web UI เชื่อม `POST /api/analysis/lines` + โหมดผู้ชม/วิเคราะห์แบบอ่านอย่างเดียว (3 แท็บ)** — ใช้ได้ทั้ง iPhone และ Android ผ่าน PWA โดยตัดแท็บ `AUTO` ออก (ไม่ทำ auto-move และ `FIXED`/`RANDOM`/`HUMAN` delay) พร้อมปุ่มพับเก็บแผงควบคุมไม่บังกระดาน และธีมสีเลือกได้
8. ยังไม่ควรทำ: auto-move และตัวหน่วงเวลาเลียนแบบคน (Fair Play — ไม่จำเป็นต่อการดูแข่ง), on-device engine (APK +40MB/dependency — รอเมื่อ network เป็นปัญหาจริง), iOS native overlay (iOS ไม่อนุญาต system overlay แบบ Android)

### 4.1 เปรียบเทียบแนวทางสำหรับ "โหมดผู้ชม/วิเคราะห์"

| ฟีเจอร์สำหรับดูการแข่ง | โหมดผู้ชมอ่านอย่างเดียว (แนะนำ) | ใส่ `AUTO MOVE` ตามคลิป |
|---|---|---|
| เทียบ 3 แนวเดิน + `Eval` + ป้าย `In theory` | ✓ | ✓ |
| วาดลูกศร/กรอบ (`DASHED` / `GLOW` / `FOCUS` / `BOX`) | ✓ | ✓ |
| ค้นหาตำราเปิดหมากพร้อมรหัส ECO | ✓ | ✓ |
| เปลี่ยนธีมสี + ปุ่มลอยพับเก็บแผงไม่บังกระดาน | ✓ | ✓ |
| กดเดินแทนคน & หน่วงเวลาเลียนแบบมนุษย์ | — | ✓ |

## 5. ผลตรวจ PR ค้าง: [PR #56](https://github.com/op003/chess-app/pull/56) เทียบ `main` (`v0.4.0`)

ตรวจ diff ของ PR #56 (`android/overlay-permission-resume`) เทียบกับโค้ดบน `main` ณ วันที่ 2026-12-28:

| ประเด็น | PR #56 (open) | `main` (`v0.4.0`) | สรุป |
|---|---|---|---|
| Version | `versionCode = 3` (`0.3.0`) | `versionCode = 5` (`0.4.0`) | Merge ตรง ๆ จะชนและถอยเวอร์ชัน |
| Auto-resume หลังให้สิทธิ์ overlay | `savedInstanceState` (`PendingOverlayRequest`) | `SharedPreferences` (`KEY_PENDING_OVERLAY`, PR #63) | **`main` ครอบคลุมกว่า** (รอดจาก process kill ระหว่างเปิดหน้า Settings) |
| Guard กันเปิด Service ซ้ำ (`OverlayService.isRunning`) | มี | ยังไม่มี | ชิ้นส่วนเล็ก ๆ ที่เก็บไปทำเป็น follow-up แยกได้หากต้องการ |
| ข้อความสถานะภาษาไทย (`overlayPermissionStatus`) | มี | ยังไม่มี | ชิ้นส่วนเล็ก ๆ ที่เก็บไปทำเป็น follow-up แยกได้หากต้องการ |

**ข้อเสนอ:** แนะนำให้ **ปิด PR #56** (ไม่ merge ตรง ๆ) แล้วเปิด issue/PR ย่อยเฉพาะ `OverlayService.isRunning` + ข้อความสถานะภาษาไทยถ้าพบว่าจำเป็นในการทดสอบเครื่องจริง

## 6. การตัดสินใจซื้อ (แยกจากการพัฒนาโดยสิ้นเชิง)

- ราคา $7 / 500 Telegram Stars · binary ปิด · ✕ ไม่มี trial · ข้อมูล lifetime/updates/device-limit/refund = ❓ Unverified
- **ห้ามคาดหวัง**: source code, สิทธิ์คัดลอก UI/assets, สิทธิ์ IP ใด ๆ — ซื้อ = ได้ "ต้นแบบ UX" เท่านั้น
- ซื้อได้ **เมื่อ**: ยอมรับความเสี่ยง $7 ว่าอาจไม่คุ้ม + ได้คำตอบยืนยัน 4 ข้อ (refund / lifetime / device limit / โหมด Android ทำงานอย่างไร)
- ไม่ว่าจะซื้อหรือไม่ — roadmap ข้อ 3–6 ข้างบนไม่เปลี่ยน
- ตามกฎ: **ไม่ให้คะแนน/จัดอันดับเปรียบเทียบ** ในประเด็นที่หลักฐานฝั่ง EDC ยัง ❓
