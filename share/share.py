#!/usr/bin/env python3
"""share.py PAGE [-o DIR] [--name NAME] [--width PX] [--card-under TEXT] [--dark] [--json] — a guide page as files to send: one HTML file, a one-page PDF, the page as a PNG, the first screen as a PNG card

  share.py proposal/index.html                       four files in the current folder, named from the page's <title>
  share.py proposal/index.html -o ~/Desktop --name q3-review
  share.py PAGE --card-under "More predictions"      the card ends under the paragraph that starts so

guide-share, on the PATH, is this same command: this file run in the Python that has Pillow.

PAGE is any HTML file, built by any of the kinds or by hand. What is written:

  NAME.html       the page as one file. Its stylesheets, scripts, fonts and pictures are inside it, so it opens
                  with nothing beside it. A link to a file beside the page becomes a download of that file.
  NAME.pdf        one tall page, no page breaks: a picture of the page as Chrome draws it, at three times
                  screen size (twice for a page over about 9,000 px tall, once over about 21,000), with the page's own text laid over
                  it unpainted, so it can be selected, copied and searched. Links to the web still work.
  NAME.png        the same picture, the whole page, at twice screen size.
  NAME-card.png   the top of that picture: the first screen (four wide by three high), or down to --card-under.
                  This is the one to paste into a chat message, with the PDF attached beside it.

The pictures are taken with reduced motion asked for, so a page shows what it shows a reader who has that
set: its still figures. Everything is drawn in a window --width CSS px wide (960: an 860 px column and its
margins), light whatever this machine is set to (--dark for dark), in the state the page opens in. A tab that
is not open is not in the PDF.

What cannot be seen from the page's files: a script that fetches a file as it runs. The pictures are taken
from NAME.html alone in an empty folder, so look at the card: what is missing there is missing for the reader.

Needs Google Chrome (CHROME names another binary) and Pillow: run it with ~/.vmk-venv/bin/python, which
setup.sh makes, or through the guide-share command beside this file.
"""
import argparse, base64, html, io, json, mimetypes, os, re, shutil, struct, subprocess, sys, tempfile, zlib

try:
    from PIL import Image
except ImportError:
    sys.exit("share.py: Pillow is not in this Python. Run: ~/.vmk-venv/bin/python %s ..." % os.path.abspath(__file__))
Image.MAX_IMAGE_PIXELS = None

PT = 0.75                # points per CSS px
MOST = 80e6              # picture pixels in all: 960 px wide, that is 9,200 px of page at 3x and 20,800 at 2x
MIME = {".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf", ".webp": "image/webp",
        ".svg": "image/svg+xml", ".js": "text/javascript", ".json": "application/json", ".md": "text/markdown"}
WEB = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)       # not a file beside the page


def die(msg):
    sys.exit("share.py: " + msg)


def short(path):
    """A path as the reader would type it: from here when it is under here, else whole."""
    rel = os.path.relpath(path)
    return path if rel.startswith("..") else rel


# ---- one file ----------------------------------------------------------------------------------------------------

