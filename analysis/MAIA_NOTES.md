# Maia-3 ผ่าน ONNX — สรุปการวิจัย (พ.ย. 2026)

## สิ่งที่ทำงานได้แล้ว
- `models_maia/maia3-23m.fp16.onnx` (46MB) + `maia3-5m.fp16.onnx` (11MB) — Maia-3 โมเดลเงื่อนไข Elo (self/oppo) จาก ChessArrow-Maia repo
- `analysis/maia3_lib.py` — encoder ถูกต้อง (port จาก Rust ของ outusuke/maia3-tauri):
  - tokens: (batch, 64, 12) one-hot per square, perspective ของฝนขึ้นก๊าก: rank-flip `sq^56` + สลับสี เมื่อฝั่งดำ, piece_num P=1..K=6, ดำ +6
  - move vocab: base = from*64+to (mirrored สำหรับดำ), promotions = 4096 + (file_from*8+file_to)*4 + {q,r,b,n} (ไฟล์เดียว a7a8-style)
  - inputs ชื่อ `tokens`, `elo_self`, `elo_oppo` (float32); outputs `logits_move` (1,4352), `logits_value` (1,3) = [loss,draw,win]
  - **ORT ต้องตั้ง graph_optimization_level=DISABLE_ALL + threads 1-2** (ไม่งั้น segfault fp16/oneDNN บน CPU sandbox)
- Validation: startpos top5 = e4/d4/c4/Nf3/e3 ✓, mate-in-1 → d1d8 อันดับ 1 (win 97.5%) ✓, latency 13.6ms (5m) / 43.8ms (23m) ต่อ move บน CPU

## ผลมวย vs บอทของเรา (8 เกม/คู่, depth 2 / 0.35s, adjudicate ที่ 80 ม้า ±150cp)
- maia3-23m elo1100 vs trained: 31% | elo1500/1900/2200: 50% ทุกคู่ (เสมอกันส่วนใหญ่)
- maia3-23m elo1900 vs kasparov 50%, vs morphy 50%
- maia3-5m elo800-1400 vs trained: รวม 28% (โมเดลเล็กอ่อนกว่าชัด)
- แปลว่า: นโยบายแชมป์เรา ≈ maia3-elo1500+ และ **เราชนะ maia3-elo1100 ชัดเจน (69%)** → มาia3 elo 700-1200 = คู่ซ้อม human-like ระดับเป้าหมาย 700-1000

## ทางที่ไม่สำเร็จ (อย่าลองซ้ำ)
- แปลง Maia-1 (.pb.gz LC0 weights จาก CSSLab/maia-chess) เอง: TFProcess ทางการใช้ไม่ได้บน Keras 3 (tf 2.21); สร้างกราฟ ONNX ตรงได้ output "ตรงกับ TF ground truth ทุกทศนิยม" (TF 2.15 ใน /tmp/tf15venv ยืนยัน) แต่ **encoder 112-plane ยังไม่ตรงกับที่ weights คาดหวัง** (sweep orientation/spatial 8 แบบไม่ผ่าน; chunkparser v3 บอก MSB-first + plane111=1 แล้วก็ยังไม่แคร์) — ถอยออกเพราะ Maia-3 พร้อมใช้แล้วดีกว่า (Elo-conditioned, โมเดลใหม่กว่า)
- ดาวน์โหลด release asset GitHub (302→0 bytes), maia2 จาก HF/gdown (โดนบล็อก) — ใช้ git clone repos ที่แถมไฟล์แทน

