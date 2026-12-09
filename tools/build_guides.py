# -*- coding: utf-8 -*-
"""Build the tool guides from guides/<slug>/guide.md into Word and OneNote-ready HTML.

Runs at home in CPython 3 (not in Revit). Needs python-docx: pip install python-docx

    python tools/build_guides.py                 build every guide
    python tools/build_guides.py deploy-models   build one guide (by slug)
    python tools/build_guides.py --check         list buttons without a guide, guides without a button
    python tools/build_guides.py --new "Deploy Models"   start a guide from the template

Output goes to guides/build/ (git-ignored):
    <Tool Name> - Guide.docx    fills the firm KB template in guides/_template (any .docx/.dotx;
                                MBI_template.* first); plain Word styles if there's none
    <slug>.html                 for OneNote (images referenced from the guide's img/ folder)

The "Where it is" section is written by this script from the button's folder
(<Tab>.tab/<Panel>.panel/<Button>.pushbutton), so moving a button only needs a rebuild.

guide.md format: a front matter block, then a limited Markdown:
    ---
    button: Deploy Models
    status: Draft            (Draft until the tool has a passing TESTING.md entry, then Verified)
    tested_in: Revit 2023    (blank while Draft)
    created: 2026-12-07      (header "Created:")
    updated: 2026-12-07      (header "Revised:")
    doc_type: KB ARTICLE     (header label; optional)
    ---
    # / ## / ### headings, paragraphs, "1." numbered and "-" bulleted lists,
    **bold**, `code`, > Note: / > Warning: callouts, |tables|,
    ![Caption](img/03-pick-folder.png)   (missing images show as a placeholder)
    {{common:picking-models}}            (pastes guides/common/picking-models.md here)
"""
from __future__ import print_function

import html
import io
import os
import re
import shutil
import sys
import tempfile
import zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GUIDES = os.path.join(ROOT, "guides")
BUILD = os.path.join(GUIDES, "build")
TEMPLATE_DIR = os.path.join(GUIDES, "_template")


# ---------- pure helpers (tested in tests/test_build_guides.py) ----------

def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def split_front_matter(text):
    """Return (meta dict, body). No front matter -> ({}, text)."""
    meta = {}
    if text.startswith("---"):
        parts = text.split("\n")
        for i in range(1, len(parts)):
            if parts[i].strip() == "---":
                for line in parts[1:i]:
                    if ":" in line:
                        k, v = line.split(":", 1)
                        meta[k.strip()] = v.strip()
                return meta, "\n".join(parts[i + 1:])
    return meta, text


def find_buttons(root=ROOT):
    """{button name: {"tab", "panel", "path", "extension"}} from the *.extension folders."""
    found = {}
    for ext in sorted(os.listdir(root)):
        if not ext.endswith(".extension"):
            continue
        for dirpath, dirnames, _ in os.walk(os.path.join(root, ext)):
            dirnames.sort()
            if dirpath.endswith(".pushbutton"):
                rel = os.path.relpath(dirpath, os.path.join(root, ext)).split(os.sep)
                tab = next((p[:-4] for p in rel if p.endswith(".tab")), "")
                panel = next((p[:-6] for p in rel if p.endswith(".panel")), "")
                name = os.path.basename(dirpath)[:-len(".pushbutton")]
                found[name] = {"tab": tab, "panel": panel, "path": dirpath, "extension": ext}
    return found


def expand_includes(body, common_dir):
    def repl(m):
        p = os.path.join(common_dir, m.group(1) + ".md")
        if not os.path.exists(p):
            return "> Warning: missing common section {0}".format(m.group(1))
        with io.open(p, encoding="utf-8") as f:
            return split_front_matter(f.read())[1].strip()
    return re.sub(r"\{\{common:([\w-]+)\}\}", repl, body)


