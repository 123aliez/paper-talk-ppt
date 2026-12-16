# -*- coding: utf-8 -*-
"""autofit: grow the text inside each card/box so it fills the box.

Small text floating in a big card is the most "machine-made" look a deck can have. This pass
runs on a finished page SVG. For every container rectangle it finds the largest font scale
(up to MAX_SCALE, with per-size caps) at which the container's text still fits, then re-wraps
and re-positions the text. Everything that is not text stays where it is, except small
decorations that belong to a line of text (bullet dots, number badges, accent bars), which move
with it.

How it knows the source text: deck_kit's T()/LT() register every paragraph they emit
(text, size, colour, wrap width) and tag the <text> with data-af="<key>". The pass re-renders a
paragraph from that record, so line breaks are recomputed rather than stretched. Untagged
text is treated as fixed.

What counts as a container:
- a <rect> at least 100 x 36 inside a top-level group (cards, header bands, inner boxes)
- the bounds of a group that carries data-af-box="1" (frameless items such as bar_item)
Text belongs to the smallest container that holds its anchor. Child containers, formula
groups, images, dividers and other shapes inside a container are obstacles: text may not grow
into them. A line of text sitting beside an obstacle (a label next to a weight bar) stays put.

Skipped: page roles other than content; the header, title and footer groups; groups holding
an <image> or a native table/formula.
"""
import re
from lxml import etree

SVGNS = "http://www.w3.org/2000/svg"
MAX_SCALE = 1.6
STEP = 0.02
SAFETY = 0.94  # PowerPoint/YaHei runs a little wider than our estimate; keep headroom
SKIP_IDS = {"bg", "top-bar", "running-header", "title", "footer"}

REG = {}
_n = [0]
_ON = [True]


def register(info):
    """Called by T()/LT(); returns the key to put in data-af."""
    if not _ON[0]:
        return None
    _n[0] += 1
    k = f"a{_n[0]}"
    REG[k] = info
    return k


def cap_for(fs):
    """Largest size a paragraph of original size fs may grow to."""
    if fs <= 15:
        return 20
    if fs <= 18:
        return 26
    if fs <= 22:
        return 30
    if fs <= 28:
        return 34
    return round(fs * 1.2)


def _f(e, k, d=0.0):
    v = e.get(k)
    return float(v) if v not in (None, "") else d


class Box:
    __slots__ = ("x", "y", "w", "h", "el", "kind")

    def __init__(self, x, y, w, h, el=None, kind=""):
        self.x, self.y, self.w, self.h, self.el, self.kind = x, y, w, h, el, kind

    @property
    def r(self):
        return self.x + self.w

    @property
    def b(self):
        return self.y + self.h

    def contains_pt(self, px, py, tol=0.5):
        return self.x - tol <= px <= self.r + tol and self.y - tol <= py <= self.b + tol

    def inside(self, o, tol=0.5):
        return self.x >= o.x - tol and self.y >= o.y - tol and self.r <= o.r + tol and self.b <= o.b + tol

    def hov(self, l, r):  # horizontal overlap with [l, r]
        return min(self.r, r) - max(self.x, l) > 1

    def vov(self, t, b):
        return min(self.b, b) - max(self.y, t) > 1


class Para:
    """A registered paragraph inside a container."""

    def __init__(self, el, info, measure):
        self.el, self.info = el, info
        self.x, self.y, self.fs = _f(el, "x"), _f(el, "y"), info["fs"]
        self.anchor = info.get("anchor") or "start"
        self.lh_ratio = info["lh"] / info["fs"]
        lines = info["lines"]
        self.n = len(lines)
        self.wmax = max(measure(l, self.fs) for l in lines) if lines else 0
        self.top = self.y - 0.82 * self.fs
        self.bottom = self.y + (self.n - 1) * info["lh"] + 0.24 * self.fs
        if self.anchor == "middle":
            self.left, self.right = self.x - self.wmax / 2, self.x + self.wmax / 2
        elif self.anchor == "end":
            self.left, self.right = self.x - self.wmax, self.x
        else:
            self.left, self.right = self.x, self.x + self.wmax


