# -*- coding: utf-8 -*-
"""Build the tool guides from guides/<slug>/guide.md into Word and OneNote-ready HTML.

Runs at home in CPython 3 (not in Revit). Needs python-docx: pip install python-docx

    python tools/build_guides.py                 build every guide
    python tools/build_guides.py deploy-models   build one guide (by slug)
    python tools/build_guides.py --check         list buttons without a guide, guides without a button
    python tools/build_guides.py --new "Deploy Models"   start a guide from the template

Output goes to guides/build/ (git-ignored):
    <Tool Name> - Guide.docx    fills the firm MBI Procedure template in guides/_template (any
                                .docx/.dotx; MBI_template.* first); plain Word styles if there's none
    <slug>.html                 for OneNote (images referenced from the guide's img/ folder)

The "Where it is" section is written by this script from the button's folder
(<Tab>.tab/<Panel>.panel/<Button>.pushbutton), so moving a button only needs a rebuild.

guide.md format: a front matter block, then a limited Markdown:
    ---
    button: Deploy Models
    doc_name: ...            (optional: Word file name when one button has several guides)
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


def location_block(button, buttons):
    """Where the button is on the ribbon: a line plus its icon (goes under Scope)."""
    b = buttons.get(button)
    if not b:
        return [("callout", ("warning", "Button '{0}' not found in the extensions.".format(button)))]
    return [("p", "**Where it is:** **{0}** tab > **{1}** panel > **{2}**".format(b["tab"], b["panel"], button)),
            ("img", ("{0} button".format(button), os.path.join(b["path"], "icon.png")))]


def assemble(guide_path, buttons, common_dir):
    """(meta, blocks) for one guide, with includes expanded and 'Where it is' inserted
    right after the Scope heading (or before the first table/heading if there's no Scope)."""
    with io.open(guide_path, encoding="utf-8") as f:
        meta, body = split_front_matter(f.read())
    blocks = parse_blocks(expand_includes(body, common_dir))
    idx = next((n + 1 for n, (k, d) in enumerate(blocks) if k == "h" and d[0] == 2
                and d[1].lower() == "scope"), None)
    if idx is None:
        idx = next((n for n, (k, d) in enumerate(blocks) if k == "h" and d[0] == 2), len(blocks))
    loc = location_block(meta.get("button", ""), buttons)
    return meta, blocks[:idx] + loc + blocks[idx:]


def split_cell(text):
    """A table cell's text -> [(kind, text)]: '<br>' starts a new paragraph, '- ' a bullet."""
    out = []
    for part in re.split(r"<br\s*/?>", text):
        part = part.strip()
        if not part:
            continue
        if part.startswith("- "):
            out.append(("bullet", part[2:].strip()))
        else:
            out.append(("p", part))
    return out or [("p", "")]


def steps_table(rows):
    """Header + rows of a Procedure Steps table -> [(no, activity, who, description, docs)]."""
    out = []
    for r in rows[1:]:
        r = list(r) + [""] * (5 - len(r))
        out.append(tuple(r[:5]))
    return out


def revisions(blocks):
    """Rows of the guide's Revision History table (without the header), or []."""
    seen = False
    for kind, data in blocks:
        if kind == "h":
            seen = data[1].strip().lower() == "revision history"
        elif seen and kind == "table":
            return [list(r) + [""] * (4 - len(r)) for r in data[1:]]
    return []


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


class ProcTemplate(object):
    """Fills the firm "MBI Procedure Template" (CPMS): cover tables (Document Status, Revision
    History, Review and Approval), then 1 Purpose, 2 Scope, 3 Definitions, 4 Procedure Steps
    (4.1 box-and-wire diagram, 4.2 step chart, then any further 4.x sections), 5 Supporting
    Documents and the END OF DOCUMENT line. Every paragraph, table and box is a copy of the
    template's own, so the guide looks like the template. Raises if the layout isn't found."""

    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

    def __init__(self, doc):
        from docx.oxml.ns import qn
        self.qn = qn
        self.doc = doc
        body = doc.element.body
        kids = list(body)
        paras = [c for c in kids if c.tag == qn("w:p")]
        tables = [c for c in kids if c.tag == qn("w:tbl")]

        def need(what, item):
            if item is None:
                raise ValueError("Word template: can't find {0}; has the template's layout changed?".format(what))
            return item

        def first(pred):
            return next((p for p in paras if pred(p)), None)

        if len(tables) < 8:
            raise ValueError("Word template: expected 8 tables (cover, definitions, steps); found {0}".format(len(tables)))
        self.status, self.revs, self.approval, self.defs = tables[0], tables[1], tables[2], tables[3]
        self.box, self.chart = tables[4], tables[7]
        self.h1 = need("the 'Purpose' heading", first(lambda p: self.text(p) == "Purpose"))
        self.h2 = need("the 'Box and Wire Diagram' heading", first(lambda p: self.text(p) == "Box and Wire Diagram"))
        self.body_p = need("the text under 'Purpose'", self.h1.getnext())
        self.stepno = need("the 'Step No. / Activity' line", first(lambda p: self.text(p).startswith("Step No.")))
        arrow = self.box.getnext()
        self.arrow = need("the arrow under step box 1", arrow if arrow is not None and arrow.tag == qn("w:p") else None)
        self.end = need("the END OF DOCUMENT line", first(lambda p: "END OF DOCUMENT" in self.text(p)))
        self.sect = body.find(qn("w:sectPr"))
        prompt = first(lambda p: self.text(p).startswith("Please delete shaded prompts"))
        if prompt is not None:
            body.remove(prompt)
        # everything from the Purpose heading on is rebuilt from the guide
        start = kids.index(self.h1)
        for el in kids[start:]:
            if el is not self.sect:
                body.remove(el)
        self.list_num = None

    # -- helpers --
    def text(self, el):
        return "".join(t.text or "" for t in el.iter(self.qn("w:t"))).strip()

    def _el(self, tag, **attrs):
        from docx.oxml import OxmlElement
        e = OxmlElement(tag)
        for k, v in attrs.items():
            e.set(self.qn("w:" + k), str(v))
        return e

    def _append(self, el):
        self.sect.addprevious(el)
        return el

    def _run(self, text, bold=False, italic=False, code=False, size_cs=True):
        r = self._el("w:r")
        rpr = self._el("w:rPr")
        if code:
            rpr.append(self._el("w:rFonts", ascii="Consolas", hAnsi="Consolas"))
        if bold:
            rpr.append(self._el("w:b"))
        if italic:
            rpr.append(self._el("w:i"))
        if size_cs:
            rpr.append(self._el("w:szCs", val=20))
        r.append(rpr)
        t = self._el("w:t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text
        r.append(t)
        return r

    def _fill(self, p, text, bold=False, italic=False):
        """Replace p's runs (and fields, bookmarks) with text; keeps its paragraph settings,
        drops the template's grey prompt highlighting and boxed-run border."""
        qn = self.qn
        for child in list(p):
            if child.tag != qn("w:pPr"):
                p.remove(child)
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            for rpr in ppr.findall(qn("w:rPr")):
                for bad in ("w:highlight", "w:shd", "w:bdr", "w:strike"):
                    for x in rpr.findall(qn(bad)):
                        rpr.remove(x)
        for t, b, code in inline_runs(text):
            p.append(self._run(t, bold=bold or b, italic=italic, code=code))
        return p

    def _para(self, proto, text, **kw):
        import copy
        return self._fill(copy.deepcopy(proto), text, **kw)

    def _set_label(self, tc, label, value):
        """A cover cell 'Label: value' with the form field replaced by plain text."""
        qn = self.qn
        p = tc.find(qn("w:p"))
        for child in list(p):
            if child.tag != qn("w:pPr"):
                p.remove(child)
        p.append(self._run(label + " ", bold=True))
        p.append(self._run(value))

    # -- cover page --
    def cover(self, title, date, revision, status, department, owner, revs):
        qn = self.qn
        for part in self.doc.part.package.iter_parts():
            if "/word/header" in str(part.partname):
                for t in part.element.iter(qn("w:t")):
                    if t.text and t.text.strip() == "Enter Document Title":
                        t.text = title
                        rpr = t.getparent().find(qn("w:rPr"))
                        if rpr is not None:  # drop the grey placeholder shading
                            for bad in ("w:highlight", "w:shd"):
                                for x in rpr.findall(qn(bad)):
                                    rpr.remove(x)
        for tc in self.status.iter(qn("w:tc")):
            txt = self.text(tc)
            if txt.startswith("Title:"):
                self._set_label(tc, "Title:", title)
            elif txt.startswith("Effective Date"):
                self._set_label(tc, "Effective Date:", date)
            elif txt.startswith("Revision No"):
                self._set_label(tc, "Revision No.:", revision)
            elif txt.startswith("Status:"):
                self._set_label(tc, "Status:", status)
            elif txt.startswith("Accountable Department") and department:
                self._set_label(tc, "Accountable Department:", department)
        if owner:
            for tc in self.approval.iter(qn("w:tc")):
                if self.text(tc).startswith("Document Owner"):
                    self._set_label(tc, "Document Owner:", owner)
        if revs:
            import copy
            trs = self.revs.findall(qn("w:tr"))
            proto = trs[1]
            for tr in trs[1:]:
                self.revs.remove(tr)
            for row in revs:
                tr = copy.deepcopy(proto)
                for tc, val in zip(tr.findall(qn("w:tc")), row):
                    self._fill(tc.find(qn("w:p")), val)
                self.revs.append(tr)

    # -- body --
    def heading1(self, text):
        self._append(self._para(self.h1, text))
        self.list_num = None

    def heading2(self, text):
        self._append(self._para(self.h2, text))
        self.list_num = None

    def paragraph(self, text, italic=False):
        self._append(self._para(self.body_p, text, italic=italic))

    def bullets(self, items, numbered=False):
        """Indented like body text, with a bullet or the step number typed in front."""
        qn = self.qn
        for i, it in enumerate(items, 1):
            p = self._para(self.body_p, it)
            ppr = p.find(qn("w:pPr"))
            if ppr is None:
                ppr = self._el("w:pPr")
                p.insert(0, ppr)
            ind = self._el("w:ind", left=1080, hanging=360)
            ppr.insert(1 if ppr.find(qn("w:pStyle")) is not None else 0, ind)
            p.insert(1, self._run("{0}.\t".format(i) if numbered else u"•\t"))
            self._append(p)

    def callout(self, kind, text):
        self.paragraph("**{0}:** {1}".format(kind.title(), text))

    def table(self, rows):
        """Any table, in the style of the template's Definitions table."""
        import copy
        qn = self.qn
        if not rows:
            return
        tbl = copy.deepcopy(self.defs)
        trs = tbl.findall(qn("w:tr"))
        head, proto = trs[0], trs[1]
        for tr in trs:
            tbl.remove(tr)
        ncols = max(len(r) for r in rows)
        total = 10080
        grid = tbl.find(qn("w:tblGrid"))
        for g in list(grid):
            grid.remove(g)
        widths = [total // ncols] * ncols
        if ncols == 2:
            widths = [2700, 7380]
        for w in widths:
            grid.append(self._el("w:gridCol", w=w))
        for ri, row in enumerate(rows):
            tr = copy.deepcopy(head if ri == 0 else proto)
            tcs = tr.findall(qn("w:tc"))
            while len(tcs) < ncols:
                tcs[-1].addnext(copy.deepcopy(tcs[-1]))
                tcs = tr.findall(qn("w:tc"))
            for extra in tcs[ncols:]:
                tr.remove(extra)
            for ci, tc in enumerate(tr.findall(qn("w:tc"))):
                tcw = tc.find(qn("w:tcPr")).find(qn("w:tcW"))
                tcw.set(qn("w:w"), str(widths[ci]))
                tcw.set(qn("w:type"), "dxa")
                self._cell(tc, row[ci] if ci < len(row) else "")
            tbl.append(tr)
        self._append(tbl)
        self._append(self._para(self.body_p, ""))

    def _cell(self, tc, text, bold=False):
        """Fill a cell from guide text: '<br>' = new paragraph, '- ' = bullet (CPMS Cellbullet1)."""
        import copy
        qn = self.qn
        ps = tc.findall(qn("w:p"))
        body_proto = ps[0]
        bullet_proto = next((p for p in ps if p.find(".//" + qn("w:pStyle")) is not None
                             and "bullet" in p.find(".//" + qn("w:pStyle")).get(qn("w:val")).lower()), None)
        for p in ps:
            tc.remove(p)
        for kind, txt in split_cell(text):
            if kind == "bullet" and bullet_proto is not None:
                tc.append(self._para(bullet_proto, txt))
            elif kind == "bullet":
                tc.append(self._para(body_proto, u"• " + txt))
            else:
                italic = txt.startswith("(Insert image here")
                tc.append(self._para(body_proto, txt, bold=bold, italic=italic))

    def steps(self, rows):
        """4.1 box-and-wire diagram + 4.2 step chart from the guide's Procedure Steps table."""
        import copy
        qn = self.qn
        steps = steps_table(rows)
        self.heading2("Box and Wire Diagram")
        self.paragraph("The steps at a glance. Each one is described in the step chart (4.2).")
        self._append(copy.deepcopy(self.stepno))
        for i, (no, act, who, desc, docs) in enumerate(steps):
            box = copy.deepcopy(self.box)
            tcs = box.findall(".//" + qn("w:tc"))
            self._fill(tcs[0].find(qn("w:p")), no, bold=True)
            self._fill(tcs[1].find(qn("w:p")), act, bold=True)
            self._append(box)
            if i < len(steps) - 1:
                self._append(copy.deepcopy(self.arrow))
        self._append(self._para(self.body_p, ""))
        self.heading2("Step Chart")
        chart = copy.deepcopy(self.chart)
        trs = chart.findall(qn("w:tr"))
        head, proto = trs[0], trs[1]
        for tr in trs[1:]:
            chart.remove(tr)
        # the template's header has a struck-through mark on its first cell: drop it
        for strike in head.iter(qn("w:strike")):
            strike.getparent().remove(strike)
        for no, act, who, desc, docs in steps:
            tr = copy.deepcopy(proto)
            tcs = tr.findall(qn("w:tc"))
            ps = tcs[0].findall(qn("w:p"))
            self._fill(ps[0], "{0}.".format(no.rstrip(".")), bold=True)
            for extra in ps[2:]:
                tcs[0].remove(extra)
            self._fill(ps[1], act)
            self._cell(tcs[1], who)
            self._cell(tcs[2], desc)
            self._cell(tcs[3], docs)
            chart.append(tr)
        self._append(chart)
        self._append(self._para(self.body_p, ""))

    def picture(self, path, width_in, center=False):
        from docx.shared import Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        self.doc.add_picture(path, width=Inches(width_in))  # lands just before sectPr, in order
        p = self.doc.paragraphs[-1]
        p.paragraph_format.left_indent = Inches(0.5)
        if center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def finish(self):
        import copy
        self._append(copy.deepcopy(self.end))


def build_docx(meta, blocks, guide_dir, out_path):
    template = find_template()
    if not template:
        return _build_docx_plain(meta, blocks, guide_dir, out_path)
    doc = _open_docx(template)
    pt = ProcTemplate(doc)
    revs = revisions(blocks)
    title = meta.get("title") or "{0}: Firm Tools Beta guide".format(meta.get("button", "Guide"))
    updated = (meta.get("updated") or "").replace("-", "/")
    revision = revs[-1][0] if revs else "1"
    for r in revs:
        r[3] = r[3].replace("-", "/")
    pt.cover(title, updated or "yyyy/mm/dd", revision, meta.get("status", "Draft"),
             meta.get("department", ""), meta.get("owner", ""), revs)
    section = ""
    steps_done = False
    for kind, data in blocks:
        if kind == "h":
            level, text = data
            if level == 1:
                continue
            section = text.strip().lower()
            if section == "revision history":
                continue
            if level == 2:
                pt.heading1(text)
            else:
                pt.heading2(text)
        elif section == "revision history":
            continue
        elif kind == "p":
            pt.paragraph(data, italic=data.startswith("(Insert image here"))
        elif kind == "ul":
            pt.bullets(data)
        elif kind == "ol":
            pt.bullets(data, numbered=True)
        elif kind == "callout":
            pt.callout(*data)
        elif kind == "table":
            if section == "procedure steps" and not steps_done:
                pt.steps(data)
                steps_done = True
            else:
                pt.table(data)
        elif kind == "img":
            caption, rel = data
            p = rel if os.path.isabs(rel) else os.path.join(guide_dir, rel)
            is_icon = os.path.basename(p).startswith("icon")
            if os.path.exists(p):
                pt.picture(p, 0.4 if is_icon else 6.0, center=not is_icon)
                if not is_icon:
                    pt.paragraph(caption, italic=True)
            else:
                pt.paragraph("(Insert image here: {0})".format(caption), italic=True)
    pt.finish()
    doc.save(out_path)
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


def _html_cell(text):
    parts = []
    for kind, txt in split_cell(text):
        inner = _html_inline(txt)
        if txt.startswith("(Insert image here"):
            inner = "<i>{0}</i>".format(inner)
        parts.append(u"• " + inner if kind == "bullet" else inner)
    return "<br/>".join(parts)


TD = "border:1px solid #999;padding:4px;vertical-align:top"
TH = TD + ";background:#D9D9D9;text-align:left"


def build_html(meta, blocks, guide_dir):
    """OneNote-ready HTML in the order of the Word guide: Purpose, Scope, Definitions, Procedure
    Steps (one table: step, activity, who, description, supporting documents), Supporting
    Documents, Revision History last."""
    h = ["<html><head><meta charset='utf-8'><title>{0}</title></head><body>".format(
        html.escape(meta.get("button", "Guide")))]
    for kind, data in blocks:
        if kind == "h":
            if data[0] > 1:
                h.append("<h{0}>{1}</h{0}>".format(data[0] - 1, _html_inline(data[1])))
        elif kind == "p":
            inner = _html_inline(data)
            h.append("<p>{0}</p>".format("<i>{0}</i>".format(inner) if data.startswith("(Insert image") else inner))
        elif kind in ("ol", "ul"):
            h.append("<{0}>{1}</{0}>".format(kind, "".join(
                "<li>{0}</li>".format(_html_inline(x)) for x in data)))
        elif kind == "callout":
            h.append("<p><b>{0}:</b> {1}</p>".format(data[0].title(), _html_inline(data[1])))
        elif kind == "table":
            rows = []
            for ri, row in enumerate(data):
                style, tag = (TH, "th") if ri == 0 else (TD, "td")
                rows.append("<tr>{0}</tr>".format("".join(
                    "<{0} style='{1}'>{2}</{0}>".format(tag, style, _html_cell(c)) for c in row)))
            h.append("<table style='border-collapse:collapse'>{0}</table>".format("".join(rows)))
        elif kind == "img":
            caption, rel = data
            p = rel if os.path.isabs(rel) else os.path.join(guide_dir, rel)
            if os.path.exists(p) and not os.path.basename(p).startswith("icon"):
                h.append("<p><img src='{0}' alt='{1}' width='600'/><br/><i>{1}</i></p>".format(
                    html.escape(p.replace(os.sep, "/")), html.escape(caption)))
            elif not os.path.exists(p):
                h.append("<p><i>(Insert image here: {0})</i></p>".format(html.escape(caption)))
    h.append("</body></html>")
    return "\n".join(h)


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
        # doc_name: for a button with more than one guide (one per job), e.g. "View Templates - Add View Filters"
        name = meta.get("doc_name") or meta.get("button", d)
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