def parse_blocks(body):
    """Markdown subset -> list of (kind, data)."""
    blocks, para = [], []
    lines = body.split("\n")
    i = 0

    def flush():
        if para:
            blocks.append(("p", " ".join(s.strip() for s in para)))
            del para[:]

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        m_h = re.match(r"^(#{1,4})\s+(.*)$", s)
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", s)
        m_ol = re.match(r"^(\d+)[.)]\s+(.*)$", s)
        m_ul = re.match(r"^[-*]\s+(.*)$", s)
        if not s:
            flush()
        elif s.startswith("<!--"):
            flush()
            while "-->" not in lines[i]:
                i += 1
        elif m_h:
            flush()
            blocks.append(("h", (len(m_h.group(1)), m_h.group(2))))
        elif m_img:
            flush()
            blocks.append(("img", (m_img.group(1), m_img.group(2))))
        elif s.startswith(">"):
            flush()
            text = s.lstrip("> ").strip()
            kind = "note"
            m_c = re.match(r"^\**(Note|Warning|Tip)\**:?\**\s*(.*)$", text, re.I)
            if m_c:
                kind, text = m_c.group(1).lower(), m_c.group(2)
            blocks.append(("callout", (kind, text)))
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not (any(cells) and all(re.match(r"^:?-+:?$", c) for c in cells if c)):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        elif m_ol or m_ul:
            flush()
            ordered = bool(m_ol)
            items = []
            while i < len(lines):
                t = lines[i]
                mo = re.match(r"^\s*(\d+)[.)]\s+(.*)$", t) if ordered else re.match(r"^\s*[-*]\s+(.*)$", t)
                if mo:
                    items.append(mo.group(mo.lastindex))
                elif re.match(r"^\s*!\[", t):
                    break  # a screenshot under a step: own block, the list carries on after it
                elif t.strip() and t.startswith((" ", "\t")) and items:
                    items[-1] += " " + t.strip()
                else:
                    break
                i += 1
            blocks.append(("ol" if ordered else "ul", items))
            continue
        else:
            para.append(s)
        i += 1
    flush()
    return blocks


def inline_runs(text):
    """'a **b** `c`' -> [(text, bold, code)]."""
    runs = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            runs.append((part[2:-2], True, False))
        elif part.startswith("`") and part.endswith("`"):
            runs.append((part[1:-1], False, True))
        else:
            runs.append((part, False, False))
    return runs


def location_block(button, buttons, level=2):
    b = buttons.get(button)
    if not b:
        return [("callout", ("warning", "Button '{0}' not found in the extensions.".format(button)))]
    return [("h", (level, "Where it is")),
            ("p", "**{0}** tab > **{1}** panel > **{2}**".format(b["tab"], b["panel"], button)),
            ("img", ("{0} button".format(button), os.path.join(b["path"], "icon.png")))]


def assemble(guide_path, buttons, common_dir):
    """(meta, blocks) for one guide, with includes expanded and 'Where it is' inserted
    before the first '## Steps' (or at the end of the intro)."""
    with io.open(guide_path, encoding="utf-8") as f:
        meta, body = split_front_matter(f.read())
    blocks = parse_blocks(expand_includes(body, common_dir))
    idx = next((n for n, (k, d) in enumerate(blocks) if k == "h" and d[0] in (2, 3)
                and d[1].lower().startswith("steps")), len(blocks))
    level = blocks[idx][1][0] if idx < len(blocks) else 2
    loc = location_block(meta.get("button", ""), buttons, level)
    return meta, blocks[:idx] + loc + blocks[idx:]


# ---------- Word ----------

def find_template():
    """The firm Word template in guides/_template (ignores Word's ~$ lock files)."""
    if not os.path.isdir(TEMPLATE_DIR):
        return None
    names = sorted(n for n in os.listdir(TEMPLATE_DIR)
                   if n.lower().endswith((".docx", ".dotx")) and not n.startswith("~$"))
    for pref in ("MBI_template.dotx", "MBI_template.docx"):
        if pref in names:
            return os.path.join(TEMPLATE_DIR, pref)
    return os.path.join(TEMPLATE_DIR, names[0]) if names else None


