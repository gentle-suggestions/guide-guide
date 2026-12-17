#!/usr/bin/env python3
"""draw.py VERB ... — a board's CAD as a VMK line drawing for a page: the mesh, a still, a boiling GIF, a live viewer

  draw.py mesh BOARD.kicad_pcb NAME         NAME.obj: KiCad's STEP, stepclean, VMK's STEP converter (z up, mm).
                                            It stops when a part's model file is not on the machine; --partial
                                            makes the mesh without those parts. Beside it, in the same frame,
                                            the board's layers (layers.py): NAME.silk.obj, the silkscreen, and
                                            NAME.F.Cu.obj and NAME.B.Cu.obj, the outer copper. still, boil and
                                            scene here draw NAME.obj alone; explore/paper/board_vmk.py draws
                                            the layers. --no-layers makes none
  draw.py still NAME OUT [options]          OUT.png: NAME.obj drawn on white paper in the house pen
  draw.py boil NAME OUT [options]           OUT.gif: the same view with the pen boiling, a looping recording
  draw.py scene NAME OUT.vmk [options]      the same drawing saved as a .vmk bundle, for the live viewer
  draw.py tune OUTDIR SCENE.vmk [POSTER]    a page with VMK's web viewer and four sliders on its pen (--site, --name)
  draw.py pen                               the house pen (pen.json)

Options of still, boil and scene:
  --size WxH      half the picture's size in px (default 1100x800): VMK's window in points on the Mac's screen
  --width PX      the width the figure is shown at on the page, in CSS px (default: the page column, 880).
                  The pen is set in px as shown, so this decides how fat it is drawn in the recording
  --pads L,T,R,B  the margin Fig leaves round the drawing, in picture px (default 40,40,40,40)
  --shown S       instead of --width: CSS px per point of the recording, given outright
  --dist D        camera distance, in diagonals of the model (default 0.8)
  --persp         a perspective camera (default orthographic)
  --quat "x y z w"  the camera's turn (default the house three-quarter view)
  --lift MM       raise what the camera looks at
  --no-shadow     no ground shadow
  --frames N      boil: frames in the loop (default 8)

Everything is read from and written to the folder it is run in. NAME.obj is a mesh with z up, in mm, one OBJ
group per part: VMK welds only inside a group, and a mesh with its groups stripped loses its thin walls.
From Python: `from draw import Fig, Projector` cuts a render to its drawing and lays labels over it (README).

Needs: for mesh, KiCad (KICAD_CLI) with the parts library's models (GS_LIB), stepclean (on the PATH or where
setup.sh installs it) and OCP 7.9 and trimesh in ~/.vmk-venv; a VMK build (VMKBUILD, default ~/.cache/vmk26/build); VMK's source (VMK) for
its STEP converter; for tune, a VMK web site folder built with VMK_WEB_EMBED=1 (--site or VMKSITE; default the
built copy in viewer/, whose VERSION says which VMK it is). VMK opens a
window, hidden, and needs the display awake: draw.py wakes it. On Linux VMK draws on a virtual screen (xvfb-run)
and the pictures come out the same size; ../../setup.sh builds VMK there and checks what is missing."""
import json, math, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PEN = json.load(open(f"{HERE}/pen.json"))
HOME = os.path.expanduser("~")
MAC = sys.platform == "darwin"
# VMK's source: on the Mac its Drive folder; elsewhere a clone beside this repo (where a cloud session puts one) or at home
VMK = os.environ.get("VMK") or next(
    (p for p in ([f"{HOME}/Library/CloudStorage/GoogleDrive-declareupdate@gmail.com/My Drive/Lunch/VMK'26"] if MAC else
                 [os.path.normpath(f"{HERE}/../../../{n}") for n in ("vmk-26", "VMK-26")] + [f"{HOME}/VMK-26", f"{HOME}/vmk-26"])
     if os.path.exists(f"{p}/CMakeLists.txt")), f"{HOME}/VMK-26")