def fit_page(svg_text, render, measure, wrap):
    """render(info, x, y, fs, maxw, lh) -> '<text ...>' ; measure(s, fs) -> px ; wrap(s, fs, w) -> lines."""
    m = re.search(r'data-pptx-page-role="([a-z]+)"', svg_text)
    role = m.group(1) if m else "content"
    if role != "content":
        return strip(svg_text)
    parser = etree.XMLParser(strip_cdata=False, remove_blank_text=False)
    root = etree.fromstring(svg_text.encode("utf-8"), parser)
    q = lambda tag: f"{{{SVGNS}}}{tag}"

    # page-level obstacles: formula groups and images
    page_obst = []
    for g in root.findall(q("g")):
        if g.get("data-pptx-replace-with") or g.find(".//" + q("image")) is not None:
            b = [float(v) for v in (g.get("data-pptx-bounds") or "0 0 0 0").split()]
            page_obst.append(Box(*b, kind="formula"))

    plans = []
    for g in root.findall(q("g")):
        if g.get("id") in SKIP_IDS or g.get("data-pptx-replace-with") or g.find(".//" + q("image")) is not None:
            continue
        plans += _fit_group(g, q, page_obst, render, measure, wrap)
    # siblings (same id stem, same frame size) get the same scale, so a row of cards stays uniform
    groups = {}
    for pl in plans:
        groups.setdefault(pl["key"], []).append(pl)
    import os as _os
    for sib in groups.values():
        s_common = min(pl["s"] for pl in sib)
        if _os.environ.get("AF_DEBUG"):
            print("AF", sib[0]["key"], [pl["s"] for pl in sib], "->", s_common)
        for pl in sib:
            _apply(pl, s_common)
    out = etree.tostring(root, encoding="unicode")
    return strip(out) + ("\n" if not out.endswith("\n") else "")


def strip(s):
    s = re.sub(r' data-af="[^"]*"', "", s)
    return re.sub(r' data-af-box="[^"]*"', "", s)


def _fit_group(g, q, page_obst, render, measure, wrap):
    kids = list(g)
    frames, shapes, paras, fixed_text = [], [], [], []
    if g.get("data-af-box"):
        b = [float(v) for v in g.get("data-pptx-bounds").split()]
        frames.append(Box(*b, kind="frame"))
    for e in kids:
        tag = etree.QName(e).localname
        if tag == "rect":
            bx = Box(_f(e, "x"), _f(e, "y"), _f(e, "width"), _f(e, "height"), e, "rect")
            if bx.w >= 100 and bx.h >= 36:
                bx.kind = "frame"
                frames.append(bx)
            else:
                shapes.append(bx)
        elif tag == "line":
            x1, y1, x2, y2 = _f(e, "x1"), _f(e, "y1"), _f(e, "x2"), _f(e, "y2")
            shapes.append(Box(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1), e, "line"))
        elif tag == "text":
            k = e.get("data-af")
            if k and k in REG:
                paras.append(Para(e, REG[k], measure))
            else:
                fs = _f(e, "font-size", 16)
                x, y = _f(e, "x"), _f(e, "y")
                fixed_text.append(Box(x, y - fs * 0.82, max(fs, len("".join(e.itertext())) * fs * 0.8), fs * 1.1, e, "text"))
        else:
            # paths, circles, polygons...: fixed obstacles; use a loose bbox when we can
            nums = [float(v) for v in re.findall(r"-?\d+\.?\d*", " ".join(e.get(a, "") for a in ("d", "points", "cx", "cy", "r")))]
            if nums:
                xs, ys = nums[0::2], nums[1::2] or [0]
                shapes.append(Box(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), e, "shape"))
    if not frames or not paras:
        return []
    # paragraphs sitting inside a small shape (badge number, weight-bar label) move with that shape
    owned = {}
    for p in paras:
        for s in shapes:
            if s.kind == "rect" and s.contains_pt(p.x if p.anchor != "start" else p.x + 1, p.y - 0.3 * p.fs):
                owned.setdefault(id(s), []).append(p)
                break
    owned_ids = {id(p) for ps in owned.values() for p in ps}
    free = [p for p in paras if id(p) not in owned_ids]
    # assign to smallest frame containing the anchor
    by_frame = {}
    for p in free:
        ax = p.x + 1 if p.anchor == "start" else p.x
        cands = [f for f in frames if f.contains_pt(ax, p.y - 0.3 * p.fs)]
        if not cands:
            continue
        f = min(cands, key=lambda f: f.w * f.h)
        by_frame.setdefault(id(f), (f, []))[1].append(p)
    stem = re.sub(r"[-_]?\d+$", "", g.get("id") or "")
    plans = []
    for f, ps in by_frame.values():
        others = [o for o in frames if o is not f and o.inside(f)]
        pl = _fit_frame(f, ps, others, shapes, owned, fixed_text, page_obst, render, measure, wrap)
        if pl:
            pl["key"] = (stem, round(f.w), round(f.h), tuple(sorted(p.fs for p in ps))) if stem else id(pl)
            plans.append(pl)
    return plans


