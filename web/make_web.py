#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Aaron Wohl
"""Build the project web site, https://www.awohl.com/z80replacement/.

    python3 web/make_web.py [--out DIR] [--no-renders] [--verify URL]

The script reads:
  web/pages/*.md          the site pages (front matter, then Markdown)
  web/blog/*.md           the project posts of the blog (YYYY-MM-DD-name.md)
  web/php/*.php           the page frame and the PHP pages of the blog (the
                          list, the reader posts, the form, the review queue,
                          the RSS feed)
  web/files/*             static files (the block diagram)
  web/z80r.css            the style sheet of the project pages
  docs/*.md               the repository documents (some are not published)
  hardware/schematic/     the KiCad schematic (PDF and one SVG for each sheet)
  hardware/pcb/           the board (3D renders), the BOM (make_fab.py) and
                          the panel drawing (make_panel_drawing.py)

The script writes DIR (default ~/www/z80replacement), which Apache serves.
The script builds the site in DIR.new, checks every internal link, and then
puts DIR.new in the place of DIR.  A failed check leaves DIR as it was.

The pages use the page frame of awohl.com (~/www/inc/site.php).  The 3D
renders take about one minute each.  The script keeps them in
~/.cache/z80r-web and makes them again only when the board file changes.

--blog-config FILE is the PHP config file of the blog on the server (default
~/etc/z80r-blog.php): the data folder of the reader posts, the e-mail
address for each new post, and the hCaptcha keys.  The reader posts are in
the data folder, not in DIR, so a build does not change them.

--verify URL fetches each page from URL (for example
https://www.awohl.com/z80replacement/) after the build and stops with an
error if a page does not give HTTP 200.

docs/website.md tells how to change the site.
"""
import argparse
import csv
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

import markdown
from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DOCS = os.path.join(REPO, "docs")
SCH = os.path.join(REPO, "hardware", "schematic", "z80r.kicad_sch")
BOARD = os.path.join(REPO, "hardware", "pcb", "z80r.kicad_pcb")
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "z80r-web")

BASE = "/z80replacement"
GITHUB = "https://github.com/avwohl/z80replacement"
# The GitHub repository became public on 29 November 2026.
REPO_PUBLIC = True

# The status line on each page.  Change it when the project changes.
STATUS = ("Status, 29 November 2026: nobody has built this module yet. "
          "The first sample run of 2 boards comes soon. "
          "Wait until the project has tested these boards before you send "
          "an order or a build request to a factory.")

# The pages, in the order of the menu: (page file, path, menu label).
PAGES = [
    ("index.md", "", "Home"),
    ("design.md", "design", "Design"),
    ("bom.md", "bom", "BOM"),
    ("pricing.md", "pricing", "Pricing"),
    ("build.md", "build", "Build"),
    ("pcbway.md", "pcbway", "PCBWay"),
    ("ai.md", "ai", "How AI made it"),
    (None, "blog", "Blog"),
    (None, "docs", "Documents"),
]

# The PHP files of the frame and of the blog: (file in web/php, place in the
# site).  The files in _inc are not pages (the virtual host denies _inc).
PHP_FILES = [
    ("frame.php", "_inc/frame.php"),
    ("blog.php", "_inc/blog.php"),
    ("blog-index.php", "blog/index.php"),
    ("blog-reader.php", "blog/reader/index.php"),
    ("blog-submit.php", "blog/submit/index.php"),
    ("blog-review.php", "blog/review/index.php"),
    ("blog-feed.php", "blog/feed/index.php"),
]

# Documents that are not published.  todo.md has the name of the PCBWay
# sales rep and copies of the messages, pcbway_contest.md is the private
# contest plan, publish.md is the request for this site (the AI page shows
# the text), website.md describes the web server.
DOCS_EXCLUDE = {"todo.md", "pcbway_contest.md", "publish.md", "website.md"}

# The schematic sheets: the name of the SVG file that kicad-cli writes,
# the short name on the site, and the title.
SHEETS = [
    ("z80r.svg", "root", "Top sheet"),
    ("z80r-Bus interface.svg", "bus", "Bus interface"),
    ("z80r-FPGA.svg", "fpga", "FPGA"),
    ("z80r-SRAM.svg", "sram", "SRAM"),
    ("z80r-USB side.svg", "usb", "USB side"),
    ("z80r-Power.svg", "power", "Power"),
]

