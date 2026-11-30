# Shubhamsaboo/awesome-llm-apps — คลัง LLM apps ที่รันได้จริง ~90 ตัว (เรียนจากตัวอย่าง)

> ที่มา: github.com/Shubhamsaboo/awesome-llm-apps · **Apache-2.0 License** (ใช้/แก้/ยืมได้เต็มที่ ให้ credit)
> ชำแหละเมื่อ: 25 พ.ย. 2569 · ขนาด repo เต็ม: 92MB (**ห้ามขนทั้งใบ** — เอาเฉพาะ `agent_skills/` 1.3MB มาเก็บแล้วที่ `ai_skill/agent_skills/`)
> สถานะ: ศึกษา + ยืมแนวคิด; **agent_skills ใช้ drop-in ได้ทันที** (ติดตั้งได้กับ agent ใด ๆ ที่อ่าน SKILL.md)

## มันคืออะไร (สั้น ๆ)

คอลเลกชัน LLM apps ที่รันได้จริง (ตัวอย่างนับสิบ ไม่ใช่โค้ด snippet) จัดหมวดตาม "รูปแบบสถาปัตยกรรม agent" — ปรัชญาคือเรียนรู้ผ่านตัวอย่างที่ `git clone` แล้วใส่ API key รันได้เลย ครบทั้ง starter (17) / advanced / RAG (24) / MCP (8) / generative UI (8) / voice (4) / always-on (2) / framework crash course

## แผนที่หมวด → "มีอะไรให้ยืม"

| หมวด | ตัวอย่างเด่น | เทคนิคที่หยิบได้ |
|---|---|---|
| `agent_skills/` ⭐ | 8 skills พร้อม evals (ขนมาแล้ว) | มาตรฐานคุณภาพ skill + orchestrator pattern (ดูด้านล่าง) |
| `starter_ai_agents/` | mixture_of_agents, ai_reasoning_agent, data_analysis | โครง agent พื้นฐาน + ensemble หลายโมเดล |
| `rag_tutorials/` | corrective_rag, hybrid_search_rag, knowledge_graph_rag_citations, **rag_failure_diagnostics_clinic** | รู้จักชนิด RAG ให้ครบ: agentic/corrective/hybrid/typed(pydantic)/vision/multimodal + **คลินิกวินิจฉัย RAG พัง** + database routing |
| `mcp_ai_agents/` | multi_mcp_agent_router, openai_remote_mcp_bridge | ต่อเครื่องมือผ่าน MCP: router/multi/remote bridge |
| `generative_ui_agents/` | ai-deep-research-agent, ai-dashboard-canvas-agent | agent สร้าง UI ตอนรัน (ผูกกับผลลัพธ์ที่ต้องแสดง) |
| `always_on_agents/` | always_on_hn_briefing_agent, release_radar_agent | agent ตามตารางเวลา (cron) รายงานเอง |
| `advanced_ai_agents/` | **ai_chess_agent** (Autogen: 2 ผู้เล่น + board-proxy ตรวจกฎ) | multi-agent orchestration; รูปแบบ "ตัวตรวจความถูกต้องแยกจากผู้เล่น" ใช้กับเกม/งานกฎเยอะ |
| `advanced_llm_apps/` | llm_apps_with_memory_tutorials, gpt_oss_critique_improvement_loop | memory patterns + ลูปวิจารณ์-ปรับปรุงตัวเอง |
| `voice_ai_agents/` | voice_rag_openaisdk, insurance_claim_live_agent_team | voice + RAG + ทีม agent สด |
| `ai_agent_framework_crash_course/` | คอร์ส framework หลัก | เปรียบเทียบเฟรมเวิร์กเรียนเร็ว |

## ⭐ Skill Quality Bar ("The bar") — นำมาใช้เป็นมาตรฐานคลังเรา

จาก `agent_skills/README.md` — skill จะถูกยอมรับต้องผ่าน 5 ข้อ:

