#!/usr/bin/env python3
"""Paper figure/table helper for paper-talk decks.

Subcommands
  inventory <pdf>                      list every "Figure k." / "Table k." caption with page and y,
                                       plus embedded-image and vector-drawing counts per page
  rules <pdf> --page N [--x0 --x1]     list horizontal rule lines (table top/mid/bottom rules) on a page
  render <pdf> --page N --out P        render a whole page to PNG (default 300 dpi)
  crop <pdf> --page N --bbox x0,y0,x1,y1 --out P [--dpi 300] [--pad 4]
                                       crop a region given in PDF points (72 pt = 1 inch)
  stack --mode v|h --out P img1 img2 ...  join images top-to-bottom or side-by-side on white

Typical table crop: run `inventory` to find "Table 3." on page 9, run `rules --page 9` to get the
y of the top and bottom rules (tables in papers are drawn with horizontal rules), then `crop`
from a little above the top rule to a little below the bottom rule. Look at the PNG before using it.
Pages are 1-based everywhere.
"""
import argparse
import re
import sys

try:
    import pymupdf as fitz
except ImportError:  # older PyMuPDF
    import fitz
from PIL import Image

CAP = re.compile(r"^\s*(Figure|Fig\.|Table)\s*(\d+)\s*[.:]", re.I)


def inventory(a):
    doc = fitz.open(a.pdf)
    print(f"{a.pdf}: {len(doc)} pages")
    for i, page in enumerate(doc, 1):
        caps = []
        for b in page.get_text("blocks"):
            txt = b[4].strip().replace("\n", " ")
            m = CAP.match(txt)
            if m:
                caps.append(f'{m.group(1).title()} {m.group(2)} @y={b[1]:.0f}  "{txt[:70]}"')
        n_img = len(page.get_images())
        n_draw = len(page.get_drawings())
        if caps or n_img:
            print(f"p{i}: images={n_img} drawings={n_draw}")
            for c in caps:
                print("    " + c)
    print("\nNote: a figure made of vector drawings has images=0 but many drawings; "
          "crop it with `crop` instead of relying on extracted images.")


def rules(a):
    page = fitz.open(a.pdf)[a.page - 1]
    ys = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                p1, p2 = it[1], it[2]
                if abs(p1.y - p2.y) < 0.8 and abs(p2.x - p1.x) > 40:
                    ys.append((round(p1.y, 1), round(min(p1.x, p2.x), 1), round(max(p1.x, p2.x), 1)))
            elif it[0] == "re":
                r = it[1]
                if r.height < 1.5 and r.width > 40:
                    ys.append((round(r.y0, 1), round(r.x0, 1), round(r.x1, 1)))
    ys = sorted(set(ys))
    if a.x0 is not None:
        ys = [y for y in ys if y[2] >= a.x0 and y[1] <= a.x1]
    print(f"page {a.page} size {page.rect.width:.0f}x{page.rect.height:.0f} pt; horizontal rules (y, x0, x1):")
    for y in ys:
        print("   ", y)


def render(a):
    page = fitz.open(a.pdf)[a.page - 1]
    pm = page.get_pixmap(matrix=fitz.Matrix(a.dpi / 72, a.dpi / 72))
    pm.save(a.out)
    print(a.out, pm.width, pm.height)


def crop(a):
    page = fitz.open(a.pdf)[a.page - 1]
    x0, y0, x1, y1 = [float(v) for v in a.bbox.split(",")]
    clip = fitz.Rect(x0 - a.pad, y0 - a.pad, x1 + a.pad, y1 + a.pad) & page.rect
    pm = page.get_pixmap(matrix=fitz.Matrix(a.dpi / 72, a.dpi / 72), clip=clip)
    pm.save(a.out)
    print(a.out, pm.width, pm.height, f"ratio={pm.width / pm.height:.4f}")


def stack(a):
    ims = [Image.open(p).convert("RGB") for p in a.images]
    gap = a.gap
    if a.mode == "v":
        W = max(i.width for i in ims); H = sum(i.height for i in ims) + gap * (len(ims) - 1)
        out = Image.new("RGB", (W, H), "white"); y = 0
        for i in ims:
            out.paste(i, (0, y)); y += i.height + gap
    else:
        W = sum(i.width for i in ims) + gap * (len(ims) - 1); H = max(i.height for i in ims)
        out = Image.new("RGB", (W, H), "white"); x = 0
        for i in ims:
            out.paste(i, (x, 0)); x += i.width + gap
    out.save(a.out)
    print(a.out, out.width, out.height, f"ratio={out.width / out.height:.4f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("inventory"); p.add_argument("pdf"); p.set_defaults(f=inventory)
    p = sp.add_parser("rules"); p.add_argument("pdf"); p.add_argument("--page", type=int, required=True)
    p.add_argument("--x0", type=float); p.add_argument("--x1", type=float); p.set_defaults(f=rules)
    p = sp.add_parser("render"); p.add_argument("pdf"); p.add_argument("--page", type=int, required=True)
    p.add_argument("--out", required=True); p.add_argument("--dpi", type=int, default=300); p.set_defaults(f=render)
    p = sp.add_parser("crop"); p.add_argument("pdf"); p.add_argument("--page", type=int, required=True)
    p.add_argument("--bbox", required=True); p.add_argument("--out", required=True)
    p.add_argument("--dpi", type=int, default=300); p.add_argument("--pad", type=float, default=4); p.set_defaults(f=crop)
    p = sp.add_parser("stack"); p.add_argument("--mode", choices=["v", "h"], required=True)
    p.add_argument("--out", required=True); p.add_argument("--gap", type=int, default=30)
    p.add_argument("images", nargs="+"); p.set_defaults(f=stack)
    a = ap.parse_args()
    if getattr(a, "x0", None) is not None and a.x1 is None:
        a.x1 = 1e9
    a.f(a)


if __name__ == "__main__":
    sys.exit(main())
