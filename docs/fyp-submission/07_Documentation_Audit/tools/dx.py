"""Edit a .docx in place while keeping its own formatting: new content is cloned from existing content.

Paragraphs and tables are addressed by the P/T numbers in the dump.py listing of the ORIGINAL file.
All lookups are taken before any edit, so the numbers stay valid while editing.
"""
import copy

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Emu
from docx.table import Table
from docx.text.paragraph import Paragraph

EMU_PER_DXA = 635


class Doc:
    def __init__(self, path):
        self.d = Document(path)
        self.P, self.T = {}, {}
        pi = ti = 0
        for child in self.d.element.body.iterchildren():
            tag = child.tag.split("}")[1]
            if tag == "p":
                self.P[pi] = child
                pi += 1
            elif tag == "tbl":
                self.T[ti] = child
                ti += 1

    def save(self, path):
        self.d.save(path)

    # ------------------------------------------------------------ paragraphs
    def para(self, el):
        return Paragraph(el, self.d._body)

    @staticmethod
    def put_text(p_el, text):
        """Replace a paragraph's text, keeping the first run's formatting. "**x**: y" style not needed:
        a leading "Label:" that was bold in the original stays bold when the new text has a colon."""
        runs = [r for r in p_el.findall(qn("w:r")) if r.find(qn("w:t")) is not None]
        for h in p_el.findall(qn("w:hyperlink")):
            p_el.remove(h)
        if not runs:
            r = p_el.makeelement(qn("w:r"), {})
            p_el.append(r)
            runs = [r]
        first, rest = runs[0], runs[1:]

        def fill(run, value):
            for c in list(run):
                if c.tag in (qn("w:t"), qn("w:tab"), qn("w:br")):
                    run.remove(c)
            for i, line in enumerate(value.split("\n")):
                if i:
                    run.append(run.makeelement(qn("w:br"), {}))
                t = run.makeelement(qn("w:t"), {})
                t.text = line
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                run.append(t)

        def bold(run):
            pr = run.find(qn("w:rPr"))
            b = None if pr is None else pr.find(qn("w:b"))
            return b is not None and b.get(qn("w:val")) not in ("0", "false")

        plain = next((r for r in rest if not bold(r)), None)
        # the original label ends with ":" or "." ("Server setup. ", "Source: ")
        original = "".join(t.text or "" for t in first.iter(qn("w:t"))).rstrip()
        sep = ". " if original.endswith(".") else ": "
        if bold(first) and plain is not None and len(original) < 60 and sep in text and len(text.split(sep, 1)[0]) < 60:
            label, body = text.split(sep, 1)
            fill(first, label + sep)
            fill(plain, body)
            keep = {first, plain}
        else:
            fill(first, text)
            keep = {first}
        for r in rest:
            if r not in keep:
                p_el.remove(r)

    def set(self, i, text):
        self.put_text(self.P[i], text)

    def after(self, anchor, template, text=None):
        """Insert a copy of paragraph `template` (number or element) after element `anchor`."""
        t = self.P[template] if isinstance(template, int) else template
        a = self.P[anchor] if isinstance(anchor, int) else anchor
        new = copy.deepcopy(t)
        pr = new.find(qn("w:pPr"))
        if pr is not None and pr.find(qn("w:sectPr")) is not None:
            pr.remove(pr.find(qn("w:sectPr")))
        if text is not None:
            self.put_text(new, text)
        a.addnext(new)
        return new

    def remove(self, el):
        el = self.P[el] if isinstance(el, int) else el
        pr = el.find(qn("w:pPr"))
        if pr is not None and pr.find(qn("w:sectPr")) is not None:
            for r in el.findall(qn("w:r")):
                el.remove(r)
        else:
            el.getparent().remove(el)

    def picture(self, p_el, image, width_emu=None, max_height_emu=None):
        """Replace the paragraph's content with one inline picture."""
        for c in list(p_el):
            if c.tag != qn("w:pPr"):
                p_el.remove(c)
        para = self.para(p_el)
        shape = para.add_run().add_picture(image)
        w = width_emu or 5943600
        ratio = shape.height / shape.width
        h = int(w * ratio)
        if max_height_emu and h > max_height_emu:
            h, w = max_height_emu, int(max_height_emu / ratio)
        shape.width, shape.height = Emu(w), Emu(h)
        return p_el

    # ------------------------------------------------------------ tables
    def cell_text(self, tc, text):
        ps = tc.findall(qn("w:p"))
        lines = str(text).split("\n")
        while len(ps) < len(lines):
            new = copy.deepcopy(ps[-1])
            ps[-1].addnext(new)
            ps.append(new)
        for p, line in zip(ps, lines):
            self.put_text(p, line)
        for p in ps[len(lines):]:
            tc.remove(p)

    def rows(self, i_or_el, data, header=None, start=1):
        """Replace the body rows of a table with `data`, cycling the original body rows (banding)."""
        tbl = self.T[i_or_el] if isinstance(i_or_el, int) else i_or_el
        trs = tbl.findall(qn("w:tr"))
        if header:
            for tc, v in zip(trs[0].findall(qn("w:tc")), header):
                self.cell_text(tc, v)
        patterns = trs[start:start + 2] or trs[-1:]
        patterns = [copy.deepcopy(x) for x in patterns]
        for tr in trs[start:]:
            tbl.remove(tr)
        for n, row in enumerate(data):
            tr = copy.deepcopy(patterns[n % len(patterns)])
            tcs = tr.findall(qn("w:tc"))
            if len(row) != len(tcs):
                raise ValueError(f"row has {len(row)} values, table has {len(tcs)} cells: {row}")
            for tc, v in zip(tcs, row):
                self.cell_text(tc, v)
            tbl.append(tr)
        return tbl

    def new_table(self, anchor, template, header, data, widths):
        """Clone a table's style after `anchor` with a different column count. widths are in inches."""
        src = self.T[template] if isinstance(template, int) else template
        a = self.P[anchor] if isinstance(anchor, int) else anchor
        tbl = copy.deepcopy(src)
        trs = tbl.findall(qn("w:tr"))
        n = len(header)

        def shape(tr):
            tcs = tr.findall(qn("w:tc"))
            while len(tcs) < n:
                new = copy.deepcopy(tcs[-1])
                tcs[-1].addnext(new)
                tcs.append(new)
            for tc in tcs[n:]:
                tr.remove(tc)
            for tc, w in zip(tr.findall(qn("w:tc")), widths):
                pr = tc.find(qn("w:tcPr"))
                if pr is not None:
                    for span in pr.findall(qn("w:gridSpan")):
                        pr.remove(span)
                    tw = pr.find(qn("w:tcW"))
                    if tw is not None:
                        tw.set(qn("w:w"), str(int(w * 1440)))
                        tw.set(qn("w:type"), "dxa")
        for tr in trs:
            shape(tr)
        grid = tbl.find(qn("w:tblGrid"))
        for g in list(grid):
            grid.remove(g)
        for w in widths:
            g = grid.makeelement(qn("w:gridCol"), {qn("w:w"): str(int(w * 1440))})
            grid.append(g)
        a.addnext(tbl)
        self.rows(tbl, data, header=header)
        return tbl
