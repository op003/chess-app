# Technical Review: Gambit Master vs EngineDChess (Evidence-Labeled)

> สถานะ: เอกสารโครงการ (project analysis) — เขียนเมื่อ 2026-12 · ทบทวนหลัง v0.3.1 แล้ว
> กฎของเอกสารนี้: **แยกหลักฐานออกจากข้อสันนิษฐานเสมอ** — ฝั่ง Gambit Master อ้างอิงจากโค้ดจริงบน main,
> ฝั่ง EngineDChess อ้างอิงเฉพาะวิดีโอตัวอย่าง 27 วินาที (ไม่มี trial, ไม่มีเอกสาร)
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
| Elo slider ~400–3200 | ✓ Confirmed (step/พฤติกรรมจริง = △) |
| Playing Style: Aggressive / Neutral / Defensive | ✓ Confirmed (ผลต่อการเดินจริง = △) |
| ช่อง Book + Inaccuracy Chance + Eval + สถานะ "In theory" | ✓ Confirmed (มี UI; semantics รายช่อง = △/❓) |
| Analysis Lines หลายสี + AUTO + Opponent move + Opponent color + RND | ✓ Confirmed (มี UI เท่านั้น) — **ห้ามสรุปว่าเป็น Multi-PV/การสุ่ม/ระบบตอบโต้**; semantics = ❓ |
| OPENINGS: King's/Queen's/Scotch/Smith-Morra/Vienna Gambit + เลือกขาว/ดำ + ค้นหาชื่อ/ลำดับเดิน | ✓ Confirmed (พฤติกรรมหลังเลือก = ❓) |
| VISUALS: ไฮไลต์ช่อง + ลูกศรบนกระดาน | ✓ Confirmed (ผลลัพธ์); การตั้งค่าในแท็บ = △ |
| AUTO MOVE + ปุ่ม HALT + RND | ✓ Confirmed (มี UI; พฤติกรรม = ❓; Gambit Master ไม่ต้องการทำตาม) |
| ผู้ขายอ้าง: PC/Android ราคาเดียว, 2 นักพัฒนา, engine อัปเดตทุกวัน, iOS ตามหลัง | ❓ Unverified claim (คำพูดผู้ขาย ไม่ใช่หลักฐานวิดีโอ) |
| ทดลองใช้ก่อนซื้อ 30 นาที | ✕ Not Available (ผู้ขายยืนยันไม่เปิดทดลอง) |

## 2. สิ่งที่ยังไม่ทราบ / ต้องทดสอบก่อนสรุป

| ประเด็น | ป้าย | วิธีแก้ความไม่ทราบ |
|---|---|---|
| Semantics ของ AUTO / Opponent move / Opponent color / RND / สีของ lines | ❓ Unknown | ทดลองจริงหรือเอกสารผู้พัฒนา — ยังไม่สรุปว่าเป็น Multi-PV |
| Multi-PV จริงหรือไม่ / จำนวนเส้น / ความลึก | ❓ Unknown | ทดสอบจริง |
| เวอร์ชัน Android: native? Floating overlay? MediaProjection vs Accessibility? Android 16? ข้อจำกัดอุปกรณ์/perf | ❓ Unknown | **ห้ามนำความสามารถ PC ไปสรุปฝั่ง Android** |
| Board recognition / สร้าง FEN จากหน้าจอบน Android | ❓ Unknown | วิดีโอไม่แสดงเลย |
| Engine รันในเครื่องหรือเรียกเซิร์ฟเวอร์ | ❓ Unknown (สันนิษฐาน "ในเครื่อง" เท่านั้น) | ทดสอบ offline/latency |
| Lifetime vs subscription / อัปเดตฟรีหรือคิดเงิน / Device limit / สิทธิ์ PC+Android / Refund | ❓ Unverified | ให้ผู้ขายยืนยันเป็นลายลักษณ์ |
| "iOS ตามมาภายหลัง" | ❓ Unverified promise | รอของจริง |

## 3. สถานะ Gambit Master ฝั่งเรา (ยืนยันจากโค้ดบน main)