1. **Real scripts** — งานที่ deterministic ต้องเป็นโค้ด ไม่ใช่ให้โมเดล generate (token generation สำหรับสิ่งที่คำนวณได้ = พังแน่)
2. **Researched references** — เนื้อหาลึกโหลดตอนใช้ (on demand) พร้อมแหล่งอ้างอิง
3. **Evidence over vibes** — ทุก claim ตรวจสอบได้
4. **Local & private by default** — ไม่เรียก network เว้นแต่ประกาศชัด ไม่มีอะไรออกจากเครื่อง
5. **Tested before shipped** — ทดสอบกับ input จริง ไม่ใช่ fixture ง่าย ๆ (มี `evals/` ให้รันก่อนติดตั้งทุกตัว)

> และคำเตือนสำคัญ: **skill = ซอฟต์แวร์ ไม่ใช่เอกสาร** — มันรันด้วย permission ของ agent (shell/ไฟล์/credentials) ต้องอ่าน SKILL.md + ทุก script ก่อนติดตั้ง จากใครก็แล้วแต่ ห้าม `curl | bash`

## Deep-dive: advisor-orchestrator-worker (pattern 3-tier model team)

โครง: **Orchestrator (เรา) → Workers ราคาถูกขนาน → Advisor แพงเฉพาะจุดตัดสินใจ → Verification gates ทุกขั้น + Budget cap**

- **Models are knobs** — สิ่งที่อยู่ยาวคือ tier ไม่ใช่ชื่อโมเดล: advisor = โมเดลเก่งสุดที่เรียกได้, workers = ถูกสุดที่ผ่าน verification ได้
- Orchestrator **ห้ามทำงานระดับ worker เอง** และห้ามใช้ advisor ทำงาน worker (แพงโป่ง)
- **Safety เขียนดีมาก**: brief ของ worker เขียนลงไฟล์ temp แล้ว dispatch จาก **empty temp dir ใหม่ + minimal env + subshell คู่ขนาน** — กัน shell-injection (brief มี quote ปน) และกัน context leak ข้าม worker
- Verification gate ระหว่างทุก step ก่อนส่งงานต่อ

เชื่อมกับ entry ของเรา: `superpowers.md` (subagent-driven-development) = ครอบครัวเดียวกัน — อันนี้เพิ่มมิติ **ต้นทุนโมเดลต่อ tier** เข้ามา

## สมาชิก agent_skills ที่ขนมาแล้ว (อยู่ที่ `ai_skill/agent_skills/`, Apache-2.0)

| Skill | ใช้เมื่อ | เทคนิคเด็ด |
|---|---|---|
| advisor-orchestrator-worker | งานใหญ่เกิน 1 model pass / "fan this out" | 3-tier team + gates + budget |
| scope-creep-detector | ก่อน commit/PR | เทียบ diff กับ intent ที่พูดไว้ ตีความไฟล์แปลกปลอม |
| commit-archaeologist | "โค้ดนี้ทำไมถึงเป็นแบบนี้" ก่อน refactor | สร้างเหตุผลย้อนหลังจาก git history ล้วน ๆ |
| thinking-out-loud | คำสั่งพูดลอย ๆ (เฉพาะ voice) | **echo กลับว่า "agent เข้าใจอะไร" พร้อมกักโดดข้อคาดเดาไว้แยกชัด** — คำถามยืนยันเฉพาะสิ่งที่โมเดลสงสัย แต่ echo ยืนยันสิ่งที่โมเดลเชื่อ |
| first-reader | ก่อนส่งเอกสาร/README | จำลองผู้อ่าน รายงานจุดที่เลิกอ่าน/จำได้ โดยไม่แก้คำเดิม |
| dependency-doctor | requirements/pyproject/package.json แปลก ๆ | autopsy manifest: shadow stdlib / backport ค้าง / unpinned / conflict |
| project-graveyard | จัดการ side project ตาย | ผ่า git history หา "สาเหตุการตาย" มีมุมจิตวิทยา |
| self-improving-agent-skills | จะทำ skill เองให้เก่งขึ้น | ใช้ ADK optimize skills อัตโนมัติ |

(มี `registry.json` ให้ agent อ่านเป็น index + `evals/` ทดสอบได้ก่อนติดตั้งทุกตัว)

## ต่อโปรเจกต์เรา (chess-app) มีอะไรใช้ได้

