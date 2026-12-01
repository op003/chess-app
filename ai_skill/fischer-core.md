# fischer-core (FischerCore)

> ที่มา: github.com/NSStudent/fischer-core · License: **MIT** (© 2024 Omar/NSStudent)
> ชำแหละเมื่อ: 2026-11-25 · commit `05b41eb` (2026-05-15) · swift-tools-version 5.10
> สถานะ: **ยืมสเปก/อัลกอริทึม** — ไลบรารีเป็น Swift (sandbox ไม่มี Swift toolchain → ไม่ vendor ทั้งก้อน, รู้จากอ่านโค้ดตรง)

## มันคืออะไร (3 บรรทัด)

ไลบรารีตรรกะหมากรุกภาษา Swift ที่ครอบคลุมสุดในตลาด OSS: bitboard, board, position, game, move gen ครบกฎ (castling/en-passant/promotion/check/undo/redo), FEN, SAN, UCI, **PGN + คอมเมนต์มีโครงสร้าง** (ลูกศร/ไฮไลต์ช่อง/นาฬิกา/eval) และ PGN move-tree (variations) — ใช้เป็น core ของแอป MindChess จริง
86 ไฟล์ / ~7,300 บรรทัด + เทส 25 ไฟล์ (codecov มี badge) + `fischer-cli` ใช้เล่นใน terminal
สำหรับโปรเจกต์เรา (Python): **ไม่เอาโค้ดมา — เอา 3 สเปก/อัลกอริทึมที่ด้านล่าง**

## โครงสร้าง (เปิด repo ใหม่ต้องรู้)

```
Sources/FischerCore/
  Bitboard.swift Board.swift Position.swift FEN.swift Square/Rank/File.swift
  Move/{Move,MoveTree}.swift   Game/{Game,+fen,+UCI,+SAN,UndoMoveElement}.swift
  PGN/Model/{PGN,PGNGame,BasicPGNGame,MoveTreePGN,PGNComment,PGNArrow,PGNSquare,
             PGNColor,PGNElement,PGNTag,NAG,PGNOutcome,CountryCode}.swift
  UCI/  Tables.swift  Variant.swift  Outcome.swift
Tests/FischerCoreTests/  (25 ไฟล์)   +  executable target `fischer-cli`
```

## เทคนิคที่ยืมได้ (พร้อม "จะใช้เมื่อ...")

### 1) ตาราง NAG — มาตรฐานคะแนนคุณภาพตาเดินใน PGN
**จะใช้เมื่อ:** Game Review ติดป้ายคุณภาพตาเดิน (Brilliant/Blunder/...) หรือ export PGN ที่มีคะแนน — ใช้รหัสมาตรฐาน ไม่ใช่ป้ายส่วนตัว

| NAG | ความหมาย | NAG | ความหมาย |
|---|---|---|---|
| $1 `!` | good move | $14/$15 | slight advantage ขาว/ดำ |
| $2 `?` | poor move | $16/$17 | moderate advantage |
| $3 `!!` | very good | $18/$19 | **decisive advantage** |
| $4 `??` | **worst/blunder** | $20/$21 | **crushing advantage** |
| $5 `!?` | speculative | $22/$23 | zugzwang |
| $6 `?!` | questionable | $36–39 | initiative (ขาว/ดำ, lasting) |
| $7 | forced | $40/$41 | attack |
| $10 | worst move (alt) | $44 | insufficient compensation |
| $11–13 | equal (drawish/quiet/active) | $30–35 | time pain (slight/mod/decisive) |

แผงเทียบกับเรา: eval เบี่ยงจาก best >250cp = Blunder ($4), 90–250 = Inaccuracy ($6/$2), เดิน = best ($1); ได้เปรียบเด็ดขาด = $18–21

### 2) Grammar คอมเมนต์ PGN แบบมีโครงสร้าง (เข้ากัน lichess/chess.com)
**จะใช้เมื่อ:** export PGN จาก analysis ของเรา (ft*.pgn) ให้เปิดใน lichess แล้วโชว์ลูกศร/eval ได้จริง หรือเก็บ annotation ของ Game Review ลงไฟล์

```
{ข้อความธรรมดา}                          — text
{ [arrow list:R-e2-e4 G-d1-h5] }         — ลูกศร: <สี>-<from>-<to> (R=red/threat, G=green/best, Y/B อื่น)
{ [square list:Y-e4 C-d5] }              — ไฮไลต์ช่อง
{ [%.clk 0:05:00] } / { [clockTime: ...] }  — เวลานาฬิกาคงเหลือ
{ [%.emt 0:00:03] } / { [elapsedMoveTime: ...] } — เวลาที่ใช้คิดตานั้น
{ [%eval 1.35] } / { [evaluation: ...] }  — eval ของตานั้น (mate: #%eval #-3)
```
หนึ่งตามีได้หลายคอมเมนต์ต่อกัน เว้นวรรคคั่น — parser ต้องกลับได้ครบทุก type (enum 4 case: text/arrowList/squareList/time/eval)