def _fit_frame(F, ps, child_frames, shapes, owned, fixed_text, page_obst, render, measure, wrap):
    left = min(p.left for p in ps)
    pad = max(12, min(32, left - F.x))
    right_lim = F.r - pad
    pad_b = max(12, min(24, pad * 0.8))
    bot_lim = F.b - pad_b
    # obstacles inside the frame
    obst = [c for c in child_frames]
    obst += [o for o in page_obst if o.inside(F, 2) or (F.contains_pt(o.x + o.w / 2, o.y + o.h / 2) and o.w * o.h < F.w * F.h)]
    obst += [t for t in fixed_text if F.contains_pt(t.x + 1, t.y + t.h / 2)]
    decos = []
    for s in shapes:
        if not F.contains_pt(s.x + s.w / 2, s.y + s.h / 2, 1):
            continue
        # a small shape directly left of a paragraph belongs to it
        near = [p for p in ps if s.vov(p.top, p.bottom) and s.r <= p.left + 2 and p.left - s.r <= 48]
        if near and (s.w <= 70 or s.h <= 12) and s.h < 0.9 * F.h:
            decos.append((s, near))
        elif s.kind == "rect" and s.h >= 0.9 * F.h and s.w <= 70:
            continue  # full-height side badge/bar: leave it
        elif s.kind == "line" and s.w < 2:
            continue  # vertical rule
        else:
            obst.append(s)
    # paragraphs beside an obstacle (same height band, no horizontal overlap) are frozen
    units = _units(ps)
    movable = []
    for u in units:
        ut, ub = min(p.top for p in u), max(p.bottom for p in u)
        ul, ur = min(p.left for p in u), max(p.right for p in u)
        if any(o.vov(ut, ub) and not o.hov(ul, ur) and o.kind != "frame" for o in obst):
            obst.append(Box(ul, ut, ur - ul, ub - ut, kind="frozen"))
        else:
            movable.append(u)
    if not movable:
        return None
    ctx = dict(units=movable, F=F, pad=pad, right_lim=right_lim, bot_lim=bot_lim, obst=obst, ps=ps,
               measure=measure, wrap=wrap, render=render, decos=decos, owned=owned)
    sc = MAX_SCALE
    while sc >= 1.0 - 1e-9:
        if _try(ctx, sc) is not None:
            break
        sc = round(sc - STEP, 4)
    ctx["s"] = max(sc, 1.0)  # kept even when it cannot grow, so its siblings stay the same size
    return ctx


def _try(ctx, sc):
    for gk in (sc, (sc + 1) / 2, 1.0):
        lay = _layout(ctx["units"], sc, ctx["F"], ctx["pad"], ctx["right_lim"], ctx["bot_lim"], ctx["obst"],
                      ctx["ps"], ctx["measure"], ctx["wrap"], gk)
        if lay is not None:
            return lay
    return None


def _apply(ctx, sc):
    lay = None
    while sc >= 1.0 - 1e-9:
        lay = _try(ctx, sc)
        if lay is not None:
            break
        sc = round(sc - STEP, 4)
    if lay is None or sc < 1.04:
        return
    render, owned = ctx["render"], ctx["owned"]
    for p, (y, fs, avail, lh, wrapped) in lay["paras"].items():
        new = etree.fromstring(_ns(render(p.info, p.x, round(y, 1), fs, (avail + 8) if wrapped else None, lh)))
        new.tail = p.el.tail
        p.el.getparent().replace(p.el, new)
    for s_, near in ctx["decos"]:
        u_old_t = min(p.top for p in near); u_old_b = max(p.bottom for p in near)
        nt = min(lay["top"][id(p)] for p in near); nb = max(lay["bot"][id(p)] for p in near)
        e = s_.el
        if s_.kind == "line":
            dy = nt - u_old_t
            for a in ("y1", "y2"):
                e.set(a, _r(_f(e, a) + dy))
            continue
        if s_.w <= 12 and s_.h <= 12:  # bullet dot: keep its offset from the first baseline
            p0 = min(near, key=lambda p: p.y)
            y0, fs0 = lay["paras"][p0][0], lay["paras"][p0][1]
            k = min(fs0 / p0.fs, 1.35)
            e.set("width", _r(s_.w * k)); e.set("height", _r(s_.h * k))
            e.set("y", _r(y0 - (p0.y - s_.y) * fs0 / p0.fs))
        elif s_.w <= 8:  # accent bar: stretch over its paragraphs
            e.set("y", _r(nt - (u_old_t - s_.y)))
            e.set("height", _r(max(s_.h, (nb - nt) + (s_.y + s_.h - u_old_b) + (u_old_t - s_.y))))
        else:  # badge: keep size, re-centre
            dy = (nt + nb) / 2 - (u_old_t + u_old_b) / 2
            e.set("y", _r(s_.y + dy))
            for p in owned.get(id(s_), []):
                p.el.set("y", _r(p.y + dy))


