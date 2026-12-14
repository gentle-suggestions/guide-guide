#!/usr/bin/env python3
"""board_vmk.py VERB NAME OUT --palette FILE [--paint WHAT=COLOUR ...] -- a board drawn by VMK in a document's palette

VMK draws the board itself: its two-colour materials, its shadows, its pen. This gives each part a material made
from one colour of a palette file, so a board in a page wears the page's colours, and one part or a few can be
picked out while the rest stay plain. Run it in a work folder that holds NAME.obj (kinds/board-drawing/draw.py
mesh: z up, mm, one OBJ group per solid).

  board_vmk.py still NAME OUT ...   OUT.png, the still on nothing: the page behind it is clear, a shadow on the
                                    page is see-through black
  board_vmk.py boil NAME OUT ...    OUT.gif, the same view with the pen boiling, on the palette's ground
  board_vmk.py scene NAME OUT ...   only the painted scene, for VMK's web viewer (<vmk-scene>, see the kind's README)

Every verb writes OUT.vmk (the painted scene as a bundle; OUT.vmk/scene.vmk is the text a viewer loads),
OUT.stage.json (the camera, for draw.py's Projector and Fig) and OUT.parts.json (each part: its number, its
reference designators when --board is given, its colour, its box in mm in the mesh's frame, its solids).

A palette file is the document's colours:

  {"ground": "#f8f7f5", "ink": "#1c1b19", "shadow": 0.16, "pulp": 0.51,
   "colours": {"white": "#fffefb", "salmon": ["#f3cdbc", "#7a4a3a"]}}

  ground   the page behind the board              ink      the pen's colour
  shadow   how far a shaded face, and the ground under a part, goes toward its dark (VMK's shadow_opacity)
  pulp     how strongly every painted material wears the paper's flecks and fibres, 0 to 1 (VMK's `mat_pulp`;
           a VMK build without it draws flat colour)
  ms       optional: how long each drawing of a boil is shown. Without it, pen.json's (480). A palette with
           its own gives its page the same pace: --boil in its .css is three times this
  colours  each one is the lit colour; its dark side is worked out from it, or given as the second of a pair

  --paint WHAT=COLOUR   WHAT is `board`, `parts` (every part not named), or parts joined by +, each one a
                        reference designator (J3; needs --board), a part's number from OUT.parts.json, or a
                        point of the mesh x,y,z in mm (a KiCad point x, y is x,-y,z): the part nearest it.
                        Everything not painted is the palette's `white`, or its first colour.
  --board FILE          the .kicad_pcb the mesh was made from, read only, for reference designators
  --join MM             solids whose boxes come within this of each other are one part (default 0.02)
  --wobble AMP,FREQ     the wobble of a shadow's edge: AMP in mm of the mesh, FREQ in waves per 100 mm (VMK's
                        shadow_noise_amp and shadow_noise_freq). Default: the stage's, which suits a board. A big
                        scene drawn small (furniture, a room) wants it smaller and tighter, 0.12,16: at the
                        stage's size its shadows swing from one drawing to the next and the light seems to move
  --fig DIR             cut the picture to the drawing plus --pads and write the figure for a page: DIR/OUT.webp
                        for a still, DIR/OUT.gif for a boil (redrawn every pen.json ms, or the palette's; on its ground),
                        and DIR/OUT.fig.html (the picture's address in it is DIR's name)
                        The figure's data-frame is "x y W H": where VMK's whole frame sits in the cut picture's
                        px, so a <vmk-scene> of the same view (the `scene` verb, same options) can be laid under it
  --label TEXT=WHAT[;WHAT...]   a label for the figure and the parts it leads to, each as for --paint; TEXT is
                        everything before the first =
  --into PAGE           also put the figure into PAGE, between <!--BOARD:OUT--> and <!--/BOARD:OUT-->
  draw.py's own options pass through: --size --width --pads --shown --dist --persp --quat --lift --no-shadow
  --frames

Needs numpy and Pillow (~/.vmk-venv/bin/python has both) and what draw.py needs: a VMK build (VMKBUILD).
"""
import json, math, os, re, subprocess, sys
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


def gap(pt, lo, hi):
    """how far a point is from a box, 0 inside it; a point of two numbers is measured in plan"""
    n = len(pt)
    return float(np.linalg.norm(np.maximum(0, np.maximum(lo[:n] - pt, pt - hi[:n]))))


