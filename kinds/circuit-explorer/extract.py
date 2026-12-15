#!/usr/bin/env python3
"""Read a design's board, sheet, circuit file and BOM into one dict for the explorer page.

    extract(pcb, sch, circuit, bom) -> dict

Reads only. KiCad files are parsed as text (no pcbnew), so it runs anywhere python3 does.
The circuit file is the house `sch` format (part / net / block lines); the BOM is the house
delivery CSV (references, quantity, mpn, manufacturer, kind, footprint, lcsc, unit_price_usd,
line_total_usd). Either may be None: the page then shows what the board alone knows.
"""
import csv, json, math, re, sys


def parse(s):
    i = 0; n = len(s); stack = [[]]
    while i < n:
        c = s[i]
        if c == '(':
            stack.append([]); i += 1
        elif c == ')':
            x = stack.pop(); stack[-1].append(x); i += 1
        elif c == '"':
            j = i + 1; buf = []
            while s[j] != '"':
                if s[j] == '\\': j += 1
                buf.append(s[j]); j += 1
            stack[-1].append(('s', ''.join(buf))); i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in '()': j += 1
            stack[-1].append(s[i:j]); i = j
    return stack[0][0]


def v(x): return x[1] if isinstance(x, tuple) else x
def kids(n, name): return [c for c in n if isinstance(c, list) and c and c[0] == name]
def kid(n, name):
    k = kids(n, name); return k[0] if k else None
def nums(n): return [float(v(a)) for a in n[1:] if not isinstance(a, list) and re.match(r'^-?[\d.]+$', v(a))]
def r(x): return round(x, 3)
def layer_of(n):
    k = kid(n, 'layer'); return v(k[1]) if k else ''
def netname(n):
    k = kid(n, 'net'); return v(k[-1]).lstrip('/') if k else ''


def rot(x, y, a):
    t = math.radians(a); c, sn = math.cos(t), math.sin(t)
    return x * c + y * sn, -x * sn + y * c


def arc_path(a, m, b):
    ax, ay, bx, by, cx, cy = a[0], a[1], m[0], m[1], b[0], b[1]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    rad = math.hypot(ax - ux, ay - uy)
    sweep = 1 if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else 0
    a0 = math.atan2(ay - uy, ax - ux); a1 = math.atan2(cy - uy, cx - ux)
    da = (a1 - a0) % (2 * math.pi) if sweep else (a0 - a1) % (2 * math.pi)
    return f'M{r(ax)} {r(ay)}A{r(rad)} {r(rad)} 0 {1 if da > math.pi else 0} {sweep} {r(cx)} {r(cy)}', rad * da


def outline(pcb):
    """The board edge as one list of points, from Edge.Cuts. A polygon or a rectangle is taken as drawn;
    loose lines and arcs are chained end to end (an arc becomes start, middle, end: good enough to look at)."""
    for g in kids(pcb, 'gr_poly'):
        if layer_of(g) == 'Edge.Cuts':
            return [[r(p[0]), r(p[1])] for p in (nums(xy) for xy in kids(kid(g, 'pts'), 'xy'))]
    for g in kids(pcb, 'gr_rect'):
        if layer_of(g) == 'Edge.Cuts':
            s, e = nums(kid(g, 'start')), nums(kid(g, 'end'))
            return [[s[0], s[1]], [e[0], s[1]], [e[0], e[1]], [s[0], e[1]]]
    segs = []
    for g in kids(pcb, 'gr_line'):
        if layer_of(g) == 'Edge.Cuts': segs.append([nums(kid(g, 'start')), nums(kid(g, 'end'))])
    for g in kids(pcb, 'gr_arc'):
        if layer_of(g) == 'Edge.Cuts': segs.append([nums(kid(g, 'start')), nums(kid(g, 'mid')), nums(kid(g, 'end'))])
    if not segs: return None
    path = segs.pop(0)
    while segs:
        end = path[-1]
        best = min(range(len(segs)), key=lambda i: min(math.dist(end, segs[i][0]), math.dist(end, segs[i][-1])))
        s = segs.pop(best)
        if math.dist(end, s[-1]) < math.dist(end, s[0]): s = s[::-1]
        path += s[1:]
    return [[r(p[0]), r(p[1])] for p in path]


