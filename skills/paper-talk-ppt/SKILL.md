---
name: paper-talk-ppt
description: Build a paper-explanation deck (论文讲解 / 论文精读 / 组会汇报 / paper report / journal club PPT) from a research paper PDF, plus a separate speaker script in Markdown. The deck shows the paper's original figures and table screenshots, and it reads like a slide deck a grad student made by hand. Use this whenever the user wants to present, explain, or report on an academic paper with slides — e.g. "帮我做一个论文讲解的ppt", "组会要讲这篇论文", "paper reading slides for this PDF", "参照这个ppt的风格做论文汇报" — even if they don't say "skill" or name a style. It runs on top of the ppt-master workflow, which must be installed.
---

# Paper-talk PPT

This skill turns one paper (PDF) into an editable PPTX for a live talk, plus a page-by-page speaker script (`.md`). It sits on top of **ppt-master**: ppt-master owns the pipeline (project, spec, SVG checker, export), and this skill owns the *content and layout decisions* that make a paper talk good.

The rules below come from a real user who iterated on a deck several times. Every rule exists because the first attempt broke it, so read the *why* and apply the spirit to papers that look different.

## What the audience and the presenter need

- **The presenter has read the paper.** Slides are a visual anchor for talking, not a transcript. Pages with an original figure or table carry only a few short points. The presenter talks over the figure.
- **Pages without a figure or table must be rich.** A bare page of three short lines leaves the presenter with nothing to say. Concept, theory and method pages need real content: how it works, pros and cons, an example, what each symbol means, and why it matters.
- **It should look human-made, not AI-made.** Use plain titles that state the point. Use short lines. Avoid decorative icons, slogans, em-dash-heavy prose, and "让我们一起探索" filler.

## Core rules

1. **Show the paper's own figures and tables.** Never redraw something the paper already drew. **Every figure in the paper must appear somewhere.** A figure may also be cropped into parts that reappear on later pages, such as the left half of a theory figure on the theorem page. Experiment results are screenshots of the original tables, cropped from the PDF at 300 dpi (`scripts/paper_assets.py`).
2. **Framework figure: verify before you label.** If the paper has a real model or pipeline architecture figure, give it a page of its own with very little text. The presenter explains the method while pointing at it. Many papers have no such figure. In that case, do not call a conceptual or theory figure the "framework". If one figure summarizes the core idea, title it after its content, e.g. "QMF 核心思路图：误差上界与假设空间", and give it its own page. Then draw the method flow yourself on a separate page, and know that page is yours, not the paper's.
3. **Experiment pages: original table on the left, 2–3 short points on the right.** Each point is a bold head plus one line with the key numbers. If a table is very wide (aspect ratio above about 3.2), side-by-side would shrink it to unreadable, so put it full-width on top with the points in a row below. `Deck.table_page` picks the layout for you.
4. **Make images as large as the page allows.** Figures get 32 px side margins and fill the width. Tables are as tall as the content area allows. Make the text column narrower before making the image smaller.
5. **No figure or table numbers in titles, captions, or the script.** Write "权重越能反映质量，准确率越高", not "图 3：……". Don't use "论文图 2", "Table 3", "附录 B.2" or "Algorithm 1". Go straight to the topic.
6. **Verify every number against the PDF.** Render the table region and read it. Markdown extraction of tables is often scrambled; one ablation table was wrong in extraction. Numbers you made up for teaching, such as a toy example or illustrative weights, must be labelled 示意 on the slide and in the script. Do not make claims the paper doesn't support.
7. **The speaker script is a separate `.md`, not PPT notes.** Export with `--no-notes`. The script has one section per page, says what is on the page, and is written in spoken language. It opens with a time table that sums to the talk length. See `references/script-guide.md`.
8. **Text fills its box.** Small text floating in a big card looks machine-made. Every page built with `deck_kit` goes through `scripts/autofit.py`: for each card or box it picks the largest font scale (up to 1.6×, capped per size) at which the text still fits, re-wraps it, and keeps siblings (a row of cards) at the same size. It avoids one- or two-character orphan lines and leaves 6% width headroom for PowerPoint. Columns of reading points use `bar_column`, which picks one size for the whole column so it fills the height. Fixed-height `bar_item(h=...)` boxes grow their text too. Don't hand-tune font sizes down to "safe" defaults; let the pass size them, then declare every resulting size in `spec_lock.md` typography (collect them with `grep -o 'font-size="[0-9]*"'`).
9. **Style.** If the user supplies a reference deck, follow its visual system. Render it first, see `references/style.md`. Otherwise use the default navy-and-orange paper-report style built into `scripts/deck_kit.py`.
10. **Self-review and deliver.** Paper-talk users usually want a finished product, not confirmation gates. If they say so (e.g. "你自己审查，直接给成品"), record the delegation in `design_spec.md` and run the ppt-master gates yourself. Still ask when something is genuinely theirs to decide.

## Deck structure (default)

Plan roughly 2 minutes per page; a 60-minute talk is about 28–30 pages (30 once the derivation and worked-example pages are in). Adapt the parts to the paper.

