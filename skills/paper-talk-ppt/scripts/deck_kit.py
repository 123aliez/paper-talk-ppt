# -*- coding: utf-8 -*-
"""deck_kit: SVG page builders for paper-talk decks (ppt-master canonical SVG, 1280x720).

Import it from a per-project generator script:

    import sys; sys.path.insert(0, "<skill_dir>/scripts")
    from deck_kit import *
    d = Deck(out_dir="<project>/svg_output", total=28, short="QMF", venue="ICML 2023",
             cite="Zhang et al., ICML 2023", footer_right="QMF: Provable Dynamic Fusion")
    d.add("05_融合输给单模态", d.figure_page(5, ("Part 01", "背景与问题"), "标题", "../images/fig1.png",
          img_ratio=5077/1439, caption="...", points=[("纵轴小于 0", "..."), ...]))
    d.write()

Everything emitted follows the ppt-master SVG contract that the checker enforces:
every top-level group has data-pptx-bounds, one <text> per paragraph with positioned
<tspan x dy> continuation lines, inline runs only as non-positioned tspans,
formulas as data-pptx-replace-with="formula" groups.

Lessons baked in (each one cost a checker round before):
- wrap() measures Latin chars at 0.62*fs and keeps numbers/words unbroken, so "63.46%" never splits.
- Orange TEXT uses ORGT (#B45309) and white-on-orange fills use ORGT; ORG (#D97706) is for shapes
  only, because #D97706 on white is 3.2:1 and fails the 4.5:1 contrast check.
- Every font size used must be declared in spec_lock.md typography (see references/workflow.md).
- Header and footer groups hoist font-size/fill to the group (canonical compact form).
"""
import json
import os
import re
import unicodedata

import autofit
from xml.sax.saxutils import escape

# ---------------- default palette (navy + orange paper-report style) ----------------
NAVY = "#0F2A52"; NAVY2 = "#1B3A6F"; TXT = "#243247"; SUB = "#5C6878"; LINE = "#D8DEE6"
ORG = "#D97706"; ORGT = "#B45309"; ORGL = "#F2A33A"; BG2 = "#F5F7FA"; BLUEL = "#EAF2FF"
WHITE = "#FFFFFF"; PALE = "#E8EEF7"; PALE2 = "#B7C7DA"
FONT = '&quot;Microsoft YaHei&quot;, sans-serif'
NUMFONT = '&quot;Microsoft YaHei&quot;, sans-serif'

# font sizes this kit emits; declare all of them in spec_lock.md typography
USED_SIZES = [140, 100, 52, 48, 44, 36, 34, 32, 28, 24, 22, 20, 19, 18, 17, 16, 15, 14]


# ---------------- text measurement & wrapping ----------------
def cw(ch, fs):
    if ch == " ":
        return 0.3 * fs
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return fs
    return 0.62 * fs


def width(s, fs):
    return sum(cw(c, fs) for c in s)


_TOK = re.compile(r"\n|[A-Za-z0-9.%+\-_/|()\[\]'·ε=]+(?:,? [A-Za-z0-9.%+\-_/|()\[\]'ε=]+)*|.")


def wrap(s, fs, maxw):
    toks = []
    for tk in _TOK.findall(s):
        if len(tk) > 1 and width(tk, fs) > maxw:
            parts = tk.split(" ")
            toks += [p + (" " if k < len(parts) - 1 else "") for k, p in enumerate(parts)]
        else:
            toks.append(tk)
    lines, cur = [], ""
    for tk in toks:
        if tk == "\n":
            lines.append(cur); cur = ""; continue
        if width(cur + tk, fs) > maxw and cur:
            if tk in "，。；：、）》”":
                cur += tk; lines.append(cur); cur = ""; continue
            lines.append(cur.rstrip()); cur = tk.lstrip()
        else:
            cur += tk
    if cur:
        lines.append(cur)
    return lines