def references(path, boxes, reach=2.0):
    """{reference: part} from a .kicad_pcb: a footprint belongs to the part whose box, seen from above, holds
    its origin or comes nearest it within `reach` mm (the smaller part when two hold it). A footprint with no
    3D model (a mounting hole, a fiducial) finds no part and is left out."""
    of = {}
    for block in re.split(r"\n\s*\(footprint ", open(path).read())[1:]:
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", block)
        ref = re.search(r'\(property "Reference" "([^"]+)"', block) or re.search(r'\(fp_text reference "([^"]+)"', block)
        if not at or not ref:
            continue
        pt = np.array([float(at.group(1)), -float(at.group(2))])
        best = min(range(len(boxes)), key=lambda k: (gap(pt, *boxes[k]), float(np.prod(boxes[k][1][:2] - boxes[k][0][:2]))),
                   default=None)
        if best is not None and gap(pt, *boxes[best]) <= reach:
            of[ref.group(1)] = best
    return of


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__); return
    mine = {"palette": "", "join": "0.02", "fig": "", "into": "", "board": "", "wobble": ""}
    paint, labels, rest, i = [], [], [], 0
    while i < len(argv):
        a = argv[i]
        if a in ("--paint", "--label"):
            (paint if a == "--paint" else labels).append(argv[i + 1]); i += 2
        elif a.startswith("--") and a[2:] in mine:
            mine[a[2:]] = argv[i + 1]; i += 2
        else:
            rest.append(a); i += 1
    o, rest = draw.options(rest)
    if len(rest) != 3 or rest[0] not in ("still", "boil", "scene") or not mine["palette"]:
        sys.exit(__doc__)
    verb, name, out = rest
    pal = json.load(open(mine["palette"]))
    mine["ms"] = int(pal.get("ms", draw.PEN["ms"]))
    colours = {k: (rgb(v), dark_of(rgb(v))) if isinstance(v, str) else (rgb(v[0]), rgb(v[1]))
               for k, v in pal["colours"].items()}
    names = list(colours)

    V, groups = read_obj(f"{name}.obj")
    board, sets, _ = parts(V, groups, float(mine["join"]))
    box = lambda members: (np.min([V[np.unique(groups[g][1])].min(0) for g in members], 0),
                           np.max([V[np.unique(groups[g][1])].max(0) for g in members], 0))
    boxes = [box(s) for s in sets]
    refs = references(mine["board"], boxes) if mine["board"] else {}

    def which(what):
        """the parts a WHAT names: numbers, points and reference designators, joined by +"""
        found = []
        for w in what.split("+"):
            if w in refs:
                found.append(refs[w])
            elif "," in w:
                pt = np.array([float(t) for t in w.split(",")])
                found.append(min(range(len(boxes)), key=lambda k: gap(pt, *boxes[k])))
            elif w.isdigit() and 1 <= int(w) <= len(sets):
                found.append(int(w) - 1)
            else:
                known = f"; the board's are {', '.join(sorted(refs))}" if refs else "; give --board to use reference designators"
                sys.exit(f"board_vmk.py: no part {w}{known}")
        return found

    plain = "white" if "white" in colours else names[0]
    wear, picked = {"board": plain, "parts": plain}, {}
    for p in paint:
        what, _, col = p.rpartition("=")
        if col not in colours:
            sys.exit(f"board_vmk.py: the palette has no colour {col}; it has {', '.join(names)}")
        if what in wear:
            wear[what] = col
        else:
            for k in which(what):
                picked[k] = col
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
    if mine["wobble"]:
        for key, v in zip(("shadow_noise_amp", "shadow_noise_freq"), mine["wobble"].split(",")):
            text, n = re.subn(rf"^{key} .*$", f"{key} {float(v)}", text, flags=re.M)
            if n != 1:
                sys.exit(f"board_vmk.py: draw.py's stage has no single {key} line; it has changed")
    open(b, "w").write(text)

    # one OBJ per colour, in the stage's frame (y up, centred, standing on y = 0), each solid still its own group
    F = np.column_stack([V[:, 0] - st["mx"], V[:, 2] - st["y0"], -V[:, 1] - st["mz"]])
    head = [l for l in open(f"{name}.obj").readlines()[:8] if l.startswith("#")]
    cmds = [f"open_vmk {os.path.abspath(name + '.stage.vmk')}"]
    for k, n in enumerate(used):
        path = os.path.abspath(f"{out}.{n}.obj")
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
    named = {}
    for ref, k in refs.items():
        named.setdefault(k, []).append(ref)
    json.dump({"board": wear["board"],
               "parts": [{"n": k + 1, "refs": sorted(named.get(k, [])), "colour": picked.get(k, wear["parts"]),
                          "box": [[round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi]],
                          "solids": [groups[g][0] for g in s]} for k, (s, (lo, hi)) in enumerate(zip(sets, boxes))]},
              open(f"{out}.parts.json", "w"), indent=1)
    said = f"{len(sets)} parts, {len(used)} colours: {', '.join(used)}"
    if verb == "scene":
        print(f"{bundle}  {os.path.getsize(bundle + '/scene.vmk') / 1e6:.1f} MB; {said}")
        return

    target = os.path.abspath(f"{out}.{'png' if verb == 'still' else 'gif'}")
    if os.path.exists(target):
        os.remove(target)
    env = {"VMK_SIZE": f"{W}x{H}", "VMK_OPEN": bundle}
    if verb == "still":
        env["VMK_PNG_EXPORT"] = target + ",transparent"
        rc = draw.run_vmk("vmk26", env, "wait 260\nquit\n", out)
    else:
        # as draw.py boil: wiggle.app's boil is a knob in the scene, 60 mm out along x. Pick it, turn it, record.
        kx, ky = (int(v) for v in draw.Projector(st, W, H)((60.0 + st["mx"], -st["mz"], 1.5 + st["y0"])))
        s = ["wait 40", "key TAB", f"mouse {kx} {ky}", "wait 2", "click", "wait 3", f"mouse {kx + 60} {ky}",
             "key R", "wait 2", "key Z", "wait 2"]
        s += ["mouse %d %d" % (kx + 60 * math.cos(math.radians(a)), ky - 60 * math.sin(math.radians(a)))
              for a in range(20, 340, 20)]
        s += ["click", "wait 900", "quit"]
        env["VMK_GIF_EXPORT"] = f"{target},{int(o['frames'])}"
        rc = draw.run_vmk("wiggle", env, "\n".join(s) + "\n", out)
    if rc or not os.path.exists(target):
        sys.exit(f"board_vmk.py: VMK exit {rc} and no {target}; see {out}.log")
    print(f"{target}  {os.path.getsize(target)} bytes; {said}")
    if mine["fig"]:
        figure(verb, out, target, st, o, labels, boxes, which, mine, g)


