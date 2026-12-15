#!/usr/bin/env python3
"""Bake Wiggle Gorton: Open Gorton with the Wiggle app's unsteady hand as variable-font axes.

    python3 build_font.py OpenGorton-Regular.otf WiggleGorton-Regular.woff2 --space 330 --kern 0.6
    python3 build_font.py OpenGorton-Bold.otf WiggleGorton-Bold.woff2 --style Bold --normal 50 --field 44 --space 400 --marks 29 --kern 0.6

Open Gorton has capitals, figures and plain punctuation. The signs a guide needs beyond those are
drawn here, in its hand (signs()): micro, degree, ohm, plus-minus, minus, times, four arrows, en
and em dashes, curly quotes, and an ellipsis of three full stops (Open Gorton's own is one dot).
Micro, degree and ohm are cut with the letters' bit; the rest with the punctuation's.

Open Gorton cuts some marks much heavier than its letters: the parentheses with a 148 bit
against 71, and | [ ] { } / \\ ' ! ? $ & < > = between. slim_mark() cuts each of those with the
letters' bit, in both weights; the dots stay. Its colon and semicolon stand 275 high, their
parts less than half a dot apart; lift_dot() raises the upper dot to the x-height, 500.

Open Gorton Bold thickens its letters and figures (a 71 bit becomes 131) and leaves its
punctuation at regular weight. Its A keeps a bar 77 thick; widen_bars() cuts it 131, the legs'
bit, about the same middle line. --marks 29 makes the punctuation bold (bold_mark()), and the
drawn signs with it, so everything in the Bold is bold.

Open Gorton has no kerning, and every glyph has the same side bearing whatever its shape (35
a side in the Regular, 70 in the Bold), so AV, AT, LT, TA and T. stand far apart. --kern writes
a `kern` feature (kerning()): each pair is measured from the outlines and moved part of the way
to its tight fit, 0.6 of it in the built fonts (AV -155, AT -130, T. -129 in the Regular). Two
upright strokes are already at the fit and do not move; figures keep their spacing among
themselves. The three drawings of a glyph kern alike.

A TrueType source with lower case reads too (--subset, --embolden, --family, --copyright).

The page then gets wiggle as plain text: real, selectable, wrapping type, vector sharp, at no
runtime cost. Three axes, WGLA WGLB WGLC, each 0 to 1 and each a different drawing of the same
wobble. "WGLA" 0.11 is a still wiggle at 0.11; stepping the same value across A, B, C is the
boil. The wobble's frequency is baked in: FREQ, as a multiple of the Wiggle app's long wave.
Chris dialled 6.5 on 11 December 2026, on a build that carried five frequencies to choose from.
Every glyph is drawn three times (X, X.w1, X.w2) and `calt` rotates them, so a repeated
letter is never the same drawing twice in a row.

The wobble is the Wiggle app's (lunch-plates/wiggle/wiggle.js): outline points displaced along
their normal by periodic two-octave value noise over arclength. Added here, because a font
letter is small: a slow 2D field that bends the strokes as a whole, and a fixed tilt and hop
per drawing that is the same in all three axes, so a boil wobbles in place.
"""
import argparse, array, math
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.tables.TupleVariation import TupleVariation

AXES = ("WGLA", "WGLB", "WGLC")          # three drawings of the same wobble; stepping them is the boil
FREQ = 6.5                               # the wobble's frequency, as a multiple of the long wave (WAVE)
NOISE = 120027                           # which wobble: the one the dialling build showed at 6.5
ALTS = 3
WAVE = 320          # outline noise wavelength, font units
FIELD_WAVE = 460    # stroke-bending field wavelength
STEP = 10           # longest gap between outline points: about five to a wave
NEAR = 8            # a point this far either side of a corner keeps it a corner


def imul(a, b):
    return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF


def hash32(a, b, c):
    h = (imul(a, 374761393) + imul(b, 668265263) + imul(c, 2246822519)) & 0xFFFFFFFF
    h = imul(h ^ (h >> 13), 1274126177)
    return ((h ^ (h >> 16)) & 0xFFFFFFFF) / 4294967296


def ring(period, s0, s1, s2):
    return [hash32(s0, s1, s2 * 7919 + i) * 2 - 1 for i in range(period)]


def sample_ring(v, t):
    P = len(v)
    x = t * P
    i = math.floor(x)
    f = x - i
    e = f * f * (3 - 2 * f)
    return v[i % P] * (1 - e) + v[(i + 1) % P] * e


def field(x, y, seed, k, wave):
    """Smooth 2D value noise in -1..1."""
    gx, gy = x / wave, y / wave
    ix, iy = math.floor(gx), math.floor(gy)
    fx, fy = gx - ix, gy - iy
    ex, ey = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def v(i, j):
        return hash32(seed, k, (i & 0xFFFF) * 65536 + (j & 0xFFFF)) * 2 - 1
    a = v(ix, iy) * (1 - ex) + v(ix + 1, iy) * ex
    b = v(ix, iy + 1) * (1 - ex) + v(ix + 1, iy + 1) * ex
    return a * (1 - ey) + b * ey


def cubic(p0, p1, p2, p3, t):
    m = 1 - t
    return (m*m*m*p0[0] + 3*m*m*t*p1[0] + 3*m*t*t*p2[0] + t*t*t*p3[0],
            m*m*m*p0[1] + 3*m*m*t*p1[1] + 3*m*t*t*p2[1] + t*t*t*p3[1])


def outline_points(glyph, glyphset):
    """Each contour as a list of points: sparse on straights, dense on curves, a pair at corners."""
    pen = DecomposingRecordingPen(glyphset)
    glyph.draw(pen)
    return ops_points(pen.value)