| Part | Pages | Content |
|---|---|---|
| Cover | 1 | venue · Paper Report, short name, full title, Chinese title, authors, affiliation, arXiv/code |
| 目录 | 1 | 5–7 numbered parts in two columns |
| Part 01 背景与问题 | 3–5 | the task, prior approaches as cards, what goes wrong; include the paper's motivation figure |
| Part 02 框架 / 核心思路 | 1 | the framework figure, or the core-idea figure, alone on its page |
| Part 03 理论 / 方法 | 6–12 | rich text pages; theorem figure crops; native formulas with plain-language reading; plus the two companion pages below |
| Part 04/05 实验 | 5–8 | setup (native table), then one page per result table or figure |
| Part 06 局限与启发 | 2–3 | limitations (the paper's own plus yours), follow-up work (from step 3's research, not memory), discussion questions, summary |
| Q&A | 1 | thanks, paper and code links |

### Companion pages for the key formulas

A formula page alone ("here is the bound", "here is the loss") leaves a grad-student audience nodding without understanding. The user asked for these two pages after seeing the first deck; add them by default.

- **Derivation page, right after the main theorem/bound** (`Deck.derivation_page`). 4–6 numbered steps, each with the formula of that step and one plain line on what happened ("Jensen：凸函数，逐样本成立", "恒等变形，没有近似"). The last step is the conclusion in words. A side card lists the preconditions the paper glosses over (normalised weights, union bound over M modalities, constants, quantities that cannot be computed), marked 以上为讲者补充. Check every step against the appendix proof; skip algebra that adds nothing.
- **Worked-numbers page, right after the method's key loss or regularizer** (`Deck.worked_example_page`). A setup strip with two or three illustrative inputs (labelled 数字为示意); the formula; one line per term saying what it controls (e.g. "前一项管方向 / 后一项管幅度"); 2–4 scenario cards that plug the numbers in, each with the inputs, the arithmetic and the result in big type (wrong case, right case, edge case such as "方向对但拉过头"); and a navy band showing how it enters the total loss with its weight (e.g. λ = 0.1). Do the arithmetic yourself and double-check it.
- **The paper's words vs yours.** If the paper only says "inspired by multi-task learning", the slide says that; your own reading of why goes in the script as "我的理解是……". The same applies to the side-card caveats.

## Workflow

Follow ppt-master's Default Generate route. This skill adds the steps marked ★. Full commands and the checker pitfalls are in `references/workflow.md`. Read it before the first build.

1. ★ **Inventory the paper.** Run `python3 scripts/paper_assets.py inventory paper.pdf` to list every Figure and Table caption with its page. A page with a caption but `images=0` holds a vector figure or table, so crop it rather than relying on extracted images. Decide where each figure goes (rule 1), and whether a real framework figure exists (rule 2).
2. ★ **If a reference deck was given, render it and extract its style** (`references/style.md`).
3. ★ **Fill the external gaps with ppt-master's topic-research.** Users usually hand over only the PDF, and a paper talk needs three facts the PDF often lacks or can't know. After reading the paper, always count them as gaps for a paper talk and run ppt-master's `workflows/stages/topic-research.md`:
   - the official venue and year (an arXiv PDF may not say where it was published);
   - the official code or project page, if the paper doesn't link it;
   - the main follow-up work of the last one or two years (papers that cite, extend or challenge it), for the 局限与启发 page.

   Search with the paper title only; never put the user's name or files in a query. Keep a fact only when it matches the PDF (same title and authors). Follow-up work is listed only with real titles, venues and years from the facts JSON; don't fill the page from memory. Skip this step when the user says to use only the paper or not to go online. When no search tool is available, build from the PDF and say in the delivery note which of the three were not checked.
4. Run ppt-master: `source_to_md` → `project_manager init/import-sources` (import the research `.md` + `.facts.json` pair together with the paper) → `design_spec.md` + `spec_lock.md`.
5. ★ **Crop the tables and figure parts** with `paper_assets.py rules/crop/stack`. Look at every PNG. Register each one in spec §VIII and in the `images` list of `spec_lock`.
6. ★ **Generate the pages with `scripts/deck_kit.py`.** Write one small per-project generator script that calls these builders: `cover`, `toc`, `figure_page`, `figure_pair_page`, `table_page`, `cards_page`, `numbered_rows_page`, `steps_page`, `derivation_page`, `worked_example_page`, `qa`, or custom groups through `Deck.page`. Keep that script, so later revisions are a rerun, not a rewrite.
7. Run compact and stamp, then the checker (early stage), fix, and run it again (final stage, `--json`). Then `finalize_svg`, then `svg_to_pptx --native-charts-and-tables --no-notes`.
8. ★ **Look at the result.** Render `svg_final/` and read the contact sheets: overlaps, tiny tables, split numbers, empty-looking text pages. A clean checker run doesn't mean the slide looks good.
9. ★ **Write the speaker script `.md`** from the final pages, then copy the PPTX and the script next to the paper.

## Revising after feedback

Users will ask for changes such as "more detail on text pages", "bigger images" or "don't say 图2". Change the generator script and rerun steps 7–8. Then **update the speaker script to match the new pages**. The script goes stale silently, and users notice. Before a restructure, move the previous SVGs, spec files and export into `backup/`.

**Inserting a page** (e.g. "正则项单独开一页，放在部件 2 之后"): bump `total`, then either regenerate with the new numbering or call `deck_kit.shift_pages(out_dir, start=N, by=1, total=new_total)` and write the new `NN_*.svg`. Then update everything that counts pages: TOC page ranges if any, `spec_lock` page_rhythm and page_visualizations, design_spec §I page count and the slide sections, the script's page headings, time table (keep the total at the talk length) and the hand-off sentence at the end of the previous page's section ("下一页我们代几个数字进去").
