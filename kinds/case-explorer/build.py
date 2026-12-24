#!/usr/bin/env python3
"""Build a case explorer page: an enclosure and what is in it as a 3D model the reader turns, with each element shown,
ghosted or hidden.

    python3 build.py CONTENT.json OUT_DIR

CONTENT.json is the one hand-written file (README.md beside this file lists the keys). The geometry is read fresh from
the case build's own meshes: qfold's work/kernel_job.json names every STL it wrote and the bodies in each.

    OUT_DIR/explorer.html      the page, ready for the Artifact tool
    OUT_DIR/mesh-N.b64.txt     the meshes (base64; the Artifact tool serves no binary type but images and PDFs)
    OUT_DIR/pic-N.png          the pictures named in the content file
    OUT_DIR/preview.html       the same page wrapped for a local look

Nothing in the design folder is written. Needs python3 and numpy."""
import base64, csv, html, json, os, re, shutil, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PART = 9_000_000            # bytes of base64 text in one mesh file (the Artifact tool's limit for a text file is 16 MB)


def text(s):
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(str(s), quote=False))


def section(title, body):
    return f'  <section>\n    <h2>{text(title)}</h2>\n    <div class="col">\n{body}\n    </div>\n  </section>\n'


def stl(path):
    raw = open(path, 'rb').read(); n = struct.unpack_from('<I', raw, 80)[0]
    return np.frombuffer(raw, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)['v'].copy()


def islands(tri, gap):
    """Triangles of one STL split into clumps that stand at least `gap` apart along x or y (boards side by side)."""
    c = tri.mean(axis=1); label = np.zeros(len(tri), int); k = 1
    for ax in (1, 0):
        new = np.zeros(len(tri), int)
        for l in np.unique(label):
            idx = np.where(label == l)[0]; lo = tri[idx][:, :, ax].min(axis=1); hi = tri[idx][:, :, ax].max(axis=1)
            order = np.argsort(lo); reach = -1e9; cur = -1 + k
            for i in order:
                if lo[i] > reach + gap: cur += 1
                new[idx[i]] = cur; reach = max(reach, hi[i])
            k = cur + 1
        label = new
    return [np.where(label == l)[0] for l in np.unique(label)]


BANNED = re.compile(r"\bnothing\s+(is|has been|was)\s+(built|made|measured|ordered|tested|quoted)\b|\bnot\s+(yet\s+)?built\b", re.I)

def check_words(C):
    """Chris, 24 December 2026: a guide never says "nothing is built". See house/README.md."""
    hits = []
    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items(): walk(v, path + "." + str(k))
        elif isinstance(x, list):
            for i, v in enumerate(x): walk(v, path + "[" + str(i) + "]")
        elif isinstance(x, str) and BANNED.search(x):
            hits.append(path.lstrip(".") + ": " + x[:90])
    walk(C, "")
    if hits:
        sys.exit("content says what the reader already knows (house/README.md, 'Do not say nothing is built'):\n  "
                 + "\n  ".join(hits) + "\nSay where the work stands and what it needs next.")


