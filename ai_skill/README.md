# 🧠 AI Skill — คลังทักษะถาวรข้ามโปรเจกต์

> โฟลเดอร์นี้คือ **คลังความรู้ที่สกัดจาก repo ภายนอก** ที่ทีมชำแหละมา
> จุดประสงค์: เวลาทำงานในโปรเจกต์อื่น (หรือโปรเจกต์นี้รอบใหม่) ให้ **ดึงแนวทางจากที่นี่ก่อนเสมอ**
> เพื่อไม่ต้องขุด repo เดิมซ้ำ และเพื่อให้งานมีมาตรฐานเดียวกันทุกครั้ง

## กฎการใช้งาน

1. **ก่อนเริ่มงานประเภทที่มี entry อยู่แล้ว** → อ่าน entry นั้นก่อนลงมือ (เช่น จะเขียนแผนหลายขั้น → อ่าน `superpowers.md` หัว writing-plans)
2. **หลังชำแหละ repo ภายนอกเสร็จ** → สร้าง entry ใหม่ในโฟลเดอร์นี้ ตั้งชื่อตาม repo (เช่น `superpowers.md`) แล้ว update index ด้านล่าง + commit ทันที (repo ภายนอกใน /tmp จะหาย แต่ที่นี่ถาวร)
3. **License ต้องระบุทุก entry** — MIT/Apache = ยืมเทคนิค+โครงสร้างได้เต็มที่ · GPL/AGPL = ยืมได้แต่ "ความคิด/สเปก" ห้ามก๊อปโค้ดมาผสม
4. เขียนให้เป็น **"ทักษะ" ไม่ใช่ "เรื่องเล่า"** — สิ่งที่ใช้ซ้ำได้ (ขั้นตอน, เช็คลิสต์, กฎ, template) ไม่ใช่บันทึกว่าวันนั้นเจออะไร
5. **ถ้า repo มีเครื่องมือที่รันได้และเล็กพอ (<10MB, license อ่อน)** → พิจารณาขนตัวเครื่องมือมาด้วย (เช่นทำกับ `ui-ux-pro-max/`, `agent_skills/`) จะได้ใช้งานจริงได้ ไม่ใช่อ่านอย่างเดียว
6. **Skill Quality Bar** (จาก awesome-llm-apps) — skill ที่เก็บเข้าคลังต้องผ่าน 5 ข้อ: ①งาน deterministic เป็น script จริง ไม่ใช่ generate ②references ลึกโหลด on demand พร้อมแหล่ง ③ทุก claim ตรวจสอบได้ ④local/private เริ่มต้น ไม่เรียก network เว้นแต่ประกาศ ⑤มี eval ทดสอบก่อนเผยแพร่ — และอ่านทุก script ก่อนติดตั้ง skill ของคนอื่นเสมอ (skill = ซอฟต์แวร์ ไม่ใช่เอกสาร)

## รูปแบบ entry (ตาม template)

ใช้ `SKILL_TEMPLATE.md` เป็นแม่แบบ — หัวบังคับ: **ชื่อ · ที่มา (repo+license) · มันคืออะไร · ทำงานยังไง · เทคนิคที่ยืมได้ · เช็คลิสต์ใช้ซ้ำ · ข้อห้าม**

## Index

| ไฟล์ | ที่มา | License | สรุป 1 บรรทัด |
|---|---|---|---|
| `superpowers.md` | [obra/superpowers](https://github.com/obra/superpowers) | MIT | ระบบวิธีทำงานของ coding agent ทั้งชุด: brainstorm → plan → TDD → subagent → verify (15 skills) |
| `ui-ux-pro-max.md` | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | Design intelligence ค้นได้: 80 styles / 194 palettes / 74 font pairings / 141 UX rules / 23 stacks — **เครื่องมือค้นขนมาเก็บแล้วที่ `ui-ux-pro-max/` รันได้ทันที** |
| `awesome-llm-apps.md` | [Shubhamsaboo/awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps) | Apache-2.0 | แผนที่ LLM app patterns ~90 ตัว (RAG/MCP/orchestrator/voice) + Skill Quality Bar — **drop-in skills 8 ตัวขนมาแล้วที่ `agent_skills/`** |
| `fischer-core.md` | [NSStudent/fischer-core](https://github.com/NSStudent/fischer-core) | MIT | ไลบรารีหมากรุก Swift ครบสุด: สเปก **NAG มาตรฐาน, grammar คอมเมนต์ PGN (arrow/eval/clock), อัลกอริทึมเดาตาเดินจากกระดาน 2 สถานะ** — ยืมสเปก ไม่ vendor (sandbox ไม่มี Swift) |
| `fischerbot.md` | [zoniin/FischerBot](https://github.com/zoniin/FischerBot) | MIT | บอทสไตล์ Bobby Fischer: book จากเกมจริง 731 เกมพร้อม citation + PVS engine + style model ที่ไม่ทับ tactic — **vendor เป็นบอทที่ 5 แล้วที่ `app/engine/fischerbot/` (v1.17)** |
| `SKILL_TEMPLATE.md` | — | — | แม่แบบเขียน entry ใหม่ (ดัดแปลงจาก format SKILL.md ของ superpowers) |

## สิ่งที่เคยชำแหละแต่อยู่ที่อื่น

| Repo | License | บันทึกอยู่ที่ | สรุป |
|---|---|---|---|
| LeelaChessZero/lc0 | GPLv3 | `analysis/MAIA_NOTES.md` | สเปก encoder 112-plane, writer bit-order, MCTS+WDL |
| maia-chess/maia | — | `analysis/MAIA_NOTES.md` | Maia-1/3 weights, chunkparser, ปริศนา encoder ที่ยังไม่ผ่าน |
| swaits/hikaru | MIT | `analysis/win_streak_mc.py` | Monte Carlo win-streak (port เป็น Python ใช้งานจริงแล้ว) |
