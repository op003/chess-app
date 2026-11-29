# obra/superpowers — ระบบวิธีทำงานของ coding agent ทั้งชุด

> ที่มา: github.com/obra/superpowers · **MIT License** © 2025 Jesse Vincent (ใช้เทคนิค/โครงสร้าง/ข้อความอ้างอิงได้เต็มที่ ให้ credit)
> ชำแหละเมื่อ: 25 พ.ย. 2569 · เวอร์ชันตอนชำแหละ: v7.0.2
> สถานะ: **ยืมทั้งระบบมาใช้เป็นแนวทางการทำงาน** (ไม่ต้องติดตั้ง plugin — เอาเฉพาะวิธีคิด/ขั้นตอน)

## มันคืออะไร (สั้น ๆ)

Plugin ฟรีไม่มี dependency ตัวเดียว ติดตั้งได้กับ coding agent เกือบทุกตัว (Claude Code, Codex, Cursor, Gemini CLI, Copilot CLI, OpenCode, Kimi, Qwen ฯลฯ) ที่ทำให้ agent ทำงานแบบมี **วิธีการ (methodology)** ไม่ใช่รับคำสั่งแล้วเขียนโค้ดทันที:

> ถามให้ชัดก่อน (brainstorm) → เขียน spec → เขียนแผนแบบคนโง่ก็ทำตามได้ → ทำทีละ task ด้วย TDD → ตรวจทุกจุด → รีวิวก่อน merge

แกนสถาปัตยกรรม: **skill 1 ตัว = โฟลเดอร์หนึ่งมี `SKILL.md`** (YAML frontmatter: `name` + `description` ที่เขียนเป็น "เงื่อนไข trigger" เช่น "Use when..." — agent อ่าน index ตอนเริ่ม session ผ่าน session-start hook แล้วเปิดไฟล์เมื่อเจองานที่ตรงเงื่อนไข) ตอนนี้มี **15 skills** เรียงเป็น pipeline

## แผนที่ 15 skills (พร้อม Iron Law ของแต่ละตัว)

| Skill | ใช้เมื่อ | Iron Law / แก่น |
|---|---|---|
| `brainstorming` | ก่อนงาน creative ทุกชนิด | อ่านบริบทให้จบก่อนถาม ("Look Before You Ask" — ห้ามถามสิ่งที่โค้ด/สเปกตอบอยู่แล้ว) · ถาม **ทำไม** ก่อนถามทำอย่างไร · โชว์ design เป็นชิ้นเล็กให้อ่านไหว |
| `writing-plans` | มี spec แล้ว ก่อนแตะโค้ด | เขียนแผนให้ "วิศวกรจูเนียร์ที่ไม่เคยเห็น repo นี้" ทำตามได้ — ต้องล็อกไฟล์/ชื่อ/ค่า/test ที่เลือกไว้ · แต่ละ step = 1 การกระทำที่ตรวจได้ · DRY, YAGNI, TDD, commit บ่อย |
| `executing-plans` | ทำแผนด้วยตัวเอง inline | **"Rulings, not stalls"** — เจอคลุมเครือให้ตัดสินใจเองและจด ledger (`Ruling: ตัดสินอะไร — เพราะ — เสียอะไรถ้าผิด`) ไม่หยุดถามทุก task · หยุดเฉพาะ 4 กรณี: ทำลายถาวร / security / ผลกระทบนอก worktree / แผนพังจนเดาอย่างเดียว |
| `subagent-driven-development` | แผนที่ task อิสระต่อกัน | **subagent ใหม่ 1 task** + รีวิวต่อ task + รีวิวทั้ง branch จบ — subagent ไม่รับ context เก่า ผู้สั่งสร้าง brief ให้พอดี |
| `dispatching-parallel-agents` | ปัญหาอิสระ ≥2 ตัว | 1 agent ต่อ 1 domain ปัญหา ทำคู่ขนาน (ไฟล์ test ต่างกัน/ระบบต่างกัน = ขนานได้; แชร์ state = ห้ามขนาน) |
| `test-driven-development` | ทุก feature/bugfix | **NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST** · เขียนโค้ดก่อน test = **ลบทิ้ง เริ่มใหม่** (ไม่เก็บ "ไว้เทียบ") · RED → ยืนยันว่า fail ถูกจุด → GREEN น้อยที่สุด → REFACTOR อยู่เขียว |
| `systematic-debugging` | เจอ bug/test fail ก่อนเสนอ fix | **ห้ามแก้ก่อนหา root cause** (4 เฟส: อ่าน error จริงจัง → ทำซ้ำให้ได้ → เช็ค recent change → เก็บหลักฐานข้ามคอมโพเนนต์) — "แก้ที่อาการ = ล้มเหลว" · ยิ่งรีบยิ่งต้องเป็นระบบ |
| `verification-before-completion` | ก่อนพูดว่า "เสร็จ/ผ่าน/หาย" | **NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE** — รันคำสั่งพิสูจน์ในข้อความนั้นจริง ๆ อ่าน exit code · ห้ามพูด "should/probably/nเนี้ยบแล้ว" ก่อนรัน |
| `requesting-code-review` | จบ task/feature ก่อน merge | รีวิวเชิงลึกบ่อย ๆ — reviewer ได้ brief ที่คราฟต์ใหม่ + git SHA ฐาน-หัว ไม่ได้ history เซสชัน |
| `receiving-code-review` | ได้ comment กลับมา | **ห้ามตอบเชิงแสดง** ("You're absolutely right!") — อ่านจบ → เรียงใหม่ด้วยคำตัว → เช็คกับโค้ดจริง → ถ้าผิดต้อง push back ด้วยเหตุผล · ทำ 1 ข้อต่อรอบพร้อม test |
| `using-git-worktrees` | เริ่มงานที่ต้องแยกจากงานค้าง | เช็คว่าอยู่ใน isolation อยู่แล้วหรือยังก่อนสร้าง worktree — "Never fight the harness" |
| `finishing-a-development-branch` | งานเสร็จจะรวม | ตรวจ/รวม/เก็บ branch ตามธรรมเนียม repo |
| `writing-skills` | จะเขียน skill ใหม่ | **TDD กับเอกสาร**: ทำ pressure test ด้วย agent แบบไม่มี skill ก่อน (RED: จดข้อแก้ตัวที่โดนหลอก) → เขียน skill ปิดข้อแก้ตัวนั้น (GREEN) → ปิดช่องโหว่ซ้ำ (REFACTOR) |
| `using-superpowers` | bootstrap | อ่าน index ทุก session-start |
| `diagnosing-superpowers` | ตัวระบบเองพัง | debug ระบบ skill |

