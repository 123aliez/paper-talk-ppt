# paper-talk-ppt

A Claude Code skill that turns a research paper PDF into an editable PPTX for a 论文讲解 / 组会汇报 talk, plus a separate page-by-page speaker script (`.md`).

- Shows the paper's own figures and table screenshots (cropped from the PDF at 300 dpi), never redrawn.
- Gives a real framework figure its own page; experiment pages put the original table on the left and 2–3 short points on the right.
- Text pages carry real content. An autofit pass enlarges text to fill each card, so slides don't look machine-made.
- Adds a derivation page after the main theorem and a worked-numbers page after the key loss/regularizer.
- Only the PDF is needed: the official venue, code link and recent follow-up work are looked up online via ppt-master's topic-research (paper title only as the query).
- Uses Microsoft YaHei throughout, native Office Math formulas, and native tables.

## Dependencies

| Dependency | Required | Used for |
|---|---|---|
| [ppt-master](https://github.com/hugohe3/ppt-master) skill | yes | project setup, SVG checker, finalize and PPTX export |
| codex-delegate plugin | optional | independent review of the spec against the paper |
| Python 3, `pymupdf`, `pillow`, `lxml` | yes | cropping, rendering, autofit |

## Install

As a plugin:

```
/plugin marketplace add 123aliez/paper-talk-ppt
/plugin install paper-talk-ppt@paper-talk-ppt
```

Or copy `skills/paper-talk-ppt/` to `~/.claude/skills/paper-talk-ppt/`.

## Use

"帮我做一个论文讲解的 ppt，60 分钟，参照 xxx.pptx 的样式" with the PDF in the working directory. See `skills/paper-talk-ppt/SKILL.md`.