| ฟีเจอร์ | ป้าย | หมายเหตุ |
|---|---|---|
| Android Floating Overlay (SYSTEM_ALERT_WINDOW) + MediaProjection + Board calibration + Teach templates + FEN 64 ช่อง | ✓ Confirmed | ทดสอบบนเครื่องจริง v0.2.0 |
| Continuous analysis loop (~2 วิ, หยุดเมื่อกระดานนิ่ง ×2) | ✓ Confirmed | PR #55 |
| Overlay auto-resume one-shot + จำ bot/FEN/era/Elo | ✓ Confirmed | v0.3.0 (PR #63) |
| Elo dial: Maia-3 500–2600 / SF17 1320–2850 (Backend clamp + Android slider) | ✓ Confirmed | Backend มีมาแต่ v1.10/v1.14.2; slider v0.3.0 |
| In-theory badge (is_book + อ้างอิงเกมจริง) | ✓ Confirmed | v0.3.0 overlay |
| Multi-line analysis: SF17 Multi-PV + **Maia top-human shares** (`POST /api/analysis/lines`) | ✓ Confirmed | v0.3.1/v1.23 (PR #64); overlay แสดง 3 เส้น; เว็บยังไม่มี UI เรียก endpoint นี้ |
| Confidence grid 64 + tap-to-fix | ✓ Confirmed (ตามแผน) | v0.4.0 — PR นี้ |
| Visual arrows/eval bar ใน overlay | ❓ ยังไม่ทำ (roadmap #4) | TextView panel อยู่; มี square mapping พร้อม |
| 7 บุคลิก + book จากเกมจริง 4 ตำนาน (Carlsen 2,466 / Kasparov 1,380 / Tal 1,562 ตำแหน่ง + Fischer 731 เกม) | ✓ Confirmed | เว็บ v1.19–1.22; Android โหลด dynamic |
| เว็บ PWA เล่นออฟไลน์ได้เต็มรูปแบบ | ✓ Confirmed | v1.22 |
| Auto Move | ✕ ไม่ทำโดยนโยบาย (Fair Play) | ต่างจาก EDC ชัดเจน |

## 4. ข้อเสนอแนะที่ทำได้ **โดยไม่ต้องรู้ Source Code ของ EngineDChess**

หลักการ: แผนพัฒนาผูกกับความต้องการของผลิตภัณฑ์เรา — ไม่ขึ้นกับสิ่งที่ยัง ❓ ฝั่ง EDC

1. ~~Elo sliders~~ ✓ เสร็จ v0.3.0
2. ~~Multi-line analysis~~ ✓ เสร็จ v0.3.1 (Backend + overlay)
3. **Confidence grid + tap-to-fix** ✓ รายการนี้ (v0.4.0) — แก้จุดเปราะสุดของ product (อ่านกระดานผิด)
4. **Visual arrows + eval bar ใน overlay** (roadmap #4 ถัดไป)
5. **Adaptive launcher icon** (แอปยังใช้ default icon)
6. **Opening explorer** — book เกมจริง 4 ตำนานเรียกดูได้ (asset เลียนไม่ได้)
7. ยังไม่ควรทำ: auto-move (Fair Play), on-device engine (APK +40MB/dependency — รอเมื่อ network เป็นปัญหาจริง), iOS

## 5. การตัดสินใจซื้อ (แยกจากการพัฒนาโดยสิ้นเชิง)

- ราคา $7 / 500 Telegram Stars · binary ปิด · ✕ ไม่มี trial · ข้อมูล lifetime/updates/device-limit/refund = ❓ Unverified
- **ห้ามคาดหวัง**: source code, สิทธิ์คัดลอก UI/assets, สิทธิ์ IP ใด ๆ — ซื้อ = ได้ "ต้นแบบ UX" เท่านั้น
- ซื้อได้ **เมื่อ**: ยอมรับความเสี่ยง $7 ว่าอาจไม่คุ้ม + ได้คำตอบยืนยัน 4 ข้อ (refund / lifetime / device limit / โหมด Android ทำงานอย่างไร)
- ไม่ว่าจะซื้อหรือไม่ — roadmap ข้อ 3–6 ข้างบนไม่เปลี่ยน
- ตามกฎ: **ไม่ให้คะแนน/จัดอันดับเปรียบเทียบ** ในประเด็นที่หลักฐานฝั่ง EDC ยัง ❓