class Fold:
    """PAGE with every file it names folded into it."""

    def __init__(self, page):
        self.page, self.root = page, os.path.dirname(page)
        self.files, self.web, self.downloads = {}, [], []

    def path(self, ref, base):
        return os.path.normpath(os.path.join(base, re.split(r"[?#]", ref, maxsplit=1)[0]))

    def raw(self, ref, base, why):
        p = self.path(ref, base)
        if not os.path.isfile(p):
            die("%s names %s, which is not there (%s)" % (os.path.relpath(self.page), ref, p))
        data = open(p, "rb").read()
        self.files[p] = len(data)
        return data, p

    def uri(self, ref, base, why):
        data, p = self.raw(ref, base, why)
        kind = MIME.get(os.path.splitext(p)[1].lower()) or mimetypes.guess_type(p)[0] or "application/octet-stream"
        return "data:%s;base64,%s" % (kind, base64.b64encode(data).decode())

    def css(self, text, base):
        def url(m):
            ref = m.group(2).strip()
            if not ref or WEB.match(ref):
                if ref.startswith(("http:", "https:", "//")):
                    self.web.append(ref)
                return m.group(0)
            return "url(%s)" % self.uri(ref, base, "a stylesheet")
        text = re.sub(r"url\(\s*(['\"]?)(.*?)\1\s*\)", url, text)

        def imp(m):
            ref = m.group(2)
            if WEB.match(ref):
                self.web.append(ref); return m.group(0)
            data, p = self.raw(ref, base, "@import")
            return self.css(data.decode("utf-8"), os.path.dirname(p))
        return re.sub(r"@import\s+(['\"])(.*?)\1\s*;", imp, text)

    def attr(self, tag, name):
        m = re.search(r'(?<![\w:-])%s\s*=\s*(?:"([^"]*)"|\'([^\']*)\')' % re.escape(name), tag, re.I)
        return (m.group(1) if m.group(1) is not None else m.group(2), m.span()) if m else (None, None)

    def swap(self, tag, name, value):
        _, span = self.attr(tag, name)
        return tag[:span[0]] + '%s="%s"' % (name, value) + tag[span[1]:]

    def run(self):
        text = open(self.page, encoding="utf-8").read()
        piece = re.compile(r"(?P<comment><!--.*?-->)"
                           r"|(?P<sopen><script\b[^>]*>)(?P<sbody>.*?)</script\s*>"
                           r"|(?P<yopen><style\b[^>]*>)(?P<ybody>.*?)</style\s*>"
                           r"|(?P<tag><(?P<el>link|img|image|use|source|video|audio|a)\b[^>]*>)", re.S | re.I)

        def one(m):
            if m.group("comment"):
                return m.group(0)
            if m.group("sopen"):
                src, span = self.attr(m.group("sopen"), "src")
                if src is None:
                    return m.group(0)
                if WEB.match(src):
                    self.web.append(src); return m.group(0)
                data, _ = self.raw(src, self.root, "a script")
                tag = (m.group("sopen")[:span[0]] + m.group("sopen")[span[1]:]).replace("  ", " ").replace(" >", ">")
                return tag + "\n" + data.decode("utf-8").replace("</script", "<\\/script") + "\n</script>"
            if m.group("yopen"):
                return m.group("yopen") + self.css(m.group("ybody"), self.root) + "</style>"
            tag, el = m.group("tag"), m.group("el").lower()
            if el == "link":
                href, _ = self.attr(tag, "href")
                rel = (self.attr(tag, "rel")[0] or "").lower()
                if href is None or WEB.match(href):
                    if href and href.startswith(("http", "//")) and "stylesheet" in rel:
                        self.web.append(href)
                    return tag
                if "stylesheet" in rel:
                    data, p = self.raw(href, self.root, "a stylesheet")
                    return "<style>\n%s\n</style>" % self.css(data.decode("utf-8"), os.path.dirname(p))
                return self.swap(tag, "href", self.uri(href, self.root, "a link"))
            if el == "a":
                href, _ = self.attr(tag, "href")
                if href is None or WEB.match(href) or not os.path.isfile(self.path(href, self.root)):
                    return tag
                self.downloads.append(href)
                tag = self.swap(tag, "href", self.uri(href, self.root, "a link"))
                return tag[:-1] + ' download="%s">' % html.escape(os.path.basename(self.path(href, self.root)))
            for name in ("src", "xlink:href", "href", "poster"):
                ref, _ = self.attr(tag, name)
                if ref is None or ref.startswith("#"):
                    continue
                if WEB.match(ref):
                    if ref.startswith(("http", "//")):
                        self.web.append(ref)
                    continue
                tag = self.swap(tag, name, self.uri(ref, self.root, el))
            return tag

        text = piece.sub(one, text)
        # a style="" that names a file
        text = re.sub(r'style="([^"]*url\([^"]*)"', lambda m: 'style="%s"' % self.css(m.group(1), self.root), text)
        return text


# ---- the picture ---------------------------------------------------------------------------------------------------