## เทคนิคที่ยืมได้ (แยกตามสถานการณ์ "จะใช้เมื่อ...")

### จะเริ่มฟีเจอร์ใหญ่ → ยืม flow brainstorming→plan
1. **Look Before You Ask** — อ่านโค้ด/สเปกที่ให้มาให้ครบก่อนถามกลับ ห้ามถามสิ่งที่หาเองได้
2. Echo ความต้องการกลับด้วยคำตัว ~200 คำ + ชี้สิ่งที่อีกฝ่ายอาจไม่ได้คิด (constraint/conflict/ทางถูกกว่า)
3. ถาม **ทำไม** 1 คำถามเปิด (ถ้ายังไม่รู้) — เพราะรู้ why แล้ว จะตัดสินใจแทน 100 อย่างที่เขาไม่ได้พูดได้ถูกทาง
4. ออกแบบ → โชว์ design เป็นชิ้น ๆ → ขอ sign-off → เขียนแผน

### จะเขียนแผน → ยืมกฎ writing-plans
- แต่ละ task = หน่วยเล็กสุดที่มี test cycle ของตัวเอง + รีวิวเดี่ยว ๆ ตัดได้ ("รีวิวเมนซีอนุมัติ task นี้แต่ปัด task ข้าง ๆ ได้ไหม" = เส้นแบ่ง)
- step ทุก step ตรวจได้: เขียน test ที่ fail → รันดูว่า fail → โค้ดน้อยสุด → รันให้ผ่าน → commit
- หัวแผนบังคับมี: Goal 1 ประโยค / Architecture 2-3 ประโยค / Tech stack / ลิงก์ spec / Global constraints
- เก็บแผนที่ `docs/superpowers/plans/YYYY-MM-DD-<feature>.md` (เราใช้ `analysis/` ตามของเดิมได้)

### จะทำงานยาวอัตโนมัติ → ยืม executing-plans
- **Ledger** ทุกการตัดสินใจ: `Ruling: <อะไร> — <เพราะ> — <เสียอะไรถ้าผิด>`
- หยุดถามเฉพาะ 4 เงื่อนไขเท่านั้น (ทำลายถาวร/security/นอกขอบเขต/แผนพัง)
- narrate ระหว่าง tool call สั้น ๆ บรรทัดเดียว — ledger กับ tool result คือบันทึกจริง