def read_board(path):
    pcb = parse(open(path).read())
    board = {'parts': {}, 'tracks': [], 'vias': [], 'zones': []}
    for fp in kids(pcb, 'footprint'):
        if kid(fp, 'at'):
            at = nums(kid(fp, 'at')); fx, fy = at[0], at[1]; fr = at[2] if len(at) > 2 else 0
        else:                                          # KiCad 10.99 writes (transform (translate x y) (rotate deg) (scale ..))
            tf = kid(fp, 'transform'); fx, fy = nums(kid(tf, 'translate'))[:2]
            fr = (nums(kid(tf, 'rotate')) or [0])[0] % 360 if kid(tf, 'rotate') else 0
        props = {v(p[1]): v(p[2]) for p in kids(fp, 'property')}
        ref = props.get('Reference', '')
        if not ref: continue
        pads, xs, ys = [], [], []
        for p in kids(fp, 'pad'):
            pa = nums(kid(p, 'at')); pr = pa[2] if len(pa) > 2 else 0
            dx, dy = rot(pa[0], pa[1], fr)
            w, h = nums(kid(p, 'size'))
            if round(pr) % 180 == 90: w, h = h, w
            layers = [v(a) for a in kid(p, 'layers')[1:]]
            x, y = fx + dx, fy + dy
            xs += [x - w / 2, x + w / 2]; ys += [y - h / 2, y + h / 2]
            pads.append({'n': v(p[1]), 'x': r(x), 'y': r(y), 'w': r(w), 'h': r(h), 'net': netname(p),
                         'sh': 'o' if v(p[3]) in ('circle', 'oval') else 'r', 'cu': any('Cu' in l for l in layers),
                         # which side its copper is on: F, B, or * for a pad through the board
                         'sd': '*' if any(l.startswith('*') for l in layers) or {'F.Cu', 'B.Cu'} <= set(layers)
                               else 'B' if 'B.Cu' in layers else 'F'})
        bx, by = [], []                                # the body, from the fab layer
        for kind in ('fp_line', 'fp_rect'):
            for g in kids(fp, kind):
                if layer_of(g) not in ('F.Fab', 'B.Fab'): continue
                for nm in ('start', 'end'):
                    q = nums(kid(g, nm)); dx, dy = rot(q[0], q[1], fr); bx.append(fx + dx); by.append(fy + dy)
        for g in kids(fp, 'fp_poly'):
            if layer_of(g) not in ('F.Fab', 'B.Fab'): continue
            for xy in kids(kid(g, 'pts'), 'xy'):
                q = nums(xy); dx, dy = rot(q[0], q[1], fr); bx.append(fx + dx); by.append(fy + dy)
        if not bx: bx, by = xs, ys
        if not bx: continue
        board['parts'][ref] = {
            'x': r(fx), 'y': r(fy), 'rot': fr, 'side': layer_of(fp),
            'body': [r(min(bx)), r(min(by)), r(max(bx)), r(max(by))],
            'box': [r(min(xs + bx)), r(min(ys + by)), r(max(xs + bx)), r(max(ys + by))],
            'pads': pads, 'fp': v(fp[1]).split(':')[-1], 'lcsc': props.get('LCSC', ''), 'mpn': props.get('MPN', ''),
            'value': props.get('Value', ''),
        }
    for sg in kids(pcb, 'segment'):
        a, b = nums(kid(sg, 'start')), nums(kid(sg, 'end'))
        board['tracks'].append({'l': layer_of(sg), 'net': netname(sg), 'w': nums(kid(sg, 'width'))[0],
                                'd': f'M{r(a[0])} {r(a[1])}L{r(b[0])} {r(b[1])}', 'len': r(math.dist(a, b))})
    for ar in kids(pcb, 'arc'):
        d, ln = arc_path(nums(kid(ar, 'start')), nums(kid(ar, 'mid')), nums(kid(ar, 'end')))
        board['tracks'].append({'l': layer_of(ar), 'net': netname(ar), 'w': nums(kid(ar, 'width'))[0], 'd': d, 'len': r(ln)})
    for vi in kids(pcb, 'via'):
        a = nums(kid(vi, 'at'))
        board['vias'].append({'x': r(a[0]), 'y': r(a[1]), 's': nums(kid(vi, 'size'))[0], 'dr': nums(kid(vi, 'drill'))[0],
                              'net': netname(vi)})
    for z in kids(pcb, 'zone'):
        for fpoly in kids(z, 'filled_polygon'):
            pts = [nums(xy) for xy in kids(kid(fpoly, 'pts'), 'xy')]
            board['zones'].append({'l': layer_of(fpoly), 'net': netname(z),
                                   'd': 'M' + 'L'.join(f'{round(p[0], 2)} {round(p[1], 2)}' for p in pts) + 'Z'})
    # the copper layers that carry anything, top to bottom
    used = {t['l'] for t in board['tracks']} | {z['l'] for z in board['zones']} | {'F.Cu'}
    key = lambda l: 0 if l == 'F.Cu' else 999 if l == 'B.Cu' else int(re.sub(r'\D', '', l) or 500)
    board['layers'] = sorted(used, key=key)
    o = outline(pcb)
    if not o:                                           # no edge drawn: a box round the parts
        bs = [p['box'] for p in board['parts'].values()]
        x0, y0, x1, y1 = min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)
        o = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
    board['outline'] = o
    x0, y0 = min(p[0] for p in o), min(p[1] for p in o); x1, y1 = max(p[0] for p in o), max(p[1] for p in o)
    board['home'] = [r(x0 - 1), r(y0 - 1), r(x1 - x0 + 2), r(y1 - y0 + 2)]
    return board


