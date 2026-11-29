# nextlevelbuilder/ui-ux-pro-max-skill — Design Intelligence ที่ค้นได้ (ตัวเครื่องมือถูกขนมาไว้ที่นี่แล้ว)

> ที่มา: github.com/nextlevelbuilder/ui-ux-pro-max-skill · **MIT License** © 2024 Next Level Builder (v2.15.0 ตอนชำแหละ)
> ชำแหละเมื่อ: 25 พ.ย. 2569 · สถานะ: **ใช้งานได้ทันที** — เครื่องมือค้นถูกเก็บในโฟลเดอร์ `ai_skill/ui-ux-pro-max/` (MIT อนุญาต)

## มันคืออะไร (สั้น ๆ)

"ฐานข้อมูลการออกแบบ UI/UX ที่ agent ค้นได้" — แนวคิดเด็ดคือ แทนที่จะให้ LLM เดาสไตล์/สี/ฟอนต์จากความจำ มันให้ **CSV ค้นหาได้ + Python CLI ไร้ dependency** ที่มี: 80 UI styles, 194 product palettes พร้อม reasoning, 74 font pairings, 141 UX guidelines, 105 icons, 20 GSAP presets, 25 chart types, **23 stacks** (html-tailwind, react, svelte, flutter, swiftui ฯลฯ) — ค้นด้วยคำธรรมชาติแล้วได้คำแนะนำพร้อม rationale + Do/Don't + code example