VMKBUILD = os.environ.get("VMKBUILD", f"{HOME}/.cache/vmk26/build")
KICAD = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
# A point of VMK's window is two picture px on the Mac's screen and one on a Linux virtual screen. There the
# window is opened twice as large, so the picture is the same size, and what the stage sets in points is doubled.
K = 1 if MAC else 2
HOUSE = os.path.normpath(f"{HERE}/../../house")
QUAT = "-0.236354038 -0.286333203 -0.0731128752 0.925637424"
COLUMN = 880                                # the house page's column, CSS px


def rot(q, v):
    x, y, z, w = q
    ux, uy, uz = v
    tx, ty, tz = 2 * (y * uz - z * uy), 2 * (z * ux - x * uz), 2 * (x * uy - y * ux)
    return (ux + w * tx + y * tz - z * ty, uy + w * ty + z * tx - x * tz, uz + w * tz + x * ty - y * tx)


class Projector:
    """Where a point of the mesh lands in a render: Projector(OUT.stage.json or its dict, W, H) maps a point in
    the mesh's own frame (x, y, z up, mm; a KiCad point is (x, -y, z)) to pixels of the W x H picture."""

    def __init__(self, stage, W, H):
        s = stage if isinstance(stage, dict) else json.load(open(stage))
        self.s, self.W, self.H = s, W, H
        q = tuple(map(float, s["quat"].split()))
        self.back, self.up, self.right = rot(q, (0, 0, 1)), rot(q, (0, 1, 0)), rot(q, (1, 0, 0))
        self.eye = [s["c"][k] + s["dist"] * self.back[k] for k in range(3)]
        self.f = (H / 2) / math.tan(math.radians(22.5))

    def __call__(self, p):
        s = self.s
        v = (p[0] - s["mx"], p[2] - s["y0"], -p[1] - s["mz"])          # z up -> y up, then the stage's shift
        d = [v[k] - self.eye[k] for k in range(3)]
        depth = s["dist"] if str(s["ortho"]) == "1" else -sum(d[k] * self.back[k] for k in range(3))
        return (self.W / 2 + self.f * sum(d[k] * self.right[k] for k in range(3)) / depth,
                self.H / 2 - self.f * sum(d[k] * self.up[k] for k in range(3)) / depth)