def read_sheet(path):
    """Where each reference's symbol sits on the sheet, in the sheet's own millimetres."""
    sch = parse(open(path).read())
    symbols = {}
    for sy in kids(sch, 'symbol'):
        if not kid(sy, 'lib_id'): continue
        props = {v(p[1]): v(p[2]) for p in kids(sy, 'property')}
        ref = props.get('Reference', '')
        inst = kid(sy, 'instances')                     # a sub-sheet's symbol carries its real reference here
        if inst:
            for pr in kids(inst, 'project'):
                for pa in kids(pr, 'path'):
                    rf = kid(pa, 'reference')
                    if rf: ref = v(rf[1]); break
                break
        if not ref or ref.startswith('#'): continue
        at = nums(kid(sy, 'at'))
        symbols.setdefault(ref, []).append([r(at[0]), r(at[1])])
    return symbols


def sheet_extent(path):
    """Every point anything on the sheet is drawn from (symbols, wires, labels, text, boxes, sheet blocks),
    as [x0, y0, x1, y1] in sheet millimetres, or None for an empty sheet. Text runs on from its point, so
    the caller adds a margin."""
    sch = parse(open(path).read())
    xs, ys = [], []
    def walk(n):
        for c in n:
            if not isinstance(c, list) or not c: continue
            if c[0] in ('at', 'xy', 'start', 'end', 'mid'):
                q = nums(c)
                if len(q) >= 2: xs.append(q[0]); ys.append(q[1])
            elif c[0] == 'size' and n and n[0] in ('sheet', 'text_box', 'rectangle'):
                q, a = nums(c), nums(kid(n, 'at') or [])
                if len(q) >= 2 and len(a) >= 2: xs.append(a[0] + q[0]); ys.append(a[1] + q[1])
            else:
                walk(c)
    for c in sch:
        if isinstance(c, list) and c and c[0] not in ('lib_symbols', 'paper', 'title_block', 'sheet_instances', 'symbol_instances'):
            walk([c])
    return [min(xs), min(ys), max(xs), max(ys)] if xs else None


def sub_sheets(path):
    """The sheets a schematic file places on itself: [(sheet name, file name)], in the file's order."""
    sch = parse(open(path).read())
    out = []
    for sh in kids(sch, 'sheet'):
        props = {v(p[1]): v(p[2]) for p in kids(sh, 'property')}
        if props.get('Sheetfile'): out.append((props.get('Sheetname', ''), props['Sheetfile']))
    return out


def read_circuit(path):
    parts, nets, blocks, order = {}, {}, {}, []
    for line in open(path):
        line = line.rstrip('\n')
        m = re.match(r'^part (\S+) (\S+)(.*)$', line)
        if m:
            ref, mpn, rest = m.groups()
            note = rest.split('#', 1)[1].strip() if '#' in rest else ''
            # the value is what is left of the line without its words for the tools (label=, kind=, side=, pn=, rating=, dnp)
            val = re.sub(r'\b(label|kind|side|pn|rating)=("[^"]*"|\S+)|\bdnp\b', '', rest.split('#', 1)[0]).strip()
            lab = re.search(r'label=("[^"]*"|\S+)', rest)
            parts[ref] = {'mpn': mpn, 'val': val or (lab.group(1).strip('"') if lab else ''), 'note': note}
            order.append(ref)
        m = re.match(r'^net (\S+) (.*)$', line)
        if m: nets[m.group(1)] = m.group(2).split()
        m = re.match(r'^block (\S+) (.*)$', line)
        if m: blocks[m.group(1)] = m.group(2).split()
    return parts, nets, blocks, order


def read_bom(path):
    bom = []
    for row in csv.DictReader(open(path)):
        if not row.get('mpn'): continue             # a totals row
        bom.append({'refs': row['references'].split(), 'qty': row['quantity'], 'mpn': row['mpn'],
                    'mfr': row.get('manufacturer', ''), 'lcsc': row.get('lcsc', ''),
                    'unit': row.get('unit_price_usd', ''), 'line': row.get('line_total_usd', '')})
    return bom


def extract(pcb, sch=None, circuit=None, bom=None):
    board = read_board(pcb)
    symbols = read_sheet(sch) if sch else {}
    if circuit:
        parts, nets, blocks, order = read_circuit(circuit)
    else:                                               # no circuit file: parts and nets as the board has them
        parts = {k: {'mpn': p['mpn'], 'val': p['value'], 'note': ''} for k, p in board['parts'].items()}
        order = list(parts); blocks = {}; nets = {}
        for k, p in board['parts'].items():
            for d in p['pads']:
                if d['net']: nets.setdefault(d['net'], []).append(f"{k}.{d['n']}")
    return {'board': board, 'symbols': symbols, 'parts': parts, 'order': order, 'nets': nets, 'blocks': blocks,
            'bom': read_bom(bom) if bom else []}


if __name__ == '__main__':
    a = sys.argv[1:] + [None] * 4
    d = extract(a[0], a[1], a[2], a[3]); b = d['board']
    print(len(b['parts']), 'footprints,', len(b['tracks']), 'tracks,', len(b['vias']), 'vias,', len(b['zones']),
          'pour fills, layers', b['layers'], ',', len(d['symbols']), 'sheet symbols,', len(d['nets']), 'nets,',
          len(d['blocks']), 'blocks,', len(d['bom']), 'BOM lines')