PROBE = """<script>setTimeout(function(){
  var lines=[], links=[], skip='script,style,noscript,template,[aria-hidden="true"],[inert]';
  function blockEnd(el){ while(el&&el!==document.body&&/^inline/.test(getComputedStyle(el).display)) el=el.parentElement;
    return (el||document.body).getBoundingClientRect().bottom+scrollY; }
  var w=document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), n;
  while(n=w.nextNode()){
    var p=n.parentElement; if(!p||p.closest(skip)) continue;
    var cs=getComputedStyle(p); if(cs.visibility==='hidden'||cs.display==='none') continue;
    var re=/\\S+/g, m, line=null;
    while(m=re.exec(n.nodeValue)){
      var r=document.createRange(); r.setStart(n,m.index); r.setEnd(n,m.index+m[0].length);
      var b=r.getBoundingClientRect(); if(!b.width||!b.height) continue;
      var word=cs.textTransform==='uppercase'?m[0].toUpperCase():m[0];
      if(line&&Math.abs(line.y-b.top)<3){line.t+=' '+word; line.r=b.right; line.b=Math.max(line.b,b.bottom);}
      else{line={x:b.left+scrollX,y:b.top+scrollY,r:b.right+scrollX,b:b.bottom+scrollY,t:word,e:blockEnd(p)}; lines.push(line);}
    }
  }
  [].forEach.call(document.querySelectorAll('a[href]'),function(a){
    if(a.closest(skip)||!/^(https?|mailto):/.test(a.href)) return;
    [].forEach.call(a.getClientRects(),function(b){ if(b.width&&b.height) links.push({x:b.left+scrollX,y:b.top+scrollY,r:b.right+scrollX,b:b.bottom+scrollY,u:a.href}); });
  });
  var pre=document.createElement('pre'); pre.id='__guide_share'; pre.setAttribute('aria-hidden','true');
  pre.textContent=JSON.stringify({h:document.documentElement.scrollHeight,lines:lines,links:links});
  document.body.appendChild(pre);
},3000)</script>"""

# Helvetica's advance widths, ASCII 32 to 126, in thousandths of the font size
HELV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + \
       [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833,
        722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556,
        556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556,
        500, 722, 500, 500, 500, 334, 260, 334, 584]


def find_chrome():
    named = os.environ.get("CHROME")
    for c in [named, "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")]:
        if c and os.path.exists(c):
            return c
    die("no Chrome on this machine%s. CHROME names the binary." % (" at %s" % named if named else ""))


SCHEME = 1               # what the page is told the reader prefers: 1 light, 0 dark


def chrome(exe, *args):
    return subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-prefers-reduced-motion",
                           "--blink-settings=preferredColorScheme=%d" % SCHEME, *args],
                          capture_output=True, text=True, timeout=300).stdout


def probe(exe, page, width, height):
    dom = chrome(exe, "--window-size=%d,%d" % (width, height), "--virtual-time-budget=6000", "--dump-dom", "file://" + page)
    m = re.search(r'<pre id="__guide_share"[^>]*>(.*?)</pre>', dom, re.S)
    if not m:
        die("Chrome did not finish drawing the page")
    return json.loads(html.unescape(m.group(1)))


def shot(exe, page, width, height, scale, out):
    chrome(exe, "--window-size=%d,%d" % (width, height), "--force-device-scale-factor=%d" % scale,
           "--virtual-time-budget=6000", "--screenshot=" + out, "file://" + page)
    if not os.path.exists(out):
        die("Chrome wrote no picture")
    im = Image.open(out).convert("RGB")
    if im.size != (width * scale, height * scale):
        die("Chrome drew %d x %d, not the page's %d x %d" % (im.size + (width * scale, height * scale)))
    return im


# ---- the PDF ---------------------------------------------------------------------------------------------------------

def pdf_str(s):
    b = s.encode("cp1252", "replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def idat(im):
    """The picture as PNG row data, which a PDF reads as it stands (FlateDecode with the PNG predictor)."""
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); raw = buf.getvalue()
    out, i = b"", 8
    while i < len(raw):
        n, kind = struct.unpack(">I4s", raw[i:i + 8])
        if kind == b"IDAT":
            out += raw[i + 8:i + 8 + n]
        i += 12 + n
    return out