class Fig:
    """One figure for a page, cut from a render. Fig(name, "OUT.png", "OUT.stage.json", out_w, art, pads) finds
    the drawing in the render, crops to it plus pads, and scales it to out_w picture px (twice the CSS width it
    is shown at). still() and gif() write the cut pictures into the folder `art`; label() and path() lay text
    and lines over it in an SVG, placed from a pixel of the render or from a point of the mesh; html() is the
    <figure>. `shown` is the scale the page shows the recording at: the --shown its pen should have been drawn
    with (draw.py works the same number out from --width before it records)."""

    def __init__(self, name, src, stage, out_w, art, pads=(40, 40, 40, 40)):
        from PIL import Image, ImageOps
        self.name, self.art = name, art
        os.makedirs(art, exist_ok=True)
        im = Image.open(src).convert("L")
        self.P = Projector(stage, *im.size)
        b = ImageOps.invert(im).point(lambda v: 255 if v > 12 else 0).getbbox()
        self.box = (b[0] - pads[0], b[1] - pads[1], b[2] + pads[2], b[3] + pads[3])
        self.s = out_w / (self.box[2] - self.box[0])
        self.shown = self.s
        print(f"{name}: shown {self.shown:.2f}")
        self.size = (out_w, round((self.box[3] - self.box[1]) * self.s))
        self.W, self.H = self.size[0] / 2, self.size[1] / 2          # the overlay's units: CSS px at full width
        self.svg = []

    def cut(self, im, w=None):
        from PIL import Image
        c = Image.new("L", (self.box[2] - self.box[0], self.box[3] - self.box[1]), 255)
        c.paste(im.convert("L"), (-self.box[0], -self.box[1]))
        size = self.size if w is None else (w, round(self.size[1] * w / self.size[0]))
        return c.resize(size, Image.LANCZOS)

    def still(self, src, out):
        from PIL import Image
        self.cut(Image.open(src)).quantize(24).save(f"{self.art}/{out}", optimize=True)

    def gif(self, src, out, ms=None, w=None):
        """A boil recording cut the same way. w: a narrower copy, e.g. 720 for a phone's column (record that one
        with --width 358, so its pen is right at the size a phone shows it)."""
        from PIL import Image
        g = Image.open(src)
        fr = []
        for i in range(g.n_frames):
            g.seek(i)
            bg = Image.new("RGB", g.size, (255, 255, 255))
            f = g.convert("RGBA"); bg.paste(f, mask=f.split()[3])
            fr.append(self.cut(bg, w).quantize(12))
        fr[0].save(f"{self.art}/{out}", save_all=True, append_images=fr[1:], duration=ms or PEN["ms"], loop=0,
                   optimize=True, disposal=1)

    def at(self, p):                       # a mesh point -> overlay units
        x, y = self.P(p)
        return self.px(x, y)

    def px(self, x, y):                    # a pixel of the source render -> overlay units
        return ((x - self.box[0]) * self.s / 2, (y - self.box[1]) * self.s / 2)

    def label(self, where, lines, anchor=None, align="start", cls=""):
        """Text at a pixel of the render; the first line is the name, the rest grey. anchor: a mesh point
        (x, y, z) or a render pixel (x, y) the leader runs to."""
        x, y = self.px(*where)
        if anchor is not None:
            ax, ay = self.at(anchor) if len(anchor) == 3 else self.px(*anchor)
            bottom = y + 16 * (len(lines) - 1) + 5
            if ay > bottom + 6:
                sx, sy = x, bottom                    # anchor below: leave from under the text's own corner
            elif ay < y - 18:
                sx, sy = x, y - 15
            else:
                sx, sy = (x - 6 if align == "start" else x + 6), y - 4
            self.svg.append(f'<path class="lead" d="M{sx:.1f} {sy:.1f} L{ax:.1f} {ay:.1f}"/>'
                            f'<circle class="dot" cx="{ax:.1f}" cy="{ay:.1f}" r="2.5"/>')
        for i, t in enumerate(lines):
            c = (cls if i == 0 else "g")
            w = ' font-weight="600"' if i == 0 else ""
            self.svg.append(f'<text x="{x:.1f}" y="{y + 16 * i:.1f}" font-size="{13 if i == 0 else 12}" '
                            f'text-anchor="{align}"{w}{" class=" + chr(34) + c + chr(34) if c else ""}>{t}</text>')

    def path(self, pts, cls):
        d = "M" + " L".join("%.1f %.1f" % self.at(p) for p in pts)
        self.svg.append(f'<path class="{cls}" d="{d}"/>')

    def html(self, img, alt, caption, still=None, cls="", phone=None, art="art"):
        """The <figure>. still: the picture a reader who asked for reduced motion gets instead of the GIF.
        phone: the GIF cut for a phone's column, used below 640 px. The page needs figure.css."""
        w, h = self.size
        pic = f'<img class="ink" src="{art}/{img}" width="{w}" height="{h}" alt="{alt}">'
        if still:
            small = f'<source media="(max-width:640px)" srcset="{art}/{phone}">' if phone else ""
            pic = (f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="{art}/{still}">'
                   f'{small}{pic}</picture>')
        over = f'<svg viewBox="0 0 {self.W:.0f} {self.H:.0f}" aria-hidden="true">{"".join(self.svg)}</svg>' if self.svg else ""
        return (f'<figure class="draw {cls}"><div class="scroll"><div class="stack">{pic}{over}</div></div>'
                f'<figcaption>{caption}</figcaption></figure>')


# --- staging and recording ---------------------------------------------------------------------------------------