def widen_bars(glyph, glyphset, letter):
    """A letter's outline as pen operations, with any crossbar cut thinner than the letters' bit
    widened to it about its middle line. Open Gorton Bold cuts the A's bar 77 thick against 131
    for its legs; no other letter or figure of either weight has such a bar. A bar is two
    straight level edges, ink between them and paper beyond each, less than 0.85 of the bit apart.
    Each edge moves out by half what is missing, and the corners at its ends slide with it along
    the straight strokes they join, so the bar meets the legs as before and the legs shorten
    under it."""
    pen = DecomposingRecordingPen(glyphset)
    glyph.draw(pen)
    ops = pen.value
    # each contour: points [[x, y]], and segments (op, indices of its control points and end)
    shapes, pts, segs = [], None, None
    for op, args in ops:
        if op == "moveTo":
            pts, segs = [list(args[0])], []
            shapes.append((pts, segs))
        elif op in ("lineTo", "curveTo"):
            idx = []
            for p in args:
                pts.append(list(p)); idx.append(len(pts) - 1)
            segs.append((op, idx))
        elif op in ("closePath", "endPath"):
            if segs and pts[segs[-1][1][-1]] == pts[0]:     # the last end is the start
                op_, idx = segs[-1]
                pts.pop(idx[-1]); segs[-1] = (op_, idx[:-1] + [0])
            elif segs:
                segs.append(("lineTo", [0]))
        else:
            return ops                  # quadratic or open outlines: left as drawn
    if not shapes or any(len(s[1]) < 3 for s in shapes):
        return ops
    polys = [[tuple(p) for p in c] for c in ops_points(ops)]
    def inside(x, y):
        w = 0
        for c in polys:
            for i in range(len(c)):
                (x0, y0), (x1, y1) = c[i - 1], c[i]
                if (y0 <= y) != (y1 <= y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                    w += 1 if y1 > y0 else -1
        return w != 0
    end = lambda segs, i: segs[i % len(segs)][1][-1]
    level = []                          # (y, x0, x1, shape, segment)
    for si, (pts, segs) in enumerate(shapes):
        for i, (op, idx) in enumerate(segs):
            a, b = pts[end(segs, i - 1)], pts[idx[-1]]
            if op == "lineTo" and abs(a[1] - b[1]) < 0.5 and abs(a[0] - b[0]) > letter / 2:
                level.append((a[1], min(a[0], b[0]), max(a[0], b[0]), si, i))
    def slide(si, i, dy, before):
        """Move the corner at one end of level edge i by dy, along the straight stroke past it."""
        pts, segs = shapes[si]
        n = len(segs)
        j = (i - 1) % n if before else (i + 1) % n          # the corner, or the stroke itself
        k = (j - 1) % n if before else (j + 1) % n          # the stroke past a rounded corner
        if segs[j][0] == "lineTo":
            move = [end(segs, i - 1) if before else end(segs, i)]
            a, b = pts[end(segs, j - 1)], pts[end(segs, j)]
        elif segs[k][0] == "lineTo":
            move = [end(segs, j - 1)] + segs[j][1] if before else [end(segs, i)] + segs[j][1]
            a, b = pts[end(segs, k - 1)], pts[end(segs, k)]
        else:
            return False
        if abs(b[1] - a[1]) < 1:
            return False
        dx = (b[0] - a[0]) / (b[1] - a[1]) * dy
        for m in set(move):
            pts[m][0] += dx; pts[m][1] += dy
        return True
    changed = False
    for lo in level:
        for hi in level:
            gap = hi[0] - lo[0]
            x0, x1 = max(lo[1], hi[1]), min(lo[2], hi[2])
            if not 0 < gap < 0.85 * letter or x1 - x0 < letter / 2:
                continue
            xm = (x0 + x1) / 2
            if not inside(xm, (lo[0] + hi[0]) / 2) or inside(xm, lo[0] - 2) or inside(xm, hi[0] + 2):
                continue
            e = (letter - gap) / 2
            keep = [[p[:] for p in pts] for pts, _ in shapes]
            if all(slide(edge[3], edge[4], dy, side) for edge, dy in ((lo, -e), (hi, e)) for side in (True, False)):
                changed = True
            else:
                for (pts, _), k in zip(shapes, keep):
                    pts[:] = k
    if not changed:
        return ops
    out = []
    for pts, segs in shapes:
        out.append(("moveTo", (tuple(pts[0]),)))
        for op, idx in segs:
            out.append((op, tuple(tuple(pts[m]) for m in idx)))
        out.append(("closePath", ()))
    return out


def poly_points(polys):
    """The same, for outlines given as polygons."""
    ops = []
    for poly in polys:
        ops += [("moveTo", (poly[0],))] + [("lineTo", (q,)) for q in poly[1:]] + [("closePath", ())]
    return ops_points(ops)


def ops_points(ops):
    contours, cur, start, here = [], [], None, None
    def close():
        nonlocal cur
        if cur and here != start:
            line(here, start)
        if len(cur) >= 3:
            contours.append(cur)
        cur = []
    def line(a, b):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.5:
            return
        at = [0.0]
        if L > 3 * NEAR:
            lo, hi = NEAR, L - NEAR
            n = max(1, math.ceil((hi - lo) / STEP))
            at += [lo + (hi - lo) * k / n for k in range(n + 1)]
        for d in at:
            cur.append((a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L))
    def curve(p0, p1, p2, p3):
        chord = [cubic(p0, p1, p2, p3, k / 8) for k in range(9)]
        L = sum(math.hypot(chord[k+1][0] - chord[k][0], chord[k+1][1] - chord[k][1]) for k in range(8))
        if L < 0.5:
            return
        ta = p1 if p1 != p0 else p2
        tb = p2 if p2 != p3 else p1
        a0 = math.atan2(ta[1] - p0[1], ta[0] - p0[0])
        a1 = math.atan2(p3[1] - tb[1], p3[0] - tb[0])
        turn = abs((a1 - a0 + math.pi) % (2 * math.pi) - math.pi)
        n = max(1, math.ceil(L / STEP), math.ceil(turn / (math.pi / 7)))
        for k in range(n):
            cur.append(cubic(p0, p1, p2, p3, k / n))
    for op, args in ops:
        if op == "moveTo":
            close()
            start = here = args[0]
        elif op == "lineTo":
            line(here, args[0]); here = args[0]
        elif op == "curveTo":
            curve(here, *args); here = args[2]
        elif op == "qCurveTo":
            pts = list(args)
            if pts[-1] is None:                 # a TrueType contour with no point on the curve
                offs = pts[:-1]
                mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                close()
                start = here = mid(offs[-1], offs[0])
                segs = [(offs[i], mid(offs[i], offs[(i + 1) % len(offs)])) for i in range(len(offs))]
            elif len(pts) == 1:
                line(here, pts[0]); here = pts[0]; segs = []
            else:
                segs = decomposeQuadraticSegment(pts)
            for q, end in segs:
                curve(here, (here[0] + (q[0] - here[0]) * 2 / 3, here[1] + (q[1] - here[1]) * 2 / 3),
                      (end[0] + (q[0] - end[0]) * 2 / 3, end[1] + (q[1] - end[1]) * 2 / 3), end)
                here = end
        elif op in ("closePath", "endPath"):
            close()
    close()
    return contours


def wobble(contours, gseed, frame, normal_amp, field_amp, scale=1 / FREQ):
    """Displacement of every point for one drawing (gseed) on one axis (frame); scale shortens the waves."""
    nseed = gseed + NOISE
    fwave = FIELD_WAVE * max(scale, 1 / 3)   # the stroke bend stops shortening there; past it only the edge gets finer
    out = []
    # the tilt and hop: per drawing, the same on every axis
    rot = (hash32(gseed, 0, 11) * 2 - 1) * math.radians(2.0)
    hop_x = (hash32(gseed, 0, 12) * 2 - 1) * 8
    hop_y = (hash32(gseed, 0, 13) * 2 - 1) * 14
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for cid, pts in enumerate(contours):
        n = len(pts)
        s, total = [], 0.0
        for i in range(n):
            s.append(total)
            q = pts[(i + 1) % n]
            total += math.hypot(q[0] - pts[i][0], q[1] - pts[i][1])
        P1 = max(3, round(total / (WAVE * scale)))
        v1 = ring(P1, nseed, frame + 1, cid + 1)
        v2 = ring(P1 * 2, nseed + 9187, frame + 1, cid + 1)
        for i in range(n):
            a, b = pts[i - 1], pts[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln, dx / ln
            t = s[i] / total
            d = (sample_ring(v1, t) * 0.72 + sample_ring(v2, t) * 0.28) * normal_amp
            x, y = pts[i]
            fx = field(x, y, nseed, frame * 2 + 1, fwave) * field_amp
            fy = field(x, y, nseed, frame * 2 + 2, fwave) * field_amp
            rx = -(y - cy) * rot + hop_x
            ry = (x - cx) * rot + hop_y
            out.append((nx * d + fx + rx, ny * d + fy + ry))
    return out


def embolden(contours, e):
    """The same letter cut with a bit e wider all round, moved right by e so its left edge stays put."""
    def area(c):
        return sum(c[i - 1][0] * c[i][1] - c[i][0] * c[i - 1][1] for i in range(len(c))) / 2
    side = -1 if area(max(contours, key=lambda c: abs(area(c)))) > 0 else 1   # away from the filled side
    out = []
    for c in contours:
        n, o = len(c), []
        for i in range(n):
            a, b = c[i - 1], c[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1
            o.append((c[i][0] - side * dy / ln * e + e, c[i][1] + side * dx / ln * e))
        out.append(o)
    return out


def thicken(contours, e):
    """embolden(), for a mark with sharp inside corners: the loop each one leaves is cut off at its crossing."""
    def cross(a, b, c, d):
        rx, ry, sx, sy = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
        den = rx * sy - ry * sx
        if abs(den) < 1e-9:
            return None
        t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den
        u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
        return (a[0] + rx * t, a[1] + ry * t) if 0 <= t <= 1 and 0 <= u <= 1 else None
    out = []
    for c in embolden(contours, e):
        again = True
        while again:
            again, n = False, len(c)
            for i in range(n):
                run = 0.0
                for k in range(2, min(n - 2, 40)):
                    j = (i + k) % n
                    run += math.hypot(c[j][0] - c[j - 1][0], c[j][1] - c[j - 1][1])
                    if run > 6 * e:
                        break
                    x = cross(c[i], c[(i + 1) % n], c[j], c[(j + 1) % n])
                    if x:
                        keep = [c[(j + 1 + m) % n] for m in range(n - k)]     # from j+1 round to i
                        c, again = keep + [x], True
                        break
                if again:
                    break
        if len(c) >= 3:
            out.append(c)
    return out


def _box(c):
    return min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)


def bit_of(contours):
    """The width of the stroke a mark is cut with: the median distance through the paper, edge to edge."""
    segs = [(c[i - 1], c[i]) for c in contours for i in range(len(c))]
    pos, neg = [], []
    for c in contours:
        n = len(c)
        for i in range(n):
            a, b, q = c[i - 1], c[(i + 1) % n], c[i]
            dx, dy = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dy) or 1
            ux, uy = -dy / l, dx / l
            best = None
            for p0, p1 in segs:
                if p0 is q or p1 is q:
                    continue
                ex, ey = p1[0] - p0[0], p1[1] - p0[1]
                den = ux * ey - uy * ex
                if abs(den) < 1e-9:
                    continue
                t = ((p0[0] - q[0]) * ey - (p0[1] - q[1]) * ex) / den
                u = ((p0[0] - q[0]) * uy - (p0[1] - q[1]) * ux) / den
                if 0 <= u <= 1 and abs(t) > 0.5 and (best is None or abs(t) < abs(best)):
                    best = t
            if best is not None:
                (pos if best > 0 else neg).append(abs(best))
    med = lambda v: sorted(v)[len(v) // 2] if v else 1e9
    return min(med(pos), med(neg))      # the paper is the nearer side


def slim_mark(contours, adv, letter):
    """A mark cut heavier than the letters, slimmed to the letters' bit. Open Gorton cuts
    ( ) | [ ] { } / \\ ' ! ? $ & < > = with a bit up to twice the letters' (148 against 71 for the
    parentheses). The strokes keep their left edge and their height, the advance narrows by what
    came off, and a dot (the one under ! and ?, the full stop) stays as cut."""
    e = (bit_of(contours) - letter) / 2
    if e < 1:
        return contours, adv
    area = lambda c: sum(c[i - 1][0] * c[i][1] - c[i][0] * c[i - 1][1] for i in range(len(c))) / 2
    ink = 1 if area(max(contours, key=lambda c: abs(area(c)))) > 0 else -1
    def dot(c):         # filled, about round, no bigger than two bits
        x0, y0, x1, y1 = _box(c)
        w, h = x1 - x0, y1 - y0
        return area(c) * ink > 0 and max(w, h) < 2 * (letter + 2 * e) and max(w, h) < 1.3 * min(w, h)
    strokes = [c for c in contours if not dot(c)]
    if not strokes:
        return contours, adv
    y0 = min(_box(c)[1] for c in strokes); y1 = max(_box(c)[3] for c in strokes)
    slim = embolden(strokes, -e)
    v0 = min(_box(c)[1] for c in slim); v1 = max(_box(c)[3] for c in slim)
    k = (y1 - y0) / (v1 - v0)
    slim = iter([[(x, y0 + (y - v0) * k) for x, y in c] for c in slim])
    return [[(x - e, y) for x, y in c] if dot(c) else next(slim) for c in contours], adv - 2 * e


def bold_mark(ch, contours, adv, e, letter):
    """A punctuation mark made bold. Open Gorton cuts its marks with many bits, from 44 (_) to 148
    (parentheses), against 71 for the letters. A mark thinner than the bold letters' bit (letter)
    is thickened up to it, by e each side at most, which is what the letters got; a mark already
    that heavy stays. Dots and wedges take e. Then the room a bold mark needs: the parts of
    " and = keep their gap, ! and ? keep theirs by shortening the upper part, * is cut larger and
    @ with a lighter bit so their insides stay open."""
    if ch == "*":
        x0, y0, x1, y1 = _box([p for c in contours for p in c])
        k, cx = 1.3, (x0 + x1) / 2
        contours = [[(cx + (x - cx) * k + (x1 - x0) * (k - 1) / 2, y1 + (y - y1) * k) for x, y in c] for c in contours]
        return thicken(contours, 0.8 * e), adv + (x1 - x0) * (k - 1) + 1.6 * e
    if ch == "@":
        return thicken(contours, 0.55 * e), adv + 1.1 * e
    if ch not in ".,:;`\u2026":
        e = min(e, max(0.0, (letter - bit_of(contours[:1] if ch == '"' else contours)) / 2))
    if e < 0.5:
        return contours, adv
    out = thicken(contours, e)
    adv += 2 * e
    if ch in '"=!?' and len(out) == 2:
        byx = ch == '"'
        lo, hi = sorted(out, key=lambda c: _box(c)[0 if byx else 1])
        if byx:
            hi = [(x + 2 * e, y) for x, y in hi]
            adv += 2 * e
        elif ch == "=":
            lo, hi = [(x, y - e) for x, y in lo], [(x, y + e) for x, y in hi]
        else:
            _, y0, _, y1 = _box(hi)
            k = (y1 - y0 - 2 * e) / (y1 - y0)
            hi = [(x, y1 + (y - y1) * k) for x, y in hi]
        out = [lo, hi]
    return out, adv


def lift_dot(contours, top):
    """A mark whose top part is a dot standing over the rest, all of it under the x-height (: ;),
    has that dot raised to sit with its top at top. Open Gorton stands these marks 275 high against
    700 capitals, with less than half a dot between the parts, which at text sizes close up into
    one fleck on the line."""
    if len(contours) < 2:
        return contours
    boxes = [_box(c) for c in contours]
    hi = max(range(len(boxes)), key=lambda i: boxes[i][3])
    x0, y0, x1, y1 = boxes[hi]
    w, h = x1 - x0, y1 - y0
    under = all(b[3] < (y0 + y1) / 2 and b[0] < x1 and b[2] > x0 for i, b in enumerate(boxes) if i != hi)
    if y1 >= top or not under or max(w, h) > 1.3 * min(w, h):
        return contours
    return [[(x, y + top - y1) for x, y in c] if i == hi else c for i, c in enumerate(contours)]


# ---- the signs Open Gorton lacks, drawn as strokes of a round bit

def arc_pts(cx, cy, R, a0, a1, step=9.0):
    n = max(2, math.ceil(abs(a1 - a0) * R / step))
    return [(cx + R * math.cos(a0 + (a1 - a0) * k / n), cy + R * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def _unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1
    return dx / l, dy / l


def _left(pts, r):
    """The line moved r to its left, as drawn: outside bends rounded, inside bends left to cross (trace() trims them)."""
    out, n = [], len(pts)
    for i, p in enumerate(pts):
        d1 = _unit(pts[i - 1], p) if i else None
        d2 = _unit(p, pts[i + 1]) if i < n - 1 else None
        if not d1 or not d2:
            d = d1 or d2
            out.append((p[0] - d[1] * r, p[1] + d[0] * r))
            continue
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        n1, n2 = (-d1[1], d1[0]), (-d2[1], d2[0])
        if abs(turn) < 0.3:
            bx, by = n1[0] + n2[0], n1[1] + n2[1]
            k = r / math.cos(turn / 2) / math.hypot(bx, by)
            out.append((p[0] + bx * k, p[1] + by * k))
        elif turn < 0:
            a0 = math.atan2(n1[1], n1[0])
            out += arc_pts(p[0], p[1], r, a0, a0 + turn)
        else:
            out += [(p[0] + n1[0] * r, p[1] + n1[1] * r), (p[0] + n2[0] * r, p[1] + n2[1] * r)]
    return out


def stroke(pts, r):
    """The outline of a round bit of radius r run along an open line: one loop, filled side on the right."""
    def cap(p, q):      # round the end at p, coming from q
        d = _unit(q, p)
        a0 = math.atan2(d[0], -d[1])
        return arc_pts(p[0], p[1], r, a0, a0 - math.pi)[1:-1]
    back = pts[::-1]
    return _left(pts, r) + cap(pts[-1], pts[-2]) + _left(back, r) + cap(pts[0], pts[1])


def trace(polys):
    """The outer edge of loops laid over each other (each with its filled side on the right, and
    free to cross itself): walk an edge, and at every crossing turn onto the edge that leads out."""
    polys = [[q for i, q in enumerate(poly) if math.hypot(q[0] - poly[i - 1][0], q[1] - poly[i - 1][1]) > 1e-6] for poly in polys]
    segs = [(pi, i) for pi, poly in enumerate(polys) for i in range(len(poly))]
    def seg(pi, i):
        poly = polys[pi]
        return poly[i], poly[(i + 1) % len(poly)]
    p0, i0 = min(segs, key=lambda s: (polys[s[0]][s[1]][1], polys[s[0]][s[1]][0]))
    cur, t0, out = (p0, i0), 0.0, [polys[p0][i0]]
    for _ in range(40000):
        a, b = seg(*cur)
        dx, dy = b[0] - a[0], b[1] - a[1]
        best = None
        for other in segs:
            if other == cur:
                continue
            c, e = seg(*other)
            ex, ey = e[0] - c[0], e[1] - c[1]
            den = dx * ey - dy * ex
            if den <= 1e-9:                 # only an edge that leads out of this one's filled side
                continue
            t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / den
            u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / den
            if t0 + 1e-7 < t <= 1 + 1e-9 and -1e-9 <= u < 1 - 1e-9 and (best is None or t < best[0]):
                best = (t, u, other)
        if best:
            t, u, other = best
            out.append((a[0] + dx * t, a[1] + dy * t))
            cur, t0 = other, u
        else:
            cur, t0 = (cur[0], (cur[1] + 1) % len(polys[cur[0]])), 0.0
            if cur == (p0, i0):
                break
            out.append(b)
    else:
        raise RuntimeError("trace did not close")
    return [q for i, q in enumerate(out) if math.hypot(q[0] - out[i - 1][0], q[1] - out[i - 1][1]) > 0.05]


def signs(f, gs, cmap, hmtx, cff, e=0.0):
    """name -> (code points, contours, advance), sized from the source font's own I and plus.
    e is how much each side the marks are thickened (--marks): the plus-minus and arrows take it too."""
    from fontTools.pens.boundsPen import BoundsPen
    def bounds(ch):
        bp = BoundsPen(gs)
        gs[cmap[ord(ch)]].draw(bp)
        return [round(v) for v in bp.bounds]
    i = bounds("I")
    sb, s = i[0], i[2] - i[0]          # the letters' side bearing and bit
    r, x0 = s / 2, i[0] + s / 2
    top, base = i[3] - r, i[1] + r     # where a capital's bit runs, top and bottom
    plus = bounds("+")
    padv = hmtx[cmap[ord("+")]][0]
    t = 73.0 + 2 * e                    # the plus sign's bit, thickened as the marks are
    rm, xm, pad = t / 2, plus[0] + t / 2, padv - plus[2]
    yc = (plus[1] + plus[3]) / 2
    def move(poly, dx, dy=0.0):
        return [(x + dx, y + dy) for x, y in poly]
    out = {}

    # degree: a small ring at cap height
    D = 210.0
    c = (x0 + D / 2, top - D / 2)
    ring_out = arc_pts(c[0], c[1], D / 2 + r, math.pi / 2, math.pi / 2 - 2 * math.pi)[:-1]
    ring_in = arc_pts(c[0], c[1], D / 2 - r, math.pi / 2, math.pi / 2 + 2 * math.pi)[:-1]
    out["degree"] = ([0xB0], [ring_out, ring_in], 2 * sb + s + D)

    # micro: the font's U, small, with its left stem run down below the line
    w, R, mt = 310.0, 155.0, 470.0
    u = [(0, mt)] + arc_pts(R, R, R, math.pi, 2 * math.pi) + [(w, mt)]
    tail = [(0, 260.0), (0, -125.0)]
    out["mu"] = ([0xB5, 0x3BC], [move(trace([stroke(u, r), stroke(tail, r - 0.6)]), x0)], 2 * sb + s + w)

    # ohm: an open bowl, legs running in to two feet on the line
    R = 265.0
    cx, cy = R, top - 22 - R            # round capitals stop 22 short of flat ones
    a = math.radians(60)               # where the bowl stops, from straight down
    end = (cx - R * math.sin(a), cy - R * math.cos(a))
    g = cx - (end[0] + (end[1] - base) / math.tan(a))
    bowl = arc_pts(cx, cy, R, math.radians(270) - a, math.radians(-90) + a)
    om = [(0, base), (cx - g, base)] + bowl + [(cx + g, base), (2 * cx, base)]
    out["Omega"] = ([0x3A9, 0x2126], [move(trace([stroke(om, r)]), x0)], 2 * sb + s + 2 * cx)

    # plus-minus: the font's plus, raised, over a bar
    pc = outline_points(gs[cmap[ord("+")]], gs)
    if cff:
        pc = [list(reversed(q)) for q in pc]
    if e:
        pc = thicken(pc, e)
    bar = stroke([(plus[0] + rm, plus[1] + rm - e), (plus[2] - rm + 2 * e, plus[1] + rm - e)], rm)
    out["plusminus"] = ([0xB1], [move(q, 0, 125 + 1.75 * e) for q in pc] + poly_points([bar]), padv + 2 * e)

    # arrows: a shaft and a head, with the plus sign's bit
    L, hx, hy = 520.0, 180.0 + 0.6 * e, 160.0 + 0.6 * e
    def arrow(pts_shaft, pts_head):
        return trace([stroke(pts_shaft, rm), stroke(pts_head, rm)])
    right = arrow([(0, yc), (L - 0.4 * rm, yc)], [(L - hx, yc + hy), (L, yc), (L - hx, yc - hy)])
    left = [(L - x, y) for x, y in right][::-1]
    lo, hi = rm - e, 610.0 + e
    up = arrow([(hy, lo), (hy, hi - 0.4 * rm)], [(0, hi - hx), (hy, hi), (2 * hy, hi - hx)])
    down = [(x, lo + hi - y) for x, y in up][::-1]
    out["arrowright"] = ([0x2192], [move(right, xm)], xm + L + rm + pad)
    out["arrowleft"] = ([0x2190], [move(left, xm)], xm + L + rm + pad)
    out["arrowup"] = ([0x2191], [move(up, xm)], xm + 2 * hy + rm + pad)
    out["arrowdown"] = ([0x2193], [move(down, xm)], xm + 2 * hy + rm + pad)

    # minus and times: the plus sign's bar, and its two strokes turned
    px0, px1 = plus[0], plus[2] + 2 * e
    out["minus"] = ([0x2212], [stroke([(px0 + rm, yc), (px1 - rm, yc)], rm)], padv + 2 * e)
    k = 0.76 * ((px1 - px0) / 2 - rm)
    cxm = px0 + rm + k
    out["multiply"] = ([0xD7], [trace([stroke([(cxm - k, yc - k), (cxm + k, yc + k)], rm),
                                        stroke([(cxm - k, yc + k), (cxm + k * 0.999, yc - k)], rm)])], cxm + k + rm + pad)

    # dashes: the hyphen's bit, longer
    hy_ = bounds("-")
    hr, hyc, hsb = (hy_[3] - hy_[1]) / 2 + e, (hy_[1] + hy_[3]) / 2, hy_[0]
    for name, cp, w in (("endash", 0x2013, 480.0), ("emdash", 0x2014, 860.0)):
        w += 2 * e
        out[name] = ([cp], [stroke([(hsb + hr, hyc), (hsb + w - hr, hyc)], hr)], 2 * hsb + w)

    # curly quotes: the comma, raised to where the straight quote sits; turned over to open
    def own(ch):
        c = outline_points(gs[cmap[ord(ch)]], gs)
        if cff:
            c = [list(reversed(q)) for q in c]
        return thicken(c, e) if e else c
    com, cadv = own(","), hmtx[cmap[ord(",")]][0] + 2 * e
    cb = _box([p for c in com for p in c])
    lift = bounds("'")[3] + e - cb[3]
    close = [move(c, 0, lift) for c in com]
    mx, my = cb[0] + cb[2], cb[1] + cb[3] + 2 * lift
    opening = [[(mx - x, my - y) for x, y in c] for c in close]
    gap = (cb[2] - cb[0]) + 30
    done = {}
    done["quoteright"] = ([0x2019], close, round(cadv))
    done["quoteleft"] = ([0x2018], opening, round(cadv))
    done["quotedblright"] = ([0x201D], close + [move(c, gap) for c in close], round(cadv + gap))
    done["quotedblleft"] = ([0x201C], opening + [move(c, gap) for c in opening], round(cadv + gap))

    # ellipsis: three full stops
    dot, dadv = own("."), hmtx[cmap[ord(".")]][0] + 2 * e
    done["ellipsis3"] = ([0x2026], [move(c, dadv * n) for n in range(3) for c in dot], round(3 * dadv))

    for name, (cps, contours, adv) in out.items():
        if name != "plusminus":
            contours = poly_points(contours)
        done[name] = (cps, contours, round(adv))
    return done


# --subset keeps these: ASCII, Latin-1, and the punctuation, arrows and signs a guide uses
def side_profiles(contours, adv, y0, n, step):
    """At each level, how far the ink stands in from the glyph's left edge and from its advance;
    None where the level has no ink."""
    left, right = [None] * n, [None] * n
    for c in contours:
        for i in range(len(c)):
            (xa, ya), (xb, yb) = c[i - 1], c[i]
            if ya > yb:
                xa, ya, xb, yb = xb, yb, xa, ya
            for k in range(max(0, math.ceil((ya - y0) / step - 0.5)), min(n - 1, math.floor((yb - y0) / step - 0.5)) + 1):
                x = xa if yb == ya else xa + (xb - xa) * (y0 + (k + 0.5) * step - ya) / (yb - ya)
                if left[k] is None or x < left[k]:
                    left[k] = x
                if right[k] is None or adv - x < right[k]:
                    right[k] = adv - x
    return left, right


def kerning(shapes, gap, strength, limit, skip, step=10):
    """(left name, right name) -> kern, font units, for every pair that stands too far apart.
    Open Gorton has no kerning and gives every glyph the same side bearing, so two upright
    strokes stand `gap` apart and an A beside a V, a T or a Y stands several times that. A
    pair's tight fit is the move that brings its two nearest points `gap` apart, measured
    straight across and on the slant, and never more than `limit`; the pair is moved `strength`
    of the way there. Two glyphs with no ink near the same level are left alone."""
    ys = [q[1] for contours, _ in shapes.values() for c in contours for q in c]
    y0 = min(ys)
    n = int((max(ys) - y0) / step) + 1
    w = int(gap / step)
    need = [math.sqrt(gap * gap - (d * step) ** 2) for d in range(w + 1)]
    prof = {}
    for name, (contours, adv) in shapes.items():
        left, right = side_profiles(contours, adv, y0, n, step)
        reach = [None] * n      # how near a point at this level of the next glyph may come
        for j in range(n):
            for i in range(max(0, j - w), min(n, j + w + 1)):
                if right[i] is not None:
                    v = need[abs(i - j)] - right[i]
                    if reach[j] is None or v > reach[j]:
                        reach[j] = v
        prof[name] = (left, reach)
    pairs = {}
    for a, (_, reach) in prof.items():
        for b, (left, _) in prof.items():
            if (a, b) in skip:
                continue
            tight = max((reach[j] - left[j] for j in range(n) if reach[j] is not None and left[j] is not None), default=None)
            if tight is None or tight >= 0:
                continue
            k = round(strength * max(tight, -limit))
            if k <= -4:
                pairs[a, b] = k
    return pairs


KEEP = set(range(0x20, 0x7F)) | set(range(0xA0, 0x100)) | {ord(c) for c in "\u2013\u2014\u2018\u2019\u201c\u201d\u2022\u2026\u2032\u2033\u2190\u2191\u2192\u2193\u2212\u2248\u2260\u2264\u2265\u221a\u221e\u2126\u03a9\u03bc\u20ac\u2122"}


def make_glyph(contours):
    g = Glyph()
    if not contours:
        g.numberOfContours = 0
        return g
    coords, ends = [], []
    for c in contours:
        coords += c
        ends.append(len(coords) - 1)
    g.numberOfContours = len(contours)
    g.coordinates = GlyphCoordinates(coords)
    g.flags = array.array("B", [0] * len(coords))   # all off-curve: quadratics through the midpoints
    g.endPtsOfContours = ends
    g.program = ttProgram.Program()
    g.program.fromBytecode(b"")
    return g


def build(src, out, style, normal_amp, field_amp, space, family, copyright, bolder, subset, marks=0.0, kern=0.0):
    f = TTFont(src)
    gs = f.getGlyphSet()
    src_order = f.getGlyphOrder()
    cmap = dict(f.getBestCmap())
    hmtx = f["hmtx"].metrics
    cff = "CFF " in f or "CFF2" in f       # PostScript outlines run the other way round
    if subset:
        cmap = {cp: g for cp, g in cmap.items() if cp in KEEP}
    wanted = set(cmap.values()) | {".notdef"}
    drawn3 = {g for cp, g in cmap.items() if 0x21 <= cp <= 0x7E} if subset else wanted   # these get three drawings
    if not subset:
        cmap.pop(0x2026, None)      # Open Gorton's ellipsis is one dot; signs() draws three
    from fontTools.pens.boundsPen import BoundsPen
    bp = BoundsPen(gs)
    gs[cmap[ord("I")]].draw(bp)
    letter = bp.bounds[2] - bp.bounds[0]        # the letters' bit
    xheight = f["OS/2"].sxHeight + bp.bounds[3] - f["OS/2"].sCapHeight   # moved as the capitals' top is
    mark = {g: chr(cp) for cp, g in cmap.items() if cp > 32 and not chr(cp).isalnum()}
    thin = mark if marks else {}        # the marks a Bold left at regular weight

    order, glyphs, metrics, variations = [], {}, {}, {}
    shapes, drawings = {}, {}      # what kerning measures, and each glyph's drawings
    base, alts = [], [[] for _ in range(ALTS - 1)]
    points = 0
    def sources():
        for gi, name in enumerate(src_order):
            if name not in wanted:
                continue
            contours = outline_points(gs[name], gs) if name in mark else ops_points(widen_bars(gs[name], gs, letter))
            if cff:
                contours = [list(reversed(c)) for c in contours]
            adv = space if space and name == cmap.get(32) else hmtx[name][0]   # Open Gorton's space is a whole letter wide
            if bolder and contours:
                contours, adv = embolden(contours, bolder), adv + 2 * bolder
            if name in mark and contours:
                contours, adv = slim_mark(contours, adv, letter)
            if name in thin and contours:
                contours, adv = bold_mark(thin[name], contours, adv, marks, letter)
            if name in mark and contours:
                contours = lift_dot(contours, xheight)
            yield gi, name, contours, adv
        if not subset:      # the signs the source lacks
            for n, (name, (cps, contours, adv)) in enumerate(signs(f, gs, dict(cmap), hmtx, cff, marks).items()):
                if any(cp in cmap for cp in cps) or name in src_order:
                    continue
                for cp in cps:
                    cmap[cp] = name
                wanted.add(name); drawn3.add(name)
                yield len(src_order) + n, name, contours, adv
    for gi, name, contours, adv in sources():
        names = [name] if not contours or name == ".notdef" or name not in drawn3 else [name] + [f"{name}.w{k}" for k in range(1, ALTS)]
        if contours and name != ".notdef":
            shapes[name] = (contours, adv); drawings[name] = names
        if len(names) > 1:
            base.append(name)
            for k in range(1, ALTS):
                alts[k - 1].append(names[k])
        for k, gname in enumerate(names):
            order.append(gname)
            ints = [[(round(x), round(y)) for x, y in c] for c in contours]
            glyphs[gname] = make_glyph(ints)
            flat = [p for c in ints for p in c]
            metrics[gname] = (adv, min((p[0] for p in flat), default=0))
            if not contours:
                continue
            points += len(flat)
            gseed = gi * 16 + k + 1
            tv = []
            for a, tag in enumerate(AXES):
                d = wobble(contours, gseed, a, normal_amp, field_amp)
                deltas = [(round(dx), round(dy)) for dx, dy in d] + [(0, 0)] * 4
                tv.append(TupleVariation({tag: (0.0, 1.0, 1.0)}, deltas))
            variations[gname] = tv
    # .notdef first
    order.sort(key=lambda n: n != ".notdef")

    os2, hhea = f["OS/2"], f["hhea"]
    fb = FontBuilder(unitsPerEm=f["head"].unitsPerEm, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=hhea.ascent, descent=hhea.descent, lineGap=hhea.lineGap)
    fb.setupNameTable({
        "familyName": family, "styleName": style, "copyright": copyright,
    })
    fb.setupOS2(sTypoAscender=os2.sTypoAscender, sTypoDescender=os2.sTypoDescender, sTypoLineGap=os2.sTypoLineGap,
                usWinAscent=os2.usWinAscent, usWinDescent=os2.usWinDescent,
                sCapHeight=getattr(os2, "sCapHeight", 700), sxHeight=getattr(os2, "sxHeight", 500),
                usWeightClass=700 if style == "Bold" else 400)
    fb.setupPost()
    fb.setupFvar([(tag, 0, 0, 1, f"Wiggle {tag[3]}") for tag in AXES], [])
    fb.setupGvar(variations)
    fea = f"@w0 = [{' '.join(base)}];\n"
    for k, names in enumerate(alts, 1):
        fea += f"@w{k} = [{' '.join(names)}];\n"
    fea += "feature calt {\n"
    for k in range(1, ALTS):
        fea += f"  sub @w{k - 1} @w0' by @w{k};\n"
    fea += "} calt;\n"
    pairs = {}
    if kern:
        figures = {cmap[cp] for cp in range(0x30, 0x3A) if cp in cmap}
        ib = shapes[cmap[ord("I")]]
        il, ir = side_profiles(ib[0], ib[1], 0, 1, letter)      # the I's bearings: two uprights stand their sum apart
        pairs = kerning(shapes, il[0] + ir[0], kern, 0.45 * os2.sCapHeight,
                        {(a, b) for a in figures for b in figures})     # figures keep their own spacing among themselves
        klass = {name: f"@K{n}" for n, name in enumerate(drawings)}
        used = {a for a, _ in pairs} | {b for _, b in pairs}
        for name in drawings:
            if name in used:
                fea += f"{klass[name]} = [{' '.join(drawings[name])}];\n"
        fea += "feature kern {\n"
        for (a, b), k in pairs.items():
            fea += f"  pos {klass[a]} {klass[b]} {k};\n"
        fea += "} kern;\n"
    fb.addOpenTypeFeatures(fea)
    fb.font.flavor = "woff2" if out.endswith(".woff2") else None
    fb.save(out)
    print(f"{out}: {len(order)} glyphs, {points} points, {len(pairs)} kerned pairs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--style", default="Regular")
    ap.add_argument("--normal", type=float, default=30, help="outline wobble at axis 1, font units")
    ap.add_argument("--field", type=float, default=40, help="stroke bend at axis 1, font units")
    ap.add_argument("--space", type=int, default=0, help="advance of the space, font units; 0 keeps the source's")
    ap.add_argument("--family", default="Wiggle Gorton")
    ap.add_argument("--copyright", default="Wiggle Gorton is Open Gorton, Copyright (c) 2020 dakotafelder, MIT License, redrawn with a wobble.")
    ap.add_argument("--embolden", type=float, default=0, help="thicken every stroke by this much each side, font units")
    ap.add_argument("--marks", type=float, default=0, help="thicken the punctuation by this much each side: Open Gorton Bold leaves it at regular weight")
    ap.add_argument("--kern", type=float, default=0, help="kerning, 0 to 1: how far a pair that stands too far apart is moved toward its tight fit; 0 writes none")
    ap.add_argument("--subset", action="store_true", help="keep ASCII, Latin-1 and a guide's symbols; three drawings for ASCII only")
    a = ap.parse_args()
    build(a.src, a.out, a.style, a.normal, a.field, a.space, a.family, a.copyright, a.embolden, a.subset, a.marks, a.kern)