def _units(ps):
    """Paragraphs sharing a baseline form one unit (a label and its description)."""
    us = []
    for p in sorted(ps, key=lambda p: (p.y, p.left)):
        for u in us:
            if abs(u[0].y - p.y) <= 2:
                u.append(p)
                break
        else:
            us.append([p])
    return us


def _avail(p, unit_ps, F, pad, right_lim, obst):
    if p.anchor == "middle":
        return 2 * min(p.x - (F.x + pad), right_lim - p.x)
    if p.anchor == "end":
        return p.x - (F.x + pad)
    rb = right_lim
    for q in unit_ps:
        if q is not p and q.left > p.left + 4:
            rb = min(rb, q.left - 14)
    for o in obst:
        if o.vov(p.top, p.bottom) and o.x > p.left + 4:
            rb = min(rb, o.x - 14)
    return rb - p.x


def _layout(units, s, F, pad, right_lim, bot_lim, obst, all_ps, measure, wrap, gk=None):
    gk = s if gk is None else gk
    res, tops, bots = {}, {}, {}
    placed = []  # (old_top, old_bottom, l, r, new_bottom)
    for u in sorted(units, key=lambda u: min(p.top for p in u)):
        old_t = min(p.top for p in u)
        old_b = max(p.bottom for p in u)
        geo = []
        for p in u:
            fs = min(round(p.fs * s), max(p.fs, cap_for(p.fs)))
            avail = _avail(p, u, F, pad, right_lim, obst) * SAFETY
            src = p.info["src"]
            wrapped = p.info.get("maxw") is not None
            lines = wrap(src, fs, avail) if wrapped else src.split("\n")
            if max(measure(l, fs) for l in lines) > avail + 1:
                return None
            if wrapped and len(lines) > 1 and len(lines[-1].strip()) <= 2 and "\n" not in src:
                return None  # no one- or two-character orphan on the last line
            lh = round(fs * p.lh_ratio)
            l = p.x - (avail / 2 if p.anchor == "middle" else 0)
            r = l + avail
            geo.append((p, fs, avail, lh, wrapped, len(lines), l, r))
        ul, ur = min(g[6] for g in geo), max(g[7] for g in geo)
        # vertical position: below every earlier unit it overlaps horizontally, keeping the gap scaled
        nt = old_t
        floor = F.y
        spacer = False
        for (pt, pb, pl, pr, nb) in placed:
            if min(pr, ur) - max(pl, ul) > 1 and pb <= old_t + 2:
                floor = max(floor, nb + min(max(0, old_t - pb), 16))
                spacer = spacer or (old_t - pb) > 2.5 * max(p.fs for p in u)
                gap = max(0, old_t - pb)
                fs_u = max(p.fs for p in u)
                # a wide spacer (e.g. a note pinned to the card bottom) may shrink instead of pushing
                need = gap * gk if gap <= 2.5 * fs_u else min(gap, max(1.2 * fs_u, 20))
                nt = max(nt, nb + need)
        # every paragraph keeps its baseline offset from the unit top
        nb_u = nt
        for (p, fs, avail, lh, wrapped, n, l, r) in geo:
            y = nt + (p.y - old_t) + 0.82 * (fs - p.fs)
            bottom = y + (n - 1) * lh + 0.24 * fs
            res[p] = (y, fs, avail, lh, wrapped)
            tops[id(p)] = y - 0.82 * fs
            bots[id(p)] = bottom
            nb_u = max(nb_u, bottom)
        over = nb_u - max(bot_lim, old_b)
        if over > 0.5 and spacer and nt - over >= floor:  # e.g. a note sitting on the card bottom grows upward
            shift = over
            for p in u:
                y, fs, avail, lh, wrapped = res[p]
                res[p] = (y - shift, fs, avail, lh, wrapped)
                tops[id(p)] -= shift
                bots[id(p)] -= shift
            nb_u -= shift
        if nb_u > max(bot_lim, old_b) + 0.5:
            return None
        for o in obst:
            if o.y >= old_b - 2 and min(o.r, ur) - max(o.x, ul) > 1:
                gap = max(6, min(14, o.y - old_b))
                if nb_u > o.y - gap + 0.5 and nb_u > old_b + 0.5:
                    return None
        placed.append((old_t, old_b, ul, ur, nb_u))
    return {"paras": res, "top": tops, "bot": bots}


def _r(v):
    return str(round(v, 1)).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _ns(s):
    return s.replace("<text", f'<text xmlns="{SVGNS}"', 1)
