# Visual style

## Following a user reference deck

When the user gives a reference PPT (e.g. a previous group-meeting deck), its look wins over the default. Render it (`workflow.md` §3) and note:

- cover treatment (dark full-bleed? accent strip? what goes on it: venue, short name, title, authors, affiliation, links)
- the running header (section label left, page "n / N" right?) and the footer (source left, short title right?)
- title marker (an orange square? bar?), title weight and size
- container vocabulary (light grey cards, coloured header bands, left accent bars, numbered rows)
- how experiment pages pair a table image with text
- palette, from `srgbClr` in the slide XML, and fonts, from `typeface`

Then change the constants at the top of `deck_kit.py`, or override `Deck.page`. Keep text contrast at 4.5:1 or above (darken accent colours used for text).

## Default style (from the user's MulT paper-report deck)

| Role | Hex | Use |
|---|---|---|
| NAVY | #0F2A52 | cover background, top bar, titles, header bands, conclusion bands |
| NAVY2 | #1B3A6F | secondary navy fills |
| ORG | #D97706 | title square, accent strips/bars, table frames (shapes only) |
| ORGT | #B45309 | orange text, white-on-orange fills |
| ORGL | #F2A33A | orange text on dark backgrounds |
| TXT | #243247 | body text |
| SUB | #5C6878 | captions, header, footer |
| LINE | #D8DEE6 | rules, card borders |
| BG2 | #F5F7FA | card background |
| BLUEL | #EAF2FF | light hint strip |
| PALE / PALE2 | #E8EEF7 / #B7C7DA | secondary / muted text on navy |

Fonts: Microsoft YaHei (微软雅黑) for everything — Chinese, Latin and numerals — with the stack `"Microsoft YaHei", sans-serif` so the PPTX theme sets both latin and ea to YaHei. Do not add Arial: PPTX would then render Latin text and numbers in Arial. Formulas keep Cambria Math. YaHei Latin glyphs are wider than Arial, so leave a little slack in narrow text columns.

Geometry (1280×720): top bar 0–10; header at y=42 (14 px); title square 64,76 20×20, title text x=98 y=98 (32 px, regular weight); content area y 118–655; footer rule y=664, footer text y=686 (14 px). Figures and tables may use 32 px side margins; text stays within 64–1216.

## Making it look hand-made

- Titles are plain statements of the point ("噪声下，融合方法可能还不如最好的单模态"). Don't use slogans.
- No icons unless the reference deck uses them.
- Each card holds a head plus 2–3 short lines, and each line says one thing.
- Big numbers only where they are the takeaway (e.g. "+3.61" on the summary page).
- Avoid "——" chains, rhetorical questions in every title, and "让我们……" phrasing.