### 3) `resolvedMove(toPlacement:)` — เดาตาเดินจากสถานะกระดาน 2 ภาพ
**จะใช้เมื่อ:** ทำ physical-board mode / กล้องจับกระดานจริง / scan ภาพสองจังหวะ แล้วต้องหา "ตาเดินอะไร" ระหว่าง placement เก่า→ใหม่

```
input: placement (FEN field เดียวหรือ full FEN)
1. ตรวจ target placement เป็นกระดานถูกกฎ + ไม่เท่ากระดานปัจจุบัน
2. วน legal moves ทั้งหมด: apply → เทียบ "placement field" เท่านั้น (ไม่เทียบ full FEN!)
3. ถ้าตานั้นเป็นการเลื่อนเบี้ยถึงแถวโปรโมต → ลองครบทั้ง 4 ชนิด (Q/R/B/N)
4. เจอตัวไหนตรง = คำตอบ (มากกว่า 1 = ข้อมูล input พัง, 0 = มีคนย้ายผิด)
```
กับดักที่เขากันไว้: เทียบเฉพาะ placement (ไม่รวม turn/castling/ep) เพราะหลังเดิน 1 ตา turn เปลี่ยนเสมอ; ต้อง enumerate promotion ครบหรือเบี้ยขึ้นครบเราจะหาไม่เจอ

### 4) MoveTree — PGN variations เป็นต้นไม้
**จะใช้เมื่อ:** Review โชว์เส้นเลือกได้ (ไม่ใช่เส้นเดียว) — โครง: แต่ละ node เก็บ move + comments + NAG + children; mainline = ลูกตัวแรก

## เช็คลิสต์ใช้ซ้ำ

- [ ] จะติดป้ายคุณภาพตาเดิน → เลือกคำจากตาราง NAG (ห้ามมั่วชื่อเอง)
- [ ] จะเขียน PGN มี eval/arrow → ใช้ grammar `{ [%eval x] }` `{ [arrow list:G-e2-e4] }` ต่อท้าย SAN ใน `{}` เดียวกันได้
- [ ] จะ parse PGN คนอื่น → ต้องรองรับคอมเมนต์ซ้อนหลาย type + NAG `$n` ต่อท้าย SAN + variations `(...)` ซ้อนได้
- [ ] จะหาตาเดินจาก 2 สถานะ → อัลกอริทึม 3 ข้างบน + enumerate promotion ครบ
- [ ] อยากได้ครบทุก edge case ของกฎ → อ่านเทสเขา 25 ไฟล์เป็นสเปก (castling ผ่านช่องโดนเช็ค, ep หมดอายุ, promotion+check พร้อมกัน)

## ข้อห้าม / ความเสี่ยง

- **อย่า vendor ทั้ง repo มา "รองรับอนาคต"** — Swift รันไม่ได้ใน sandbox/Vercel ของเรา (ไม่มี toolchain) = ของตาย 7.9MB; ถ้าวันหน้าใช้จริง ให้ clone สดจาก repo (MIT)
- MIT เปิดให้ก๊อปโค้ดได้ แต่พอร์ต Swift→Python ให้เขียนใหม่ตามพฤติกรรม + เทสตาม ดีกว่าแปลบรรทัดต่อบรรทัด (สไตล์ภาษาต่างกันมาก)
- NAG $10 vs $4 ซ้อนความหมาย (worst/blunder) — เลือกใช้ชุดเดียวให้คงที่ทั้งแอป

## Rationalization Prevention

| ข้อแก้ตัว | ความจริง |
|---|---|
| "เขียนป้าย move quality เองก็เหมือนกัน" | เครื่องมือ PGN ทั่วโลกใช้ NAG — ใช้มาตรฐานแล้วไฟล์เปิดที่อื่นไม่พัง |
| "เทียบ full FEN ก็เวิร์ก" | turn/castling/ep เปลี่ยนหลังเดิน 1 ตา → จับคู่ไม่เจอเป๊ะ ๆ เสมอ; เทียบ placement เท่านั้น |
| "โปรโมตเดาแค่ Q พอ" | ถ้าเกมจริงโปรโมต N/R/B จะหา move ไม่เจอ — enumerate ครบ 4 ตลอด |
| "ลูกศรใน PGN ใส่แบบไหนก็ได้ lichess เดาเอง" | มี format ตายตัว `Color-from-to`; ผิดรูป = เงียบหายไปทั้ง annotation |
| "Swift lib = ไม่มีประโยชน์กับ Python โปรเจกต์" | สเปก (NAG/grammar/อัลกอริทึม) ข้ามภาษา — ที่ชำแหละคือความคิด ไม่ใช่บรรทัดโค้ด |