# The 3D renders: file name and the arguments of kicad-cli pcb render.
RENDERS = [
    ("board-top.png", ["--side", "top", "-w", "1600", "-h", "820", "--zoom", "1.7"]),
    ("board-bottom.png", ["--side", "bottom", "-w", "1600", "-h", "820", "--zoom", "1.7"]),
    ("board-iso.png", ["--rotate", "-40,0,25", "--perspective", "-w", "1600", "-h", "1000",
                       "--zoom", "0.95"]),
]

MD_EXT = ["tables", "fenced_code", "toc", "attr_list", "md_in_html", "sane_lists"]


def log(msg):
    print("make_web: " + msg, flush=True)


def run(cmd, **kw):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, **kw)


# --- Markdown ---------------------------------------------------------------

def slugify(value, separator="-"):
    """The heading anchor of GitHub, so that links of the form doc.md#heading
    in the repository documents also work on the site."""
    value = re.sub(r"<[^>]+>", "", value)
    value = html.unescape(value).strip().lower()
    value = re.sub(r"[^\w\- ]", "", value)
    return value.replace(" ", separator)


def md_to_html(text):
    md = markdown.Markdown(extensions=MD_EXT,
                           extension_configs={"toc": {"slugify": slugify}})
    return md.convert(text)


def gfm_to_html(text):
    """The repository documents are written for GitHub.  markdown-it follows
    CommonMark like GitHub: a list right after a paragraph and a nested list
    with 2 spaces of indent are lists (python-markdown does not see them)."""
    md = MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")
    md.use(anchors_plugin, min_level=1, max_level=6, slug_func=slugify)
    return md.render(text)


LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+\.)\s")


def lint_page(text, name):
    """python-markdown sees no list right after a paragraph line, and no
    nested list with less than 4 spaces of indent.  Stop on these forms."""
    bad, fence, prev = [], False, ""
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        if fence:
            prev = line
            continue
        m = LIST_ITEM.match(line)
        # A wrapped line can start with a number and a period ("2024. The"):
        # only "1." starts an ordered list.
        if m and m.group(2)[0].isdigit() and m.group(2) != "1.":
            m = None
        if m and prev.strip() and not LIST_ITEM.match(prev) and not prev.startswith(" ") \
                and not prev.lstrip().startswith(("#", ">", "|", "<")):
            bad.append("%s:%d: a list right after a paragraph line (add a blank line)" % (name, n))
        if m and 0 < len(m.group(1)) < 4 and not line.startswith("\t"):
            bad.append("%s:%d: a nested list needs 4 spaces of indent" % (name, n))
        prev = line
    return bad


def front_matter(text, name, required=("title", "lede", "desc")):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit("make_web: %s has no front matter" % name)
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    for k in required:
        if not meta.get(k):
            raise SystemExit("make_web: %s has no %r in the front matter" % (name, k))
    return meta, text[m.end():]


def rewrite_links(body, base_dir, published_docs):
    """Relative links in a document: a published document goes to its page,
    other repository files go to GitHub."""
    def fix(m):
        attr, url = m.group(1), html.unescape(m.group(2))
        if re.match(r"^(#|/|[a-z][a-z0-9+.-]*:)", url, re.I):
            return m.group(0)
        path, _, anchor = url.partition("#")
        target = os.path.normpath(os.path.join(base_dir, path)).replace(os.sep, "/")
        frag = "#" + anchor if anchor else ""
        if target.startswith("docs/") and target.endswith(".md") \
                and os.path.basename(target) in published_docs:
            new = "%s/docs/%s/%s" % (BASE, os.path.basename(target)[:-3], frag)
        elif target in ("README.md", "."):
            new = BASE + "/"
        else:
            kind = "tree" if os.path.isdir(os.path.join(REPO, target)) else "blob"
            new = "%s/%s/main/%s%s" % (GITHUB, kind, target, frag)
        return '%s="%s"' % (attr, html.escape(new))
    return re.sub(r'(href|src)="([^"]*)"', fix, body)


