#!/usr/bin/env python3
"""layers.py NAME -- a board's silkscreen and outer copper as meshes beside NAME.obj, in its frame (z up, mm)

`draw.py mesh` runs this after it has made NAME.obj; it reads the two STEP files that verb had KiCad write:

  NAME.silk.step   the silkscreen alone: flat faces, a little above the board
  NAME.cu.step     the outer copper alone: tracks, pads and zones as solids, vias and plated holes through the board

and writes, each with one OBJ group per body:

  NAME.silk.obj    the silkscreen, front and back. Each drawn shape is a thin slab standing on the board: its
                   top is where KiCad puts the silk (above the copper and the mask), its foot is just inside
                   the board, so it is closed and VMK shades it and gives it no gap to see under
  NAME.F.Cu.obj    the front copper, with the top half of every via and plated hole
  NAME.B.Cu.obj    the back copper, with the bottom half of each

A layer with nothing on it writes no file, and a file left from an earlier run is removed. The board's top and
bottom are read from NAME.obj: its solid with the widest footprint.

Needs cadquery-ocp (OCP 7.9) and numpy: ~/.vmk-venv/bin/python has both.
"""
import os, sys
import numpy as np

FOOT = 0.01          # mm a silk slab's foot goes into the board
SAG, TURN = 0.02, 0.5    # the tessellation: mm a facet may sag from the true surface, and radians it may turn


def board_faces(path):
    """the top and bottom z of the board in NAME.obj: its group with the widest footprint"""
    V, groups, cur = [], [], None
    for line in open(path):
        if line.startswith("v "):
            V.append([float(t) for t in line.split()[1:4]])
        elif line.startswith("g "):
            cur = set()
            groups.append(cur)
        elif line.startswith("f ") and cur is not None:
            cur.update(int(t.split("/")[0]) - 1 for t in line.split()[1:])
    V = np.array(V)
    boxes = [(V[list(g)].min(0), V[list(g)].max(0)) for g in groups if g]
    lo, hi = max(boxes, key=lambda b: (b[1][0] - b[0][0]) * (b[1][1] - b[0][1]))
    return float(lo[2]), float(hi[2])


def read(path):
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    r = STEPControl_Reader()
    if r.ReadFile(path) != IFSelect_RetDone:
        sys.exit(f"layers.py: cannot read {path}")
    r.TransferRoots()
    return r.OneShape()


def each(shape, kind):
    from OCP.TopExp import TopExp_Explorer
    e = TopExp_Explorer(shape, kind)
    while e.More():
        yield e.Current()
        e.Next()


def zbox(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b, False)
    return b.Get()


def triangles(solid):
    """a solid's facets: vertices welded where two of its faces meet, triangles wound outward"""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    BRepMesh_IncrementalMesh(solid, SAG, False, TURN, True)
    at, V, F = {}, [], []
    for f in each(solid, TopAbs_FACE):
        face = TopoDS.Face_s(f)
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None:
            continue
        t, idx = loc.Transformation(), []
        for i in range(1, tri.NbNodes() + 1):
            p = tri.Node(i).Transformed(t)
            key = (round(p.X(), 5), round(p.Y(), 5), round(p.Z(), 5))
            if key not in at:
                at[key] = len(V)
                V.append(key)
            idx.append(at[key])
        rev = face.Orientation() == TopAbs_REVERSED
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = (idx[k - 1] for k in tri.Triangle(i).Get())
            if a != b and b != c and a != c:
                F.append((a, c, b) if rev else (a, b, c))
    return V, F


def write(path, bodies):
    """bodies: (group name, solid). Writes nothing, and removes an old file, when there is none."""
    if os.path.exists(path):
        os.remove(path)
    n, tris, out = 0, 0, ["# guide-guide layers.py: z up, mm, one group a body\n", "# vmk:no-remesh\n"]
    for name, solid in bodies:
        V, F = triangles(solid)
        if not F:
            continue
        out.append(f"g {name}\n")
        out += ["v %.5f %.5f %.5f\n" % v for v in V]
        out += ["f %d %d %d\n" % (a + 1 + n, b + 1 + n, c + 1 + n) for a, b, c in F]
        n += len(V)
        tris += len(F)
    if tris:
        open(path, "w").writelines(out)
        print(f"{path}  {sum(1 for l in out if l.startswith('g '))} bodies, {tris} triangles")
    return tris


def silk(name, bottom, top):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.gp import gp_Vec
    mid, bodies = (bottom + top) / 2, []
    for k, f in enumerate(each(read(f"{name}.silk.step"), TopAbs_FACE)):
        z = zbox(f)[2]
        front = z > mid
        down = (top - FOOT) - z if front else (bottom + FOOT) - z        # from the silk's own height to its foot
        bodies.append(("%s.%03d" % ("F.SilkS" if front else "B.SilkS", k), BRepPrimAPI_MakePrism(f, gp_Vec(0, 0, down)).Shape()))
    return write(f"{name}.silk.obj", bodies)


def copper(name, bottom, top):
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    shape = read(f"{name}.cu.step")
    x0, y0, z0, x1, y1, z1 = zbox(shape)
    mid = (bottom + top) / 2
    half = {"F.Cu": BRepPrimAPI_MakeBox(gp_Pnt(x0 - 1, y0 - 1, mid), gp_Pnt(x1 + 1, y1 + 1, z1 + 1)).Shape(),
            "B.Cu": BRepPrimAPI_MakeBox(gp_Pnt(x0 - 1, y0 - 1, z0 - 1), gp_Pnt(x1 + 1, y1 + 1, mid)).Shape()}
    of = {"F.Cu": [], "B.Cu": []}
    for k, s in enumerate(each(shape, TopAbs_SOLID)):
        _, _, lo, _, _, hi = zbox(s)
        if lo >= mid:
            of["F.Cu"].append(("F.Cu.%04d" % k, s))
        elif hi <= mid:
            of["B.Cu"].append(("B.Cu.%04d" % k, s))
        else:                                        # a via or a plated hole: each side takes its half
            for layer, box in half.items():
                cut = BRepAlgoAPI_Common(s, box)
                if cut.IsDone() and not cut.Shape().IsNull():
                    of[layer].append(("%s.%04d" % (layer, k), cut.Shape()))
    return [write(f"{name}.{layer}.obj", bodies) for layer, bodies in of.items()]


def main(argv):
    if len(argv) != 1 or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    name = argv[0]
    bottom, top = board_faces(f"{name}.obj")
    if os.path.exists(f"{name}.silk.step"):
        silk(name, bottom, top)
    if os.path.exists(f"{name}.cu.step"):
        copper(name, bottom, top)


if __name__ == "__main__":
    main(sys.argv[1:])