def options(argv):
    o = {"size": "1100x800", "width": None, "pads": "40,40,40,40", "shown": None, "dist": "0.8", "persp": False,
         "quat": QUAT, "lift": "0", "no-shadow": False, "frames": "8", "site": os.environ.get("VMKSITE", f"{HERE}/viewer"),
         "name": "A board", "partial": False, "no-layers": False}
    rest, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and a[2:] in o:
            if isinstance(o[a[2:]], bool):
                o[a[2:]] = True
            else:
                i += 1
                if i >= len(argv):
                    sys.exit(f"draw.py: {a} needs a value")
                o[a[2:]] = argv[i]
        elif a.startswith("--"):
            sys.exit(f"draw.py: no option {a}; see draw.py --help")
        else:
            rest.append(a)
        i += 1
    return o, rest


def stage(name, out, o):
    """Lay NAME.obj flat (z up -> y up) as NAME.flat.obj, write the paper-and-ink stage NAME.stage.vmk with the
    house pen at this figure's scale, and OUT.stage.json, the camera a Projector reads. Returns that dict."""
    if not os.path.exists(f"{name}.obj"):
        sys.exit(f"draw.py: no {name}.obj here; `draw.py mesh BOARD.kicad_pcb {name}` makes one")
    W, H = (K * int(v) for v in o["size"].split("x"))
    lo, hi, lines, pts = [1e30] * 3, [-1e30] * 3, [], []
    for line in open(f"{name}.obj"):
        if line.startswith("v "):
            x, y, z = map(float, line.split()[1:4])
            pts.append((x, y, z))
            p = (x, z, -y)
            for k in range(3):
                lo[k] = min(lo[k], p[k]); hi[k] = max(hi[k], p[k])
            lines.append(p)
        elif line.startswith("vn "):
            x, y, z = map(float, line.split()[1:4])
            lines.append("vn %.5f %.5f %.5f\n" % (x, z, -y))
        else:
            lines.append(line)
    # centre the model on the origin (x, z) and stand it on y = 0, so wiggle's knob at x = 60 is clear of it
    mx, mz, y0 = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, lo[1]
    with open(f"{name}.flat.obj", "w") as f:
        for l in lines:
            f.write(l if isinstance(l, str) else "v %.5f %.5f %.5f\n" % (l[0] - mx, l[1] - y0, l[2] - mz))
    hi = [hi[0] - mx, hi[1] - y0, hi[2] - mz]; lo = [lo[0] - mx, 0.0, lo[2] - mz]
    c = [(lo[k] + hi[k]) / 2 for k in range(3)]
    c[1] += float(o["lift"])
    dist = float(o["dist"]) * math.sqrt(sum((hi[k] - lo[k]) ** 2 for k in range(3)))
    ortho = "0" if o["persp"] else "1"
    st = {"mx": mx, "y0": y0, "mz": mz, "c": c, "dist": dist, "quat": o["quat"], "ortho": ortho}
    # The pen is the house pen in CSS px as shown. `shown` is how many CSS px one point of the recording becomes
    # on the page: the figure's width over the drawing's own width (the model's outline, as the camera sees it,
    # plus the pads Fig will leave), so a recording the page shrinks is drawn with a pen that much fatter.
    if o["shown"]:
        shown = float(o["shown"]) / K
    else:
        P = Projector(st, W, H)
        xs = [P(p)[0] for p in pts]
        pl, _, pr, _ = (float(v) for v in o["pads"].split(","))
        shown = float(o["width"] or COLUMN) / ((max(xs) - min(xs)) + (pl + pr) * K / 2)
    b = f"{name}.stage.vmk"
    os.makedirs(b, exist_ok=True)
    open(f"{b}/scene.vmk", "w").write(f"""vmk26 5
units mm
watermark 1
verts 0
faces 0
edge_ids 0
materials 1
0 255 255 255 255 228 227 223 255 104 1
camera {c[0]:.3f} {c[1]:.3f} {c[2]:.3f} {dist:.2f} {o["quat"]} {ortho}
shot {c[0]:.3f} {c[1]:.3f} {c[2]:.3f} {dist:.2f} {o["quat"]} {ortho}
style
bg 255 255 255 255
wire_front 20 20 20 255
wire_back 160 160 160 255
select_face 255 255 255 0
hover_face 255 255 255 0
wire_width 3
wire_pivot 0.5
show_faces 1
show_wireframe 0
stroke_aa 1
shadow_enabled {0 if o["no-shadow"] else 1}
shadow_opacity 0.12
shadow_self_angle 0
shadow_pivot 0.5
shadow_noise_amp {0.26 * K:.2f}
shadow_noise_freq {8.1 / K:.2f}
show_ink 1
ink_width {PEN["width"] / shown:.3f}
ink_color 20 20 20 255
ink_crease_angle 30
ink_noise_amp {PEN["amp"] / shown:.3f}
ink_noise_freq {PEN["freq"] * shown:.3f}
step_extrude 25
light_dir 0.5 1 0.75
""")
    json.dump(st, open(f"{out}.stage.json", "w"))
    print(f"{out}: shown {shown * K:.2f} (pen {PEN['width'] / shown:.2f} px, amplitude {PEN['amp'] / shown:.2f} px, "
          f"{PEN['freq'] * shown:.2f} waves per 100 px in the recording)")
    return st, (W, H)


def run_vmk(app, env, script, log):
    binary = f"{VMKBUILD}/{app}.app/Contents/MacOS/{app}" if MAC else f"{VMKBUILD}/{app}"
    if not os.path.exists(binary):
        sys.exit(f"draw.py: no {binary}; set VMKBUILD to a VMK build folder")
    open(f"{log}.in", "w").write(script)
    if MAC:
        subprocess.Popen(["caffeinate", "-u", "-t", "4"])          # VMK draws nothing on a sleeping display
        time.sleep(2)
        cmd = ["caffeinate", "-d", "nice", binary]
    elif os.environ.get("DISPLAY"):
        cmd = [binary]
    else:                                                          # no screen: a virtual one, larger than any window
        cmd = ["xvfb-run", "-a", "-s", "-screen 0 4096x3072x24", binary]
    e = dict(os.environ, VMK_WINDOW="hidden", VMK_SEED="7", VMK_SCRIPT=os.path.abspath(f"{log}.in"), **env)
    with open(f"{log}.log", "w") as lf:
        return subprocess.run(cmd, env=e, stdout=lf, stderr=subprocess.STDOUT).returncode


def record(kind, name, out, o):
    st, (W, H) = stage(name, out, o)
    target = os.path.abspath(f"{out}.{'png' if kind == 'still' else 'gif'}")
    if os.path.exists(target):
        os.remove(target)
    env = {"VMK_SIZE": f"{W}x{H}", "VMK_OPEN": os.path.abspath(f"{name}.stage.vmk"),
           "VMK_IMPORT": os.path.abspath(f"{name}.flat.obj")}
    if kind == "still":
        env["VMK_PNG_EXPORT"] = target + ",quit"               # VMK quits when the file is written; the script's wait
        rc = run_vmk("vmk26", env, "wait 260\nquit\n", out)       # is the longest a build without the word runs
    else:
        # wiggle.app's boil is a knob in the scene, 60 mm out along x: pick it, turn it, let the loop record
        kx, ky = (int(v) for v in Projector(st, W, H)((60.0 + st["mx"], -st["mz"], 1.5 + st["y0"])))
        s = ["wait 40", "key TAB", f"mouse {kx} {ky}", "wait 2", "click", "wait 3", f"mouse {kx + 60} {ky}",
             "key R", "wait 2", "key Z", "wait 2"]
        s += ["mouse %d %d" % (kx + 60 * math.cos(math.radians(a)), ky - 60 * math.sin(math.radians(a)))
              for a in range(20, 340, 20)]
        s += ["click", "wait 900", "quit"]
        env["VMK_GIF_EXPORT"] = f"{target},{int(o['frames'])},quit"
        rc = run_vmk("wiggle", env, "\n".join(s) + "\n", out)
    if rc or not os.path.exists(target):
        sys.exit(f"draw.py: VMK exit {rc} and no {target}; see {out}.log")
    print(f"{target}  {os.path.getsize(target)} bytes")