def finish_html(body):
    # A WARNING block gets its own style.
    body = re.sub(r"<blockquote>\s*<p><strong>WARNING",
                  '<blockquote class="z80r-warning">\n<p><strong>WARNING', body)
    # Wide tables scroll on a narrow screen.
    body = re.sub(r"<table>", '<div class="table-scroll">\n<table>', body)
    body = body.replace("</table>", "</table>\n</div>")
    # The page goes through PHP: no "<?" may stay in the text.
    return body.replace("<?", "&lt;?")


# --- The page frame ---------------------------------------------------------

def php_str(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def site_config(css_ver, blog_config):
    """_inc/site_config.php: the settings that web/php/frame.php uses."""
    menu = ",\n    ".join("[%s, %s]" % (php_str(path), php_str(label))
                          for _, path, label in PAGES)
    return f"""<?php
declare(strict_types=1);
// Generated by web/make_web.py in the z80replacement repository.
// Do not edit this file: change the source and build again (docs/website.md).
const Z80R_BASE = {php_str(BASE)};
const Z80R_GITHUB = {php_str(GITHUB)};
const Z80R_REPO_PUBLIC = {"true" if REPO_PUBLIC else "false"};
const Z80R_STATUS = {php_str(STATUS)};
const Z80R_CSS = {php_str(BASE + "/z80r.css?v=" + css_ver)};
const Z80R_BLOG_CONFIG = {php_str(blog_config)};
const Z80R_MENU = [
    {menu},
];
"""


def page(path, title, lede, desc, body, menu=None):
    """A generated page: the frame of _inc/frame.php around the HTML body."""
    depth = path.count("/") + 1 if path else 0
    frame = "/".join([".."] * depth + ["_inc", "frame.php"])
    opts = [("title", title), ("lede", lede), ("desc", desc), ("path", path)]
    if menu is not None:
        opts.append(("menu", menu))
    args = ",\n    ".join("%s => %s" % (php_str(k), php_str(v)) for k, v in opts)
    return f"""<?php
declare(strict_types=1);
// Generated by web/make_web.py in the z80replacement repository.
// Do not edit this file: change the source and build again (docs/website.md).
require __DIR__ . '/{frame}';
z80r_start([
    {args},
]);
?>
{body}
<?php z80r_end(); ?>
"""


# --- Files: schematic, renders, BOM, panel drawing --------------------------

def file_hash(*paths):
    h = hashlib.sha256()
    for p in paths:
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:16]


def schematic(files):
    run(["kicad-cli", "sch", "export", "pdf", "-o",
         os.path.join(files, "z80r-schematic.pdf"), SCH])
    out = os.path.join(files, "sch")
    os.makedirs(out)
    with tempfile.TemporaryDirectory() as tmp:
        run(["kicad-cli", "sch", "export", "svg", "-o", tmp, SCH])
        made = set(os.listdir(tmp))
        want = {s[0] for s in SHEETS}
        if made != want:
            raise SystemExit("make_web: the schematic sheets changed: %s" % sorted(made ^ want))
        for src, name, _ in SHEETS:
            shutil.copy(os.path.join(tmp, src), os.path.join(out, name + ".svg"))
            run(["rsvg-convert", "-b", "white", "-w", "1800", "-o",
                 os.path.join(out, name + ".png"), os.path.join(tmp, src)])
    log("schematic: PDF and %d sheets" % len(SHEETS))


def renders(files, skip):
    os.makedirs(CACHE, exist_ok=True)
    key = file_hash(BOARD)
    for name, args in RENDERS:
        akey = hashlib.sha256((key + " ".join(args)).encode()).hexdigest()[:16]
        cached = os.path.join(CACHE, "%s-%s" % (akey, name))
        if not os.path.exists(cached):
            if skip:
                old = sorted((p for p in os.listdir(CACHE) if p.endswith(name)),
                             key=lambda p: os.path.getmtime(os.path.join(CACHE, p)))
                if not old:
                    raise SystemExit("make_web: --no-renders, but no old render of %s" % name)
                cached = os.path.join(CACHE, old[-1])
                log("render %s: old file (--no-renders)" % name)
            else:
                log("render %s (about one minute)" % name)
                run(["kicad-cli", "pcb", "render", "--quality", "high", "-o", cached]
                    + args + [BOARD], stderr=subprocess.DEVNULL)
        shutil.copy(cached, os.path.join(files, name))