def figure(verb, out, target, st, o, labels, boxes, which, mine, ground):
    """Cut the still or the boil to the drawing plus the pads and write the page's figure."""
    from PIL import Image
    name = os.path.basename(out)
    os.makedirs(mine["fig"], exist_ok=True)
    if verb == "still":
        im = Image.open(target).convert("RGBA")
        drawn = np.asarray(im.getchannel("A")) > 8
    else:
        gif, frames = Image.open(target), []
        for i in range(gif.n_frames):
            gif.seek(i)
            frames.append(gif.convert("RGB"))
        im = frames[0]
        drawn = np.abs(np.asarray(im).astype(int) - np.array(ground)).max(2) > 24
    # the drawing's box, from the rows and columns that hold more than a speck
    ys, xs = np.where(drawn.sum(1) >= 3)[0], np.where(drawn.sum(0) >= 3)[0]
    pads = [int(v) for v in o["pads"].split(",")]
    box = (int(xs.min()) - pads[0], int(ys.min()) - pads[1], int(xs.max()) + 1 + pads[2], int(ys.max()) + 1 + pads[3])
    size = (box[2] - box[0], box[3] - box[1])
    if verb == "still":
        cut = Image.new("RGBA", size, (0, 0, 0, 0))
        cut.paste(im, (-box[0], -box[1]))
        pic = f"{name}.webp"
        cut.save(f"{mine['fig']}/{pic}", quality=95, method=6)
    else:
        cuts = []
        for f in frames:
            c = Image.new("RGB", size, ground)
            c.paste(f, (-box[0], -box[1]))
            cuts.append(c.quantize(255, dither=Image.Dither.NONE))
        cut, pic = cuts[0], f"{name}.gif"
        cut.save(f"{mine['fig']}/{pic}", save_all=True, append_images=cuts[1:], duration=mine["ms"], loop=0,
                 optimize=True, disposal=1)
    P = draw.Projector(st, *im.size)
    labs = []
    for l in labels:
        text, _, whats = l.partition("=")
        to = []
        for k in which(whats.replace(";", "+")):
            lo, hi = boxes[k]
            x, y = P(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 0.3 * (hi[2] - lo[2])))
            to.append([round(x - box[0], 1), round(y - box[1], 1)])
        labs.append({"text": text, "to": to})
    w, h = cut.size
    fig = (f"<svg class=\"board\" viewBox=\"0 0 {w} {h}\" data-frame=\"{-box[0]} {-box[1]} {im.size[0]} {im.size[1]}\" "
           f"data-labels='{json.dumps(labs)}'>"
           f"<image href=\"{os.path.basename(os.path.normpath(mine['fig']))}/{pic}\" width=\"{w}\" height=\"{h}\"/></svg>")
    open(f"{mine['fig']}/{name}.fig.html", "w").write(fig + "\n")
    print(f"{mine['fig']}/{pic}  {w} x {h}, {os.path.getsize(mine['fig'] + '/' + pic)} bytes")
    if mine["into"]:
        page = open(mine["into"]).read()
        a, z = f"<!--BOARD:{name}-->", f"<!--/BOARD:{name}-->"
        if a not in page or z not in page:
            sys.exit(f"board_vmk.py: {mine['into']} has no {a} ... {z}")
        open(mine["into"], "w").write(page[:page.index(a) + len(a)] + "\n" + fig + "\n" + page[page.index(z):])


if __name__ == "__main__":
    main(sys.argv[1:])