# ---------------- primitives ----------------
def T(x, y, s, fs=20, fill=TXT, bold=False, anchor=None, maxw=None, lh=None, italic=False, family=None):
    """One paragraph. Returns (svg, n_lines). Use '\\n' for forced breaks."""
    lh = lh or round(fs * 1.45)
    lines = wrap(s, fs, maxw - 8) if maxw else s.split("\n")
    a = f' x="{x}" y="{y}" font-size="{fs}" fill="{fill}"'
    if bold: a += ' font-weight="bold"'
    if italic: a += ' font-style="italic"'
    if anchor: a += f' text-anchor="{anchor}"'
    if family: a += f' font-family="{family}"'
    k = autofit.register(dict(kind="T", src=s, fs=fs, fill=fill, bold=bold, anchor=anchor, maxw=maxw, lh=lh,
                              italic=italic, family=family, lines=lines))
    if k: a += f' data-af="{k}"'
    inner = escape(lines[0]) + "".join(f'<tspan x="{x}" dy="{lh}">{escape(l)}</tspan>' for l in lines[1:])
    return f"<text{a}>{inner}</text>", len(lines)


def t(*a, **k):
    return T(*a, **k)[0]


def LT(x, y, label, text, fs=17, maxw=320, lh=None, lcolor=ORGT, fill=TXT):
    """Paragraph whose first line starts with a bold coloured label such as '做法：'."""
    lh = lh or round(fs * 1.45)
    lines = wrap(label + text, fs, maxw - 8)
    k = autofit.register(dict(kind="LT", src=label + text, label=label, text=text, fs=fs, fill=fill, lcolor=lcolor,
                              maxw=maxw, lh=lh, lines=lines))
    af = f' data-af="{k}"' if k else ""
    inner = f'<tspan fill="{lcolor}" font-weight="bold">{escape(label)}</tspan>{escape(lines[0][len(label):])}'
    inner += "".join(f'<tspan x="{x}" dy="{lh}">{escape(l)}</tspan>' for l in lines[1:])
    return f'<text x="{x}" y="{y}" font-size="{fs}" fill="{fill}"{af}>{inner}</text>', len(lines)


def render(info, x, y, fs, maxw, lh):
    """Re-emit a registered paragraph at a new size/position (used by autofit)."""
    autofit._ON[0] = False
    try:
        if info["kind"] == "LT":
            return LT(x, y, info["label"], info["text"], fs, maxw, lh, info["lcolor"], info["fill"])[0]
        return T(x, y, info["src"], fs, info["fill"], info["bold"], info["anchor"], maxw, lh,
                 info["italic"], info["family"])[0]
    finally:
        autofit._ON[0] = True


def fit(svg_text):
    """Grow text to fill its cards (see autofit.py). Applied to every page by Deck.svg."""
    return autofit.fit_page(svg_text, render, width, wrap)


def G(gid, bounds, body, extra=""):
    b = " ".join(str(round(v, 2)) for v in bounds)
    return f'  <g id="{gid}" data-pptx-bounds="{b}"{extra}>\n    ' + "\n    ".join(body) + "\n  </g>"


def R(x, y, w, h, fill="none", stroke=None, sw=1):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{round(x,2)}" y="{round(y,2)}" width="{round(w,2)}" height="{round(h,2)}" fill="{fill}"{s} />'


def L(x1, y1, x2, y2, stroke=LINE, sw=1):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" />'


def IMGE(iid, href, x, y, w, h):
    return (f'<image id="{iid}" href="{href}" x="{round(x,2)}" y="{round(y,2)}" width="{round(w,2)}" '
            f'height="{round(h,2)}" preserveAspectRatio="xMidYMid meet" />')


def FORM(gid, x, y, w, h, latex, fallback, fs=26, color=NAVY, align="left"):
    """Native editable Office Math formula with an SVG text fallback."""
    meta = json.dumps({"latex": latex, "display": "block", "font_size": fs, "color": color, "align": align}, ensure_ascii=False)
    tx = x + (w / 2 if align == "center" else 8)
    anc = ' text-anchor="middle"' if align == "center" else ""
    ty = y + h / 2 + fs * 0.35
    return (f'  <g id="{gid}" data-pptx-replace-with="formula" data-pptx-x="{x}" data-pptx-y="{y}" data-pptx-width="{w}" '
            f'data-pptx-height="{h}" data-pptx-bounds="{x} {y} {w} {h}">\n'
            f'    <metadata type="application/json"><![CDATA[\n      {meta}\n    ]]></metadata>\n'
            f'    <text x="{round(tx,1)}" y="{round(ty,1)}" font-size="{fs}" fill="{color}"{anc}>{escape(fallback)}</text>\n  </g>')


