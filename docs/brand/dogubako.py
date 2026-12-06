#!/usr/bin/env python3
"""Generate the fortran-toolchains identity, Dogubako in Kakishibu: python3 docs/brand/dogubako.py [DOCS_DIR]

Writes, under DOCS_DIR (default: the docs/ folder this script lives in):
  public/logo.svg, public/logo-dark.svg      hero logo: the mark on its brushed AMR ground, with the seal
  public/mark.svg, public/mark-dark.svg      nav logo: the small cut, no ground, no seal, heavier strokes
  public/favicon.svg                         the small cut, following the visitor's light/dark setting
  public/favicon-16.png, favicon-32.png,     PNG fallbacks on a washi tile, and the iOS home-screen icon
  public/apple-touch-icon.png, favicon.ico   (rsvg-convert, else ImageMagick; no date chunks: same bytes every run)
  public/icons/<name>.svg, <name>-dark.svg   the six feature icons of the home page

The mark, Dogubako 道具箱: a carpenter's open toolbox, five tools standing in it (one per compiler
vendor): the saw, the chisel, the hammer, the square and the ink line. The one thing in colour is the hammer's head,
Kakishibu 柿渋 (the persimmon tannin a wooden box is finished with); the carved seal sits lower right in the same
colour, over the family's three-level brushed AMR ground.

Kakishibu #9f563a is a fill colour on washi (4.7:1); text, links and buttons on washi use the deeper #8a4a30 (5.3:1 or
more on every washi ground, white on it 6.8:1). At night #e39a6a carries everything (7.7:1 or more). The script prints
the contrast of every pair the site uses and exits 1 when one is under 4.5:1.

Every stroke is seeded: the output is identical on every run. Needs numpy; brush.py is the family's (PENF's) engine.
"""
import math
import os
import shutil
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brush import stroke, blob, ring, sample, amr_ground, SEAL  # noqa: E402

# --------------------------------------------------------------------------- palette
WASHI = dict(ground="#f3ede1", raised="#f7f2e8", alt="#ebe3d3", ink="#1d1b18", mesh="#6f6a62", acc="#9f563a",
             text="#8a4a30")
NIGHT = dict(ground="#0e1116", raised="#141820", alt="#0a0d11", ink="#e8ecf0", mesh="#8b949e", acc="#e39a6a",
             text="#e39a6a", on="#14110a")
OPACITY = [0.62, 0.384, 0.186]          # AMR levels 0, 1, 2
ICONS = ["compiler-stack", "five-compilers", "image-environment", "reusable-workflows", "versions", "reproduce"]
LABELS = ["One compiler, its MPI, its HDF5", "Five compilers", "The image is the environment", "Reusable workflows",
          "Versions from one file", "CI reproduced locally"]
NAME = "fortran-toolchains"


def M():
    return dict(ink=[], acc=[], shadow=[], spine=[], hot=[])


def add(d, layer, pts, w, kind="tome", seed=1, wm=1.0, **kw):
    d[layer].append(stroke(pts, w, kind, seed=seed, wm=wm, **kw))
    d["spine"] += sample(pts, 40)
    if layer == "acc":
        d["hot"] += sample(pts, 40)


def addb(d, layer, cx, cy, rx, ry=None, rot=0, seed=1, wm=1.0):
    d[layer].append(blob(cx, cy, rx * wm ** 0.5, (ry or rx) * wm ** 0.5, rot, seed=seed))
    d["spine"].append((cx, cy))
    if layer == "acc":
        d["hot"].append((cx, cy))