def bom(files):
    """The BOM of make_fab.py, as a CSV file and as rows for the table."""
    sys.path.insert(0, os.path.join(REPO, "hardware", "pcb"))
    import make_fab
    with open(os.path.join(REPO, "hardware", "schematic", "model.json")) as f:
        model = json.load(f)
    with open(os.path.join(REPO, "hardware", "schematic", "parts.json")) as f:
        parts = json.load(f)
    with tempfile.TemporaryDirectory() as tmp:
        make_fab.FAB = tmp
        out, n = make_fab.bom(parts, model)
        shutil.copy(out, os.path.join(files, "z80r-bom.csv"))
        with open(out, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
    log("BOM: %d lines" % n)
    return rows


def bom_table(rows):
    head, body = rows[0], rows[1:]
    keep = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #",
            "Description / Value", "Package/Footprint", "Your Instructions / Notes"]
    idx = [head.index(k) for k in keep]
    out = io.StringIO()
    out.write('<div class="table-scroll">\n<table class="z80r-bom">\n<thead>\n<tr>')
    for k in keep:
        out.write("<th>%s</th>" % html.escape(k))
    out.write("</tr>\n</thead>\n<tbody>\n")
    total = 0
    for r in body:
        out.write("<tr>")
        for i, k in zip(idx, keep):
            v = r[i]
            if k == "Designator":
                v = v.replace(",", ", ")
            out.write("<td>%s</td>" % html.escape(v))
        out.write("</tr>\n")
        total += int(r[head.index("Qty")])
    out.write("</tbody>\n</table>\n</div>\n")
    out.write("<p>%d BOM lines, %d parts on one board. Generated from "
              "<code>hardware/schematic/parts.json</code> by "
              "<code>hardware/pcb/make_fab.py</code>.</p>\n" % (len(body), total))
    return out.getvalue()


def panel(files):
    run([sys.executable, os.path.join(REPO, "hardware", "pcb", "make_panel_drawing.py"),
         os.path.join(files, "z80r-panel-1x2.png")], stderr=subprocess.DEVNULL)


# --- The documents ----------------------------------------------------------