def text_layer(lines, page_h):
    ops = [b"BT", b"3 Tr"]                               # 3: neither filled nor stroked
    for ln in lines:
        s = ln["t"].encode("cp1252", "replace")
        size = (ln["b"] - ln["y"]) * PT * 0.72
        natural = sum(HELV[c - 32] if 32 <= c <= 126 else 556 for c in s) / 1000 * size
        if size <= 0 or natural <= 0:
            continue
        ops.append(b"/F1 %.2f Tf %.1f Tz 1 0 0 1 %.2f %.2f Tm (%s) Tj" % (
            size, 100 * (ln["r"] - ln["x"]) * PT / natural, ln["x"] * PT,
            page_h - (ln["y"] + 0.78 * (ln["b"] - ln["y"])) * PT, pdf_str(ln["t"])))
    ops.append(b"ET")
    return b"\n".join(ops)


def write_pdf(path, im, found, width, css_h, title):
    w, h = width * PT, css_h * PT
    content = zlib.compress(b"q %.2f 0 0 %.2f 0 0 cm /Im0 Do Q\n" % (w, h) + text_layer(found["lines"], h))
    pix = idat(im)
    notes = [b"<< /Type /Annot /Subtype /Link /Border [0 0 0] /Rect [%.2f %.2f %.2f %.2f] /A << /S /URI /URI (%s) >> >>" % (
        a["x"] * PT, h - a["b"] * PT, a["r"] * PT, h - a["y"] * PT, pdf_str(a["u"])) for a in found["links"]]
    first = 8                                            # the first link's object number
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Contents 4 0 R /Annots [%s] "
        b"/Resources << /XObject << /Im0 5 0 R >> /Font << /F1 6 0 R >> >> >>" % (
            w, h, b" ".join(b"%d 0 R" % (first + i) for i in range(len(notes)))),
        b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 "
        b"/Filter /FlateDecode /DecodeParms << /Predictor 15 /Colors 3 /BitsPerComponent 8 /Columns %d >> "
        b"/Length %d >>\nstream\n" % (im.width, im.height, im.width, len(pix)) + pix + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Title (%s) >>" % pdf_str(title),
    ] + notes
    out, at = b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % a for a in at)
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info 7 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    open(path, "wb").write(out)