def stack(x, y, paras, fs=17, maxw=320, gap=12, lh=None, fill=TXT, lcolor=ORGT):
    """Vertical list of (label, text); label may be ''. Returns (elements, next_y)."""
    lh = lh or round(fs * 1.45)
    out = []
    for lab, txt in paras:
        el, n = LT(x, y, lab, txt, fs, maxw, lh, lcolor=lcolor, fill=fill) if lab else T(x, y, txt, fs, fill, maxw=maxw, lh=lh)
        out.append(el); y += n * lh + gap
    return out, y


def bullets(x, y, items, fs=17, maxw=500, gap=12, lh=None, fill=TXT, dot=ORG):
    lh = lh or round(fs * 1.45)
    out = []
    for it in items:
        el, n = T(x + 18, y, it, fs, fill, maxw=maxw - 18, lh=lh)
        out += [R(x, y - fs * 0.45, 7, 7, dot), el]
        y += n * lh + gap
    return out, y


def bar_item(gid, x, y, w, head, body, h=None, fs_h=20, fs_b=17, color=ORG):
    """Orange left bar + bold head + short body: the standard 'reading point'.

    With h given, the item is a fixed box and autofit grows its text to fill it."""
    hy = y + round(fs_h * 1.1)
    by = hy + round(fs_b * 1.88)
    lh = round(fs_b * 1.45)
    box = h is not None
    h = h or bar_item_height(body, w, fs_h, fs_b)
    return G(gid, (x, y - 2, w, h + 4), [R(x, y, 5, h, color), t(x + 20, hy, head, fs_h, NAVY, bold=True),
                                          t(x + 20, by, body, fs_b, TXT, maxw=(w - 30) * 0.94 + 8, lh=lh)],
             extra=' data-af-box="1"' if box else "")


def bar_item_height(body, w, fs_h=20, fs_b=17):
    nb = len(wrap(body, fs_b, (w - 30) * 0.94))
    return round(fs_h * 1.1) + round(fs_b * 1.88) + (nb - 1) * round(fs_b * 1.45) + round(fs_b * 0.5)


def bar_column(prefix, x, y0, w, y1, items, fs_max=26, fs_min=16, gap_min=22, gap_max=56, center=True):
    """Stack bar_items in the column [y0, y1] at the largest size that fits, so the column is full.

    items: [(head, body)]. Returns a list of groups."""
    n = len(items)
    for fs_b in range(fs_max, fs_min - 1, -1):
        fs_h = min(fs_b + 3, 30)
        hs = [bar_item_height(b, w, fs_h, fs_b) for _, b in items]
        # bodies written with explicit line breaks must keep exactly those lines
        kept = all(len(wrap(b, fs_b, (w - 30) * 0.94)) == b.count("\n") + 1 for _, b in items if "\n" in b)
        heads = all(width(hd, fs_h) <= w - 28 for hd, _ in items)
        # no one- or two-character orphan at the end of a soft-wrapped line
        kept = kept and all(len(seg.strip()) > 2 for _, b in items for seg in
                            [ls[-1] for ls in [wrap(part, fs_b, (w - 30) * 0.94) for part in b.split("\n")] if len(ls) > 1])
        if kept and heads and sum(hs) + gap_min * (n - 1) <= y1 - y0:
            break
    gap = min(gap_max, (y1 - y0 - sum(hs)) / max(1, n - 1)) if n > 1 else 0
    used = sum(hs) + gap * (n - 1)
    y = y0 + ((y1 - y0 - used) / 2 if center else 0)
    out = []
    for i, ((hd, b), hh) in enumerate(zip(items, hs)):
        out.append(bar_item(f"{prefix}-{i+1}", x, round(y), w, hd, b, fs_h=fs_h, fs_b=fs_b))
        y += hh + gap
    return out