def dogubako(wm=1.0):
    """The toolbox, tilted a little as when it is set down, and its five tools."""
    d = M()
    a = math.radians(-5)
    ca, sa = math.cos(a), math.sin(a)
    cx, cy = 30.0, 44.0

    def R(p):
        x, y = p[0] - cx, p[1] - cy
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    # the tools first, so the box's front board is painted over their feet
    # 1 the saw (nokogiri): a long blade leaning left out of the box
    add(d, "ink", [R((18.6, 34.6)), R((16.6, 24.0)), R((14.0, 10.5))], 3.4, "harai", 300, wm)
    # 2 the chisel (nomi): a narrow shaft with its round cap
    add(d, "ink", [R((24.6, 34.6)), R((24.4, 26.0)), R((24.2, 17.0))], 1.5, "tome", 302, wm)
    addb(d, "ink", *R((24.2, 15.6)), 1.9, 1.6, 0.1, 303, wm)
    # 3 the hammer (genno): the handle in ink, the head on its top in Kakishibu, the one thing in colour
    add(d, "ink", [R((31.0, 34.6)), R((31.2, 24.0)), R((31.4, 10.2))], 1.4, "even", 304, wm)
    add(d, "acc", [R((26.8, 10.6)), R((31.4, 10.2)), R((36.2, 10.6))], 3.8, "tome", 305, wm)
    # 4 the square (sashigane): an L, its long arm standing, its short arm to the right
    add(d, "ink", [R((37.8, 34.6)), R((37.6, 27.0)), R((37.4, 19.4))], 1.2, "even", 306, wm)
    add(d, "ink", [R((37.2, 19.6)), R((40.6, 19.4)), R((44.0, 19.8))], 1.2, "hook", 307, wm)
    # 5 the ink line (sumitsubo): its reel set on the rim at the right end
    addb(d, "ink", *R((44.2, 28.4)), 2.7, 2.2, 0.3, 308, wm)
    # the box: two end boards, the rim (dry at its tail), the bottom, the seam between its two planks
    xl, xr, yt, yb = 11.5, 48.5, 32.0, 54.0
    add(d, "ink", [R((xl, yt - 1.0)), R((xl - 0.4, (yt + yb) / 2)), R((xl + 0.2, yb))], 2.8, "tome", 310, wm)
    add(d, "ink", [R((xr, yt - 1.0)), R((xr + 0.4, (yt + yb) / 2)), R((xr - 0.2, yb))], 2.8, "tome", 311, wm)
    add(d, "ink", [R((xl - 1.6, yt + 0.2)), R(((xl + xr) / 2, yt - 0.6)), R((xr + 1.6, yt + 0.1))], 3.0, "tome", 312,
        wm, kasure=4, k0=0.7)
    add(d, "ink", [R((xl, yb + 0.2)), R(((xl + xr) / 2, yb + 0.8)), R((xr, yb + 0.1))], 3.0, "tome", 313, wm)
    add(d, "ink", [R((xl + 1.8, 43.2)), R(((xl + xr) / 2, 42.9)), R((xr - 1.8, 43.1))], 1.0, "even", 314, wm)
    # the snapped ink line, dry, out to the lower left
    d["shadow"].append(stroke([R((44.0, 30.0)), (26.0, 58.5), (4.0, 61.0)], 0.7, "harai", seed=318, wm=wm))
    d["shadow"].append(stroke([(9.0, 59.4), (5.0, 60.2), (1.5, 60.6)], 0.9, "harai", seed=319, wm=wm))
    return d


class P:
    """A small icon in the same hand: ink strokes, blobs and rings, the accent on request."""

    def __init__(self, seed):
        self.ink, self.acc, self.seed = [], [], seed

    def s(self, pts, w=1.9, kind="tome", a=False, **kw):
        self.seed += 1
        (self.acc if a else self.ink).append(stroke(pts, w, kind, seed=self.seed, jit=0.06, **kw))

    def b(self, cx, cy, rx, ry=None, a=False, rot=0):
        self.seed += 1
        (self.acc if a else self.ink).append(blob(cx, cy, rx, ry or rx, rot, seed=self.seed, jit=0.05))

    def o(self, cx, cy, r, w=1.4, a=False, a0=-1.9, sweep=0.93):
        self.seed += 1
        (self.acc if a else self.ink).append(ring(cx, cy, r, w, a0=a0, sweep=2 * math.pi * sweep, seed=self.seed,
                                                  jit=0.05))

    def out(self):
        return self.ink, self.acc


def box(p, x0, x1, y0, y1, seams=0, w=1.7, a=False):
    p.s([(x0, y0), (x0 - 0.2, (y0 + y1) / 2), (x0 + 0.1, y1)], w, a=a)
    p.s([(x1, y0), (x1 + 0.2, (y0 + y1) / 2), (x1 - 0.1, y1)], w, a=a)
    p.s([(x0 - 0.3, y0), ((x0 + x1) / 2, y0 - 0.25), (x1 + 0.3, y0)], w, a=a)
    p.s([(x0 - 0.2, y1 + 0.1), ((x0 + x1) / 2, y1 + 0.3), (x1 + 0.2, y1 + 0.1)], w, a=a)
    for i in range(seams):
        y = y0 + (y1 - y0) * (i + 1) / (seams + 1)
        p.s([(x0 + 1.0, y), ((x0 + x1) / 2, y - 0.15), (x1 - 1.0, y)], 0.85, "even")


