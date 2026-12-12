#!/usr/bin/env python3
"""board_vmk.py NAME OUT --palette FILE [--paint WHAT=COLOUR ...] -- a board drawn by VMK in a document's palette

VMK draws the board itself: its two-colour materials, its shadows, its pen. This gives each part a material made
from one colour of a palette file, so a board in a page wears the page's colours. Run it in a work folder that
holds NAME.obj (kinds/board-drawing/draw.py mesh: z up, mm, one OBJ group per solid). It writes there:

  OUT.png          the still on nothing: the page behind it is clear, a shadow on the page is see-through black
  OUT.stage.json   the camera, for draw.py's Projector and Fig
  OUT.vmk          the scene as a bundle, every part painted
  OUT.parts.json   each part: its number, its colour, its box in mm (the mesh's frame), the solids in it

With --fig DIR it also cuts the still to the drawing plus --pads and writes DIR/OUT.webp and DIR/OUT.fig.html, the
figure for a page: an <svg class="board"> holding the picture, with each --label as data for the page to draw.

A palette file is the document's colours:

  {"ground": "#f8f7f5", "ink": "#1c1b19", "shadow": 0.16,
   "colours": {"white": "#fffefb", "salmon": ["#f3cdbc", "#7a4a3a"]}}

  ground   the page behind the board              ink      the pen's colour
  shadow   how far a shaded face, and the ground under a part, goes toward its dark (VMK's shadow_opacity)
  colours  each one is the lit colour; its dark side is worked out from it, or given as the second of a pair
  pulp     how strongly every painted material wears the paper's flecks and fibres, 0 to 1 (VMK's `mat_pulp`;
           a VMK build without it draws flat colour)

  --paint WHAT=COLOUR   WHAT is `board`, `parts` (every part not named), a part's number, or a point of the
                        mesh x,y,z in mm (a KiCad point x, y is x,-y,z): the part whose box is nearest it.
                        Default: board=sage parts=white, when the palette has them, else its first two.
  --join MM             solids whose boxes come within this of each other are one part (default 0.02)
  --fig DIR             write the figure for a page into DIR (the picture's address in the page is DIR's name)
  --label TEXT=POINT[;POINT...]   a label and the parts it leads to, each a point as for --paint
  --into PAGE           also put the figure into PAGE, between <!--BOARD:OUT--> and <!--/BOARD:OUT-->
  draw.py's own options pass through: --size --width --pads --shown --dist --persp --quat --lift --no-shadow

Needs numpy (~/.vmk-venv/bin/python has it) and what draw.py needs: a VMK build (VMKBUILD).
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(f"{HERE}/../../kinds/board-drawing"))
sys.path.insert(0, HERE)
import draw                                    # noqa: E402  (the kind's script: stage, run_vmk, VMKBUILD)
from board_paper import read_obj, parts        # noqa: E402


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def dark_of(c, depth=0.30, rich=1.5):
    """The shadow side of a paper colour: the same hue, much darker and a little richer, so a face that mixes
    a part of the way toward it reads as that paper in shade and not as grey laid over it."""
    lin = [((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c]
    y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    out = [max(0.0, (y + (v - y) * rich) * depth) for v in lin]
    return tuple(round(255 * (1.055 * v ** (1 / 2.4) - 0.055 if v > 0.0031308 else 12.92 * v)) for v in out)


def main(argv):
    mine = {"palette": "", "join": "0.02", "fig": "", "into": ""}
    paint, labels, rest, i = [], [], [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--paint":
            paint.append(argv[i + 1]); i += 2
        elif a == "--label":
            labels.append(argv[i + 1]); i += 2
        elif a.startswith("--") and a[2:] in mine:
            mine[a[2:]] = argv[i + 1]; i += 2
        else:
            rest.append(a); i += 1
    o, rest = draw.options(rest)
    if len(rest) != 2 or not mine["palette"]:
        sys.exit(__doc__)
    name, out = rest
    pal = json.load(open(mine["palette"]))
    colours = {k: (rgb(v), dark_of(rgb(v))) if isinstance(v, str) else (rgb(v[0]), rgb(v[1]))
               for k, v in pal["colours"].items()}
    names = list(colours)

    V, groups = read_obj(f"{name}.obj")
    board, sets, _ = parts(V, groups, float(mine["join"]))
    box = lambda members: (np.min([V[np.unique(groups[g][1])].min(0) for g in members], 0),
                           np.max([V[np.unique(groups[g][1])].max(0) for g in members], 0))
    boxes = [box(s) for s in sets]
    wear = {"board": "sage" if "sage" in colours else names[0],
            "parts": "white" if "white" in colours else names[min(1, len(names) - 1)]}
    def nearest(point):
        pt = np.array([float(t) for t in point.split(",")])
        return int(np.argmin([float(np.linalg.norm(np.maximum(0, np.maximum(lo - pt, pt - hi)))) for lo, hi in boxes]))
    picked = {}
    for p in paint:
        what, _, col = p.partition("=")
        if col not in colours:
            sys.exit(f"board_vmk.py: the palette has no colour {col}; it has {', '.join(names)}")
        if what in wear:
            wear[what] = col
        elif "," in what:
            picked[nearest(what)] = col
        else:
            picked[int(what) - 1] = col
    of_group = {board: wear["board"]}
    for k, s in enumerate(sets):
        for g in s:
            of_group[g] = picked.get(k, wear["parts"])
    used = [n for n in names if n in of_group.values()]
    if len(used) > 15:
        sys.exit("board_vmk.py: VMK holds 15 materials beside the page")

    st, (W, H) = draw.stage(name, out, o)
    # the stage draw.py wrote is the line drawing's: one material, the page. Give it the palette.
    b = f"{name}.stage.vmk/scene.vmk"
    text = open(b).read()
    line = lambda k, n: "%d %d %d %d 255 %d %d %d 255 104 1" % ((k,) + colours[n][0] + colours[n][1])
    mats = "".join(line(k + 1, n) + "\n" for k, n in enumerate(used))
    g, ink = rgb(pal.get("ground", "#ffffff")), rgb(pal.get("ink", "#141414"))
    for a, c in (("materials 1\n", f"materials {len(used) + 1}\n"),
                 ("0 255 255 255 255 228 227 223 255 104 1\n", "0 255 255 255 255 228 227 223 255 104 1\n" + mats),
                 ("bg 255 255 255 255\n", "bg %d %d %d 255\n" % g),
                 ("ink_color 20 20 20 255\n", "ink_color %d %d %d 255\n" % ink),
                 ("shadow_opacity 0.12\n", f"shadow_opacity {pal.get('shadow', 0.16)}\n"
                  + "".join(f"mat_pulp {k + 1} {pal['pulp']}\n" for k in range(len(used)) if pal.get("pulp")))):
        if a not in text:
            sys.exit(f"board_vmk.py: draw.py's stage has no line {a.strip()!r}; it has changed")
        text = text.replace(a, c)
    open(b, "w").write(text)

    # one OBJ per colour, in the stage's frame (y up, centred, standing on y = 0), each solid still its own group
    F = np.column_stack([V[:, 0] - st["mx"], V[:, 2] - st["y0"], -V[:, 1] - st["mz"]])
    head = [l for l in open(f"{name}.obj").readlines()[:8] if l.startswith("#")]
    cmds = [f"open_vmk {os.path.abspath(name + '.stage.vmk')}"]
    for k, n in enumerate(used):
        path = os.path.abspath(f"{name}.{n}.obj")
        with open(path, "w") as f:
            f.writelines(head)
            at, count = {}, 0
            for gi, (gname, faces) in enumerate(groups):
                if of_group[gi] != n:
                    continue
                f.write(f"g {gname}\n")
                for v in np.unique(faces):
                    if v not in at:
                        count += 1
                        at[v] = count
                        f.write("v %.5f %.5f %.5f\n" % tuple(F[v]))
                for a, b2, c in faces:
                    f.write(f"f {at[a]} {at[b2]} {at[c]}\n")
        cmds += [f"import {path}", f"assign_material {k + 1}"]        # an import leaves its faces selected
    bundle = os.path.abspath(f"{out}.vmk")
    cmds += [f"save_vmk {bundle}", "quit"]
    r = subprocess.run([f"{draw.VMKBUILD}/vmk_repl"], input="\n".join(cmds) + "\n", text=True, capture_output=True)
    open(f"{out}.repl.log", "w").write(r.stdout + r.stderr)
    if r.returncode or not os.path.exists(f"{bundle}/scene.vmk"):
        sys.exit(f"board_vmk.py: vmk_repl exit {r.returncode}; see {out}.repl.log")

    target = os.path.abspath(f"{out}.png")
    if os.path.exists(target):
        os.remove(target)
    env = {"VMK_SIZE": o["size"], "VMK_OPEN": bundle, "VMK_PNG_EXPORT": target + ",transparent"}
    rc = draw.run_vmk("vmk26", env, "wait 260\nquit\n", out)
    if rc or not os.path.exists(target):
        sys.exit(f"board_vmk.py: VMK exit {rc} and no {target}; see {out}.log")
    json.dump({"board": wear["board"],
               "parts": [{"n": k + 1, "colour": picked.get(k, wear["parts"]),
                          "box": [[round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi]],
                          "solids": [groups[g][0] for g in s]} for k, (s, (lo, hi)) in enumerate(zip(sets, boxes))]},
              open(f"{out}.parts.json", "w"), indent=1)
    print(f"{target}  {os.path.getsize(target)} bytes; {len(sets)} parts, {len(used)} colours: {', '.join(used)}")
    if mine["fig"]:
        figure(out, target, st, pal, o, labels, boxes, nearest, mine)


def figure(out, target, st, pal, o, labels, boxes, nearest, mine):
    """Cut the still to the drawing plus the pads, as draw.py's Fig finds it, and write the page's figure."""
    from PIL import Image
    im = Image.open(target).convert("RGBA")
    b = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    pads = [int(v) for v in o["pads"].split(",")]
    box = (b[0] - pads[0], b[1] - pads[1], b[2] + pads[2], b[3] + pads[3])
    cut = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0))
    cut.paste(im, (-box[0], -box[1]))
    name = os.path.basename(out)
    os.makedirs(mine["fig"], exist_ok=True)
    cut.save(f"{mine['fig']}/{name}.webp", quality=95, method=6, exact=False)
    P = draw.Projector(st, *im.size)
    labs = []
    for l in labels:
        text, _, pts = l.partition("=")
        to = []
        for pt in pts.split(";"):
            lo, hi = boxes[nearest(pt)]
            x, y = P(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 0.3 * (hi[2] - lo[2])))
            to.append([round(x - box[0], 1), round(y - box[1], 1)])
        labs.append({"text": text, "to": to})
    w, h = cut.size
    fig = (f"<svg class=\"board\" viewBox=\"0 0 {w} {h}\" data-labels='{json.dumps(labs)}'>"
           f"<image href=\"{os.path.basename(os.path.normpath(mine['fig']))}/{name}.webp\" width=\"{w}\" height=\"{h}\"/></svg>")
    open(f"{mine['fig']}/{name}.fig.html", "w").write(fig + "\n")
    print(f"{mine['fig']}/{name}.webp  {w} x {h}, {os.path.getsize(mine['fig'] + '/' + name + '.webp')} bytes")
    if mine["into"]:
        page = open(mine["into"]).read()
        a, z = f"<!--BOARD:{name}-->", f"<!--/BOARD:{name}-->"
        if a not in page or z not in page:
            sys.exit(f"board_vmk.py: {mine['into']} has no {a} ... {z}")
        open(mine["into"], "w").write(page[:page.index(a) + len(a)] + "\n" + fig + "\n" + page[page.index(z):])


if __name__ == "__main__":
    main(sys.argv[1:])