# ---------------- deck ----------------
class Deck:
    def __init__(self, out_dir, total, short, venue, cite, footer_right):
        self.out_dir, self.total, self.short, self.venue = out_dir, total, short, venue
        self.cite, self.footer_right = cite, footer_right
        self.pages = {}

    # ----- frame -----
    @staticmethod
    def svg(role, parts):
        """role: cover | toc | section | content | ending"""
        return fit(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" font-family="{FONT}" '
                   f'data-pptx-page-role="{role}">\n' + "\n\n".join(parts) + "\n</svg>\n")

    def page(self, n, part, title, groups, role="content"):
        """Content page: navy top bar, 'Part 0X · name' header, orange-square title, footer rule."""
        p, name = part
        head = [
            f'  <rect id="bg" x="0" y="0" width="1280" height="720" fill="{WHITE}" />',
            G("top-bar", (0, 0, 1280, 10), [R(0, 0, 1280, 10, NAVY)]),
            G("running-header", (64, 22, 1152, 28), [
                f'<text x="64" y="42" fill="{NAVY}"><tspan font-weight="bold">{escape(p)}</tspan> · {escape(name)}</text>',
                f'<text x="1216" y="42" fill="{SUB}" text-anchor="end">{escape(self.short)} · {escape(self.venue)}  |  {n} / {self.total}</text>'],
                extra=' font-size="14"'),
            G("title", (64, 66, 1152, 46), [R(64, 76, 20, 20, ORG), t(98, 98, title, 32, NAVY)]),
        ]
        foot = G("footer", (64, 660, 1152, 34), [
            L(64, 664, 1216, 664),
            f'<text x="64" y="686" font-style="italic">{escape(self.cite)}</text>',
            f'<text x="1216" y="686" text-anchor="end">{escape(self.footer_right)}</text>'],
            extra=f' data-pptx-role="footer" fill="{SUB}" font-size="14"')
        return self.svg(role, head + groups + [foot])

    def cover(self, kicker, big, subtitle_en, subtitle_cn, meta):
        """meta: list of (label, value) e.g. [('Authors', '...'), ('Affiliation', '...'), ('Resources', '...')]."""
        g = [G("cover-bg", (0, 0, 1280, 720), [R(0, 0, 1280, 720, NAVY), R(0, 0, 32, 720, ORG)]),
             G("cover-kicker", (100, 96, 900, 30), [t(100, 118, kicker, 20, PALE, bold=True)]),
             G("cover-title", (100, 130, 1000, 140), [t(100, 228, big, 100, WHITE, bold=True)]),
             G("cover-subtitle", (100, 262, 1100, 120), [t(100, 300, subtitle_en, 34, PALE, italic=True, lh=48)]),
             G("cover-cn", (100, 380, 1100, 34), [t(100, 404, subtitle_cn, 22, PALE2)]),
             G("cover-rule", (100, 432, 420, 4), [R(100, 432, 420, 3, ORG)])]
        body, y = [], 486
        for lab, val in meta:
            lines = wrap(f"{lab}  {val}", 20, 1080)
            inner = f'<tspan fill="{ORGL}" font-weight="bold">{escape(lab)}</tspan>{escape(lines[0][len(lab):])}'
            inner += "".join(f'<tspan x="100" dy="29">{escape(l)}</tspan>' for l in lines[1:])
            body.append(f'<text x="100" y="{y}" font-size="20" fill="{WHITE}">{inner}</text>')
            y += 29 * len(lines) + 12
        g.append(G("cover-meta", (100, 458, 1120, y - 458), body))
        return self.svg("cover", g)

    def qa(self, meta, tag):
        g = [G("qa-bg", (0, 0, 1280, 720), [R(0, 0, 1280, 720, NAVY), R(0, 0, 32, 720, ORG)]),
             G("qa-title", (100, 190, 900, 180), [t(100, 316, "Q & A", 140, WHITE, bold=True, family=NUMFONT)]),
             G("qa-rule", (100, 372, 420, 4), [R(100, 372, 420, 3, ORG)]),
             G("qa-thanks", (100, 400, 900, 44), [t(100, 432, "感谢聆听 · Thank You", 32, PALE)])]
        body, y = [], 510
        for lab, val in meta:
            body.append(f'<text x="100" y="{y}" font-size="20" fill="{WHITE}"><tspan fill="{ORGL}" font-weight="bold">{escape(lab)}</tspan>  {escape(val)}</text>')
            y += 36
        body.append(t(100, y + 18, tag, 16, PALE2, italic=True))
        g.append(G("qa-meta", (100, 480, 1000, y - 480 + 30), body))
        return self.svg("ending", g)

    def toc(self, n, title, items):
        """items: [(num, name, sub)], up to 8, two columns."""
        g = []
        rows = (len(items) + 1) // 2
        step = min(140, 480 // max(rows, 1))
        for i, (num, name, sub) in enumerate(items):
            x = 96 if i % 2 == 0 else 676
            y = 170 + (i // 2) * step
            g.append(G(f"toc-{num}", (x, y, 520, 84), [
                t(x, y + 58, num, 52, ORGT, bold=True, italic=True, family=NUMFONT), L(x + 96, y + 8, x + 96, y + 76),
                t(x + 116, y + 34, name, 24, NAVY), t(x + 116, y + 70, sub, 17, SUB)]))
        return self.page(n, ("目录", "Contents"), title, g, role="toc")

    # ----- figure / table pages (images as large as the page allows) -----
    def figure_page(self, n, part, title, href, img_ratio, caption, points, y=116):
        """Full-width original figure (32px side margins) + caption + up to 3 short points below.
        Very tall figures are height-limited; they are centred."""
        fw = 1216; fh = fw / img_ratio
        max_h = 640 - y - (150 if points else 40)
        if fh > max_h:
            fh = max_h; fw = fh * img_ratio
        x = 640 - fw / 2
        g = [G("paper-figure", (x, y, fw, fh), [IMGE("paper-figure-image", href, x, y, fw, fh)])]
        cy = y + fh + 18
        if caption:
            g.append(G("figure-caption", (64, cy, 1152, 24), [t(640, cy + 18, caption, 15, SUB, anchor="middle")]))
        if points:
            py = cy + 46; w = (1152 - 32 * (len(points) - 1)) / len(points)
            for i, (h, b) in enumerate(points):
                g.append(bar_item(f"point-{i+1}", 64 + i * (w + 32), py, w, h, b, h=min(110, 640 - py)))
        return self.page(n, part, title, g)

    def figure_pair_page(self, n, part, title, hrefs, ratios, labels, points, y=114):
        """Two original sub-figures side by side (e.g. (a)/(b) panels) + labels + points below."""
        w = 604
        hs = [w / r for r in ratios]
        g = [G("paper-figure", (32, y, 1216, max(hs)), [IMGE("figure-a", hrefs[0], 32, y, w, hs[0]),
                                                         IMGE("figure-b", hrefs[1], 644, y, w, hs[1])])]
        ly = y + max(hs) + 18
        g.append(G("figure-labels", (32, ly, 1216, 24), [t(334, ly + 18, labels[0], 15, SUB, anchor="middle"),
                                                          t(946, ly + 18, labels[1], 15, SUB, anchor="middle")]))
        py = ly + 42
        for i, (h, b) in enumerate(points):
            g.append(bar_item(f"point-{i+1}", 64 + i * 392, py, 360, h, b, h=min(92, 640 - py)))
        return self.page(n, part, title, g)

    def table_page(self, n, part, title, href, img_ratio, points, note=None):
        """Original table screenshot in an orange frame + short points.
        ratio <= 3.2: table left (as large as height allows), points right.
        ratio  > 3.2: table full-width on top, points in a row below (side-by-side would make it tiny)."""
        if img_ratio > 3.2:
            iw = 1204; ih = iw / img_ratio
            g = [G("paper-table", (32, 118, iw + 12, ih + 12), [R(32, 118, iw + 12, ih + 12, WHITE, ORG, 1.5),
                                                                 IMGE("paper-table-image", href, 38, 124, iw, ih)])]
            ny = 118 + ih + 36
            if note:
                g.append(G("table-note", (32, ny - 18, 1216, 24), [t(32, ny, note, 14, SUB)]))
            py = ny + 40; w = (1152 - 32 * (len(points) - 1)) / len(points)
            for i, (h, b) in enumerate(points):
                g.append(bar_item(f"point-{i+1}", 64 + i * (w + 32), py, w, h, b, h=min(110, 640 - py)))
            return self.page(n, part, title, g)
        # left/right: try the largest image that still leaves >= 200px for the text column
        ih = 522; iw = ih * img_ratio
        if iw > 1000:
            iw = 1000; ih = iw / img_ratio
        fx = 32; fy = 387 - (ih + 12) / 2
        g = [G("paper-table", (fx, fy, iw + 12, ih + 12), [R(fx, fy, iw + 12, ih + 12, WHITE, ORG, 1.5),
                                                            IMGE("paper-table-image", href, fx + 6, fy + 6, iw, ih)])]
        rx = fx + iw + 12 + 28; rw = 1240 - rx
        y = 160
        if note:
            _, nn = T(0, 0, note, 14, maxw=rw)
            g.append(G("table-note", (rx, y - 18, rw, 26 + (nn - 1) * 20), [t(rx, y, note, 14, SUB, maxw=rw)]))
            y += 12 + nn * 20
        for i, (h, b) in enumerate(points):
            _, nb = T(0, 0, b, 17, maxw=rw - 22)
            hh = 30 + nb * 25 + 6
            g.append(bar_item(f"point-{i+1}", rx, y, rw, h, b, h=hh))
            y += hh + 30
        return self.page(n, part, title, g)

    # ----- text-only content blocks (these pages should be rich, see SKILL.md) -----
    def cards_page(self, n, part, title, cards, bottom=None, highlight=None):
        """Three columns of cards: cards = [(head, [(label, text), ...])]; bottom = (head, [lines]) navy band."""
        g = []
        k = len(cards); w = (1152 - 24 * (k - 1)) / k
        ch = 300 if bottom else 500
        for i, (h, paras) in enumerate(cards):
            x = 64 + i * (w + 24)
            hl = highlight == i
            body, _ = stack(x + 22, 214, paras, 17, w - 56, 14)
            g.append(G(f"card-{i+1}", (x, 128, w, ch), [R(x, 128, w, ch, WHITE, ORG if hl else LINE, 2 if hl else 1),
                                                        R(x, 128, w, 52, NAVY), t(x + 18, 162, h, 20, WHITE, bold=True)] + body))
        if bottom:
            bh, lines = bottom
            body = [R(64, 448, 1152, 192, NAVY), t(96, 486, bh, 17, PALE2)]
            y = 528
            for j, ln in enumerate(lines):
                body.append(t(96, y, ln, 22 if j == 0 else 18, WHITE if j == 0 else ORGL, maxw=1090)); y += 44
            g.append(G("bottom-band", (64, 448, 1152, 192), body))
        return self.page(n, part, title, g)

    def numbered_rows_page(self, n, part, title, rows, note=None, highlight=None):
        """Up to 4 rows: (num, head, line1, line2). Navy number block, light row, head + two lines."""
        g = []
        step = 118 if len(rows) >= 4 else 140
        for i, (num, h, b, b2) in enumerate(rows):
            y = 128 + i * step
            hl = highlight == i
            g.append(G(f"row-{num}", (64, y, 1152, step - 12), [
                R(64, y, 84, step - 12, ORGT if hl else NAVY),
                t(106, y + (step - 12) / 2 + 12, num, 32, WHITE, bold=True, anchor="middle", family=NUMFONT),
                R(148, y, 1068, step - 12, BG2), t(176, y + 34, h, 20, ORGT if hl else NAVY, bold=True),
                t(176, y + 64, b, 16, TXT), t(176, y + 90, b2, 15, SUB)]))
        if note:
            g.append(G("row-note", (64, 600, 1152, 30), [t(64, 622, note, 15, SUB)]))
        return self.page(n, part, title, g)

    def steps_page(self, n, part, title, steps, panel=None):
        """Up to 5 STEP boxes with ▶ arrows; steps = [(label, head, [lines])]; panel = (head, [bullets])."""
        g = []
        k = len(steps); gap = 30.5; bw = (1152 - gap * (k - 1)) / k
        for i, (s, h, bl) in enumerate(steps):
            x = 64 + i * (bw + gap)
            g.append(G(f"step-{i+1}", (x, 128, bw, 232), [R(x, 128, bw, 232, WHITE, NAVY, 1.5), R(x, 128, bw, 46, NAVY),
                t(x + bw / 2, 158, s, 18, WHITE, bold=True, anchor="middle"), t(x + bw / 2, 214, h, 20, NAVY, bold=True, anchor="middle"),
                t(x + bw / 2, 260, "\n".join(bl), 16, TXT, anchor="middle", lh=28)]))
            if i < k - 1:
                g.append(G(f"step-arrow-{i+1}", (x + bw, 230, gap, 28), [t(x + bw + gap / 2, 250, "▶", 16, ORGT, anchor="middle")]))
        if panel:
            ph, items = panel
            ob, _ = bullets(92, 430, items, 16, 1100, 10, lh=23)
            g.append(G("steps-panel", (64, 380, 1152, 260), [R(64, 380, 1152, 260, BG2, LINE), t(92, 414, ph, 20, NAVY, bold=True)] + ob))
        return self.page(n, part, title, g)

    def derivation_page(self, n, part, title, steps, caveats=None,
                        caveat_head="严格来说，还需要这些前提",
                        caveat_note="以上为讲者补充，不影响论文的整体思路"):
        """'How the main bound is derived': 4-6 numbered step rows on the left, a side card of
        preconditions the paper leaves implicit on the right.
        steps = [(head, latex|None, fallback|None, note)]: a step with a formula shows it plus a short
        note to its right; the last step (latex=None) is usually the plain-language conclusion.
        caveats = [(label, text)] -> labelled paragraphs in the side card (presenter's addition)."""
        k = len(steps); gap = 7
        left_w = 760 if caveats else 1152
        rh = (520 - gap * (k - 1)) / k
        g, y = [], 120
        for i, (head, latex, fb, note) in enumerate(steps):
            last = latex is None
            body = [R(64, y, left_w, rh, BG2, LINE), R(64, y, 48, rh, ORGT if last else NAVY),
                    t(88, y + rh / 2 + 9, str(i + 1), 24, WHITE, bold=True, anchor="middle"),
                    t(132, y + 30, head, 19, NAVY, bold=True)]
            if latex:
                body.append(t(124 + 436, y + 56, note, 16, SUB, maxw=left_w - 504, lh=22))
            else:
                body.append(t(132, y + 58, note, 17, TXT, maxw=left_w - 140))
            g.append(G(f"derive-step-{i+1}", (64, y, left_w, rh), body))
            if latex:
                g.append(FORM(f"derive-formula-{i+1}", 124, y + 40, 420, min(48, rh - 44), latex, fb, fs=20))
            y += rh + gap
        if caveats:
            side = [R(848, 120, 368, 520, WHITE, LINE), R(848, 120, 368, 52, NAVY),
                    t(872, 154, caveat_head, 19, WHITE, bold=True)]
            el, _ = stack(872, 212, caveats, fs=16, maxw=330, gap=16)
            side += el
            if caveat_note:
                side.append(t(872, 620, caveat_note, 14, SUB))
            g.append(G("derive-caveats", (848, 120, 368, 520), side))
        return self.page(n, part, title, g)

    def worked_example_page(self, n, part, title, setup, formula, terms, cases, bottom=None,
                            tag="数字为示意"):
        """'Plug numbers into the key loss/regularizer': setup strip, the formula, what each term
        controls, 2-4 scenario cards, and an optional navy band showing how it enters the total loss.
        setup = sentence with the illustrative inputs; formula = (latex, fallback);
        terms = [(label, text)] (1-2); cases = [(head, inputs, calc, result, bad, note)] where
        bad=True colours the result orange (penalised / wrong) and False navy (fine);
        bottom = (head, latex, fallback, line) or None."""
        g = [G("ex-setup", (64, 116, 1152, 50), [R(64, 116, 1152, 50, BLUEL),
                t(88, 148, setup, 18, NAVY, maxw=1152 - 48 - (width(tag, 15) + 24 if tag else 0)),
                *([t(1192, 148, tag, 15, SUB, anchor="end")] if tag else [])]),
             FORM("ex-formula", 64, 176, 1152, 56, formula[0], formula[1], 26, align="center")]
        if terms:
            tw = 1152 / len(terms)
            g.append(G("ex-terms", (64, 240, 1152, 30),
                       [LT(110 + i * tw, 264, lab, txt, 19, tw - 40)[0] for i, (lab, txt) in enumerate(terms)]))
        k = len(cases); cgap = 24; cw_ = (1152 - cgap * (k - 1)) / k
        y0, ch = 284, (214 if bottom else 356)
        for i, (h, inp, calc, res, bad, note) in enumerate(cases):
            x = 64 + i * (cw_ + cgap)
            col = ORGT if bad else NAVY
            g.append(G(f"ex-case-{i+1}", (x, y0, cw_, ch), [
                R(x, y0, cw_, ch, BG2, LINE), R(x, y0, cw_, 6, ORG if bad else NAVY2),
                t(x + 22, y0 + 44, h, 22, NAVY, bold=True, maxw=cw_ - 44),
                t(x + 22, y0 + 88, inp, 20, TXT, maxw=cw_ - 44),
                t(x + 22, y0 + 128, calc, 19, TXT, maxw=cw_ - 44),
                t(x + 22, y0 + ch - 28, note, 17, SUB, maxw=cw_ - 44 - width(res, 40) * 0.85),
                t(x + cw_ - 22, y0 + ch - 22, res, 40, col, bold=True, anchor="end")]))
        if bottom:
            bh, blatex, bfb, bline = bottom
            g.append(G("ex-overall", (64, 514, 1152, 126), [R(64, 514, 1152, 126, NAVY),
                t(88, 548, bh, 18, PALE2), t(88, 618, bline, 17, WHITE, maxw=1104)]))
            g.append(FORM("ex-overall-formula", 80, 554, 1120, 44, blatex, bfb, 22, color=WHITE))
        return self.page(n, part, title, g)

    # ----- output -----
    def add(self, name, svg_text):
        self.pages[name] = svg_text

    def write(self):
        os.makedirs(self.out_dir, exist_ok=True)
        for name, s in self.pages.items():
            with open(os.path.join(self.out_dir, name + ".svg"), "w", encoding="utf-8") as f:
                f.write(s)
        return len(self.pages)


def shift_pages(out_dir, start, by=1, total=None):
    """Make room for inserted page(s) in an already-generated svg_output/: rename every
    NN_*.svg with NN >= start to NN+by and rewrite its 'n / N' header (N -> total if given).
    Prefer regenerating everything with the new numbering; use this for a quick insert."""
    import glob, re
    for f in sorted(glob.glob(os.path.join(out_dir, "[0-9][0-9]_*.svg")), reverse=True):
        b = os.path.basename(f); n = int(b[:2])
        if n < start:
            if total:
                s = open(f, encoding="utf-8").read()
                s = re.sub(r"\|  (\d+) / \d+<", lambda m: f"|  {m.group(1)} / {total}<", s)
                open(f, "w", encoding="utf-8").write(s)
            continue
        s = open(f, encoding="utf-8").read()
        s = re.sub(r"\|  \d+ / (\d+)<", lambda m: f"|  {n + by} / {total or m.group(1)}<", s)
        os.remove(f)
        with open(os.path.join(out_dir, f"{n + by:02d}" + b[2:]), "w", encoding="utf-8") as fh:
            fh.write(s)