- **ai_chess_agent pattern**: White-agent / Black-agent / **Board-proxy validator แยกชั้น** — เหมาะกับฝั่ง bot-vs-bot simulation/Training Lab ที่มีอยู่แล้ว (เรา validate ด้วย python-chess อยู่แล้ว แต่ "แยกผู้เล่นออกจากผู้ตัดสิน" คือหลักการที่ใช้ได้กับจัดบทเรียน/ประเมินน้ำหนัก)
- **critique-improvement loop**: ใช้เป็นแนว Training Lab — รุ่นเล่นเอง → ให้ "ที่ปรึกษา" วิจารณ์เกม → ปรับ weights → วนใหม่ (ตอนนี้เรามี self-play แล้ว ขาดวงวิจารณ์ชัดเจน)
- **always-on pattern**: ถ้าวันหนึ่งทำ league tournament รอบยาว — ให้ agent สรุปผลทุก N เกมรายงานอัตโนมัติ
- **RAG**: ยังไม่มีคอร์ส/เอกสารในเว็บให้ค้น แต่ถ้าทำ "สอนเปิดเกม/ทฤษฎี" ในเว็บ → เริ่มจาก hybrid_search_rag + rag_failure_diagnostics_clinic ก่อนใช้จริง

## เช็คลิสต์ใช้ซ้ำ (ก่อนทำ LLM app / skill ใหม่)

- [ ] เลือกสถาปัตยกรรมจากแผนที่หมวดด้านบน (อย่ารื้อสร้าง pattern ที่มีตัวอย่างรันได้แล้ว)
- [ ] งาน deterministic → เป็น script จริง ไม่ใช่ generate (Quality bar ข้อ 1)
- [ ] มี eval รันได้ก่อนเผยแพร่ skill (ข้อ 5)
- [ ] ไม่มี network ที่ไม่ประกาศ (ข้อ 4) — ประกาศ compatibility ใน SKILL.md ถ้ามี
- [ ] งานใหญ่ = worker ถูก + advisor แพงเฉพาะจุดตัดสิน + gate ตรวจทุกขั้น + budget cap
- [ ] ตัวตรวจความถูกต้อง (validator) แยกจากตัวสร้างงาน (generator) เสมอ
- [ ] อ่าน SKILL.md + ทุก script ก่อนติดตั้ง skill คนอื่น (มันรันด้วย permission ของเรา)

## ข้อห้าม / ความเสี่ยง

- repo เต็ม 92MB — **ห้าม clone ทั้งใบเข้า repo** (ผ่านงบ ~128MB ของ workspace แน่) — ใช้ shallow clone ที่ /tmp แล้วเลือกขนเฉพาะส่วน
- apps เหล่านี้เป็น **ตัวอย่างสอน ไม่ใช่ production code** — ต้องเติม error handling/secret management เองทุกครั้ง
- เกือบทุก app ต้องใช้ API key (OPENAI/GEMINI/ANTHROPIC) — รันในแซนด์บ็อกซ์ไม่ได้ถ้าไม่มี key; agent_skills ส่วนใหญ่รัน local ได้ (dependency-doctor/commit-archaeologist ฯลฯ)
- Apache-2.0: ใช้ได้เต็มที่ ให้ credit + รักษา NOTICE ถ้าก๊อปไฟล์ส่วนใหญ่

## Rationalization Prevention

| ข้อแก้ตัว | ความจริง |
|---|---|
| "เขียน agent ใหม่เอง สนุกกว่า" | มีตัวอย่างรันได้ ~90 ตัว — หยิบ pattern ที่ใกล้ที่สุดมาแก้เร็วกว่าและพลาดน้อยกว่า |
| "skill ก็แค่ข้อความ prompt" | skill รันด้วย permission จริง (shell/ไฟล์) — อ่านทุก script ก่อนติดตั้งเสมอ |
| "ไม่ต้องมี eval ก็เผยแพร่ได้" | quality bar ข้อ 5 — ไม่มี eval = ยังไม่พร้อมลงคลัง |
| "ให้โมเดลคำนวณ/สแกนเองก็ได้" | deterministic งานต้องเป็น script — generate = เสียเงินเรียกซ้ำและพังได้ |
| "advisor แพง ใช้เฉพาะพอตัดสินใจใหญ่" อย่าลืม | กลับกันคือ worker ถูกที่สุดที่ผ่าน gate ได้ — อย่าใช้ advisor ทำงานดราย |