def main():
    cpath, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    C = json.load(open(cpath)); check_words(C); design = os.path.expanduser(C['design'])
    if not os.path.isabs(design): design = os.path.join(os.path.dirname(cpath), design)
    src = lambda p: os.path.join(design, p)
    os.makedirs(out, exist_ok=True)
    job = json.load(open(src(C['sources']['job'])))
    E = C['elements']; tris = [[] for _ in E]; warn = []

    def which(name):                                   # the element whose longest `match` prefix begins the body's name
        best = max(((len(m), -i) for i, e in enumerate(E) for m in e['match'] if name.startswith(m)), default=None)
        return -best[1] if best else None

    unused = set()
    for g in job['outputs']['stl']:
        p = g['path'] if os.path.exists(g['path']) else src(os.path.join(os.path.dirname(C['sources']['job']), '..', 'stl', os.path.basename(g['path'])))
        owners = sorted({which(n) for n in g['geom']} - {None})
        unused |= {n.split('/')[0].split('_standoff')[0] for n in g['geom'] if which(n) is None}
        if not owners: continue
        t = stl(p)
        if len(owners) == 1: tris[owners[0]].append(t); continue
        parts = islands(t, C.get('island_gap', 2.0))              # one STL, several elements: split it where it stands apart
        for idx in parts:
            c = t[idx].reshape(-1, 3).mean(axis=0)
            near = [(np.linalg.norm(c[:len(E[o]['near'])] - np.array(E[o]['near'])), o) for o in owners if E[o].get('near')]
            if not near: warn.append(f"{os.path.basename(p)} holds {[E[o]['name'] for o in owners]}: give each a `near` point"); break
            tris[min(near)[1]].append(t[idx])
    if unused: print('note: bodies no element takes (left off the page):', ' '.join(sorted(unused)))
    for w in warn: print('WARNING:', w)

    allv = np.concatenate([np.concatenate(t).reshape(-1, 3) for t in tris if t]); lo = allv.min(axis=0); span = float((allv.max(axis=0) - lo).max())
    weld = C.get('weld', 0.05); blob = b''; man = []
    for e, t in zip(E, tris):
        if not t: print('WARNING: nothing found for element', e['name']); continue
        v = np.concatenate(t).reshape(-1, 3)
        w = e.get('weld', weld)
        uniq, idx = np.unique(np.round(v / w).astype(np.int64), axis=0, return_inverse=True)
        idx = idx.reshape(-1, 3); idx = idx[(idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])]
        q = np.round((uniq * w - lo) / span * 65535).clip(0, 65535).astype('<u2')
        pv = q.tobytes(); pv += b'\0' * (-len(pv) % 4); pi = idx.astype('<u4').tobytes()
        b = v.reshape(-1, 3)
        man.append({'name': e['name'], 'note': e.get('note', ''), 'color': e['color'], 'state': e.get('state', 'show'), 'metal': e.get('metal', 0.1),
                    'v': [len(blob), len(q)], 'i': [len(blob) + len(pv), int(idx.size)], 'box': [b.min(axis=0).round(1).tolist(), b.max(axis=0).round(1).tolist()]})
        blob += pv + pi
        print(f"  {e['name']}: {len(v) // 3} triangles in, {len(idx)} out, {len(q)} points")
    b64 = base64.b64encode(blob).decode(); files = []
    for old in os.listdir(out):
        if re.match(r'mesh-\d+\.b64\.txt$', old): os.remove(os.path.join(out, old))
    for k in range(0, len(b64), PART):
        fn = f'mesh-{len(files) + 1}.b64.txt'; open(os.path.join(out, fn), 'w').write(b64[k:k + PART]); files.append(fn)
    print(f'{len(man)} elements, {len(blob) / 1e6:.1f} MB of mesh in {len(files)} file(s)')

    m = C['meta']
    mast = '  <div class="meta">\n' + ''.join(f'    <div><b>{text(a)}</b>{text(b)}</div>\n' for a, b in m) + '  </div>\n'
    mast += f'  <div class="mast">\n    <h1>{text(C["headline"])}<span>{text(C.get("open", ""))}</span></h1>\n  </div>'
    S = ''
    if C.get('glance'):
        S += section('At a glance', '      <div class="glance">\n' + ''.join(
            f'        <div><div class="v">{text(a)}</div><div class="k">{text(b)}</div></div>\n' for a, b in C['glance']) + '      </div>')
    for T in C.get('tables', []):
        rows = T.get('rows')
        if T.get('csv'):
            r = list(csv.reader(open(src(T['csv'])))); ix = [r[0].index(c) for c in T['columns']]; rows = [[x[i] for i in ix] for x in r[1:]]
        num = set(T.get('numeric', []))
        b = (f'      <p>{text(T["intro"])}</p>\n' if T.get('intro') else '') + '      <div class="tablebox"><table>\n        <thead><tr>' + ''.join(
            f'<th{" class=num" if c in num else ""}>{text(T.get("heads", {}).get(c, c))}</th>' for c in T['columns']) + '</tr></thead>\n        <tbody>\n'
        for x in rows: b += '          <tr>' + ''.join(f'<td{" class=num" if c in num else ""}>{text(v)}</td>' for c, v in zip(T['columns'], x)) + '</tr>\n'
        S += section(T['title'], b + '        </tbody>\n      </table></div>')
    if C.get('standing'):
        b = '      <ul class="plain">\n'
        for s_ in C['standing']:
            you = s_.get('you')
            b += (f'        <li{" class=decision" if you else ""}><span class="chip{" you" if you else ""}">{text(s_["chip"])}</span>'
                  f'<h3>{text(s_["title"])}</h3><p>{text(s_["text"])}</p></li>\n')
        S += section('Where it stands', b + '      </ul>')
    pics = []
    for i, p in enumerate(C.get('pictures', [])):
        fn = f'pic-{i + 1}{os.path.splitext(p["file"])[1]}'; shutil.copy(src(p['file']), os.path.join(out, fn)); pics.append(fn)
    if pics:
        S += section(C.get('pictures_title', 'Drawings'), '      <div class="pics">\n' + ''.join(
            f'        <figure><img src="{fn}" alt="{html.escape(p["alt"])}" loading="lazy"><figcaption>{text(p["alt"])}</figcaption></figure>\n' for fn, p in zip(pics, C['pictures'])) + '      </div>')
    foot = f'  <footer>\n    <div>{text(C["footer"][0])}</div>\n    <div>{text(C["footer"][1])}</div>\n  </footer>'

    data = {'elements': man, 'lo': lo.round(3).tolist(), 'span': span, 'files': files, 'up': C.get('up', 'z'), 'views': C.get('views')}
    tpl = open(os.path.join(HERE, 'explorer.tpl.html')).read()
    css = open(os.path.join(HERE, '..', '..', 'house', 'house.css')).read()
    housejs = open(os.path.join(HERE, '..', '..', 'house', 'house.js')).read()  # the Light and Dark buttons
    page = (tpl.replace('/*HOUSE*/', css).replace('/*HOUSEJS*/', housejs).replace('<!--TITLE-->', html.escape(C['title'])).replace('<!--MAST-->', mast)
            .replace('<!--SECTIONS-->', S + foot).replace('/*DATA*/', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')))
    open(os.path.join(out, 'explorer.html'), 'w').write(page)
    open(os.path.join(out, 'preview.html'), 'w').write('<!doctype html><html><head><meta charset="utf8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                                                       '<style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style></head><body>' + page + '</body></html>')
    print(f'{out}/explorer.html {len(page)} bytes; publish with files:', json.dumps(files + pics))


if __name__ == '__main__':
    main()
