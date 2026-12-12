#!/usr/bin/env python3
"""board_paper.py NAME.obj OUT.stage.json OUT.png OUTDIR -- a VMK board drawing's parts as outlines to cut from paper

Reads what guide-guide's board-drawing kind leaves in a work folder (kinds/board-drawing/draw.py): the mesh a
drawing was made from (NAME.obj, z up, mm, one OBJ group per solid), the camera of one render of it
(OUT.stage.json) and the render (OUT.png). Writes into OUTDIR:

  OUT.pieces.json   the board and every part as outlines in the picture's own pixels, far to near:
                    {"box": [x0, y0, x1, y1], "pieces": [{"id", "kind": "board"|"part", "d", "at": [x, y],
                    "mm": [x, y, z], "size": [w, h]}]}
  OUT-ink.png       the render's lines alone, in ink on nothing, cut to the box
  OUT.fig.html      the figure for a page: an <svg class="board"> with a <path class="paper"> a piece, in
                    order, and the ink as an <image> over them (its href is OUTDIR's name/OUT-ink.png)

A page lays the pieces down in order as <path class="paper"> (paper.js) and the ink over them: each part is a
piece of paper, the nearer ones on top, and VMK's pen is what is drawn on them.

How an outline is found: a part is the solids whose boxes touch; its triangles are put through the camera
(draw.py's Projector) and filled into a mask at --ss times the picture's size; the mask's edge is walked and
straightened. The outline is the whole part as if nothing stood in front of it; the pieces are given far to
near, so laying them down in order hides what is hidden.

  --pads L,T,R,B   margin round the drawing, picture px (default 40,40,40,40)
  --ss N           mask pixels per picture pixel (default 3)
  --join MM        solids whose boxes come within this of each other are one part (default 0.02)
  --into PAGE      also put the figure into PAGE, between <!--BOARD:OUT--> and <!--/BOARD:OUT-->

Needs numpy and Pillow: ~/.vmk-venv/bin/python has both.
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(f"{HERE}/../../kinds/board-drawing"))
INK = (28, 27, 25)


def read_obj(path):
    """vertices (n, 3), and for each group its name and its faces as vertex-index triples"""
    V, groups, cur = [], [], None
    for line in open(path):
        if line.startswith("v "):
            V.append([float(t) for t in line.split()[1:4]])
        elif line.startswith("g "):
            cur = (line.split(None, 1)[1].strip(), [])
            groups.append(cur)
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) for t in line.split()[1:]]
            idx = [i - 1 if i > 0 else len(V) + i for i in idx]
            if cur is None:
                cur = ("all", [])
                groups.append(cur)
            for k in range(1, len(idx) - 1):
                cur[1].append((idx[0], idx[k], idx[k + 1]))
    return np.array(V), [(n, np.array(f, dtype=int)) for n, f in groups if f]


def project(stage, W, H, V):
    """draw.py's Projector, for every vertex at once: picture x, y and depth (larger is further)"""
    from draw import rot
    s = stage
    q = tuple(map(float, s["quat"].split()))
    back, up, right = (np.array(rot(q, v)) for v in ((0, 0, 1), (0, 1, 0), (1, 0, 0)))
    eye = np.array(s["c"]) + s["dist"] * back
    f = (H / 2) / math.tan(math.radians(22.5))
    P = np.stack([V[:, 0] - s["mx"], V[:, 2] - s["y0"], -V[:, 1] - s["mz"]], axis=1) - eye
    depth = -(P @ back)
    div = s["dist"] if str(s["ortho"]) == "1" else depth
    return W / 2 + f * (P @ right) / div, H / 2 - f * (P @ up) / div, depth


def parts(V, groups, join):
    """The board (the solid with the widest footprint) and the rest gathered into parts: solids whose boxes touch."""
    box = [(V[np.unique(f)].min(0), V[np.unique(f)].max(0)) for _, f in groups]
    board = max(range(len(groups)), key=lambda i: (box[i][1][0] - box[i][0][0]) * (box[i][1][1] - box[i][0][1]))
    rest = [i for i in range(len(groups)) if i != board]
    top = box[board][1][2]
    parent = {i: i for i in rest}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a in rest:
        for b in rest:
            if a < b:
                lo, hi = np.maximum(box[a][0], box[b][0]), np.minimum(box[a][1], box[b][1])
                lo[2], hi[2] = max(lo[2], top), max(hi[2], top)        # under the board's top does not count
                if np.all(hi - lo >= -join):
                    parent[find(a)] = find(b)
    sets = {}
    for i in rest:
        sets.setdefault(find(i), []).append(i)
    return board, list(sets.values()), top