def icons():
    out = []
    # one compiler, its MPI, its HDF5: three boards stacked, the compiler at the base in colour
    p = P(2000)
    box(p, 4.5, 19.5, 3.5, 8.5, w=1.4)
    box(p, 4.5, 19.5, 10.0, 15.0, w=1.4)
    box(p, 4.5, 19.5, 16.5, 21.0, w=1.6, a=True)
    out.append(p.out())
    # five compilers: five tools standing in a low box, the middle one in colour
    p = P(2010)
    for k, (x, top) in enumerate(((5.5, 6.5), (9.2, 4.2), (12.6, 3.0), (16.0, 4.8), (19.4, 7.0))):
        p.s([(x, 17.0), (x + 0.1, (top + 17) / 2), (x + 0.2, top)], 1.3, "tome", a=(k == 2))
    box(p, 3.0, 21.0, 15.5, 21.0, w=1.6)
    out.append(p.out())
    # the image is the environment: an open box, its contents a dot of colour
    p = P(2020)
    box(p, 4.0, 20.0, 8.5, 20.5, seams=1)
    p.s([(4.0, 8.3), (6.5, 4.6), (12.0, 3.6)], 1.2, "even")
    p.b(12.0, 14.6, 2.1, 1.8, a=True)
    out.append(p.out())
    # reusable workflows: one call, three nodes on a ring, the caller in colour
    p = P(2030)
    p.o(12.0, 12.0, 7.4, 1.3, a0=-1.2, sweep=0.86)
    p.b(12.0, 4.6, 2.3, 2.0, a=True)
    p.b(5.6, 15.7, 2.1, 1.8)
    p.b(18.4, 15.7, 2.1, 1.8)
    out.append(p.out())
    # versions from one file: a sheet of pins, the pin read in colour
    p = P(2040)
    box(p, 5.0, 19.0, 3.0, 21.0, w=1.5)
    for k, y in enumerate((7.4, 11.8, 16.2)):
        p.s([(8.0, y), (12.0, y - 0.1), (16.2 - 1.6 * (k == 2), y)], 1.2, "even", a=(k == 1))
    out.append(p.out())
    # CI reproduced locally: two boxes, the same contents, the second one here in colour
    p = P(2050)
    box(p, 2.6, 10.4, 4.5, 12.5, w=1.4)
    p.b(6.5, 8.6, 1.6, 1.4)
    p.s([(11.4, 12.4), (12.6, 13.4), (13.4, 14.4)], 0.9, "harai")
    box(p, 13.6, 21.4, 11.5, 19.5, w=1.4, a=True)
    p.b(17.5, 15.6, 1.6, 1.4)
    out.append(p.out())
    return out


# --------------------------------------------------------------------------- SVG writers
def svg(vb, body, label):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s" role="img" aria-label="%s">%s</svg>\n' % (vb, label, body)


def mark_body(pal, seed=7):
    d = dogubako(1.0)
    S, H = np.array(d["spine"]), np.array(d["hot"] or d["spine"])

    def near(Q, m, x0, y0, x1, y1):
        dx = np.maximum(np.maximum(x0 - Q[:, 0], Q[:, 0] - x1), 0)
        dy = np.maximum(np.maximum(y0 - Q[:, 1], Q[:, 1] - y1), 0)
        return (np.hypot(dx, dy) <= m).sum()

    def hot(x0, y0, x1, y1):
        if x1 - x0 <= 4.01:
            return 2 if near(H, 0.6, x0, y0, x1, y1) else 0
        return 2 if near(H, 1.0, x0, y0, x1, y1) else (1 if near(S, 0.0, x0, y0, x1, y1) >= 6 else 0)
    out = []
    for i, s in enumerate(amr_ground(hot, seed=seed)):
        if s:
            out.append('<path fill="%s" opacity="%s" d="%s"/>' % (pal["mesh"], OPACITY[i], s))
    for s in d["shadow"]:
        out.append('<path fill="%s" opacity="0.5" d="%s"/>' % (pal["mesh"], s))
    out.append('<path fill="%s" d="%s"/>' % (pal["ink"], " ".join(d["ink"])))
    out.append('<path fill="%s" d="%s"/>' % (pal["acc"], " ".join(d["acc"])))
    out.append('<path fill="%s" fill-rule="evenodd" d="%s"/>' % (pal["acc"], SEAL))
    return "".join(out)


def small_paths(cls=False, pal=None):
    d = dogubako(1.45)
    if cls:
        return '<path class="i" d="%s"/><path class="a" d="%s"/>' % (" ".join(d["ink"]), " ".join(d["acc"]))
    return '<path fill="%s" d="%s"/><path fill="%s" d="%s"/>' % (pal["ink"], " ".join(d["ink"]), pal["acc"],
                                                                 " ".join(d["acc"]))


SMALL_VB = "4 4 54 54"


def favicon_svg():
    style = ("<style>.i{fill:%s}.a{fill:%s}@media (prefers-color-scheme: dark){.i{fill:%s}.a{fill:%s}}</style>"
             % (WASHI["ink"], WASHI["acc"], NIGHT["ink"], NIGHT["acc"]))
    return svg(SMALL_VB, style + small_paths(cls=True), NAME)