def readme_doc_lines():
    """The one-line description of each document, from the README."""
    lines = {}
    with open(os.path.join(REPO, "README.md"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"- \[docs/([\w.]+)\]\(docs/[\w.]+\) - (.*)", line.strip())
            if m:
                lines[m.group(1)] = m.group(2)
    return lines


def docs_pages(out, published):
    descs = readme_doc_lines()
    index = []
    for name in sorted(published):
        with open(os.path.join(DOCS, name), encoding="utf-8") as f:
            text = f.read()
        m = re.match(r"#\s+(.*)\n", text)
        title = m.group(1).strip() if m else name[:-3]
        if m:
            text = text[m.end():]
        body = finish_html(rewrite_links(gfm_to_html(text), "docs", published))
        src = '<p class="muted">Repository file: <code>docs/%s</code></p>\n' % name
        desc = descs.get(name, title)
        slug = name[:-3]
        write(out, "docs/" + slug, page("docs/" + slug, title, desc, desc[:160], src + body))
        index.append((slug, title, descs.get(name, "")))
    order = list(descs)
    index.sort(key=lambda t: order.index(t[0] + ".md") if t[0] + ".md" in order else 999)
    items = "\n".join('<li><a href="%s/docs/%s/">%s</a>%s</li>' % (
        BASE, s, html.escape(t), " - " + html.escape(d) if d else "") for s, t, d in index)
    body = ("<p>These pages show the documents of the <code>docs/</code> folder of the "
            "repository. The order is the order of the README.</p>\n<ul>\n%s\n</ul>\n" % items)
    write(out, "docs", page("docs", "Documents", "The design documents of the repository.",
                            "The design documents of the z80replacement project: plan, FPGA, bus, "
                            "memory, USB, schematic, PCB, firmware and cost.", body))
    return len(index)


# --- The blog ---------------------------------------------------------------

def blog_posts(out, published):
    """The project posts: web/blog/YYYY-MM-DD-name.md.  Each post gets a page
    blog/<file name>/, and _inc/blog_posts.php lists the posts for the PHP
    pages of the blog (the list, the feed)."""
    src = os.path.join(HERE, "blog")
    items = []
    for n in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        if not n.endswith(".md"):
            continue
        slug = n[:-3]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+", slug):
            raise SystemExit("make_web: web/blog/%s: the name must be YYYY-MM-DD-name.md" % n)
        with open(os.path.join(src, n), encoding="utf-8") as f:
            meta, text = front_matter(f.read(), "web/blog/" + n, ("title", "date", "summary", "desc"))
        if meta["date"] != slug[:10]:
            raise SystemExit("make_web: web/blog/%s: the date is not the date of the file name" % n)
        problems = lint_page(text, "web/blog/" + n)
        if problems:
            raise SystemExit("make_web: Markdown forms that python-markdown does not read:\n  "
                             + "\n  ".join(problems))
        when = "%d %s %s" % (int(slug[8:10]), MONTHS[int(slug[5:7]) - 1], slug[:4])
        body = ('<p class="muted">Project news, %s. <a href="%s/blog/">All posts</a></p>\n'
                % (when, BASE)) + finish_html(rewrite_links(md_to_html(text), "web/blog", published))
        write(out, "blog/" + slug, page("blog/" + slug, meta["title"], meta["summary"],
                                        meta["desc"], body, menu="blog"))
        items.append((slug, meta))
    rows = "".join("    [%s => %s, %s => %s, %s => %s, %s => %s],\n" % (
        php_str("slug"), php_str(slug), php_str("title"), php_str(m["title"]),
        php_str("date"), php_str(m["date"]), php_str("summary"), php_str(m["summary"]))
        for slug, m in items)
    with open(os.path.join(out, "_inc", "blog_posts.php"), "w", encoding="utf-8") as f:
        f.write("<?php\ndeclare(strict_types=1);\n// Generated by web/make_web.py "
                "from web/blog/*.md. Do not edit.\nreturn [\n%s];\n" % rows)
    return len(items)


MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


# --- Build, check, put in place ---------------------------------------------

def write(out, path, text):
    d = os.path.join(out, path) if path else out
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.php"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def check_links(out):
    """Every href and src that starts with BASE must name a file or a page."""
    bad = []
    for root, _, names in os.walk(out):
        for n in names:
            if not n.endswith(".php"):
                continue
            p = os.path.join(root, n)
            with open(p, encoding="utf-8") as f:
                text = f.read()
            generated = "// Generated by web/make_web.py in the z80replacement repository." in text
            if generated and "\nz80r_start([" in text and "\n?>\n" in text \
                    and "<?" in text.split("\n?>\n", 1)[1].rsplit("<?php z80r_end", 1)[0]:
                bad.append("%s: '<?' in the page text" % p)
            for url in re.findall(r'(?:href|src)="([^"]+)"', text):
                url = html.unescape(url).split("#")[0].split("?")[0]
                if not url.startswith(BASE):
                    continue
                rel = url[len(BASE):].lstrip("/")
                t = os.path.join(out, rel)
                if not (os.path.isfile(t) or os.path.isfile(os.path.join(t, "index.php"))):
                    bad.append("%s: %s" % (os.path.relpath(p, out), url))
    for _, path, label in PAGES:
        if not os.path.isfile(os.path.join(out, path, "index.php")):
            bad.append("menu entry %r: no page %s/" % (label, path))
    return bad


def verify(url):
    bad = 0
    paths = [path for _, path, _ in PAGES] + ["blog/submit", "blog/feed"]
    for path in paths:
        u = url.rstrip("/") + "/" + (path + "/" if path else "")
        try:
            with urllib.request.urlopen(u, timeout=30) as r:
                ok = r.status == 200
        except Exception as e:  # noqa: BLE001 - report every failure
            ok = False
            log("%s: %s" % (u, e))
        log("%s %s" % ("ok  " if ok else "FAIL", u))
        bad += not ok
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "www", "z80replacement"))
    ap.add_argument("--no-renders", action="store_true",
                    help="use the last 3D renders, also if the board changed")
    ap.add_argument("--verify", metavar="URL", help="fetch each page after the build")
    ap.add_argument("--blog-config", default=os.path.join(os.path.expanduser("~"), "etc",
                                                          "z80r-blog.php"),
                    help="the PHP config file of the blog on the server (data folder, "
                         "e-mail, hCaptcha keys); docs/website.md gives the form")
    a = ap.parse_args()

    out = os.path.abspath(a.out)
    site = os.path.dirname(out)
    if not os.path.isfile(os.path.join(site, "inc", "site.php")):
        raise SystemExit("make_web: %s/inc/site.php not found: --out must be a folder of the site"
                         % site)
    new = out + ".new"
    if os.path.exists(new):
        shutil.rmtree(new)
    os.makedirs(new)
    files = os.path.join(new, "files")
    os.makedirs(files)

    shutil.copy(os.path.join(HERE, "z80r.css"), os.path.join(new, "z80r.css"))
    css_ver = file_hash(os.path.join(HERE, "z80r.css"))[:8]
    src_files = os.path.join(HERE, "files")
    if os.path.isdir(src_files):
        for n in os.listdir(src_files):
            shutil.copy(os.path.join(src_files, n), os.path.join(files, n))

    os.makedirs(os.path.join(new, "_inc"))
    with open(os.path.join(new, "_inc", "site_config.php"), "w", encoding="utf-8") as f:
        f.write(site_config(css_ver, os.path.abspath(a.blog_config)))
    for src, dst in PHP_FILES:
        os.makedirs(os.path.dirname(os.path.join(new, dst)), exist_ok=True)
        shutil.copy(os.path.join(HERE, "php", src), os.path.join(new, dst))
    if not os.path.isfile(a.blog_config):
        log("WARNING: no blog config %s: the blog accepts no reader posts" % a.blog_config)

    schematic(files)
    renders(files, a.no_renders)
    rows = bom(files)
    panel(files)

    published = {n for n in os.listdir(DOCS) if n.endswith(".md") and n not in DOCS_EXCLUDE}
    for src, path, _ in PAGES:
        if src is None:
            continue
        with open(os.path.join(HERE, "pages", src), encoding="utf-8") as f:
            meta, text = front_matter(f.read(), src)
        problems = lint_page(text, "web/pages/" + src)
        if problems:
            raise SystemExit("make_web: Markdown forms that python-markdown does not read:\n  "
                             + "\n  ".join(problems))
        body = md_to_html(text)
        if "<!-- BOM_TABLE -->" in text:
            body = body.replace("<!-- BOM_TABLE -->", bom_table(rows))
        body = finish_html(rewrite_links(body, "web/pages", published))
        write(new, path, page(path, meta["title"], meta["lede"], meta["desc"], body))
    n = docs_pages(new, published)
    nb = blog_posts(new, published)
    log("%d pages, %d documents, %d blog posts" % (len(PAGES) - 2, n, nb))

    bad = check_links(new)
    if shutil.which("php"):
        for root, _, names in os.walk(new):
            for n in names:
                if n.endswith(".php"):
                    r = subprocess.run(["php", "-l", os.path.join(root, n)],
                                       capture_output=True, text=True)
                    if r.returncode:
                        bad.append("%s: %s" % (os.path.join(root, n), r.stdout.strip()))
    if bad:
        for b in bad:
            log("broken: " + b)
        raise SystemExit("make_web: %d broken links, %s is not changed (the new site is in %s)"
                         % (len(bad), out, new))

    # The web server reads the site and never writes to the site.  The ACL
    # of ~/www gives www-data write access to each new file, so take the
    # write access away (the reader posts are in the data folder).
    if shutil.which("setfacl"):
        for args in (["-R", "-m", "u:www-data:rX"], ["-R", "-d", "-m", "u:www-data:rX"]):
            subprocess.run(["setfacl"] + args + [new], check=False,
                           stderr=subprocess.DEVNULL)

    old = out + ".old"
    if os.path.exists(old):
        shutil.rmtree(old)
    if os.path.exists(out):
        os.rename(out, old)
    os.rename(new, out)
    if os.path.exists(old):
        shutil.rmtree(old)
    log("site in %s" % out)

    if a.verify and verify(a.verify):
        raise SystemExit("make_web: a page did not load")
    return 0


if __name__ == "__main__":
    sys.exit(main())