### จะ debug → ยืม systematic-debugging
- เฟส 1 ต้องครบก่อนแตะโค้ด: อ่าน error เต็ม (line/file/code) → ทำซ้ำได้ถาวร → `git diff` หาสิ่งที่เปลี่ยน → หลักฐานระบบอื่น
- ชีวิตจริง: เคส pytest flaky ของเรา / Maia encoder 12 คอมโบ = บทเรียนตรงกัน **ยิ่งเดาเร็วยิ่งเสียเวลามาก**

### จะปิดงาน → ยืม verification-before-completion
- ตาราง claim→evidence: "test ผ่าน" ต้องมี output ว่า 0 failures จากรอบนี้ ไม่ใช่รอบก่อน
- ห้าม "should/probably" · ห้ามยินดีก่อนรัน ("เสร็จแล้ว!") · ไม่เชื่อ report ของ agent ตัวอื่น ต้อง verify อิสระ
- ตรงกับมาตรฐานเราอยู่แล้ว (fetch_page โปรดักชันหลัง merge, รัน pytest ×3 เมื่อ flaky) — ยกมาตรฐานเป็นกฎเขียนไว้แทนความจำ

### จะเขียน skill/เอกสารสอน agent → ยืม writing-skills
- เริ่มจาก "เคสที่ agent พลาดจริง" ไม่ใช่เขียนดี ๆ ก่อนแล้วค่อยดู
- กดดันทดสอบ: ให้ agent ใหม่อ่าน skill แล้วเจอสถานการณ์ยั่วให้โกง — skill ดีต้องทำให้เขาทำถูก
- **Skills are NOT narratives** — เก็บเฉพาะสิ่ง reuse ได้

## เช็คลิสต์ใช้ซ้ำ (ตอนทำฟีเจอร์ใหม่ทุกที)

- [ ] อ่านบริบท/โค้ดที่เกี่ยวจบก่อนถาม (Look Before You Ask)
- [ ] รู้ **ทำไม** ของผู้ใช้แล้ว (ไม่ใช่แค่ทำอะไร)
- [ ] มี spec/design ที่อีกฝ่ายอนุมัติแล้ว (แสดงเป็นชิ้นเล็ก)
- [ ] แผนแบ่ง task = หน่วยที่ test ได้ + รีวิวตัดได้ / step ทุก step ตรวจได้
- [ ] RED-GREEN ทุก task — เคยเห็น test fail ก่อนเขียนโค้ดจริง
- [ ] Ledger ทุก ruling + หยุดเฉพาะ 4 เงื่อนไข
- [ ] รัน verification สดก่อนประกาศสำเร็จทุกครั้ง (output จริง ไม่ใช่ความจำ)
- [ ] รีวิวก่อน merge (diff ทั้ง branch) และรับ feedback แบบ verify-first
- [ ] จดสิ่งที่ relearn ได้ลง ai_skill/ (ถ้าเขียนเป็น "ทักษะ" ได้ = เพิ่ม entry)

## ข้อห้าม / ความเสี่ยง

- MIT → ยืมได้ 100% รวมข้อความ (ให้ credit "adapted from obra/superpowers (MIT)")
- อย่าติดตั้ง plugin ในสภาพแวดล้อมที่ไม่รองรับ hook แบบเขา (เรามีระบบของตัวเอง — เอาเฉพาะ methodology)
- กับ repo นั้นเอง: อย่ายื่น PR เลยถ้าไม่มี human partner จริง — เขาปฏิเสธ agent-PR 94% และบังคับ disclosure โมเดล/harness + human summary + มี evidence ว่าเจอปัญหาจริง (AGENTS.md เขียนไว้เข้มมาก — อ่านก่อน contribute)

## Rationalization Prevention (ยกแนวเขามาใช้กับงานเรา)

| ข้อแก้ตัว | ความจริง |
|---|---|
| "น่าจะผ่านแล้ว" | รันคำสั่งพิสูจน์ก่อนพูด |
| "แค่ครั้งเดียว ข้าม test" | ไม่มีข้อยกเว้น — "แค่ครั้งเดียว" คือจุดเริ่ม regress |
| "เขียนโค้ดไว้ก่อน test มาร์ค reference" | ลบทิ้ง เริ่มใหม่จาก test |
| "แก้ตามอาการไปก่อน" | หา root cause ก่อน ไม่งั้นกำลังสร้างงานซ่อมรอบหน้า |
| "agent ตัวอื่นบอกว่าสำเร็จ" | verify อิสระเสมอ (diff/output จริง) |
| "เขียน skill จากความรู้สึกก็ได้" | ต้องเริ่มจากเคสที่พลาดจริง (RED ก่อน GREEN) |