# ---- the command -------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(usage="share.py PAGE [-o DIR] [--name NAME] [--width PX] [--card-under TEXT] [--dark] [--json]",
                                 description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", metavar="PAGE", help="the page's HTML file, or the folder that holds its index.html")
    ap.add_argument("-o", "--out", default=".", metavar="DIR", help="where the four files go, made if it is not there; default the current folder")
    ap.add_argument("--name", help="what the files are called; default the page's <title>, in lower case with dashes")
    ap.add_argument("--width", type=int, default=960, metavar="PX", help="the window's width in CSS px; default 960")
    ap.add_argument("--card-under", metavar="TEXT", help="end the card under the paragraph (or heading, or cell) whose text starts with TEXT, capitals or not; default the first screen, four by three")
    ap.add_argument("--dark", action="store_true", help="draw the page as it shows a reader whose machine is set dark")
    ap.add_argument("--json", action="store_true", help="the report as one JSON object")
    a = ap.parse_args()
    global SCHEME
    SCHEME = 0 if a.dark else 1

    page = os.path.abspath(os.path.expanduser(a.page))
    if os.path.isdir(page):
        page = os.path.join(page, "index.html")
    if not os.path.isfile(page):
        die("no page at %s" % page)
    exe = find_chrome()
    fold = Fold(page)
    one = fold.run()
    m = re.search(r"<title>(.*?)</title>", one, re.S | re.I)
    title = html.unescape(m.group(1).strip()) if m else os.path.splitext(os.path.basename(page))[0]
    name = a.name or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if not name:
        die("the page has no <title> to name the files from: give --name")
    out = os.path.abspath(os.path.expanduser(a.out))
    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, name)
    if os.path.abspath(base + ".html") == page:
        die("%s.html is the page itself: give another --name or -o" % name)
    open(base + ".html", "w", encoding="utf-8").write(one)

    with tempfile.TemporaryDirectory() as tmp:           # an empty folder: only what is inside the one file is drawn
        plain, probed = os.path.join(tmp, "page.html"), os.path.join(tmp, "probe.html")
        open(plain, "w", encoding="utf-8").write(one)
        open(probed, "w", encoding="utf-8").write(re.sub(r"</body\s*>(?!.*</body\s*>)", lambda _: PROBE + "</body>", one, flags=re.S | re.I)
                                                  if re.search(r"</body\s*>", one, re.I) else one + PROBE)
        css_h = probe(exe, probed, a.width, 200)["h"]     # a short window: the page's own height
        for _ in range(3):                                # then a window that tall, as the picture is taken
            found = probe(exe, probed, a.width, css_h)
            if found["h"] == css_h:
                break
            css_h = found["h"]
        else:
            die("the page's height follows the window's (%d px and growing): it cannot be drawn as one page" % css_h)
        scale = next((s for s in (3, 2, 1) if a.width * s * css_h * s <= MOST), None)
        if scale is None or css_h * PT > 14400:           # 14,400 points is the tallest page a PDF may have
            die("the page is %d px tall at %d px wide, too tall for one PDF page. A wider --width makes it shorter." % (css_h, a.width))
        big = shot(exe, plain, a.width, css_h, scale, os.path.join(tmp, "big.png"))
        write_pdf(base + ".pdf", big, found, a.width, css_h, title)
        two_scale = min(2, scale)
        two = big if scale == two_scale else shot(exe, plain, a.width, css_h, two_scale, os.path.join(tmp, "two.png"))
        two.save(base + ".png", optimize=True)
        if a.card_under:
            want = a.card_under.strip().lower()
            foot = next((max(ln["b"], ln["e"]) + 36 for ln in found["lines"] if ln["t"].lower().startswith(want)), None)
            if foot is None:
                die("--card-under: no line of the page's text starts with %r" % a.card_under)
        else:
            foot = a.width * 3 / 4
        card_h = int(min(foot, css_h))
        two.crop((0, 0, two.width, card_h * two_scale)).save(base + "-card.png", optimize=True)

    files = {ext: {"path": base + ext, "bytes": os.path.getsize(base + ext)} for ext in (".html", ".pdf", ".png", "-card.png")}
    rep = {"title": title, "files": files, "width_px": a.width, "dark": a.dark, "height_px": css_h, "pdf_scale": scale, "card_height_px": card_h,
           "text_lines": len(found["lines"]), "web_links_in_pdf": len(found["links"]),
           "folded_in": len(fold.files), "folded_in_bytes": sum(fold.files.values()),
           "loaded_from_the_web": sorted(set(fold.web)), "links_to_files": fold.downloads}
    if a.json:
        print(json.dumps(rep, indent=1)); return
    print('"%s", %d x %d px' % (title, a.width, css_h))
    for ext, f in files.items():
        print("  %-52s %s" % (short(f["path"]), "{:,} bytes".format(f["bytes"])))
    n = len(found["links"])
    print("  PDF: one page, drawn at %dx, %d lines of text to select and search; %s" % (
        scale, rep["text_lines"], "the page has no links to the web" if not n else "its %d link%s to the web work%s" % (n, "" if n == 1 else "s", "s" if n == 1 else "")))
    print("  card: the top %d px%s" % (card_h, " (under %r)" % a.card_under if a.card_under else
                                         ", the whole page" if card_h == css_h else ", the first screen"))
    print("  HTML: %d file%s from beside the page inside it" % (len(fold.files), "" if len(fold.files) == 1 else "s"))
    if fold.downloads:
        print("  links to files beside the page, a download in the HTML and not in the PDF: " + ", ".join(fold.downloads))
    if rep["loaded_from_the_web"]:
        print("  still loaded from the web when the HTML opens: " + ", ".join(rep["loaded_from_the_web"]))
    print("next: look at %s; paste it into the message and attach the PDF" % short(files["-card.png"]["path"]))


if __name__ == "__main__":
    main()
