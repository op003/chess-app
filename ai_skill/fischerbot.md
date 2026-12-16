# FischerBot — บอทหมากรุกสไตล์ Bobby Fischer จากเกมจริง 731 เกม

> **ที่มา:** [zoniin/FischerBot](https://github.com/zoniin/FischerBot) · **License: MIT © 2025 FischerBot**
> **สถานะในโปรเจกต์นี้:** ✅ vendor แล้วที่ `app/engine/fischerbot/` (+LICENSE) ข้อมูลที่ `app/engine/fischerbot_data/` — ใช้เป็นบอทที่ 5 "Bobby Fischer" ตั้งแต่ v1.17
> ชำแหละเมื่อ 2025-11-25 · upstream @ `267bc91`

## มันคืออะไร

บอทหมากรุก Python บริสุทธิ์ (ไม่มี numpy ตอน runtime) ที่เล่นเหมือน Bobby Fischer โดยมี **3 ชั้นตัดสินใจตามลำดับ**:

1. **Opening book จากเกมจริง** — `book.json` (1.7MB) สร้างจาก 731 เกมจริงของ Fischer (career 651 + Match of the Century 60 + WC 1972 21; สถิติ +407 =241 −83) → ตอนเปิดกระดานได้ **ตาของ Fischer พร้อม citation ชี้เกมจริง** ("Fischer–Spassky, World Championship 1972, Game 10") เกือบ instant
2. **Engine PVS เขียนเอง** — alpha-beta + transposition table + null-move + LMR + futility + quiescence + tapered eval (material+PST+mobility+king safety) ไม่พึ่ง Stockfish/NN
3. **Style model** — `style.json` เรียนรู้รูปแบบการตัดสินใจของ Fischer จากเกมจริง **แต่ห้ามทับ tactic เด็ดขาด**: เสนอ move "สไตล์ Fischer" ได้เฉพาะเมื่อ search ยืนยันว่าเสียไม่เกิน margin (cp) ที่ตั้งไว้ (`source: search+style` พร้อมบอกว่า engine อยากเล่นตัวไหน)

**จุดขายเชิงออกแบบ:** ความ "เหมือนคนจริง" มาจาก **ข้อมูลเกมจริง 2 ชั้น** (book + style) ไม่ใช่การสุ่มเจตนา และความถูกต้องถูกคุมด้วย engine ของตัวเองเสมอ

## ทำงานยังไง (สเปกที่ยืมได้)

### Interface
```python
from fischerbot.bot import FischerBot
bot = FischerBot(time_budget_ms=3000, max_depth=64, use_book=True,
                 use_style=True, style_margin_cp=40, book_year=1963)
choice = bot.choose(chess.Board())
# MoveChoice: move, san, source(book|search|search+style), book_citation,
#             eval_cp (POV ของฝั่งเดิน), depth, nodes, time_ms, pv, engine_san
```

### Era dial = "เลือก Fischer คนไหน" (ปรับ book_year)
| era | book_year | depth | margin_cp | ระดับ |
|---|---|---|---|---|
| prodigy | 1956 | 4 | 60 | ~2100 (วัย 13) |
| grandmaster | 1958 | 7 | 50 | ~2400 (GM อายุน้อยที่สุดในโลกตอนนั้น) |
| champion | 1963 | 64 | 40 | ~2650 (11-0 US Championship) |
| world | 1972 (+book_later) | 64 | 30 | ~2800 (แชมป์โลก) |

`book_year` กรอง book ให้เหลือเฉพาะเกมที่ Fischer เล่น **ถึงปีนั้น** — บอทวัย 13 ไม่รู้จักทฤษฎีปี 1972 → dial ความแข็งแรงโดยไม่ต้องแตะ engine เลย

### Book format (book.json)
- keyed ด้วย FEN → เก็บ candidate moves + weight + **citation (เกม/ทัวร์นาเมนต์/ปี)**
- เลือกแบบถ่วงน้ำหนักตามที่ Fischer เลือกจริงในเกมนั้น ๆ
- สร้างใหม่ได้จาก PGN corpus: `dataset.py` อ่าน `data/*.pgn` → rebuild book (runtime ไม่ต้องใช้ PGN)

## เทคนิคที่ยืมได้ (สำหรับโปรเจกต์อื่น)

1. **"Book with citations" pattern** — เก็บต้นกำเนิดของทุก book move ไว้ในไฟล์ข้อมูลเลย → UI แสดง "ตานี้มาจากเกมจริง X vs Y ปี Z" = trust ที่ random bot ไม่มีได้ฟรี
2. **Style-with-guardrail** — personality layer ต้องพิสูจน์ด้วย search ก่อนเสียเปรียบ ≤ margin เสมอ → บอท "มีตัวตน" โดยไม่แพ้โง่ ๆ (ตรงข้ามกับการเติม randomness/เลือกตาเลวเก่ง ๆ)
3. **Era filtering ด้วย metadata เวลา** — เก็บปีไว้กับข้อมูล → dial ความรู้/ความแข็งแรงของบอทเป็น "ช่วงวัย" ได้ ไม่ต้องมีหลายโมเดล
4. **Pure-python engine ที่เร็วพอ** — PVS+TT+null-move+LMR ใน Python ล้วน เข้าถึง d4 ใน ~0.08s บน sandbox ธรรมดา → เหมาะกับงานที่ห้ามพึ่ง binary ภายนอก
5. **Rebuild-from-source** — ข้อมูล runtime เป็น artifact ที่ rebuild ได้จาก corpus ดิบเสมอ (book.json จาก PGN)

## เช็คลิสต์ใช้ซ้ำ (vendor บอทขนาดเล็กแบบนี้)

- [ ] ตรวจ LICENSE ก่อน (MIT ✅) + ก๊อป LICENSE ไปกับ package
- [ ] หา runtime data ให้ครบ (ไฟล์ไหนจำเป็นตอนรัน vs ไว้ rebuild) — อย่าโหลดทั้ง repo
- [ ] grep path constants ทุกโมดูล (`Path(__file__).parent...`) → patch ให้ชี้โครงสร้างใหม่
- [ ] รันจริงก่อน commit: เปิดกระดาน + สถานการณ์กลางเกม
- [ ] ห่อ wrapper ของโปรเจกต์ + ปรับ time budget ให้เข้ากับขีดจำกัด API เดิม
- [ ] eval ให้เข้า convention เดิม (POV, cp, หน่วยเวลา) ก่อนฉีดเข้า UI

## ข้อห้าม / ระวัง

- **อย่าเชื่อ eval_cp ข้าม POV** — ค่าที่ได้เป็นฝั่งผู้เล่นที่กำลังเดิน ต้องกลับ sign เมื่อแสดงเป็น white-POV
- FischerBot **ไม่ใช่ engine แข็งสุด** — มันเร็วระดับ Python; อย่าใช้แทน Stockfish ในงานวิเคราะห์
- book move เป็น "สิ่งที่ Fischer เคยเล่นในสถานการณ์นั้น" ไม่ใช่ "ตาที่ดีที่สุดตามทฤษฎีปัจจุบัน"
- corpus PGN มีขนาดพอสมควร — ถ้าเก็บเพื่อ rebuild ให้แยกจาก runtime path ชัดเจน
