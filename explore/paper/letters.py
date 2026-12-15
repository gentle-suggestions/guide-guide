#!/usr/bin/env python3
"""Words as outlines, one SVG path a letter, for cutting from paper (class "paper" in paper.js).

    python3 letters.py BodoniModa.ttf "Paper" --axes wght=900,opsz=11 --size 246 --x 26 --y 215
    python3 letters.py BodoniModa.ttf "29 parts & $3.82" --axes wght=900,opsz=6 --size 88 --x 34 --y 375 --colours salmon

Prints one <path> per letter, in the order written, placed along a baseline that starts at
(--x, --y) in the SVG's own units. --colours takes the paper colours to go through, a letter each.
Spacing is the font's advances and its pair kerning; --track adds to each, in thousandths of the
size. --axes sets a variable font's axes. "font.ttc#2" is the third face in a collection.

BodoniModa.ttf is Bodoni Moda (SIL Open Font License, bodoni-moda-OFL.txt), from
github.com/google/fonts, ofl/bodonimoda: weight 400 to 900, optical size 6 to 96. Its display
sizes (opsz 36 and up) have hairlines under a pixel at these sizes, too thin to cut; 6 to 18 hold.
"""
import argparse
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ap = argparse.ArgumentParser()
ap.add_argument("font"); ap.add_argument("text")
ap.add_argument("--axes", default="", help="a variable font's axes, as wght=900,opsz=96")
ap.add_argument("--size", type=float, default=200)
ap.add_argument("--x", type=float, default=0); ap.add_argument("--y", type=float, default=200)
ap.add_argument("--track", type=float, default=0)
ap.add_argument("--colours", default="sky,salmon,butter,sage,kraft")
ap.add_argument("--seed", type=int, default=0, help="the first letter's --seed, counting up; left out, each letter gets its own")
a = ap.parse_args()

path, _, n = a.font.partition("#")
f = TTFont(path, fontNumber=int(n or 0))
if a.axes:
    from fontTools.varLib import instancer
    f = instancer.instantiateVariableFont(f, {k: float(v) for k, v in (kv.split("=") for kv in a.axes.split(","))})
gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"].metrics


def kerns(font):
    """(left glyph, right glyph) -> how much closer or further, from the font's kern feature."""
    if "GPOS" not in font:
        return lambda l, r: 0
    t = font["GPOS"].table
    idx = {i for fr in t.FeatureList.FeatureRecord if fr.FeatureTag == "kern" for i in fr.Feature.LookupListIndex}
    subs = []
    for i in sorted(idx):
        for st in t.LookupList.Lookup[i].SubTable:
            st = getattr(st, "ExtSubTable", st)
            if type(st).__name__ == "PairPos":
                subs.append(st)
    def kern(l, r):
        for st in subs:                       # the first subtable that covers the pair decides, as a shaper does
            cov = st.Coverage.glyphs
            if l not in cov:
                continue
            if st.Format == 1:
                for rec in st.PairSet[cov.index(l)].PairValueRecord:
                    if rec.SecondGlyph == r:
                        return getattr(rec.Value1, "XAdvance", 0) or 0 if rec.Value1 else 0
            else:
                c1 = st.ClassDef1.classDefs.get(l, 0)
                c2 = st.ClassDef2.classDefs.get(r, 0)
                v = st.Class1Record[c1].Class2Record[c2].Value1
                k = getattr(v, "XAdvance", 0) or 0 if v else 0
                if k or c2:
                    return k
        return 0
    return kern


kern = kerns(f)
k = a.size / f["head"].unitsPerEm
cols = a.colours.split(",")
x, i, prev = a.x, 0, None
for ch in a.text:
    name = cmap.get(ord(ch))
    if name is None:
        raise SystemExit(f"the font has no {ch!r}")
    if prev:
        x += kern(prev, name) * k
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    gs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, a.y)))
    d = pen.getCommands()
    if d:
        print(f'<path class="paper" d="{d}" style="fill:var(--{cols[i % len(cols)]}){f";--seed:{a.seed + i}" if a.seed else ""}"/>')
        i += 1
    x += (hmtx[name][0] + a.track) * k
    prev = name
print(f"<!-- ends at x {x:.0f} -->")