def mesh(board, name, partial=False, layers=True):
    conv = f"{VMK}/scripts/vmk_stepconv.py"
    py = f"{HOME}/.vmk-venv/bin/python3"
    clean = shutil.which("stepclean") or f"{HOME}/.cache/vmk26/stepclean-venv/bin/stepclean"
    lack = [w for w, there in (("KiCad's kicad-cli (KICAD_CLI)", os.path.exists(KICAD)),
                               ("stepclean", os.path.exists(clean)),
                               (f"VMK's STEP converter {conv} (VMK)", os.path.exists(conv))) if not there]
    if lack:
        sys.exit(f"draw.py mesh: this machine has no {', no '.join(lack)}; setup.sh at the top of this repo says "
                 f"what is missing and installs what it can")
    lib = os.environ.get("GS_LIB", HOME + "/parts/kicad")
    prl = os.path.splitext(board)[0] + ".kicad_prl"      # kicad-cli writes one beside the board; a board is only read
    had = os.path.exists(prl)
    r = subprocess.run([KICAD, "pcb", "export", "step", "--force", "--subst-models", "--no-dnp",
                        "-D", f"GS_LIB={lib}", "-o", f"{name}.step", board], capture_output=True, text=True)
    said = r.stdout + r.stderr
    if not had and os.path.exists(prl):
        os.remove(prl)
    gone = [l.split(" for ", 1)[1].rstrip(". ") for l in said.splitlines() if l.startswith("Could not add 3D model for ")]
    if r.returncode or not os.path.exists(f"{name}.step"):
        sys.exit(f"draw.py mesh: kicad-cli exit {r.returncode}\n{said[-1500:]}")
    if gone:
        print(f"draw.py mesh: {len(gone)} parts have a model named in the board file that is not on this machine "
              f"(GS_LIB is {lib}): {' '.join(gone)}")
        if not partial:
            sys.exit("draw.py mesh: stopped, the drawing would lack them. --partial makes the mesh without them")
    for s in ([clean, "board", f"{name}.step"],
              [py, conv, f"{name}.cleaned.step", f"{name}.obj", "--quality", "fine", "--engine", "ocp"]):
        if subprocess.run(s).returncode:
            sys.exit(f"draw.py: failed: {' '.join(s[:4])} ...")
    groups = sum(1 for l in open(f"{name}.obj") if l.startswith("g "))
    print(f"{name}.obj  {groups} groups" + (f", without {len(gone)} parts" if gone else ""))
    if not groups:
        sys.exit("draw.py: the mesh has no OBJ groups; VMK would weld the parts together and lose thin walls")
    if not layers:
        return
    # the layers: KiCad writes the silkscreen alone and the outer copper alone, and layers.py meshes each
    had = os.path.exists(prl)
    for out, what in ((f"{name}.silk.step", ["--include-silkscreen"]),
                      (f"{name}.cu.step", ["--include-tracks", "--include-pads", "--include-zones"])):
        if os.path.exists(out):
            os.remove(out)
        r = subprocess.run([KICAD, "pcb", "export", "step", "--force", "--no-components", "--no-board-body", *what,
                            "-o", out, board], capture_output=True, text=True)
        if not os.path.exists(out):                  # a board with nothing on the layer may write no file
            print(f"draw.py mesh: KiCad wrote no {out}" + (f" (exit {r.returncode})" if r.returncode else ""))
    if not had and os.path.exists(prl):
        os.remove(prl)
    if subprocess.run([py, f"{HERE}/layers.py", name]).returncode:
        sys.exit(f"draw.py mesh: {name}.obj is made, its layers are not: layers.py failed")