**รันจากที่นี่ได้เลย (เก็บถาวรแล้ว):**
```bash
python3 ai_skill/ui-ux-pro-max/scripts/search.py "chess game dark dashboard" --design-system -p "ProjectName"
python3 ai_skill/ui-ux-pro-max/scripts/search.py "error summary validation" --domain ux
python3 ai_skill/ui-ux-pro-max/scripts/search.py "chip badge overflow nowrap" --stack html-tailwind
```
ทดสอบแล้ว: ทำงานกับ python3 ล้วน ไม่ต้อง pip อะไรเลย · ทดลอง query "chess game dark dashboard" แล้วได้ design system เข้ากับ Gambit Master เป๊ะ ("Felt green + gold on dark", primary #15803D, accent #D97706)

## โครงสร้าง / กลไก

- **7 skills** ภายใต้ `.claude/skills/` (ใน repo ต้นทาง): `ui-ux-pro-max` (แกนหลัก = ฐานข้อมูล+tool), `design-system` (token architecture), `ui-styling` (shadcn/Tailwind), `brand` (voice/logo/color framework), `design` (logo/icon/slides), `banner-design`, `slides` — เราขนเฉพาะตัวแกนมาเก็บ (เหลืออีก 6 เป็น docs ล้วน สรุปอยู่ใน entry นี้แล้ว)
- **Trigger แบบ SKILL.md**: description เขียนเป็นเงื่อนไขครอบคลุม "ทุกงานที่เกี่ยวกับสิ่งที่ **ดู/รู้สึก/ขยับ/โต้ตอบ**" — และบอกด้วยว่าเมื่อไรไม่ต้องใช้ (backend/DevOps)
- **ค้นเป็น domain**: `style` `product` `color` `typography` `ux` `icons` `chart` `motion` `gsap` `stack` + โหมดรวม `--design-system` + flag `--rtl` (คัด style ที่รองรับ RTL ระดับ full/partial/caveats)
- **สำคัญ**: ข้อมูลมี `data-provenance.json` บอกที่มา — ใช้ตัดสินใจว่าเชื่อแค่ไหน

## ตารางลำดับความสำคัญ UX (หัวใจ 141 กฎ — เจาะลำดับ 1→10)

| # | หมวด | ระดับ | ต้องมี | ห้าม |
|---|---|---|---|---|
| 1 | Accessibility | CRITICAL | Contrast 4.5:1, alt text, keyboard nav, aria | ลบ focus ring, ปุ่มรูปไอคอนไร้ label |
| 2 | Touch & Interaction | CRITICAL | แตะ ≥44×44px, เว้น ≥8px, มี loading feedback | ใช้ hover อย่างเดียว, เปลี่ยน state แบบ 0ms |
| 3 | Performance | HIGH | WebP/AVIF, lazy load, จองพื้นที่ (CLS<0.1) | Layout thrashing, กระตุก layout |
| 4 | Style Selection | HIGH | สไตล์เข้ากับชนิดสินค้า, SVG ไม่ใช่ emoji | ผสม flat/skeuomorphic มั่ว, emoji เป็นไอคอน |
| 5 | Layout & Responsive | HIGH | mobile-first, viewport meta, ไม่เลื่อนแนวนอน | container ล็อก px, ห้าม zoom |
| 6 | Typography & Color | MEDIUM | body ≥16px, line-height 1.5, semantic color tokens | ตัว <12px, เทาบนเทา, hex ลอย ๆ ใน component |
| 7 | Animation | MEDIUM | timing ตามบริบท, motion สื่อความหมาย | duration เดียวทุก transition, animate width/height, ไม่มี reduced-motion |
| 8 | Forms & Feedback | MEDIUM | label เห็นชัด, error ใกล้ฟิลด์, progressive disclosure | ใช้ placeholder เป็น label, error รวมบนสุด |
| 9 | Navigation | HIGH | back ทำนายได้, bottom nav ≤5, deep linking | nav แน่นเกิน, back พัง |
| 10 | Charts | LOW | legend, tooltip, สี accessible | ใช้สีอย่างเดียวสื่อความหมาย |

## เทคนิคที่ยืมได้ ("จะใช้เมื่อ...")

### จะเริ่ม design ใหม่ → Query Contract (เลือกโหมดเล็กสุดที่พอ)
1. โปรเจกต์/หน้าใหม่ทั้งระบบ → `--design-system` (รวม product/style/color/typography + reasoning ให้เป็นชุดเดียว)
2. จุดใดจุดหนึ่ง/บั๊ก component → `--domain` เดียวชี้ชัด
3. รู้ stack แน่ → `--stack` แยกออกจาก design concern
- Query หนึ่ง = **intent เดียว 2–5 คำ + constraint หนึ่งอย่าง** (ผลิตภัณฑ์/แพลตฟอร์ม/interaction)
- **Verify ก่อนใช้**: เช็ค domain/ผลลัพธ์อันดับหนึ่ง/เข้ากับสินค้าจริงไหม — retry ซับซ้อนขึ้นได้ 1 ครั้ง ถ้ายังไม่ match ให้ระบุว่า "ไม่เจอตรง ๆ" และติดป้ายว่าเป็น fallback — **ห้าม persist ผลที่ยังไม่ verify**

### จะทำ accessibility → ค้นตาม "ผลลัพธ์เชิงสังเกต" ไม่ใช่ชื่อ component
- ค้นเชิง semantic ก่อน: `"error summary validation" --domain ux` → แล้วค่อย component: `"icon button accessible label" --domain icons` → ท้ายสุด stack
- ห้ามยอมรับผล accessibility แบบ generic สำหรับ interaction/เกณฑ์ WCAG เฉพาะจุด

### จะทำ design token → ยืม 3-Layer Architecture (จาก skill design-system)
```
Primitive (ค่าดิบ: #15803D, 16px) → Semantic (จุดประสงค์: --color-primary, --space-md) → Component (ใช้งาน: --button-bg)
```
- แปลง "สี" เป็น "บทบาท" ตั้งแต่ชั้น semantic — นี่คือเหตุผลที่ v1.14 ธีมของเราทำงานได้ (แปลง hex hardcode → CSS vars แล้ว light mode override ทั้งชุดได้) ยืนยันแนวทางเดียวกับมาตรฐานสากล
- Spacing/typography ทำ scale แบบเดียวกัน (ตัวเลขไว้ชั้น primitive ชื่อไว้ชั้น semantic)

### จะจัดการธีม/brand หลายรูปแบบ → Master + Overrides
- Design system หลัก (master) เก็บเป็นไฟล์ใน repo · ต่อหน้า/project ที่ต่างให้ทำ **overrides เฉพาะจุด** ไม่แก้ master — เหมือนที่เราทำ `body[data-ui="light"]` ทับบาง var เท่าที่จำเป็น

### จะรีวิว UI ที่ทำเสร็จ → เดินตาราง 1→10
- ไล่เช็คตาม priority (accessibility ก่อนเป็นอันดับแรกเสมอ) แล้วอ่านรายละเอียดจาก `ai_skill/ui-ux-pro-max/references/quick-reference.md` + `pro-rules.md` (มี pre-delivery checklist)

## เช็คลิสต์ใช้ซ้ำ (ก่อนส่ง UI ทุกครั้ง)

- [ ] รู้ product type + กลุ่มผู้ใช้ + stack ก่อนค้น (**ห้ามเดา stack** — เดาผิด = คำแนะนำเพี้ยนทั้งชุด)
- [ ] ค้นด้วยโหมดเล็กสุดที่พอ (design-system ใหม่ / domain เดียว / stack) — query ละ intent เดียว
- [ ] Verify ผลลัพธ์อันดับ 1 ว่าเข้ากับสินค้าจริง ก่อนนำไปใช้/persist
- [ ] เดินตาราง priority 1→10 ครบ (accessibility/touch แรกเสมอ)
- [ ] ห้าม emoji เป็นไอคอน · ปุ่มแตะ ≥44px · contrast ≥4.5:1 · body ≥16px
- [ ] ใช้ semantic token (ไม่ใส่ hex ลอย ๆ ใน component) — ธีม/โหมดจอเปลี่ยนได้
- [ ] มี reduced-motion + focus มองเห็น + error อยู่ใกล้ฟิลด์
- [ ] RTL? เช็ค rtl_level ก่อนเลือก style (full/partial/caveats)

## ข้อห้าม / ความเสี่ยง

- MIT → ใช้ได้เต็มที่ (เครดิต "adapted from nextlevelbuilder/ui-ux-pro-max-skill (MIT)")
- เครื่องมือที่ขนมา = **แนะนำ ไม่ใช่คำสั่ง** — ผลค้นต้องเทียบกับ repo/ความต้องการผู้ใช้จริงเสมอ (tool เองเตือนไว้ใน SKILL.md)
- ห้ามใส่ข้อมูลส่วนตัวของโปรเจกต์ลงใน query/persisted output
- อย่าขน repo ทั้งใบมา (758 ไฟล์ มี cli/gallery/screenshots) — เอาเฉพาะ core skill พอ (ทำแล้วที่นี่)

## Rationalization Prevention

| ข้อแก้ตัว | ความจริง |
|---|---|
| "รู้จักสี/ฟอนต์สวยอยู่แล้ว ไม่ต้องค้น" | เดาจากความจำ = ไม่มี rationale/Do-Don't — ค้นแล้วอ้างอิงได้ |
| "query มั่ว ๆ ก็เจอ" | intent เดียว 2–5 คำ + constraint — มั่ว = ผลเพี้ยนไม่รู้ตัว |
| "ผลค้นอันดับ 1 ใช้ได้แน่" | verify กับ product/platform จริงก่อนเสมอ |
| "ใส่ hex ตรง ๆ เร็วกว่า" | hex ลอย ๆ = ธีม/โหมดจอพังทีหลัง — token ตั้งแต่แรก |
| "accessibility ไว้ค่อยทำ" | มันคือ priority 1 CRITICAL — แก้ทีหลังแพงกว่าทำตั้งแต่แรกเสมอ |
| "44px ไม่จำเป็น desktop" | touch ≥44px ใช้ได้ทั้ง desktop/mobile — ไม่แยกเกณฑ์ |