## สถานะดีพลอย (28 พ.ย.)
- **v1.10 LIVE บน prod แล้ว** (PR #13 + #14 + #15 merged to main)
- Vercel build = `uv sync --frozen` + embedded Python 3.14 → pyproject ต้องคง requires-python >= ">=3.14" (แก้ >=3.11 แล้ว build ERROR: No interpreter 3.11)
- uv.lock regenerate ด้วย local 3.11 (resolution ครอบ range) แล้ว patch requires-python line เป็น >=3.14 — ผ่าน
- onnxruntime มี wheel cp311–cp314 ครบ (เช็ค PyPI แล้ว); โมเดล 46MB ถูกแพ็กเข้า lambda ✓
- `/api/health/maia3` (GET) = ยืนยันบน prod: ORT ok, model ok, sample move ok (cold 1.1s → warm ~50-100ms)
- Elo dial ทำงานจริง: elo700 เลือกกินเบี้ย Nd4, elo2000 เลือก Be7 พัฒนา
- Segfault trap: ORT ต้อง graph_optimization_level=DISABLE_ALL + intra_op 1-2 threads (fp16/oneDNN)

## v1.11 — Stockfish 17 (28 พ.ย.)
- บอทที่ 6 = Stockfish 17 (tag sf_17, build x86-64-avx2 lto=no, net ฝังใน binary 79MB) ใน app/engine/bin/ + STOCKFISH_LICENSE.txt (GPLv3, แยก process ตามกฎ)
- ปรับได้ UCI_Elo 1320-2850 (default 2000); ผลมวยจริง 24 เกม: แชมป์เรา ≈ SF elo1400-1600, SF@1800/2100 ชนะเรา ~58%
- sf_bot.py: persistent SimpleEngine + respawn เมื่อ crash; /api/health/stockfish ✓ บน prod (cold 1.6s)
- **pkill กับดัก**: `pkill -f "sf17-bin"` ฆ่า shell ตัวเองเพราะ pattern อยู่ใน cmdline ของตัวเอง → ใช้ `pkill -x stockfish17`; pytest ค้างจริงที่ตอนแรกคือ SF child process ค้าง pipe — แก้ด้วย tearDownClass → _reset_engine()
- NNUE nets: LFS pointer บน master (โหลดไม่ได้ใน sandbox) — tag sf_17 ใช้ nn-1111cefa1111 (75MB) + nn-37f18f62d772 (3.5MB) ซึ่งเป็นไฟล์จริงใน official-stockfish/networks (clone 4GB ได้)

## swaits/hikaru (MIT) → port เป็น analysis/win_streak_mc.py (29 พ.ย.)
- ไอเดีย: เทียบ win-streak จริง vs Monte Carlo (จำลองผลเดิมด้วย Elo expectancy + draw curve 0.33·exp(-0.01·Δ^0.88))
- รันบนข้อมูลจริง Magnus (Lichess): บัญชีรอง DrDrunkenstein 989 เกม (streak ยาวสุด 20, P≥20 = 18.6% ปกติ) | บัญชีหลัก DrNykterstein 10,024 เกม: streak ≥4 เกินคาด ~2-3.5 เท่าทุกความยาว, เจอ streak 47 เกม (P≥47 = 0.00% ใน 1500 จักรวาล) → "มือร้อน" มีจริงเกินสิ่งที่ Elo ทำนาย
- ใช้ต่อได้: รันกับ PGN ของ user (chess.com API archive) เพื่อวัดว่า field test ของเขา "ร้อน/ปกติ" — เขียนเวอร์ชันรับ PGN ของ chess.com ได้ทันที (header เหมือนกันแต่ชื่อ header ต่างนิด: UTCDate/UTCTime มีเหมือนกัน)

## lc0 ชำแหละ (LeelaChessZero/lc0, GPLv3) — สเปก encoder ที่เปิดเผยแล้ว (29 พ.ย.)
จาก src/neural/encoder.cc + chess/types.h + trainingdata/trainingdata.cc:
- Square: **a1=0, b1=1 ... h8=63** (rank-major), Flip = idx^56; BitBoard bit i = square i
- Plane layout: block 0 = ตำแหน่งปัจจุบัน, 13 planes/block (0-5 our PNBRQK, 6-11 their PNBRQK, 12 reps), 8 blocks (kAuxPlaneBase=104)
- Aux: 104=our-OOO, 105=our-OO, 106=their-OOO, 107=their-OO (INPUT_CLASSICAL_112_PLANE), 108=we_are_black, 109=**rule50 raw** (non-hectoplies), 110=zeros, **111=all ones**
- History: FillEmptyHistory ใช้ oldest-known เติมช่องที่ขาด; Mirror สลับทุก step ย้อนหลัง (toggle เฉพาะเมื่อมี position จริง)
- Writer: `ReverseBitsInBytes` ต่อ byte → unpackbits(MSB-first) คืน bit v = square v → **NN vector order = a1..h1,a2..h8 (mode C)**
- maia chunkparser reader: rule50 = count/99 (ต่างจาก lc0 raw!), move_count=0, plane111=ones, PIECES="PNBRQKpnbrqk"
**สถานะการรื้อฟื้น Maia-1→ONNX: ยังไม่ผ่าน** — ทดสอบ mode C/D × block order × mirror × rule50 บนกราฟที่ตรงกับ TF ground truth แล้ว policy ยังเพี้ยนทุกคอมโบ (startpos ไม่ออก e4/d4) → ยังมีตัวแปรที่ไม่รู้ (น่าจะใน writer ของ pipeline supervised ของ maia เอง ไม่ใช่ lc0 writer ปัจจุบัน) — หยุดแค่นี้ก่อน ใช้ Maia-3 ต่อ (ทำงานสมบูรณ์แล้ว)