def loops_of(mask):
    """The edge of a filled mask as closed loops of corner points, the filled side on the left."""
    m = np.pad(mask, 1)
    nxt = {}
    def add(a, b):
        nxt.setdefault(a, []).append(b)
    ys, xs = np.nonzero(m[1:, :] != m[:-1, :])            # an edge along the top of pixel row y+1
    for y, x in zip(ys.tolist(), xs.tolist()):
        if m[y + 1, x]:
            add((x + 1, y + 1), (x, y + 1))                # filled below: run leftwards
        else:
            add((x, y + 1), (x + 1, y + 1))
    ys, xs = np.nonzero(m[:, 1:] != m[:, :-1])            # an edge along the left of pixel column x+1
    for y, x in zip(ys.tolist(), xs.tolist()):
        if m[y, x + 1]:
            add((x + 1, y), (x + 1, y + 1))                # filled to the right: run downwards
        else:
            add((x + 1, y + 1), (x + 1, y))
    loops = []
    while nxt:
        start = next(iter(nxt))
        loop, cur, came = [start], start, None
        while True:
            outs = nxt[cur]
            if len(outs) == 1 or came is None:
                b = outs.pop(0)
            else:                                          # two ways on at a corner where two pixels touch: turn left
                dx, dy = cur[0] - came[0], cur[1] - came[1]
                b = max(outs, key=lambda o: dx * (o[1] - cur[1]) - dy * (o[0] - cur[0]))
                outs.remove(b)
            if not outs:
                del nxt[cur]
            came, cur = cur, b
            if cur == start:
                break
            loop.append(cur)
        loops.append(np.array(loop, dtype=float) - 1)     # take the padding off
    return loops


def straighten(loop, tol):
    """Douglas-Peucker on a closed loop: the stair steps of the mask go, the corners stay."""
    n = len(loop)
    if n < 4:
        return loop
    a = 0
    b = int(np.argmax(((loop - loop[a]) ** 2).sum(1)))
    def run(pts):
        keep = np.zeros(len(pts), bool)
        keep[0] = keep[-1] = True
        stack = [(0, len(pts) - 1)]
        while stack:
            i, j = stack.pop()
            if j - i < 2:
                continue
            p, q = pts[i], pts[j]
            d = q - p
            L = math.hypot(*d) or 1
            off = np.abs((pts[i + 1:j, 0] - p[0]) * d[1] - (pts[i + 1:j, 1] - p[1]) * d[0]) / L
            k = int(np.argmax(off))
            if off[k] > tol:
                keep[i + 1 + k] = True
                stack += [(i, i + 1 + k), (i + 1 + k, j)]
        return pts[keep]
    first = run(loop[a:b + 1])
    second = run(np.vstack([loop[b:], loop[:1]]))
    return np.vstack([first[:-1], second[:-1]])


