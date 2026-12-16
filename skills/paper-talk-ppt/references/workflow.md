# Build workflow and pitfalls (ppt-master integration)

`S=~/.claude/skills/ppt-master/scripts`, `K=<this skill>/scripts`, `P=<project dir>`.

## 1. Paper intake

```bash
python3 $K/paper_assets.py inventory paper.pdf          # captions per page, images/drawings counts
python3 $S/source_to_md.py paper.pdf                     # ppt-master markdown + extracted raster images
python3 $S/project_manager.py init <name>
# step 3 (topic-research, ppt-master stage) writes projects/<short>_research.md + .facts.json first;
python3 $S/project_manager.py import-sources projects/<name>_<date> paper.md projects/<short>_research.md projects/<short>_research.facts.json
```

Research brief for step 3, in the stage's own `## Research Brief` format: baseline = the paper PDF; gaps = venue/year, official code, follow-up work (last 1–2 years); outcome = a paper talk. Query with the paper title (and first author's surname if the title is generic). Good sources: the venue's proceedings page, DBLP, the arXiv listing, the official GitHub repo, Semantic Scholar or Google Scholar "cited by" lists, then the follow-up papers' own pages.

The markdown is good for prose and terrible for tables. Read numbers from renders, not from it.

## 2. Table / figure crops

```bash
python3 $K/paper_assets.py rules paper.pdf --page 9                 # y of horizontal rules
python3 $K/paper_assets.py crop  paper.pdf --page 9 --bbox 74.7,243.5,270.2,330.5 --out $P/images/table3.png
python3 $K/paper_assets.py stack --mode v --out $P/images/t1_bottom.png header.png body.png
```

- A table's top rule sits just under its column header; include the header rows (crop from slightly above the first rule).
- A tall table spanning two datasets can be split into two pages. Crop the header once and `stack` it onto each body part, so both halves are readable on their own.
- A long appendix table that is too tall can be cut in two and joined side by side (`--mode h`), keeping a header on each half.
- A raster figure with several panels can be cropped into parts with PIL. White out stray fragments of neighbouring panels.
- Register every derived PNG in design_spec §VIII (name, size, ratio, purpose, Reference = how it was derived) and in spec_lock `images` (`key: images/x.png | source=user | crop=no-crop`).

## 3. Reference deck (when the user gives one)

```bash
python3 $S/pptx_to_svg.py ref.pptx -o ref_svg --embed-images --inheritance-mode flat
# then render ref_svg/svg/*.svg with PyMuPDF into contact sheets and look at them;
# unzip the pptx and grep srgbClr / typeface / sz in ppt/slides/*.xml for exact colours and sizes
```

## 4. Spec files that the checker enforces

- **spec_lock.md typography** must list every font size used, or you get "Typography sizes outside every declared role anchor". deck_kit's base sizes: 140 100 52 48 44 36 34 32 28 24 22 20 19 18 17 16 15 14; autofit adds more (collect with grep).
- **spec_lock colors** should list the palette (deck_kit defaults are in `style.md`).
- **spec_lock page_rhythm** has one line per page; **page_visualizations** has one line per native table or chart page.
- **design_spec §IX**: every `#### Slide NN - title` block needs an `- **Audience move**:` line. A page with a native table needs `- **Native-ready**: yes — <marker id>`. Keep §I Page Count, §VII and §VIII in sync with the real pages.
- Record user delegations ("自行审查直接给成品", "讲稿单独 md") in §I, so the gates are justified.

## 5. Page generation

```python
import sys; sys.path.insert(0, "<skill>/scripts")
from deck_kit import *
d = Deck(out_dir=f"{P}/svg_output", total=28, short="QMF", venue="ICML 2023",
         cite="Zhang et al., ICML 2023 (PMLR 202)", footer_right="QMF: Provable Dynamic Fusion")
d.add("01_封面", d.cover(...)); d.add("02_目录", d.toc(2, "...", [...])); ...
d.write()
```