def _open_docx(path):
    import docx
    if not path.lower().endswith(".dotx"):
        return docx.Document(path)
    # python-docx won't open a .dotx: copy it with the document content type
    tmp = tempfile.NamedTemporaryFile(suffix=".docx", delete=False)
    tmp.close()
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(b"wordprocessingml.template.main+xml",
                                    b"wordprocessingml.document.main+xml")
            zout.writestr(item, data)
    return docx.Document(tmp.name)


class KBTemplate(object):
    """Fills the firm "KB Article or SOP" template: every paragraph, list and table is a copy
    of the template's own formatting, so the guide looks like the template.

    Template body it expects (V2): a bold "Summary" heading, an italic body line under it,
    a horizontal-rule paragraph, a bulleted list, a table with a shaded header row, and a
    closing "Questions or suggested revisions..." line. Raises if it can't find them.
    """

    def __init__(self, doc):
        from docx.oxml.ns import qn
        self.qn = qn
        self.doc = doc
        body = doc.element.body
        paras = [c for c in body if c.tag == qn("w:p")]
        tables = [c for c in body if c.tag == qn("w:tbl")]

        def text(p):
            return "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()

        def need(what, item):
            if item is None:
                raise ValueError("Word template: can't find {0}; has the template's layout changed?".format(what))
            return item

        heads = [p for p in paras if text(p) == "Summary"]
        self.heading = need("the 'Summary' heading", heads[0] if heads else None)
        nxt = self.heading.getnext()
        self.text = need("the line under 'Summary'", nxt if nxt is not None and text(nxt) else None)
        self.rule = next((p for p in paras if p.find(".//" + qn("w:pict")) is not None), None)
        self.bullet = need("a bulleted list", next((p for p in paras if p.find(".//" + qn("w:numPr")) is not None), None))
        # a table whose first body row has text (Revision History) carries the body-row formatting
        filled = [t for t in tables if len(t.findall(qn("w:tr"))) > 1 and text(t.findall(qn("w:tr"))[1])]
        self.tbl_proto = need("a table", (filled or tables or [None])[0])
        self.closing = next((p for p in paras if text(p).startswith("Questions or")), None)
        self.sect = body.find(qn("w:sectPr"))
        for child in list(body):
            if child is not self.sect:
                body.remove(child)
        self.decimal = self._decimal_abstract()
        self.list_num = None

    # -- XML helpers --
    def _el(self, tag, **attrs):
        from docx.oxml import OxmlElement
        e = OxmlElement(tag)
        for k, v in attrs.items():
            e.set(self.qn("w:" + k), str(v))
        return e

    def _append(self, el):
        self.sect.addprevious(el)
        return el

    def _size(self, p, default=None):
        """Font size (half-points) set on p, or default (None: inherit from the style)."""
        sz = p.find(".//" + self.qn("w:sz"))
        return int(sz.get(self.qn("w:val"))) if sz is not None else default

    def _rpr(self, proto, size, bold=False, italic=False, code=False):
        import copy
        rpr = self._el("w:rPr")
        rf = proto.find(".//" + self.qn("w:rFonts"))
        rf = copy.deepcopy(rf) if rf is not None else self._el("w:rFonts")
        if code:
            rf.set(self.qn("w:ascii"), "Consolas")
            rf.set(self.qn("w:hAnsi"), "Consolas")
        rpr.append(rf)
        if bold:
            rpr.append(self._el("w:b"))
            rpr.append(self._el("w:bCs"))
        if italic:
            rpr.append(self._el("w:i"))
            rpr.append(self._el("w:iCs"))
        if size:
            rpr.append(self._el("w:sz", val=size))
            rpr.append(self._el("w:szCs", val=size))
        return rpr

    def _para(self, proto, text, size=None, bold=False, italic=False, keep_num=False):
        """A copy of proto's paragraph settings with new text (Markdown **bold** and `code`)."""
        import copy
        size = size or self._size(proto)
        p = self._el("w:p")
        ppr = copy.deepcopy(proto.find(self.qn("w:pPr")))
        if ppr is None:
            ppr = self._el("w:pPr")
        if not keep_num:
            for n in ppr.findall(self.qn("w:numPr")):
                ppr.remove(n)
        for r in ppr.findall(self.qn("w:rPr")):
            ppr.remove(r)
        ppr.append(self._rpr(proto, size, bold, italic))
        p.append(ppr)
        for t, b, code in inline_runs(text):
            r = self._el("w:r")
            r.append(self._rpr(proto, size, bold or b, italic, code))
            te = self._el("w:t")
            te.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            te.text = t
            r.append(te)
            p.append(r)
        return p

    def _decimal_abstract(self):
        try:
            numbering = self.doc.part.numbering_part.element
        except Exception:
            return None
        qn = self.qn
        for a in numbering.findall(qn("w:abstractNum")):
            lvl = a.find(qn("w:lvl"))
            fmt = lvl.find(qn("w:numFmt")) if lvl is not None else None
            if fmt is not None and fmt.get(qn("w:val")) == "decimal" and lvl.find(qn("w:pStyle")) is None:
                ind = lvl.find(".//" + qn("w:ind"))
                if ind is not None and ind.get(qn("w:left")) == "720":
                    return a.get(qn("w:abstractNumId"))
        return None

    def _new_num(self):
        """A numbering instance that starts at 1 (each numbered list restarts)."""
        qn = self.qn
        numbering = self.doc.part.numbering_part.element
        ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
        nid = max(ids or [0]) + 1
        num = self._el("w:num", numId=nid)
        num.append(self._el("w:abstractNumId", val=self.decimal))
        ov = self._el("w:lvlOverride", ilvl=0)
        ov.append(self._el("w:startOverride", val=1))
        num.append(ov)
        numbering.append(num)
        return nid

    # -- content --
    def header(self, title, doc_type, created, revised):
        """Header band: 'KB ARTICLE or SOP: Name', 'Created:', 'Revised:'."""
        qn = self.qn
        for part in self.doc.part.package.iter_parts():
            if "/word/header" not in str(part.partname):
                continue
            ts = list(part.element.iter(qn("w:t")))
            for t in ts:
                if t.text == "KB ARTICLE":
                    t.text = doc_type
                elif t.text and t.text.strip() == "or SOP":
                    t.text = ""
                elif t.text == "Name":
                    t.text = title
                elif t.text and re.match(r"^\d{4}-\d{2}-\d{2}$", t.text.strip()):
                    t.text = created
                elif t.text and t.text.startswith("Revised:"):
                    t.text = "Revised: {0}".format(revised or "YYYY-MM-DD")

    def heading2(self, text, first):
        if not first and self.rule is not None:
            import copy
            self._append(copy.deepcopy(self.rule))
        self._append(self._para(self.heading, text, bold=True))
        self.list_num = None

    def heading3(self, text):
        self._append(self._para(self.heading, text, size=26, bold=True))
        self.list_num = None

    def paragraph(self, text, italic=False, size=None):
        self._append(self._para(self.text, text, italic=italic, size=size))

    def bullets(self, items):
        for it in items:
            self._append(self._para(self.bullet, it, keep_num=True))

    def numbered(self, items):
        if self.decimal is None:
            return self.bullets(items)
        if self.list_num is None:  # a screenshot between steps keeps the numbering going
            self.list_num = self._new_num()
        qn = self.qn
        for it in items:
            p = self._para(self.bullet, it, keep_num=True)
            p.find(".//" + qn("w:numId")).set(qn("w:val"), str(self.list_num))
            self._append(p)

    def callout(self, kind, text):
        fill = {"warning": "FFF2CC"}.get(kind, "DEEAF6")
        p = self._para(self.text, "**{0}:** {1}".format(kind.title(), text))
        ppr = p.find(self.qn("w:pPr"))
        bdr = self._el("w:pBdr")
        bdr.append(self._el("w:left", val="single", sz=18, space=6, color="4472C4" if kind != "warning" else "BF9000"))
        ppr.insert(0, bdr)
        ppr.insert(1, self._el("w:shd", val="clear", color="auto", fill=fill))
        self._append(p)

    def table(self, rows):
        import copy
        qn = self.qn
        if not rows:
            return
        tbl = copy.deepcopy(self.tbl_proto)
        trs = tbl.findall(qn("w:tr"))
        head_tr, body_tr = trs[0], trs[1] if len(trs) > 1 else trs[0]
        for tr in trs:
            tbl.remove(tr)
        ncols = max(len(r) for r in rows)
        grid = tbl.find(qn("w:tblGrid"))
        total = sum(int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol")))
        for g in list(grid):
            grid.remove(g)
        for _ in range(ncols):
            grid.append(self._el("w:gridCol", w=total // ncols))
        for ri, row in enumerate(rows):
            tr = copy.deepcopy(head_tr if ri == 0 else body_tr)
            tcs = tr.findall(qn("w:tc"))
            while len(tcs) < ncols:
                tcs[-1].addnext(copy.deepcopy(tcs[-1]))
                tcs = tr.findall(qn("w:tc"))
            for extra in tcs[ncols:]:
                tr.remove(extra)
            for ci, tc in enumerate(tr.findall(qn("w:tc"))):
                proto = tc.find(qn("w:p"))
                for p in tc.findall(qn("w:p")):
                    tc.remove(p)
                tc.append(self._para(proto, row[ci] if ci < len(row) else "",
                                     size=self._size(proto, 24), bold=(ri == 0)))
            tbl.append(tr)
        self._append(tbl)
        self._append(self._para(self.text, "", size=12))  # space after the table

    def picture(self, path, width_in, center=True):
        from docx.shared import Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        self.doc.add_picture(path, width=Inches(width_in))  # lands just before sectPr, in order
        if center:
            self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    def finish(self):
        import copy
        if self.rule is not None:
            self._append(copy.deepcopy(self.rule))
        if self.closing is not None:
            self._append(copy.deepcopy(self.closing))


def build_docx(meta, blocks, guide_dir, out_path):
    template = find_template()
    if not template:
        return _build_docx_plain(meta, blocks, guide_dir, out_path)
    kb = KBTemplate(_open_docx(template))
    title = meta.get("button", "Guide")
    kb.header(title, meta.get("doc_type", "KB ARTICLE"), meta.get("created") or meta.get("updated", ""),
              meta.get("updated", ""))
    # Status (Draft / tested) is kept in the guide's Revision History table, not a line here.
    first = True
    for kind, data in blocks:
        if kind == "h":
            level, text = data
            if level == 1:
                continue
            if level == 2:
                kb.heading2(text, first)
                first = False
            else:
                kb.heading3(text)
        elif kind == "p":
            kb.paragraph(data)
        elif kind == "ul":
            kb.bullets(data)
        elif kind == "ol":
            kb.numbered(data)
        elif kind == "callout":
            kb.callout(*data)
        elif kind == "table":
            kb.table(data)
        elif kind == "img":
            caption, rel = data
            p = rel if os.path.isabs(rel) else os.path.join(guide_dir, rel)
            is_icon = os.path.basename(p).startswith("icon")
            if os.path.exists(p):
                kb.picture(p, 0.4 if is_icon else 6.5, center=not is_icon)
                if not is_icon:
                    kb.paragraph(caption, italic=True, size=20)
            else:
                kb.paragraph("(Insert image here: {0})".format(caption), italic=True)
    kb.finish()
    kb.doc.save(out_path)
    return os.path.basename(template)


def _build_docx_plain(meta, blocks, guide_dir, out_path):
    """No template in guides/_template: plain Word styles."""
    import docx
    from docx.shared import Inches
    doc = docx.Document()
    doc.add_paragraph(meta.get("button", "Guide"), style="Title")
    for kind, data in blocks:
        if kind == "h" and data[0] > 1:
            doc.add_paragraph(data[1], style="Heading {0}".format(data[0] - 1))
        elif kind == "p":
            doc.add_paragraph(re.sub(r"\*\*|`", "", data))
        elif kind in ("ol", "ul"):
            for item in data:
                doc.add_paragraph(re.sub(r"\*\*|`", "", item),
                                  style="List Number" if kind == "ol" else "List Bullet")
        elif kind == "callout":
            doc.add_paragraph("{0}: {1}".format(data[0].title(), re.sub(r"\*\*|`", "", data[1])))
        elif kind == "table" and data:
            t = doc.add_table(rows=len(data), cols=max(len(r) for r in data))
            t.style = "Table Grid"
            for ri, row in enumerate(data):
                for ci, c in enumerate(row):
                    t.cell(ri, ci).text = re.sub(r"\*\*|`", "", c)
        elif kind == "img":
            p = data[1] if os.path.isabs(data[1]) else os.path.join(guide_dir, data[1])
            if os.path.exists(p):
                doc.add_picture(p, width=Inches(0.4 if os.path.basename(p).startswith("icon") else 6.0))
            else:
                doc.add_paragraph("[Screenshot needed: {0}]".format(data[0]))
    doc.save(out_path)
    return None


# ---------- HTML (OneNote) ----------

def _html_inline(text):
    out = []
    for t, bold, code in inline_runs(text):
        t = html.escape(t)
        out.append("<b>{0}</b>".format(t) if bold else "<code>{0}</code>".format(t) if code else t)
    return "".join(out)


def build_html(meta, blocks, guide_dir):
    h = ["<html><head><meta charset='utf-8'><title>{0}</title></head><body>".format(
        html.escape(meta.get("button", "Guide"))),
        "<h1>{0}</h1>".format(html.escape(meta.get("button", "Guide")))]
    count = 0  # numbered steps carry on past screenshots until the next heading
    for kind, data in blocks:
        if kind == "h":
            count = 0
            if data[0] > 1:
                h.append("<h{0}>{1}</h{0}>".format(data[0], _html_inline(data[1])))
        elif kind == "p":
            h.append("<p>{0}</p>".format(_html_inline(data)))
        elif kind in ("ol", "ul"):
            start = " start='{0}'".format(count + 1) if kind == "ol" and count else ""
            h.append("<{0}{1}>{2}</{0}>".format(kind, start, "".join(
                "<li>{0}</li>".format(_html_inline(x)) for x in data)))
            if kind == "ol":
                count += len(data)
        elif kind == "callout":
            h.append("<p style='background:#fff4ce;padding:4px'><b>{0}:</b> {1}</p>".format(
                data[0].title(), _html_inline(data[1])))
        elif kind == "table":
            rows = []
            for ri, row in enumerate(data):
                tag = "th" if ri == 0 else "td"
                rows.append("<tr>{0}</tr>".format("".join(
                    "<{0} style='border:1px solid #999;padding:3px'>{1}</{0}>".format(tag, _html_inline(c)) for c in row)))
            h.append("<table style='border-collapse:collapse'>{0}</table>".format("".join(rows)))
        elif kind == "img":
            caption, rel = data
            p = rel if os.path.isabs(rel) else os.path.join(guide_dir, rel)
            if os.path.exists(p) and not os.path.basename(p).startswith("icon"):
                h.append("<p><img src='{0}' alt='{1}' width='600'/><br/><i>{1}</i></p>".format(
                    html.escape(p.replace(os.sep, "/")), html.escape(caption)))
            elif not os.path.exists(p):
                h.append("<p><i>(Insert image here: {0})</i></p>".format(html.escape(caption)))
    h = _merge_steps(h)
    h.append("</body></html>")
    return "\n".join(h)


def _merge_steps(parts):
    """OneNote ignores <ol start>, so keep each run of numbered steps in ONE <ol>: a screenshot
    note or bullet list between two steps goes inside the step before it, and the next <ol>
    continues the same list."""
    out = []
    for part in parts:
        prev = out[-1] if out else ""
        if prev.startswith("<ol") and prev.endswith("</li></ol>"):
            if part.startswith("<ol start="):
                out[-1] = prev[:-len("</ol>")] + part[part.index(">") + 1:]
                continue
            if part.startswith("<ul>") or part.startswith("<p><i>(Insert image here"):
                inner = part[3:-4] if part.startswith("<p>") else part
                sep = "<br/>" if part.startswith("<p>") else ""
                out[-1] = prev[:-len("</li></ol>")] + sep + inner + "</li></ol>"
                continue
        out.append(part)
    return out


# ---------- commands ----------

def guide_dirs():
    if not os.path.isdir(GUIDES):
        return []
    return sorted(d for d in os.listdir(GUIDES)
                  if not d.startswith(("_", ".")) and d not in ("common", "build")
                  and os.path.exists(os.path.join(GUIDES, d, "guide.md")))


def check():
    buttons = find_buttons()
    have = {}
    for d in guide_dirs():
        with io.open(os.path.join(GUIDES, d, "guide.md"), encoding="utf-8") as f:
            have[split_front_matter(f.read())[0].get("button", "")] = d
    missing = sorted(b for b in buttons if b not in have)
    orphans = sorted(d for b, d in have.items() if b not in buttons)
    print("{0} buttons, {1} guides".format(len(buttons), len(have)))
    for b in missing:
        print("  no guide:      {0}  ({1} > {2})".format(b, buttons[b]["tab"], buttons[b]["panel"]))
    for d in orphans:
        print("  no button for: guides/{0}".format(d))
    return 0 if not orphans else 1


def new(button):
    buttons = find_buttons()
    if button not in buttons:
        print("No button named '{0}'. Buttons: {1}".format(button, ", ".join(sorted(buttons))))
        return 1
    d = os.path.join(GUIDES, slugify(button))
    if os.path.exists(os.path.join(d, "guide.md")):
        print("Already exists: {0}".format(d))
        return 1
    os.makedirs(os.path.join(d, "img"))
    for name in ("guide.md", "shots.md"):
        with io.open(os.path.join(TEMPLATE_DIR, name.replace(".md", "_template.md")), encoding="utf-8") as f:
            text = f.read().replace("BUTTON NAME", button)
        with io.open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(text)
    print("Started guides/{0}/".format(slugify(button)))
    return 0


def build(only=None):
    buttons = find_buttons()
    if not os.path.isdir(BUILD):
        os.makedirs(BUILD)
    for d in guide_dirs():
        if only and d != only:
            continue
        gdir = os.path.join(GUIDES, d)
        meta, blocks = assemble(os.path.join(gdir, "guide.md"), buttons, os.path.join(GUIDES, "common"))
        name = meta.get("button", d)
        template = build_docx(meta, blocks, gdir, os.path.join(BUILD, "{0} - Guide.docx".format(name)))
        with io.open(os.path.join(BUILD, d + ".html"), "w", encoding="utf-8") as f:
            f.write(build_html(meta, blocks, gdir))
        print("built {0}  (template: {1})".format(name, template or "none, plain Word styles"))
    return 0


def main(argv):
    if argv[:1] == ["--check"]:
        return check()
    if argv[:1] == ["--new"] and len(argv) > 1:
        return new(" ".join(argv[1:]))
    return build(argv[0] if argv else None)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