def tile_svg(pal, radius):
    # the small cut on a washi tile, for the PNG favicons
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="%s" fill="%s"/>'
            '<g transform="translate(2 2) scale(1.111) translate(-4 -4)">%s</g></svg>\n'
            % (radius, pal["ground"], small_paths(pal=pal)))


def icon_svgs(pal):
    return {name: svg("0 0 24 24", '<path fill="%s" d="%s"/><path fill="%s" d="%s"/>'
                      % (pal["ink"], " ".join(ink), pal["acc"], " ".join(acc)), label)
            for name, label, (ink, acc) in zip(ICONS, LABELS, icons())}


# --------------------------------------------------------------------------- contrast (WCAG 2)
def luminance(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def contrast_table():
    """Every text pair custom.css sets; 1 when one is under WCAG AA (4.5:1)."""
    pairs = [("washi: link/brand text on ground", WASHI["text"], WASHI["ground"]),
             ("washi: link/brand text on raised", WASHI["text"], WASHI["raised"]),
             ("washi: link/brand text on alt", WASHI["text"], WASHI["alt"]),
             ("washi: white on the button", "#ffffff", WASHI["text"]),
             ("washi: body text on ground", WASHI["ink"], WASHI["ground"]),
             ("washi: text-3 on ground", "#6f6a62", WASHI["ground"]),
             ("night: link/brand text on ground", NIGHT["text"], NIGHT["ground"]),
             ("night: link/brand text on raised", NIGHT["text"], NIGHT["raised"]),
             ("night: link/brand text on alt", NIGHT["text"], NIGHT["alt"]),
             ("night: dark text on the button", NIGHT["on"], NIGHT["acc"]),
             ("night: body text on ground", NIGHT["ink"], NIGHT["ground"]),
             ("night: text-3 on ground", "#8b949e", NIGHT["ground"])]
    bad = 0
    for label, fg, bg in pairs:
        r = contrast(fg, bg)
        bad += r < 4.5
        print("%-36s %s on %s  %5.2f:1%s" % (label, fg, bg, r, "" if r >= 4.5 else "  UNDER 4.5"))
    return 1 if bad else 0


def png(svg_path, size, out):
    """An SVG rendered to a PNG with no date chunks, so the bytes are the same on every run."""
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run([rsvg, "-w", str(size), "-h", str(size), svg_path, "-o", out], check=True)
        return True
    magick = shutil.which("magick") or shutil.which("convert")
    if magick:
        subprocess.run([magick, "-background", "none", "-density", str(max(72, size * 72 // 16)), svg_path,
                        "-resize", "%dx%d" % (size, size), "-define", "png:exclude-chunks=date,time",
                        "+set", "date:create", "+set", "date:modify", "-strip", out], check=True)
        return True
    return False


def main():
    docs = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pub = os.path.join(docs, "public")
    os.makedirs(os.path.join(pub, "icons"), exist_ok=True)

    def w(rel, s):
        with open(os.path.join(pub, rel), "w", encoding="utf-8") as f:
            f.write(s)
    w("logo.svg", svg("0 0 64 64", mark_body(WASHI), NAME))
    w("logo-dark.svg", svg("0 0 64 64", mark_body(NIGHT, seed=11), NAME))
    w("mark.svg", svg(SMALL_VB, small_paths(pal=WASHI), NAME))
    w("mark-dark.svg", svg(SMALL_VB, small_paths(pal=NIGHT), NAME))
    w("favicon.svg", favicon_svg())
    for suf, pal in (("", WASHI), ("-dark", NIGHT)):
        for name, s in icon_svgs(pal).items():
            w("icons/%s%s.svg" % (name, suf), s)
    tmp = os.path.join(pub, "_tile.svg")
    done = True
    for name, size, radius in (("favicon-16.png", 16, 12), ("favicon-32.png", 32, 12), ("apple-touch-icon.png", 180, 0)):
        w("_tile.svg", tile_svg(WASHI, radius))
        done = png(tmp, size, os.path.join(pub, name)) and done
    os.remove(tmp)
    magick = shutil.which("magick") or shutil.which("convert")
    if done and magick:
        subprocess.run([magick, os.path.join(pub, "favicon-16.png"), os.path.join(pub, "favicon-32.png"),
                        os.path.join(pub, "favicon.ico")], check=True)
    elif not done:
        print("neither rsvg-convert nor ImageMagick found: SVGs written, PNG favicons skipped")
    print("fortran-toolchains identity written to", pub)
    sys.exit(contrast_table())


if __name__ == "__main__":
    main()