Builders: `cover`, `toc`, `figure_page`, `figure_pair_page`, `table_page`, `cards_page`, `numbered_rows_page`, `steps_page`, `derivation_page` (steps = `[(head, latex|None, fallback|None, note)]`, caveats = `[(label, text)]`), `worked_example_page` (setup, `(latex, fallback)`, terms, cases = `[(head, inputs, calc, result, bad, note)]`, bottom = `(head, latex, fallback, line)`), `qa`. Formulas render as their fallback text in PyMuPDF previews; they become native equations in the PPTX.

File names `NN_短名.svg` decide page order. To insert a page into an existing `svg_output/`, `shift_pages(out_dir, start, by=1, total=N)` renames the later files and rewrites their `n / N` headers. Page roles: cover | toc | section | content | ending (nothing else).

Native table (setup page): emit a `data-pptx-replace-with="table"` group with `ppt-master.semantic-table.v2` metadata and a drawn SVG fallback. Then run `stamp_native_fallbacks.py <svg> --write`. Do not use row band fills unless they are projected per cell (the checker blocks the export otherwise); `band_row: false` is safest.

## 5b. Autofit (automatic)

`Deck.svg` / your generator's `svg()` must call `deck_kit.fit()` so every content page passes through `autofit.py`. Debug with `AF_DEBUG=1 python3 gen.py`: it prints each sibling group, the scale each member reached and the common scale used. Typical reasons a box does not grow: a one-line note pinned to the box bottom (handled: it may move up), a paragraph beside an obstacle such as a formula or a weight bar (frozen on purpose), an orphan at the larger size, or the box is already full vertically. Afterwards add any new font sizes to `spec_lock.md` typography.

## 6. Check → finalize → export

```bash
python3 $S/compact_svg_styles.py $P/svg_output --inplace
python3 $S/compact_svg_coordinates.py $P/svg_output --inplace --keep-native-frames
python3 $S/stamp_native_fallbacks.py $P/svg_output/<table page>.svg --write   # re-stamp after compaction
python3 $S/svg_quality_checker.py $P --canonical-authoring --stage early
python3 $S/svg_quality_checker.py $P --canonical-authoring --stage final --json   # --json writes the report export needs
rm -rf $P/svg_final && python3 $S/finalize_svg.py $P
python3 $S/svg_to_pptx.py $P --native-charts-and-tables --no-notes
```

- "export requires a passing final SVG quality report … found stale": you ran the final check without `--json`, or changed SVGs after it. Rerun with `--json`.
- Text overflow errors: the checker estimates about 17–18 px per character at 17 px. Add an explicit `\n`, narrow `maxw`, or shorten the text. A narrow column (under about 200 px) needs manual breaks.
- Contrast warning on orange: use `#B45309` for orange text and for white-on-orange fills.

## 7. Visual review

`svg_output` images use `../images/...` hrefs, which PyMuPDF ignores. Render `svg_final/` (images embedded by finalize) instead, or inline the hrefs as data URIs:

```python
import fitz, glob
for f in sorted(glob.glob(f"{P}/svg_final/*.svg")):
    fitz.open(f)[0].get_pixmap(matrix=fitz.Matrix(0.6, 0.6)).save(f"/tmp/r/{f[-12:-4]}.png")
```

Paste 6 pages into one contact sheet and read it. To check the exported PPTX itself, convert it back with `pptx_to_svg.py` and render. Formulas show as linear text in that preview only; in PowerPoint they are native equations.

Check: tables readable? images as big as possible? any number split across lines? text pages substantial? labels overlapping bars? all paper figures present?

## 8. Deliver

Copy `exports/*.pptx` next to the paper under a clear name (`<短名>论文讲解_<N>分钟.pptx`) and write `<短名>论文讲解_讲稿.md` beside it. Move older exports to `backup/`.
