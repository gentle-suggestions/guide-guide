#!/usr/bin/env python3
"""dials.py OUTDIR --palette FILE.palette.json [--css FILE.css] NAME=OUT.vmk[,POSTER] [NAME=OUT.vmk ...]

Builds a page for choosing a palette's colours by eye: VMK's web viewer draws a scene live, and there is a
colour picker for the ground, the ink, the small print and every colour of the palette, and a slider for the
shadow and for the pulp. Turn one and the drawing and the page around it take the colour. Under the dials the
page shows the palette file and the :root block for those values, each with a copy button: paste them into
NAME.palette.json and NAME.css and the palette is saved. Keys of the palette that have no dial (ms) come back
in the file as they were.

  OUTDIR      the folder to write; publish every file in it as one private artifact, or serve it (python3 -m
              http.server) and open index.html
  --palette   the palette the scenes were painted with (board_vmk.py --palette): where the dials start
  --css       that palette's .css, for its --soft (the caption colour); without it, a mix of ink and ground
  NAME=OUT.vmk[,POSTER]
              a scene to draw, under a button called NAME: a bundle board_vmk.py wrote (`scene`, `still` or
              `boil`; its scene.vmk is what the viewer loads). POSTER is the still shown until the viewer is
              live; default OUT.png beside the bundle, which `board_vmk.py still` writes. Paint and view are
              the scene's own.

How it works: the page reads each scene's materials, and a material whose lit colour is one of the palette's
follows that colour's dial (its dark side worked out as board_vmk.py's dark_of() does). So a scene must have
been painted with this palette, and two palette colours with the same value move together under the first.
On each change the page rewrites the scene's text and has the viewer open it again, keeping the view it was
turned to. Nothing is drawn by VMK here: no build is needed, only the built viewer in
../../kinds/board-drawing/viewer/. Needs Pillow (~/.vmk-venv/bin/python has it) to read a poster's size.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIND = os.path.normpath(f"{HERE}/../../kinds/board-drawing")
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
hexof = lambda c: "#%02x%02x%02x" % tuple(c)


def main(argv):
    opt, rest, i = {"palette": "", "css": ""}, [], 0
    while i < len(argv):
        if argv[i].startswith("--") and argv[i][2:] in opt:
            opt[argv[i][2:]] = argv[i + 1]; i += 2
        else:
            rest.append(argv[i]); i += 1
    if len(rest) < 2 or not opt["palette"] or any("=" not in a for a in rest[1:]):
        sys.exit(__doc__)
    out, pal = rest[0], json.load(open(opt["palette"]))
    lit = {k: (v if isinstance(v, str) else v[0]).lower() for k, v in pal["colours"].items()}
    soft = None
    if opt["css"]:
        m = re.search(r"--soft:\s*(#[0-9a-fA-F]{6})", open(opt["css"]).read())
        soft = m and m.group(1).lower()
    if not soft:                                         # captions: the ink, well on its way to the ground
        soft = hexof(round(a + (b - a) * 0.4) for a, b in zip(rgb(pal["ink"]), rgb(pal["ground"])))
    start = {"ground": pal["ground"].lower(), "ink": pal["ink"].lower(), "soft": soft,
             "shadow": pal.get("shadow", 0.16), "pulp": pal.get("pulp", 0), "colours": lit,
             "more": {k: v for k, v in pal.items() if k not in ("name", "ground", "ink", "shadow", "pulp", "colours")}}
    role = {}
    for k, v in lit.items():
        role.setdefault(rgb(v), k)

    os.makedirs(out, exist_ok=True)
    for f in ("vmk-scene.js", "vmk_viewer.js", "vmk_viewer.wasm"):
        shutil.copy(f"{KIND}/viewer/{f}", out)
    for f in ("paper.css", "paper.js", "WiggleGorton-Regular.woff2", "WiggleGorton-Bold.woff2", "open-gorton-LICENSE.txt"):
        shutil.copy(f"{HERE}/{f}", out)
    from PIL import Image
    scenes, said = {}, []
    for n, arg in enumerate(rest[1:]):
        name, where = arg.split("=", 1)
        bundle, _, poster = where.partition(",")
        bundle = bundle.rstrip("/")
        poster = poster or re.sub(r"\.vmk$", "", bundle) + ".png"
        if not os.path.exists(f"{bundle}/scene.vmk"):
            sys.exit(f"dials.py: no {bundle}/scene.vmk; board_vmk.py writes the bundle")
        if not os.path.exists(poster):
            sys.exit(f"dials.py: no poster {poster}; `board_vmk.py still` writes one, or name it after a comma")
        text = open(f"{bundle}/scene.vmk").read()
        m = re.search(r"^materials (\d+)\n(.*?)^camera ", text, re.S | re.M)
        if not m:
            sys.exit(f"dials.py: {bundle}/scene.vmk has no materials block before its camera; VMK's format has changed")
        roles = [None]                                   # material 0 is the page: it follows the ground by itself
        for line in m.group(2).strip().split("\n")[1:]:
            roles.append(role.get(tuple(int(x) for x in line.split()[1:4])))
        key = f"s{n}"
        ext = os.path.splitext(poster)[1]
        open(f"{out}/{key}.vmk.txt", "w").write(text)    # an artifact serves no .vmk; the scene is text
        shutil.copy(poster, f"{out}/{key}{ext}")
        w, h = Image.open(poster).size
        scenes[key] = {"src": f"{key}.vmk.txt", "poster": f"{key}{ext}", "aspect": h / w, "roles": roles, "name": name}
        said.append(f"{name}: {sum(r is not None for r in roles)} of {len(roles) - 1} materials follow a dial")
    pen = json.load(open(f"{KIND}/pen.json"))
    page = open(f"{HERE}/dials.tpl.html").read()
    for a, b in (("/*START*/", json.dumps(start)), ("/*SCENES*/", json.dumps(scenes)), ("/*PEN*/", json.dumps(pen)),
                 ("/*NAME*/", json.dumps(pal.get("name", "palette"))),
                 ("/*ROOT*/", "".join(f"--{k}:{v};" for k, v in [("ground", start["ground"]), ("ink", start["ink"]),
                                                                ("soft", soft)] + list(lit.items())))):
        if a not in page:
            sys.exit(f"dials.py: dials.tpl.html has no {a}")
        page = page.replace(a, b)
    open(f"{out}/index.html", "w").write(page)
    print(f"{out}/index.html  " + "; ".join(said))


if __name__ == "__main__":
    main(sys.argv[1:])