def scene(name, out, o):
    stage(name, out[:-4] if out.endswith(".vmk") else out, o)
    repl = f"{VMKBUILD}/vmk_repl"
    cmds = f"open_vmk {os.path.abspath(name + '.stage.vmk')}\nimport {os.path.abspath(name + '.flat.obj')}\n" \
           f"save_vmk {os.path.abspath(out)}\nquit\n"
    r = subprocess.run([repl], input=cmds, text=True, capture_output=True)
    if r.returncode or not os.path.exists(f"{out}/scene.vmk"):
        sys.exit(f"draw.py: vmk_repl exit {r.returncode}\n{r.stdout[-600:]}{r.stderr[-600:]}")
    print(f"{out}  {os.path.getsize(f'{out}/scene.vmk') / 1e6:.1f} MB")


def tune(outdir, bundle, poster, o):
    """The live tuning page. An artifact serves neither a .data file nor a .vmk one, so the viewer's fonts must
    be inside its .wasm (VMK_WEB_EMBED=1 scripts/build_web.sh) and the scene, which is text, is named as text."""
    site = o["site"]
    if not site or not os.path.exists(f"{site}/vmk_viewer.wasm"):
        sys.exit("draw.py: --site (or VMKSITE) must be a VMK web site folder: build-web/site of a VMK build")
    if os.path.exists(f"{site}/vmk_viewer.data"):
        sys.exit("draw.py: the site has a vmk_viewer.data; build it with VMK_WEB_EMBED=1")
    os.makedirs(outdir, exist_ok=True)
    for f in ("vmk-scene.js", "vmk_viewer.js", "vmk_viewer.wasm"):
        shutil.copy(f"{site}/{f}", f"{outdir}/{f}")
    shutil.copy(f"{bundle}/scene.vmk", f"{outdir}/scene.vmk.txt")
    if poster:
        shutil.copy(poster, f"{outdir}/scene.png")
    page = open(f"{HERE}/tune.tpl.html").read()
    for a, b in (("/*HOUSE*/", open(f"{HOUSE}/house.css").read()), ("/*HOUSEJS*/", open(f"{HOUSE}/house.js").read()),
                 ("/*NOW*/", json.dumps(PEN)), ("<!--NAME-->", o["name"]),
                 ("<!--DATE-->", time.strftime("%-d %B %Y"))):
        page = page.replace(a, b)
    open(f"{outdir}/index.html", "w").write(page)
    print(f"{outdir}/index.html; publish it with vmk-scene.js, vmk_viewer.js, vmk_viewer.wasm, scene.vmk.txt"
          + (", scene.png" if poster else ""))


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__); return
    verb = sys.argv[1]
    o, rest = options(sys.argv[2:])
    need = {"mesh": 2, "still": 2, "boil": 2, "scene": 2, "tune": 2, "pen": 0}
    if verb not in need:
        sys.exit(f"draw.py: no verb {verb}; see draw.py --help")
    if len(rest) < need[verb]:
        sys.exit(f"draw.py {verb}: too few arguments; see draw.py --help")
    if verb == "mesh":
        mesh(*rest[:2], partial=o["partial"], layers=not o["no-layers"])
    elif verb in ("still", "boil"):
        record(verb, rest[0], rest[1], o)
    elif verb == "scene":
        scene(rest[0], rest[1], o)
    elif verb == "tune":
        tune(rest[0], rest[1], rest[2] if len(rest) > 2 else None, o)
    else:
        print(f"stroke {PEN['width']} px, amplitude {PEN['amp']} px, {PEN['freq']} waves per 100 px, "
              f"a redraw every {PEN['ms']} ms; all in CSS px as the drawing is shown ({HERE}/pen.json)")


if __name__ == "__main__":
    main()
