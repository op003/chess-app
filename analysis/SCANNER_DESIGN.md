> **RESTORED in v1.21** (user request, mobile edition): screenshot mode only — the desktop getDisplayMedia live loop stays retired — and the analysis brain is now **FischerBot** (era World Champion 1972) instead of Stockfish 17. Share Room remains unimplemented (as scoped in v1.12).

# ดีไซน์: Real-time Board Scanner + Share Room (วางแผนไว้ ยังไม่สร้าง)

สถานะ: **PLANNED** (ผู้ใช้เลือก "ยังไม่ทำ" เมื่อ 28 พ.ย.) — โหมดวิเคราะห์ที่ตกลง: **เต็มรูปแบบ (มี best move)**

## สถาปัตยกรรม
1. **จับหน้าจอ**: Screen Capture API (`navigator.mediaDevices.getDisplayMedia`) — เบราว์เซอร์ขออนุญาตในตัว (Chrome/Edge เดสก์ท็อป)
2. **Calibrate**: ผู้ใช้ลากกรอบครอบกระดานบนหน้าจอครั้งเดียว → เก็บพิกัด + สีช่อง a1 ใน localStorage
3. **อ่านหมาก**: Template matching (ไม่ใช่ OCR) — ตัด template หมากจากสกิน chess.com/lichess ยอดนิยม ~4 ชุด; รันใน canvas ฝั่ง browser ทุก ~1 วิ; FEN ที่ได้ต้องผ่าน sanity check (king ครบ 2 ตัว, จำนวนหมากสมเหตุผล, เปลี่ยนจากเมื่อกี้ได้ move เดียว) ก่อนใช้
4. **วิเคราะห์ (มีอยู่แล้ว)**: ส่ง FEN เข้า `/api/evaluate` + SF17 (`/api/bot/move` personality=stockfish) — eval bar + best move; อัปเดตทุก 0.5–1 วิ
5. **Share Room (ขออนุญาตก่อนเข้าดู)**:
   - เจ้าของกด Share → โค้ด 6 หลัก (in-memory dict บน server + TTL 2 ชม.)
   - ผู้ดูส่งคำขอ → เจ้าของกด approve/deny → ผ่านแล้ว GET `/api/room/{code}/state` ทุก 1 วิ (polling MVP รองรับ 2–5 คนดู)
   - เจ้าของเตะออกได้; ถ้าอยากลื่นขึ้น: เติม Upstash Redis (ฟรี) เป็น pub/sub ภายหลัง

## ข้อควรระวัง (บันทึกไว้ให้ชัด)
- ใช้ best move ขณะเล่น rated จริง = ผิดกฎ Fair Play ของ chess.com (โดนแบนได้) — UI ต้องมีคำเตือนชัดเจน + สวิตช์ปิด best move เผื่อใช้ขณะเล่นเอง
- Serverless polling = จำกัดจำนวนคนดู; อย่าสร้าง WebSocket บน Vercel โดยตรง

## งานที่ต้องเขียน (เมื่อเริ่มทำ)
- [ ] `app/static/js/scanner.js` (getDisplayMedia + template match + FEN builder)
- [ ] template images (~4 skins × 12 หมาก) — ตัดจาก screenshot จริง
- [ ] `app/server.py`: room API (create/request/approve/state/kick) + TTL cleanup
- [ ] UI: ปุ่ม Scan, กรอบ calibrate, eval overlay, room panel + คำเตือน Fair Play

## สถานะอัปเดต: v1.12 สร้างแล้ว LIVE บน prod (28 พ.ย., PR #17)
- สร้างแล้วขั้น 1-4 ทั้งหมด: scanner.js (getDisplayMedia + drag-calibrate + template matching NCC 24x24 + FEN sanity + ยิง /api/bot/move SF17 elo2850) + modal UI + ลูกศร best move บน overlay canvas (เขียว=ได้เปรียบ แดง=เสียเปรียบ)
- Teach Mode: คลิกตัวหมาก 12 ปุ่ม → คลิกช่องจริงบนภาพ 2-3 ช่อง/ตัว → เก็บ template ใน localStorage (จำเป็นสำหรับสกิน chess.com/lichess; default bank = Unicode glyphs เหมาะกับกระดานที่วาดเป็นตัวอักษร)
- ยังไม่ทำ: Share room (ผู้ดูต้องขออนุญาต) — เฟสถัดไป
- Known limits: อ่าน ~2Hz; ต้องลากกรอบใหม่เมื่อย้าย/ย่อหน้าต่าง; turn เลือกมือ (ยังไม่ auto-detect); template Unicode จับสกินกราฟิกของ chess.com ไม่ค่อยตรง → ต้อง teach ก่อน

## Hotfix (28 พ.ย.): รองรับมือถือ (PR #18)
- สาเหตุ: `getDisplayMedia` มีเฉพาะ desktop browser — มือถือ/แท็บเล็ตไม่มี API นี้เลย
- เพิ่มโหมด "จากภาพหน้าจอ": เลือกไฟล์แคปหน้าจอ หรือ Ctrl+V วางรูป → pipeline เดิมรันบนภาพนิ่ง (ลากกรอบ → อ่าน → SF17 → ลูกศร) — useMedia() ทำให้ video/img ใช้โค้ดเดียวกัน
- feature detection บอกสาเหตุชัด (HTTPS / ไม่มี API)
- บทเรียน: ตอน patch JS ด้วย python ต้องยืนยัน replace สำเร็จทุกจุด (state fields หลุดไป 1 จุด — ไม่พังเพราะ useMedia กำหนดให้ก่อนใช้ แต่ยึด pattern ว่า set ก่อน read เสมอ)