def area(loop):
    x, y = loop[:, 0], loop[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def outline(px, py, faces, ss, least):
    """The outline of some triangles in the picture: loops in picture px (holes too), and the box they fill."""
    idx = np.unique(faces)
    x0, y0 = math.floor(px[idx].min()) - 2, math.floor(py[idx].min()) - 2
    w, h = math.ceil(px[idx].max()) + 2 - x0, math.ceil(py[idx].max()) + 2 - y0
    im = Image.new("1", (w * ss, h * ss), 0)
    dr = ImageDraw.Draw(im)
    X, Y = (px - x0) * ss, (py - y0) * ss
    for a, b, c in faces.tolist():
        dr.polygon([(X[a], Y[a]), (X[b], Y[b]), (X[c], Y[c])], fill=1, outline=1)
    out = []
    for lp in loops_of(np.array(im, dtype=bool)):
        lp = straighten(lp, 1.6) / ss + (x0, y0)
        if len(lp) >= 3 and abs(area(lp)) >= least:
            out.append(lp)
    return out


def main(argv):
    o = {"pads": "40,40,40,40", "ss": "3", "join": "0.02", "into": ""}
    rest, i = [], 0
    while i < len(argv):
        if argv[i].startswith("--") and argv[i][2:] in o:
            o[argv[i][2:]] = argv[i + 1]; i += 2
        elif argv[i].startswith("--"):
            sys.exit(__doc__)
        else:
            rest.append(argv[i]); i += 1
    if len(rest) != 4:
        sys.exit(__doc__)
    obj, stage_path, png, outdir = rest
    name = os.path.basename(png)[:-4]
    os.makedirs(outdir, exist_ok=True)
    pads, ss = [int(v) for v in o["pads"].split(",")], int(o["ss"])

    im = Image.open(png)
    W, H = im.size
    grey = im.convert("RGBA")
    white = Image.new("RGBA", grey.size, (255, 255, 255, 255))
    grey = Image.alpha_composite(white, grey).convert("L")
    b = ImageOps.invert(grey).point(lambda v: 255 if v > 12 else 0).getbbox()        # as draw.py's Fig finds it
    box = (b[0] - pads[0], b[1] - pads[1], b[2] + pads[2], b[3] + pads[3])

    # the ink: the render's dark lines, its grey tone and ground shadow left out
    alpha = grey.point(lambda v: max(0, min(255, round((150 - v) * 255 / 110))))
    ink = Image.new("RGBA", grey.size, INK + (0,))
    ink.putalpha(alpha)
    cut = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), INK + (0,))
    cut.paste(ink, (-box[0], -box[1]))
    cut.save(f"{outdir}/{name}-ink.png", optimize=True)

    V, groups = read_obj(obj)
    stage = json.load(open(stage_path))
    px, py, depth = project(stage, W, H, V)
    board, sets, top = parts(V, groups, float(o["join"]))
    # what a part has under the board's top (pins, legs through holes) is drawn as if pressed up onto it:
    # the board is in front of it, and a part's paper should not show through the board
    up = V.copy()
    up[:, 2] = np.maximum(up[:, 2], top)
    ux, uy, _ = project(stage, W, H, up)
    pieces = []
    def piece(kind, members):
        faces = np.vstack([groups[i][1] for i in members])
        idx = np.unique(faces)
        loops = outline(*((px, py) if kind == "board" else (ux, uy)), faces, ss, 6.0 if kind == "part" else 30.0)
        if not loops:
            return
        d = "".join("M" + "L".join(f"{x - box[0]:.1f} {y - box[1]:.1f}" for x, y in lp) + "Z" for lp in loops)
        big = max(loops, key=lambda lp: abs(area(lp)))
        lo, hi = V[idx].min(0), V[idx].max(0)
        pieces.append({"kind": kind, "d": d, "depth": float(depth[idx].mean()),
                       "at": [round(float(big[:, 0].mean()) - box[0], 1), round(float(big[:, 1].mean()) - box[1], 1)],
                       "mm": [round(float(v), 2) for v in (lo + hi) / 2],
                       "size": [round(float(hi[0] - lo[0]), 2), round(float(hi[1] - lo[1]), 2)],
                       "solids": [groups[i][0] for i in members]})
    piece("board", [board])
    for members in sets:
        piece("part", members)
    pieces.sort(key=lambda p: (p["kind"] != "board", -p["depth"]))
    for n, p in enumerate(pieces):
        p["id"] = n
        del p["depth"]
    size = [box[2] - box[0], box[3] - box[1]]
    json.dump({"box": list(box), "size": size, "pieces": pieces}, open(f"{outdir}/{name}.pieces.json", "w"))
    fig = [f'<svg class="board" viewBox="0 0 {size[0]} {size[1]}" data-ink="{os.path.basename(outdir)}/{name}-ink.png">']
    for p in pieces:
        fig.append(f'<path class="paper" data-piece="{p["id"]}" data-kind="{p["kind"]}" d="{p["d"]}" fill-rule="evenodd"/>')
    fig.append(f'<image href="{os.path.basename(outdir)}/{name}-ink.png" width="{size[0]}" height="{size[1]}"/>')
    fig.append("</svg>")
    open(f"{outdir}/{name}.fig.html", "w").write("\n".join(fig) + "\n")
    if o["into"]:
        page = open(o["into"]).read()
        a, b = f"<!--BOARD:{name}-->", f"<!--/BOARD:{name}-->"
        if a not in page or b not in page:
            sys.exit(f"board_paper.py: {o['into']} has no {a} ... {b}")
        page = page[:page.index(a) + len(a)] + "\n" + "\n".join(fig) + "\n" + page[page.index(b):]
        open(o["into"], "w").write(page)
    print(f"{name}: {len(pieces) - 1} parts and the board, {sum(len(p['d']) for p in pieces) // 1024} KB of outline, "
          f"{os.path.getsize(f'{outdir}/{name}-ink.png') // 1024} KB of ink, {box[2] - box[0]} x {box[3] - box[1]} px")


if __name__ == "__main__":
    main(sys.argv[1:])
