#!/usr/bin/env python3
"""single.py PAGE_DIR OUT.html -- fold a page's folder into ONE html file that opens from disk with no network.

For handing a page to someone who cannot open the artifact: a file to attach to a message or an email. The
stylesheets and scripts the page links go inline, and the fonts and every picture become data: URIs. Links
out (http, https, mailto) are left as they are.

  PAGE_DIR   the page's folder: index.html and what it loads from beside it (paper.css, paper.js, the fonts,
             board/...)
  OUT.html   the file to write. Its size is about a third more than the folder's: a page with boiling
             pictures is some megabytes

A boiling picture (a .gif) whose first drawing lies beside it (NAME.still.webp, or NAME.webp) carries that
still too, and a reader who asked for reduced motion is shown it.
Not folded: a live <vmk-scene>. The viewer loads its .wasm by address, which a file opened from disk cannot
do; single.py stops and says so. Give such a page as an artifact, or draw its boards as stills or boils.
"""
import base64, os, re, sys

MIME = {".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".gif": "image/gif", ".webp": "image/webp",
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}
OUTSIDE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)          # http:, data:, mailto:, //host, #anchor


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    page, dst = argv
    said = {"stylesheets": 0, "scripts": 0, "pictures": 0, "fonts": 0, "stills": 0}

    def data(rel, base=""):
        path = os.path.normpath(os.path.join(page, base, rel.split("?")[0].split("#")[0]))
        ext = os.path.splitext(path)[1].lower()
        if ext not in MIME:
            sys.exit(f"single.py: {rel}: a {ext or 'nameless'} file is not one this folds in")
        if not os.path.exists(path):
            sys.exit(f"single.py: the page loads {rel}, which is not in {page}")
        said["fonts" if "font" in MIME[ext] else "pictures"] += 1
        return "data:%s;base64,%s" % (MIME[ext], base64.b64encode(open(path, "rb").read()).decode())

    def urls(css, base):                                 # url(...) inside a stylesheet, relative to that sheet
        def one(m):
            u = m.group(2)
            return m.group(0) if OUTSIDE.match(u) else "url(%s)" % data(u, base)
        return re.sub(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)", one, css)

    s = open(os.path.join(page, "index.html")).read()
    if "<vmk-scene" in s:
        sys.exit("single.py: this page has a live <vmk-scene>, which a file opened from disk cannot run "
                 "(the viewer loads its .wasm by address). Give it as an artifact, or draw the board as a still or a boil.")

    def sheet(m):
        href = re.search(r'href="([^"]+)"', m.group(0)).group(1)
        if OUTSIDE.match(href):
            return m.group(0)
        said["stylesheets"] += 1
        return "<style>\n/* %s */\n%s\n</style>" % (href, urls(open(os.path.join(page, href)).read(), os.path.dirname(href)))

    s = re.sub(r'<link\b[^>]*rel="stylesheet"[^>]*>', sheet, s)
    s = re.sub(r"(<style\b[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + urls(m.group(2), "") + m.group(3), s, flags=re.S)

    def script(m):
        if OUTSIDE.match(m.group(1)):
            return m.group(0)
        c = open(os.path.join(page, m.group(1))).read()
        if "</script" in c.lower():
            sys.exit(f"single.py: {m.group(1)} holds the text </script, which would end the tag it is folded into")
        said["scripts"] += 1
        return "<script>\n/* %s */\n%s\n</script>" % (m.group(1), c)

    s = re.sub(r'<script\b[^>]*\bsrc="([^"]+)"[^>]*></script>', script, s)

    def picture(m):
        tag, attr, u = m.group(1), m.group(2), m.group(3)
        if OUTSIDE.match(u):
            return m.group(0)
        out = f'{tag}{attr}="{data(u)}"'
        if u.lower().endswith(".gif"):                   # a boil: carry its first drawing for reduced motion
            for still in (u[:-4] + ".still.webp", u[:-4] + ".webp"):
                if os.path.exists(os.path.join(page, still)):
                    out += f' data-still="{data(still)}"'
                    said["stills"] += 1
                    said["pictures"] -= 1
                    break
        return out

    # pictures in the page's markup only: a script's text may build an <image> of its own (paper.js does)
    parts = re.split(r"(<script\b.*?</script>)", s, flags=re.S)
    s = "".join(part if part.startswith("<script") else
                re.sub(r'(<(?:img|image)\b[^>]*?\s)(src|href|xlink:href)="([^"]+)"', picture, part) for part in parts)
    if said["stills"]:
        swap = ("<script>\n/* single.py: a reader who asked for reduced motion gets each boil's first drawing */\n"
                "if (matchMedia('(prefers-reduced-motion: reduce)').matches)\n"
                "  document.querySelectorAll('[data-still]').forEach(function (i) {\n"
                "    i.setAttribute(i.hasAttribute('src') ? 'src' : 'href', i.getAttribute('data-still')); });\n</script>\n")
        at = s.lower().rfind("</body>")
        s = s[:at] + swap + s[at:] if at >= 0 else s + swap

    # nothing may still point at a file beside the page (text inside a script, such as paper.js's, is not looked at)
    bare = re.sub(r"<script\b.*?</script>", "", s, flags=re.S)
    left = [u for u in re.findall(r'<(?:link|script|img|image|source|video|audio|iframe)\b[^>]*?\s(?:src|href)="([^"]+)"', bare)
            if not OUTSIDE.match(u)]
    if left:
        sys.exit("single.py: not folded in, so the file would not stand alone: " + ", ".join(left))
    open(dst, "w").write(s)
    print("%s  %.1f MB; folded in: %s" % (dst, os.path.getsize(dst) / 1e6,
                                         ", ".join(f"{v} {k}" for k, v in said.items() if v)))


if __name__ == "__main__":
    main(sys.argv[1:])
