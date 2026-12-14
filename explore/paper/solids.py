"""solids.py -- a few closed solids and an OBJ writer for VMK's importer: a model of something that is not a
circuit board (a bench, a device, a room) built from boxes, cylinders, rings, balls, prisms and hoses, for
board_vmk.py to paint and VMK to draw. example/bench.py is a worked example.

    from solids import Scene, rounded
    S = Scene("a shelf")
    S.box("shelf.plank", 0, -200, 900, 800, 0, 920)        # name, then two opposite corners
    S.cyl("shelf.jar", (120, -100, 920.5), (120, -100, 1010), 35)
    S.anchor("jar", 120, -100, 960)                        # a point inside a part, to paint it by
    S.write("shelf.obj")                                   # scale=1/20 to draw something big small

A solid is named PART.piece. Solids that touch are one part to board_vmk.py (--join), so leave a small gap
between two things that should be painted apart, and none inside one thing.
Frame: x to the right along the wall, y away from the viewer (the wall is at y = 0, the room at y < 0), z up, mm.
One OBJ group per solid: VMK welds only inside a group. The header carries `# vmk:no-remesh`, so VMK keeps the
facets as they are written. Round things are cut fine enough (22.5 degrees a facet or less) that the pen's 30
degree crease rule leaves their sides unlined.
"""
import math


class Scene:
    def __init__(self, title):
        self.title, self.solids, self.anchors = title, [], {}

    def add(self, name, verts, faces):
        self.solids.append((name, verts, faces))

    # --- solids ------------------------------------------------------------------------------------------------
    def box(self, name, x0, y0, z0, x1, y1, z1):
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(name, v, [t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])
        return (x0, y0, z0, x1, y1, z1)

    def cyl(self, name, p0, p1, r, n=16, r1=None):
        """a cylinder (or a cone frustum, r at p0 and r1 at p1) between two points, capped"""
        r1 = r if r1 is None else r1
        ax = [p1[k] - p0[k] for k in range(3)]
        L = math.sqrt(sum(a * a for a in ax)); ax = [a / L for a in ax]
        ref = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
        u = _unit(_cross(ax, ref)); w = _cross(ax, u)
        v, f = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            d = [math.cos(a) * u[k] + math.sin(a) * w[k] for k in range(3)]
            v.append(tuple(p0[k] + r * d[k] for k in range(3)))
            v.append(tuple(p1[k] + r1 * d[k] for k in range(3)))
        v += [tuple(p0), tuple(p1)]
        c0, c1 = 2 * n, 2 * n + 1
        for i in range(n):
            a0, a1, b0, b1 = 2 * i, 2 * i + 1, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1
            f += [(a0, b0, b1), (a0, b1, a1), (c0, b0, a0), (c1, a1, b1)]
        self.add(name, v, f)

    def ring(self, name, c, r_out, r_in, h, n=24):
        """a hollow cylinder standing on z = c[2] (a roll of tape)"""
        v, f = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            cs, sn = math.cos(a), math.sin(a)
            v += [(c[0] + r_out * cs, c[1] + r_out * sn, c[2]), (c[0] + r_out * cs, c[1] + r_out * sn, c[2] + h),
                  (c[0] + r_in * cs, c[1] + r_in * sn, c[2]), (c[0] + r_in * cs, c[1] + r_in * sn, c[2] + h)]
        for i in range(n):
            a, b = 4 * i, 4 * ((i + 1) % n)
            f += [(a, b, b + 1), (a, b + 1, a + 1),            # outside
                  (a + 2, b + 3, b + 2), (a + 2, a + 3, b + 3),  # inside
                  (a + 1, b + 1, b + 3), (a + 1, b + 3, a + 3),  # top
                  (a, b + 2, b), (a, a + 2, b + 2)]            # bottom
        self.add(name, v, f)

    def sphere(self, name, c, r, n=16, m=8):
        v, f = [(c[0], c[1], c[2] - r)], []
        for j in range(1, m):
            t = math.pi * j / m
            for i in range(n):
                a = 2 * math.pi * i / n
                v.append((c[0] + r * math.sin(t) * math.cos(a), c[1] + r * math.sin(t) * math.sin(a), c[2] - r * math.cos(t)))
        v.append((c[0], c[1], c[2] + r))
        top = len(v) - 1
        row = lambda j, i: 1 + (j - 1) * n + i % n
        for i in range(n):
            f.append((0, row(1, i + 1), row(1, i)))
            f.append((top, row(m - 1, i), row(m - 1, i + 1)))
            for j in range(1, m - 1):
                f += [(row(j, i), row(j, i + 1), row(j + 1, i + 1)), (row(j, i), row(j + 1, i + 1), row(j + 1, i))]
        self.add(name, v, f)

    def prism(self, name, outline, lo, hi, axis="y"):
        """A convex outline (a list of 2D points, counter-clockwise seen from the + end of `axis`) pushed from lo
        to hi along `axis`. For axis y the outline is (x, z); for x it is (y, z); for z it is (x, y)."""
        put = {"y": lambda p, t: (p[0], t, p[1]), "x": lambda p, t: (t, p[0], p[1]), "z": lambda p, t: (p[0], p[1], t)}[axis]
        n = len(outline)
        v = [put(p, lo) for p in outline] + [put(p, hi) for p in outline]
        f = []
        for i in range(n):
            a, b = i, (i + 1) % n
            f += [(a, b, b + n), (a, b + n, a + n)]
        for i in range(1, n - 1):
            f += [(0, i + 1, i), (n, n + i, n + i + 1)]
        if axis == "y":                                   # (x, z) seen from +y is mirrored: flip
            f = [(a, c, b) for a, b, c in f]
        self.add(name, v, f)

    def tube(self, name, pts, r, n=12):
        """a hose: one cylinder a segment and a ball at each bend, each its own solid"""
        for i in range(len(pts) - 1):
            self.cyl(f"{name}.s{i}", pts[i], pts[i + 1], r, n)
            if i:
                self.sphere(f"{name}.j{i}", pts[i], r, n, 6)

    def anchor(self, key, x, y, z):
        self.anchors[key] = (round(x, 1), round(y, 1), round(z, 1))

    # --- writing -----------------------------------------------------------------------------------------------
    def write(self, path, scale=1.0):
        with open(path, "w") as f:
            f.write(f"# {self.title}\n# vmk:no-remesh\n")
            base = 0
            for name, verts, faces in self.solids:
                f.write(f"g {name}\n")
                for x, y, z in verts:
                    f.write("v %.6f %.6f %.6f\n" % (x * scale, y * scale, z * scale))
                for a, b, c in faces:
                    f.write(f"f {base + a + 1} {base + b + 1} {base + c + 1}\n")
                base += len(verts)
        return len(self.solids), base


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _unit(a):
    L = math.sqrt(sum(x * x for x in a))
    return [x / L for x in a]


def rounded(x0, z0, x1, z1, r, n=4):
    """the outline of a rectangle with round corners, counter-clockwise"""
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts
