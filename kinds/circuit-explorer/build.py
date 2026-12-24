#!/usr/bin/env python3
"""Build a circuit explorer page.

    python3 build.py CONTENT.json OUT_DIR

CONTENT.json is the one file written by hand for a design: where its files are, and every word and
number the page says (README.md beside this file lists the keys). Everything drawn comes from the
design's own files, read fresh on each run:

    OUT_DIR/explorer.html      the page, ready for the Artifact tool (the silkscreen is inside it)
    OUT_DIR/sheet.svg          the schematic, from kicad-cli
    OUT_DIR/render-N.png       the renders named in the content file
    OUT_DIR/model.html         the 3D model page named in the content file (`model`), shown in a frame
    OUT_DIR/preview.html       the same page wrapped for a local look (headless Chrome)

Nothing in the design folder is written.
"""
import html, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from extract import extract, read_sheet, sheet_extent, sub_sheets

KICAD = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'


def text(s):
    """Content is plain text. `backticks` set a file or a command in the code face."""
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(str(s), quote=False))


def section(title, body):
    return f'  <section>\n    <h2>{text(title)}</h2>\n    <div class="col">\n{body}\n    </div>\n  </section>\n'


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
    C = json.load(open(cpath)); check_words(C)
    design = os.path.expanduser(C['design'])
    if not os.path.isabs(design): design = os.path.join(os.path.dirname(cpath), design)
    src = lambda k: os.path.join(design, C['sources'][k]) if C['sources'].get(k) else None
    os.makedirs(out, exist_ok=True)

    D = extract(src('pcb'), src('sch'), src('circuit'), src('bom'))

    # the schematic: kicad-cli's SVG, without the DOCTYPE the Artifact tool refuses
    # Every sheet of the design, the root first: sheet.svg, sheet-2.svg, ... The page has one button per sheet.
    D['sheets'] = []
    if src('sch'):
        tmp = tempfile.mkdtemp()
        subprocess.run([KICAD, 'sch', 'export', 'svg', '--exclude-drawing-sheet', '--no-background-color',
                        '-o', tmp, src('sch')], check=True, capture_output=True)
        stem = os.path.splitext(os.path.basename(src('sch')))[0]
        # kicad-cli names the root STEM.svg and a sub-sheet STEM-<its sheet name>.svg, nested names joined by '-'
        todo, seen = [('Top', src('sch'), stem)], set()
        while todo:
            name, path, svgstem = todo.pop(0)
            f = os.path.join(tmp, svgstem + '.svg')
            if not os.path.exists(f) or not os.path.exists(path) or f in seen: continue
            seen.add(f)
            svg = re.sub(r'<!DOCTYPE[^>]*>\s*', '', open(f).read())
            n = len(D['sheets']) + 1
            fname = 'sheet.svg' if n == 1 else f'sheet-{n}.svg'
            open(os.path.join(out, fname), 'w').write(svg)
            vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
            syms = read_sheet(path)
            ext = sheet_extent(path)
            if n == 1 and C.get('sheet_box'):
                box = C['sheet_box']
            elif ext:                                   # everything drawn, with a margin, when no crop is given
                x0 = max(0, ext[0] - 15); y0 = max(0, ext[1] - 15)
                x1 = min(vb[2], ext[2] + 30); y1 = min(vb[3], ext[3] + 15)
                box = [round(x0, 1), round(y0, 1), round(x1 - x0, 1), round(y1 - y0, 1)]
            else:
                box = [0, 0, vb[2], vb[3]]
            D['sheets'].append({'name': name, 'file': fname, 'size': [vb[2], vb[3]], 'box': box, 'symbols': syms})
            for sname, sfile in sub_sheets(path):
                todo.append((sname, os.path.join(os.path.dirname(path), sfile), svgstem + '-' + sname))
        shutil.rmtree(tmp, ignore_errors=True)
        D['symbols'] = {}
        for s in D['sheets']:
            for ref, ps in s['symbols'].items(): D['symbols'].setdefault(ref, []).extend(ps)

    # the silkscreen, as KiCad plots it for the fab: one SVG per side, in the board's own millimetres, set
    # into the page so it takes the page's colour. Plotted from a copy: kicad-cli writes beside the board.
    D['board']['silk'] = {}
    tmp = tempfile.mkdtemp()
    try:
        cp = os.path.join(tmp, 'board.kicad_pcb'); shutil.copy(src('pcb'), cp)
        for side, layer in (('F', 'F.SilkS'), ('B', 'B.SilkS')):
            f = os.path.join(tmp, side + '.svg')
            subprocess.run([KICAD, 'pcb', 'export', 'svg', '--mode-single', '--layers', layer, '--black-and-white',
                            '--exclude-drawing-sheet', '--page-size-mode', '0', '-o', f, cp], capture_output=True)
            if not os.path.exists(f): continue
            svg = open(f).read()
            body = svg[svg.index('>', svg.index('<svg')) + 1:svg.rindex('</svg>')]
            body = re.sub(r'<title>.*?</title>|<desc>.*?</desc>|<text\b.*?</text>', '', body, flags=re.S)
            body = re.sub(r'\s*\n\s*', ' ', body).replace('#000000', 'currentColor')
            if re.search(r'<(path|circle|rect|polyline|polygon)\b', body): D['board']['silk'][side] = body.strip()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # masthead
    m = C['meta']
    mast = '  <div class="meta">\n' + ''.join(f'    <div><b>{text(a)}</b>{text(b)}</div>\n' for a, b in m) + '  </div>\n'
    mast += f'  <div class="mast">\n    <h1>{text(C["headline"])}<span>{text(C.get("open", ""))}</span></h1>\n  </div>'

    S = ''
    if C.get('glance'):
        S += section('At a glance', '      <div class="glance">\n' + ''.join(
            f'        <div><div class="v">{text(a)}</div><div class="k">{text(b)}</div></div>\n' for a, b in C['glance']) + '      </div>')
    R = C.get('results')
    if R:
        b = f'      <p>{text(R["intro"])}</p>\n' if R.get('intro') else ''
        if C.get('charts'):
            b += '      <div class="two">\n' + ''.join(
                f'        <div>\n          <svg id="chart-{i}" viewBox="0 0 520 230" role="img" aria-label="{html.escape(c["label"])}"></svg>\n'
                f'          <p class="note">{text(c["caption"])}</p>\n        </div>\n' for i, c in enumerate(C['charts'])) + '      </div>\n'
        if R.get('rows'):
            cols = R.get('columns', ['Quantity', 'Value', 'Condition'])
            b += ('      <div class="tablebox">\n        <table>\n          <thead><tr>'
                  + ''.join(f'<th{" class=num" if i == 1 else ""}>{text(c)}</th>' for i, c in enumerate(cols)) + '</tr></thead>\n          <tbody>\n'
                  + ''.join('            <tr>' + ''.join(f'<td{" class=num" if i == 1 else ""}>{text(c)}</td>' for i, c in enumerate(row)) + '</tr>\n' for row in R['rows'])
                  + '          </tbody>\n        </table>\n      </div>')
        S += section(R.get('title', 'How it behaves'), b)
    if C.get('knobs'):
        rows = ''
        for k in C['knobs']:
            who = ' with '.join(f'<button class="lk" data-part="{html.escape(p)}">{text(p)}</button>' for p in k['parts'])
            rows += f'        <div><dt>{who}</dt><dd>{text(k["name"])}<span>{text(k.get("detail", ""))}</span></dd></div>\n'
        S += section('The knobs', '      <dl class="terms">\n' + rows + '      </dl>')
    if C.get('standing'):
        li = ''
        for s in C['standing']:
            you = s.get('you')
            li += (f'        <li{" class=decision" if you else ""}><span class="chip{" you" if you else ""}">{text(s["chip"])}</span>'
                   f'<h3>{text(s["title"])}</h3><p>{text(s["text"])}</p></li>\n')
        S += section('Where it stands', '      <ul class="plain">\n' + li + '      </ul>')
    if C.get('model'):
        # a page of its own with a 3D model to turn (a module's toon page), shown in a frame; it is published beside the explorer
        m = C['model']
        page = open(os.path.join(design, m['file'])).read()
        if not page.lstrip().lower().startswith('<!doctype'):
            # a page written for the Artifact tool's own wrapper: beside the explorer it is served as written, so it gets its own
            page = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' + page + '</body></html>')
        open(os.path.join(out, 'model.html'), 'w').write(page)
        cap = f'      <p>{text(m["caption"])}</p>\n' if m.get('caption') else ''
        S += section(m.get('section', 'The model'), cap +
                     f'      <iframe class="model" src="model.html{html.escape(m.get("hash", ""))}" title="{html.escape(m.get("alt", "A 3D model to turn"))}" '
                     f'loading="lazy" style="width:100%;height:{int(m.get("height", 640))}px;border:0;display:block"></iframe>')
    if C.get('renders'):
        imgs = ''
        for i, rn in enumerate(C['renders'], 1):
            ext = os.path.splitext(rn['file'])[1]
            shutil.copy(os.path.join(design, rn['file']), os.path.join(out, f'render-{i}{ext}'))
            imgs += f'        <img src="render-{i}{ext}" alt="{html.escape(rn["alt"])}" loading="lazy">\n'
        S += section('Renders', '      <div class="shots">\n' + imgs + '      </div>')
    f = C.get('footer', ['', ''])
    S += f'  <footer>\n    <div>{text(f[0])}</div>\n    <div>{text(f[1])}</div>\n  </footer>'

    # a block or net the content file does not describe, or describes but the design lacks: say so
    for kind, have in (('blocks', D['blocks']), ('nets', D['nets'])):
        said = C.get(kind, {})
        missing = [k for k in have if k not in said]; extra = [k for k in said if k not in have]
        if missing: print(f'note: no description for {kind}:', ' '.join(missing))
        if extra: print(f'WARNING: {kind} described but not in the design:', ' '.join(extra))
    for k in C.get('knobs', []):
        for p in k['parts']:
            if p not in D['board']['parts']: print('WARNING: knob names a part not on the board:', p)

    page_content = {k: C.get(k) for k in ('blocks', 'nets', 'charts', 'sheet_note', 'price_note', 'filter_hint')}
    js = lambda o: json.dumps(o, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    t = open(os.path.join(HERE, 'explorer.tpl.html')).read()
    housejs = open(os.path.join(HERE, '..', '..', 'house', 'house.js')).read()  # the Light and Dark buttons
    t = (t.replace('__TITLE__', html.escape(C['title'])).replace('__MAST__', mast).replace('__SECTIONS__', S).replace('__HOUSEJS__', housejs)
          .replace('__DATA__', js(D)).replace('__CONTENT__', js(page_content)))
    open(os.path.join(out, 'explorer.html'), 'w').write(t)
    open(os.path.join(out, 'preview.html'), 'w').write(
        '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<style>img{max-width:100%}[hidden]{display:none!important}</style></head><body>' + t + '</body></html>')
    b = D['board']
    print(f"{len(b['parts'])} footprints, {len(b['tracks'])} tracks, {len(b['vias'])} vias, layers {' '.join(b['layers'])}, "
          f"{len(D['sheets'])} sheets ({', '.join(s['file'] for s in D['sheets'])}), "
          f"{len(D['symbols'])} sheet symbols, {len(D['nets'])} nets, {len(D['bom'])} BOM lines")
    print('silk:', ', '.join(f"{k} {len(s) // 1024} KB" for k, s in b['silk'].items()) or 'none drawn')
    print(os.path.join(out, 'explorer.html'), os.path.getsize(os.path.join(out, 'explorer.html')), 'bytes')


if __name__ == '__main__':
    main()
