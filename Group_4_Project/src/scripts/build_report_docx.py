r"""Build the Group 4 course project report (.docx) from Report_Template_v2.docx.

Usage (from repository root):
    .\.venv\Scripts\python.exe -X utf8 -B scripts/build_report_docx.py --regenerate-fig1
"""

from __future__ import annotations

import argparse
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
TEMPLATE = REPO / "docs" / "Report_Template_v2.docx"
OUT_DOCX = REPO / "docs" / "Group4_Report_Draft_v1.docx"
DEFAULT_FIG1 = REPO / "output" / "report" / "fig1_workflow.png"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"

def w_tag(name): return f"{{{W_NS}}}{name}"
def r_tag(name): return f"{{{R_NS}}}{name}"
def wp_tag(name): return f"{{{WP_NS}}}{name}"
def a_tag(name): return f"{{{A_NS}}}{name}"
def pic_tag(name): return f"{{{PIC_NS}}}{name}"

ET.register_namespace("w", W_NS)
ET.register_namespace("r", R_NS)
ET.register_namespace("wp", WP_NS)
ET.register_namespace("a", A_NS)
ET.register_namespace("pic", PIC_NS)
ET.register_namespace("mc", MC_NS)

NAVY_HEX = "102F50"
ICE_HEX = "EDF4F7"
ROW_ALT_HEX = "F7FAFC"
RULE_HEX = "C5D3DD"
INK_HEX = "142E44"

BODY_PT = 10.0

class DocxBuilder:
    def __init__(self, template_path: Path):
        self.template_path = template_path
        self.images = []
        self.next_rid = 10
        self.next_docpr_id = 100
        self.elements = []

    def add_image_asset(self, img_path: Path):
        with Image.open(img_path) as im:
            w_px, h_px = im.size
        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        media_name = f"image{len(self.images) + 1}.png"
        self.images.append((rid, media_name, img_path, w_px, h_px))
        return rid, w_px, h_px

    def _run(self, text, bold=False, italic=False, size_pt=BODY_PT, color=None, font="Times New Roman", vert=None):
        r = ET.Element(w_tag("r"))
        rPr = ET.SubElement(r, w_tag("rPr"))
        if font:
            rf = ET.SubElement(rPr, w_tag("rFonts"))
            for k in ("ascii", "hAnsi", "eastAsia", "cs"):
                rf.set(w_tag(k), font)
        if bold:
            ET.SubElement(rPr, w_tag("b"))
            ET.SubElement(rPr, w_tag("bCs"))
        if italic:
            ET.SubElement(rPr, w_tag("i"))
            ET.SubElement(rPr, w_tag("iCs"))
        if color:
            c = ET.SubElement(rPr, w_tag("color"))
            c.set(w_tag("val"), color)
        if size_pt is not None:
            half = str(int(round(size_pt * 2)))
            sz = ET.SubElement(rPr, w_tag("sz"))
            sz.set(w_tag("val"), half)
            szCs = ET.SubElement(rPr, w_tag("szCs"))
            szCs.set(w_tag("val"), half)
        if vert in ("subscript", "superscript"):
            va = ET.SubElement(rPr, w_tag("vertAlign"))
            va.set(w_tag("val"), vert)
        t = ET.SubElement(r, w_tag("t"))
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text
        return r

    def add_p(self, segments, style=None, align=None, space_before=None, space_after=None, line=None,
              keep_next=False, keep_lines=False, left_indent=None, hanging=None):
        p = ET.Element(w_tag("p"))
        pPr = ET.SubElement(p, w_tag("pPr"))
        if style:
            ps = ET.SubElement(pPr, w_tag("pStyle"))
            ps.set(w_tag("val"), style)
        if keep_next:
            ET.SubElement(pPr, w_tag("keepNext"))
        if keep_lines:
            ET.SubElement(pPr, w_tag("keepLines"))
        if any(x is not None for x in (space_before, space_after, line)):
            sp = ET.SubElement(pPr, w_tag("spacing"))
            if space_before is not None: sp.set(w_tag("before"), str(space_before))
            if space_after is not None: sp.set(w_tag("after"), str(space_after))
            if line is not None:
                sp.set(w_tag("line"), str(line))
                sp.set(w_tag("lineRule"), "auto")
        if left_indent is not None or hanging is not None:
            ind = ET.SubElement(pPr, w_tag("ind"))
            if left_indent is not None: ind.set(w_tag("left"), str(left_indent))
            if hanging is not None: ind.set(w_tag("hanging"), str(hanging))
        if align:
            jc = ET.SubElement(pPr, w_tag("jc"))
            jc.set(w_tag("val"), align)

        if isinstance(segments, str):
            p.append(self._run(segments))
        else:
            for seg in segments:
                if isinstance(seg, str):
                    p.append(self._run(seg))
                elif isinstance(seg, dict):
                    p.append(self._run(**seg))
                else:
                    txt = seg[0]
                    b = seg[1] if len(seg) > 1 else False
                    it = seg[2] if len(seg) > 2 else False
                    sz = seg[3] if len(seg) > 3 else BODY_PT
                    col = seg[4] if len(seg) > 4 else None
                    fnt = seg[5] if len(seg) > 5 else "Times New Roman"
                    vt = seg[6] if len(seg) > 6 else None
                    p.append(self._run(txt, bold=b, italic=it, size_pt=sz, color=col, font=fnt, vert=vt))
        self.elements.append(p)
        return p

    def add_title(self, text):
        self.add_p([(text, True, False, 16.5, NAVY_HEX)], style="Title", align="center", space_before=0, space_after=60, line=240)

    def add_subtitle_group(self, text):
        self.add_p([(text, True, False, 10.0, "333333")], align="center", space_before=0, space_after=50, line=225)

    def add_h1(self, text):
        self.add_p([(text, True, False, 12.5, NAVY_HEX)], style="Heading1", space_before=130, space_after=48, keep_next=True, keep_lines=True)

    def add_h2(self, text):
        self.add_p([(text, True, False, 11.0, "000000")], style="Heading2", space_before=95, space_after=40, keep_next=True, keep_lines=True)

    def add_h3(self, text):
        self.add_p([(text, True, False, 10.2, NAVY_HEX)], space_before=75, space_after=30, line=240, keep_next=True, keep_lines=True)

    def add_body(self, segments, space_after=50):
        self.add_p(segments, align="both", space_before=0, space_after=space_after, line=238)

    def add_bullet(self, lead_bold, segments_or_text, space_after=34):
        segs = [("• ", True, False, BODY_PT, NAVY_HEX)]
        if lead_bold:
            segs.append((lead_bold, True, False, BODY_PT, None))
        if isinstance(segments_or_text, str):
            segs.append((segments_or_text, False, False, BODY_PT, None))
        else:
            segs.extend(segments_or_text)
        self.add_p(segs, align="both", space_before=0, space_after=space_after, line=235, left_indent=290, hanging=160)

    def add_code_block(self, lines):
        tbl = ET.Element(w_tag("tbl"))
        tblPr = ET.SubElement(tbl, w_tag("tblPr"))
        tw = ET.SubElement(tblPr, w_tag("tblW")); tw.set(w_tag("w"), "9024"); tw.set(w_tag("type"), "dxa")
        jc = ET.SubElement(tblPr, w_tag("jc")); jc.set(w_tag("val"), "center")
        borders = ET.SubElement(tblPr, w_tag("tblBorders"))
        for side in ("top", "bottom", "left", "right"):
            b = ET.SubElement(borders, w_tag(side))
            b.set(w_tag("val"), "single"); b.set(w_tag("sz"), "4"); b.set(w_tag("color"), RULE_HEX)
        grid = ET.SubElement(tbl, w_tag("tblGrid"))
        gc = ET.SubElement(grid, w_tag("gridCol")); gc.set(w_tag("w"), "9024")
        tr = ET.SubElement(tbl, w_tag("tr"))
        trPr = ET.SubElement(tr, w_tag("trPr"))
        ET.SubElement(trPr, w_tag("cantSplit"))
        tc = ET.SubElement(tr, w_tag("tc"))
        tcPr = ET.SubElement(tc, w_tag("tcPr"))
        tcw = ET.SubElement(tcPr, w_tag("tcW")); tcw.set(w_tag("w"), "9024"); tcw.set(w_tag("type"), "dxa")
        shd = ET.SubElement(tcPr, w_tag("shd")); shd.set(w_tag("val"), "clear"); shd.set(w_tag("fill"), "F4F6F8")
        mar = ET.SubElement(tcPr, w_tag("tcMar"))
        for side, val in (("top", "60"), ("bottom", "60"), ("left", "110"), ("right", "110")):
            m = ET.SubElement(mar, w_tag(side)); m.set(w_tag("w"), val); m.set(w_tag("type"), "dxa")
        for idx, ln in enumerate(lines):
            p = ET.SubElement(tc, w_tag("p"))
            pPr = ET.SubElement(p, w_tag("pPr"))
            sp = ET.SubElement(pPr, w_tag("spacing")); sp.set(w_tag("before"), "0"); sp.set(w_tag("after"), "15" if idx < len(lines) - 1 else "0"); sp.set(w_tag("line"), "215"); sp.set(w_tag("lineRule"), "auto")
            p.append(self._run(ln, size_pt=8.0, color=INK_HEX, font="Consolas"))
        self.elements.append(tbl)
        self.add_p("", space_before=0, space_after=45, line=100)

    def add_page_break(self):
        p = ET.Element(w_tag("p"))
        r = ET.SubElement(p, w_tag("r"))
        br = ET.SubElement(r, w_tag("br"))
        br.set(w_tag("type"), "page")
        self.elements.append(p)

    def add_member_table(self, members):
        total_w = 9024
        col_w = total_w // len(members)
        tbl = ET.Element(w_tag("tbl"))
        tblPr = ET.SubElement(tbl, w_tag("tblPr"))
        tw = ET.SubElement(tblPr, w_tag("tblW")); tw.set(w_tag("w"), str(total_w)); tw.set(w_tag("type"), "dxa")
        jc = ET.SubElement(tblPr, w_tag("jc")); jc.set(w_tag("val"), "center")
        borders = ET.SubElement(tblPr, w_tag("tblBorders"))
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b = ET.SubElement(borders, w_tag(side)); b.set(w_tag("val"), "nil")
        tl = ET.SubElement(tblPr, w_tag("tblLayout")); tl.set(w_tag("val"), "fixed")
        grid = ET.SubElement(tbl, w_tag("tblGrid"))
        for _ in members:
            gc = ET.SubElement(grid, w_tag("gridCol")); gc.set(w_tag("w"), str(col_w))
        tr = ET.SubElement(tbl, w_tag("tr"))
        for name, sid in members:
            tc = ET.SubElement(tr, w_tag("tc"))
            tcPr = ET.SubElement(tc, w_tag("tcPr"))
            tcw = ET.SubElement(tcPr, w_tag("tcW")); tcw.set(w_tag("w"), str(col_w)); tcw.set(w_tag("type"), "dxa")
            p = ET.SubElement(tc, w_tag("p"))
            pPr = ET.SubElement(p, w_tag("pPr"))
            sp = ET.SubElement(pPr, w_tag("spacing")); sp.set(w_tag("before"), "10"); sp.set(w_tag("after"), "50"); sp.set(w_tag("line"), "220"); sp.set(w_tag("lineRule"), "auto")
            jc_p = ET.SubElement(pPr, w_tag("jc")); jc_p.set(w_tag("val"), "center")
            p.append(self._run(name, bold=True, size_pt=10.0))
            r_br = ET.SubElement(p, w_tag("r"))
            ET.SubElement(r_br, w_tag("br"))
            p.append(self._run(f"Student ID: {sid}", size_pt=9.0, color="444444"))
        self.elements.append(tbl)
        p_rule = ET.Element(w_tag("p"))
        pPr = ET.SubElement(p_rule, w_tag("pPr"))
        pBdr = ET.SubElement(pPr, w_tag("pBdr"))
        btm = ET.SubElement(pBdr, w_tag("bottom")); btm.set(w_tag("val"), "single"); btm.set(w_tag("sz"), "8"); btm.set(w_tag("space"), "2"); btm.set(w_tag("color"), NAVY_HEX)
        sp = ET.SubElement(pPr, w_tag("spacing")); sp.set(w_tag("before"), "0"); sp.set(w_tag("after"), "85"); sp.set(w_tag("line"), "80"); sp.set(w_tag("lineRule"), "auto")
        self.elements.append(p_rule)

    def add_figure(self, img_path: Path, caption_label: str, caption_text: str, width_inches=5.55, max_height_inches=None):
        rid, w_px, h_px = self.add_image_asset(img_path)
        cx_in = width_inches
        cy_in = width_inches * (h_px / w_px)
        if max_height_inches is not None and cy_in > max_height_inches:
            scale = max_height_inches / cy_in
            cy_in *= scale
            cx_in *= scale
        cx = int(round(cx_in * 914400))
        cy = int(round(cy_in * 914400))
        docpr_id = self.next_docpr_id
        self.next_docpr_id += 1

        p = ET.Element(w_tag("p"))
        pPr = ET.SubElement(p, w_tag("pPr"))
        ET.SubElement(pPr, w_tag("keepNext"))
        sp = ET.SubElement(pPr, w_tag("spacing")); sp.set(w_tag("before"), "60"); sp.set(w_tag("after"), "25"); sp.set(w_tag("line"), "220"); sp.set(w_tag("lineRule"), "auto")
        jc = ET.SubElement(pPr, w_tag("jc")); jc.set(w_tag("val"), "center")

        r = ET.SubElement(p, w_tag("r"))
        drawing = ET.SubElement(r, w_tag("drawing"))
        inline = ET.SubElement(drawing, wp_tag("inline"))
        for attr in ("distT", "distB", "distL", "distR"):
            inline.set(attr, "0")
        extent = ET.SubElement(inline, wp_tag("extent")); extent.set("cx", str(cx)); extent.set("cy", str(cy))
        eff = ET.SubElement(inline, wp_tag("effectExtent"))
        for attr in ("l", "t", "r", "b"): eff.set(attr, "0")
        docPr = ET.SubElement(inline, wp_tag("docPr")); docPr.set("id", str(docpr_id)); docPr.set("name", caption_label)
        cNv = ET.SubElement(inline, wp_tag("cNvGraphicFramePr"))
        locks = ET.SubElement(cNv, a_tag("graphicFrameLocks")); locks.set("noChangeAspect", "1")
        graphic = ET.SubElement(inline, a_tag("graphic"))
        gdata = ET.SubElement(graphic, a_tag("graphicData")); gdata.set("uri", PIC_NS)
        pic = ET.SubElement(gdata, pic_tag("pic"))
        nvPicPr = ET.SubElement(pic, pic_tag("nvPicPr"))
        cNvPr = ET.SubElement(nvPicPr, pic_tag("cNvPr")); cNvPr.set("id", str(docpr_id + 1000)); cNvPr.set("name", img_path.name)
        ET.SubElement(nvPicPr, pic_tag("cNvPicPr"))
        blipFill = ET.SubElement(pic, pic_tag("blipFill"))
        blip = ET.SubElement(blipFill, a_tag("blip")); blip.set(r_tag("embed"), rid)
        stretch = ET.SubElement(blipFill, a_tag("stretch"))
        ET.SubElement(stretch, a_tag("fillRect"))
        spPr = ET.SubElement(pic, pic_tag("spPr"))
        xfrm = ET.SubElement(spPr, a_tag("xfrm"))
        off = ET.SubElement(xfrm, a_tag("off")); off.set("x", "0"); off.set("y", "0")
        ext = ET.SubElement(xfrm, a_tag("ext")); ext.set("cx", str(cx)); ext.set("cy", str(cy))
        prstGeom = ET.SubElement(spPr, a_tag("prstGeom")); prstGeom.set("prst", "rect")
        ET.SubElement(prstGeom, a_tag("avLst"))

        self.elements.append(p)
        self.add_p(
            [(f"{caption_label}. ", True, False, 8.6, NAVY_HEX), (caption_text, False, False, 8.6, "222222")],
            style="Caption", align="both", space_before=20, space_after=80, line=218
        )

    def add_table(self, caption_label, caption_text, headers, rows, col_widths, alignments=None, font_size=8.0, bold_rows=None, keep_together=False):
        bold_rows = set(bold_rows or [])
        if alignments is None:
            alignments = ["left"] * len(headers)
        self.add_p(
            [(f"{caption_label}. ", True, False, 8.8, NAVY_HEX), (caption_text, False, False, 8.8, "222222")],
            style="Caption", align="both", space_before=70, space_after=35, line=218, keep_next=True
        )

        total_w = sum(col_widths)
        tbl = ET.Element(w_tag("tbl"))
        tblPr = ET.SubElement(tbl, w_tag("tblPr"))
        tw = ET.SubElement(tblPr, w_tag("tblW")); tw.set(w_tag("w"), str(total_w)); tw.set(w_tag("type"), "dxa")
        jc = ET.SubElement(tblPr, w_tag("jc")); jc.set(w_tag("val"), "center")
        borders = ET.SubElement(tblPr, w_tag("tblBorders"))
        for side, val, sz, col in [
            ("top", "single", "12", NAVY_HEX),
            ("bottom", "single", "12", NAVY_HEX),
            ("left", "nil", "0", "auto"),
            ("right", "nil", "0", "auto"),
            ("insideV", "nil", "0", "auto"),
            ("insideH", "single", "4", "E1E8EE"),
        ]:
            b = ET.SubElement(borders, w_tag(side))
            b.set(w_tag("val"), val)
            if val != "nil":
                b.set(w_tag("sz"), sz)
                b.set(w_tag("color"), col)
        tl = ET.SubElement(tblPr, w_tag("tblLayout")); tl.set(w_tag("val"), "fixed")

        grid = ET.SubElement(tbl, w_tag("tblGrid"))
        for cw in col_widths:
            gc = ET.SubElement(grid, w_tag("gridCol")); gc.set(w_tag("w"), str(cw))

        # Header row
        tr_h = ET.SubElement(tbl, w_tag("tr"))
        trPr_h = ET.SubElement(tr_h, w_tag("trPr"))
        ET.SubElement(trPr_h, w_tag("cantSplit"))
        ET.SubElement(trPr_h, w_tag("tblHeader"))
        for h_txt, cw, al in zip(headers, col_widths, alignments):
            tc = ET.SubElement(tr_h, w_tag("tc"))
            tcPr = ET.SubElement(tc, w_tag("tcPr"))
            tcw = ET.SubElement(tcPr, w_tag("tcW")); tcw.set(w_tag("w"), str(cw)); tcw.set(w_tag("type"), "dxa")
            tcBdr = ET.SubElement(tcPr, w_tag("tcBorders"))
            btm = ET.SubElement(tcBdr, w_tag("bottom")); btm.set(w_tag("val"), "single"); btm.set(w_tag("sz"), "8"); btm.set(w_tag("color"), NAVY_HEX)
            shd = ET.SubElement(tcPr, w_tag("shd")); shd.set(w_tag("val"), "clear"); shd.set(w_tag("fill"), ICE_HEX)
            mar = ET.SubElement(tcPr, w_tag("tcMar"))
            for side, val in (("top", "40"), ("bottom", "40"), ("left", "65"), ("right", "65")):
                m = ET.SubElement(mar, w_tag(side)); m.set(w_tag("w"), val); m.set(w_tag("type"), "dxa")
            va = ET.SubElement(tcPr, w_tag("vAlign")); va.set(w_tag("val"), "center")
            p = ET.SubElement(tc, w_tag("p"))
            pPr = ET.SubElement(p, w_tag("pPr"))
            if keep_together:
                ET.SubElement(pPr, w_tag("keepNext"))
            sp = ET.SubElement(pPr, w_tag("spacing")); sp.set(w_tag("before"), "0"); sp.set(w_tag("after"), "0"); sp.set(w_tag("line"), "210"); sp.set(w_tag("lineRule"), "auto")
            jc_p = ET.SubElement(pPr, w_tag("jc")); jc_p.set(w_tag("val"), al)
            p.append(self._run(h_txt, bold=True, size_pt=font_size, color=NAVY_HEX))

        # Body rows
        for ri, row in enumerate(rows):
            tr = ET.SubElement(tbl, w_tag("tr"))
            trPr = ET.SubElement(tr, w_tag("trPr"))
            ET.SubElement(trPr, w_tag("cantSplit"))
            is_bold = ri in bold_rows
            fill_hex = ROW_ALT_HEX if (ri % 2 == 1) else None
            for cell_val, cw, al in zip(row, col_widths, alignments):
                tc = ET.SubElement(tr, w_tag("tc"))
                tcPr = ET.SubElement(tc, w_tag("tcPr"))
                tcw = ET.SubElement(tcPr, w_tag("tcW")); tcw.set(w_tag("w"), str(cw)); tcw.set(w_tag("type"), "dxa")
                if fill_hex:
                    shd = ET.SubElement(tcPr, w_tag("shd")); shd.set(w_tag("val"), "clear"); shd.set(w_tag("fill"), fill_hex)
                mar = ET.SubElement(tcPr, w_tag("tcMar"))
                for side, val in (("top", "24"), ("bottom", "24"), ("left", "65"), ("right", "65")):
                    m = ET.SubElement(mar, w_tag(side)); m.set(w_tag("w"), val); m.set(w_tag("type"), "dxa")
                va = ET.SubElement(tcPr, w_tag("vAlign")); va.set(w_tag("val"), "center")
                p = ET.SubElement(tc, w_tag("p"))
                pPr = ET.SubElement(p, w_tag("pPr"))
                if keep_together and ri < len(rows) - 1:
                    ET.SubElement(pPr, w_tag("keepNext"))
                sp = ET.SubElement(pPr, w_tag("spacing")); sp.set(w_tag("before"), "0"); sp.set(w_tag("after"), "0"); sp.set(w_tag("line"), "210"); sp.set(w_tag("lineRule"), "auto")
                jc_p = ET.SubElement(pPr, w_tag("jc")); jc_p.set(w_tag("val"), al)
                p.append(self._run(str(cell_val), bold=is_bold, size_pt=font_size, color="111111"))

        self.elements.append(tbl)
        self.add_p("", space_before=0, space_after=50, line=80)

    def save(self, out_path: Path):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(self.template_path, "r") as zin:
            doc_root = ET.fromstring(zin.read("word/document.xml"))
            ign_key = f"{{{MC_NS}}}Ignorable"
            if ign_key in doc_root.attrib:
                del doc_root.attrib[ign_key]
            body = doc_root.find(w_tag("body"))
            sectPr = body.find(w_tag("sectPr"))
            for child in list(body):
                if child is not sectPr:
                    body.remove(child)
            for el in self.elements:
                body.insert(len(body) - 1, el)

            new_doc_xml = ET.tostring(doc_root, encoding="utf-8", xml_declaration=True)
            decoded = new_doc_xml.decode("utf-8")
            assert "\u2014" not in decoded, "Found em-dash in document XML!"
            assert "\u2013" not in decoded, "Found en-dash in document XML!"

            ct_xml = zin.read("[Content_Types].xml").decode("utf-8")
            if 'Extension="png"' not in ct_xml:
                ct_xml = ct_xml.replace(
                    '<Default Extension="jpeg" ContentType="image/jpeg"/>',
                    '<Default Extension="jpeg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/>'
                )

            rels_root = ET.fromstring(zin.read("word/_rels/document.xml.rels"))
            rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
            ET.register_namespace("", rel_ns)
            for rid, media_name, _, _, _ in self.images:
                rel = ET.SubElement(rels_root, f"{{{rel_ns}}}Relationship")
                rel.set("Id", rid)
                rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image")
                rel.set("Target", f"media/{media_name}")
            new_rels_xml = ET.tostring(rels_root, encoding="utf-8", xml_declaration=True)

            with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if item.filename == "word/document.xml":
                        zout.writestr(item, new_doc_xml)
                    elif item.filename == "[Content_Types].xml":
                        zout.writestr(item, ct_xml.encode("utf-8"))
                    elif item.filename == "word/_rels/document.xml.rels":
                        zout.writestr(item, new_rels_xml)
                    else:
                        zout.writestr(item, zin.read(item.filename))
                for _, media_name, src_path, _, _ in self.images:
                    zout.write(src_path, f"word/media/{media_name}")


def m_it(t): return (t, False, True, BODY_PT, None, "Times New Roman", None)
def m_sub(t): return (t, False, False, BODY_PT, None, "Times New Roman", "subscript")
def m_sup(t): return (t, False, False, BODY_PT, None, "Times New Roman", "superscript")


def build_report(
    template_path: Path = TEMPLATE,
    out_docx: Path = OUT_DOCX,
    fig1_path: Path = DEFAULT_FIG1,
    regenerate_fig1: bool = False,
) -> Path:
    if regenerate_fig1 or not fig1_path.exists():
        script_dir = str(Path(__file__).resolve().parent)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        from build_report_fig1 import generate_fig1

        generate_fig1(out_path=fig1_path)
    doc = DocxBuilder(template_path)

    # === TITLE & MEMBERS ===
    doc.add_title("Behind the Steam Thumbs-Up: Multilingual Topic Mining, Cross-Language Comparisons, and Recommendation Analysis Across 50 PC Games")
    doc.add_subtitle_group("AIAA 3111 Data Mining Course Project Report  |  Group 4")
    doc.add_member_table([
        ("Wenjun Lu", "50026004"),
        ("Xunzhi Cai", "50027462"),
        ("Zihan Lin", "50027371"),
    ])

    # =========================================================================
    # 1. INTRODUCTION
    # =========================================================================
    doc.add_h1("1. Introduction")
    doc.add_body(
        "Digital game storefronts such as Steam condense player feedback into a binary recommendation indicator "
        "(thumbs-up or thumbs-down) alongside coarse store genre tags. Although aggregate approval rates summarize "
        "overall reception, they obscure the concrete experiential dimensions driving player satisfaction or "
        "frustration. A 75% approval rating can reflect strong narrative praise offset by technical crashes in one "
        "game, or enjoyable co-op play undercut by monetization complaints in another. Moreover, English and "
        "Simplified Chinese represent two of Steam's largest review communities, and players post reviews after "
        "widely varying playtimes ranging from under an hour to thousands of hours."
    )
    doc.add_body(
        "Using a SHA-256 frozen bilingual corpus of 19,486 English and Simplified Chinese reviews across 50 PC games "
        "(183-day window: May 2 to November 1, 2026), we examine five research questions: "
        "(RQ1) what primary themes recur across games, genres, and languages; "
        "(RQ2) how review themes associate with recommendation odds after controlling for game, language, and playtime; "
        "(RQ3) how topic detection coverage, theme composition, recommendation rates, and theme-recommendation "
        "associations differ between Simplified Chinese and English source reviews within identical games; "
        "(RQ4) how review-time playtime relates to recommendation tendency and topic emphasis; and "
        "(RQ5) whether mined topics improve out-of-fold predictive accuracy beyond structured covariates, after "
        "formally auditing whether author overlap supports personalized game recommendation."
    )
    doc.add_body(
        "A central methodological lesson of our workflow is that document-level topic models break down on noisy "
        "game reviews: monolingual TF-IDF + NMF models cannot align topics across languages, while document-level "
        "multilingual embeddings (BGE-M3) group generic praise, memes, and multi-aspect essays together. Informed by "
        "a label-blind two-reviewer audit of 300 reviews and 30 candidate clusters, we redesigned topic mining at the "
        "fragment level (34,491 fragments including repaired long-review and checklist templates) with explicit "
        "generic-praise rejection and strict isolation from recommendation and playtime labels. Our four main "
        "contributions are:"
    )
    doc.add_bullet(
        "Reproducible bilingual dataset and audit layer: ",
        "A SHA-256 frozen corpus (19,486 reviews, 50 games, 10 curated genres), non-destructive cleaning flags "
        "(master, association, and fitting cohorts), and full metadata documenting four partial Chinese samples "
        "and regional store fallbacks."
    )
    doc.add_bullet(
        "Audited multilingual fragment topic pipeline: ",
        "Empirical benchmarking of NMF, document BGE-M3 clustering (KMeans, Ward, Average), and fragment BGE-M3 "
        "clustering, selecting K=10 via resampling stability on the Nov 18 7,269 fit fragments (held-out ARI 0.750) "
        "before carrying those centers and 37 multilingual seeds into the Nov 25 34,491-fragment structured delivery "
        "covering eight themes (T01 to T08) across 5,301 evidenced reviews (27.2% all; 3,996 / 20.5% fit)."
    )
    doc.add_bullet(
        "Within-game statistical inference with 11 to 16 robustness checks per RQ: ",
        "Using game fixed-effects cluster-robust logit and paired-game bootstrapping, we show that Performance & bugs "
        "(T03, OR=0.75) was strongly associated with lower recommendation odds while Visuals & sound (T05, OR=1.31) "
        "and Story (T04, OR=1.12) were associated with higher odds (all 14/14 continuous checks); Chinese reviews "
        "emphasize bugs (+15.1 pp) and content (+8.5 pp) more and visuals (-14.0 pp) less than English reviews; and "
        "middle-playtime reviews have higher adjusted recommendation odds than low-playtime reviews (OR=1.39)."
    )
    doc.add_bullet(
        "Feasibility-gated predictive validation: ",
        "We formally reject personalized recommendation due to extreme author sparsity (98.52% single-game authors) "
        "and show under author-grouped 5-fold CV that adding all eight topic weights raises Balanced Accuracy by "
        "+7.97 pp (LogReg) to +9.46 pp (HGB; +9.93 pp on unseen games), with T03, T04, and T05 each yielding "
        "significant standalone single-topic gains (while total 8-topic gains cannot be attributed solely to those three)."
    )

    # =========================================================================
    # 2. RELATED WORK
    # =========================================================================
    doc.add_h1("2. Related Work")
    doc.add_body(
        "Empirical software engineering research has demonstrated that PC game reviews differ systematically from "
        "mobile app reviews. Analyzing 6,224 Steam games, Lin et al. [1] characterized review volume dynamics, "
        "recurrent concern themes (bugs, content, pricing), and pre-review playtime, observing that Steam reviewers "
        "typically play substantially before posting. Separately, historical Steam datasets have been widely used for "
        "bundle recommendation [2], monotonic behavior chains on Australian Steam data [3], and sequential "
        "recommendation via a distinct Steam review set released with SASRec [4]. Those benchmarks focused primarily "
        "on English text or older catalogs; during setup we inspected the UCSD historical CS:GO records for appid 730 "
        "(3,759 raw records, 3,708 users, 51 exact duplicates, 742 missing year) solely for historical boundary checks "
        "and isolated live Counter-Strike 2 collection using 2023-09-27 00:00 UTC as an approximate cutoff."
    )
    doc.add_body(
        "Recent studies highlight cross-language differences in Steam reception. Ma and Jenkel [5] reported stronger "
        "anger in Simplified Chinese negative reviews relative to English reviews in their sample, while Yang and Xiao "
        "[6] used multilingual models to assist coding under researcher-defined codebooks and interpretation. Our RQ3 "
        "design contributes equal-weighted same-game comparisons supplemented by common UTC date-window checks (to "
        "reduce timing composition differences), paired with joint reporting of topic detection coverage alongside "
        "conditional topic weights among detected reviews so coverage gaps are never conflated with preference gaps."
    )
    doc.add_body(
        "For topic extraction, lexical decompositions such as Non-Negative Matrix Factorization (NMF) [7] and Latent "
        "Dirichlet Allocation (LDA) [8] offer interpretability within one language, but topic IDs from separate "
        "monolingual models lack natural cross-language correspondence. Neural sentence embeddings such as "
        "Sentence-BERT [9, 10] and BGE-M3 [12], as well as embedding-clustering pipelines like BERTopic (combining "
        "embeddings, clustering, and class-based TF-IDF) [11], bridge languages in a shared vector space, yet "
        "full-review clustering still entangles generic praise with multi-aspect essays. We combine NMF and BGE-M3 "
        "benchmarking with label-blind audit coding (Cohen's κ [13]), fragment-level resampling stability (Adjusted "
        "Rand Index [17]), cluster-robust finite-sample inference [14], and Holm-Bonferroni multiplicity correction [15]."
    )

    # =========================================================================
    # 3. PROBLEM FORMULATION
    # =========================================================================
    doc.add_h1("3. Problem Formulation")
    doc.add_body([
        "Let ", m_it("G"), " = {1, ..., 50} denote the purposive set of 50 Steam games and ", m_it("L"),
        " = {english, schinese} the two Steam API source-language filters. Each record ", m_it("i"),
        " in the frozen master dataset ", m_it("D"), m_sub("master"), " (", m_it("N"), " = 19,486) is a tuple (",
        m_it("r"), m_sub("i"), ", ", m_it("g"), m_sub("i"), ", ", m_it("u"), m_sub("i"), ", ", m_it("l"), m_sub("i"),
        ", ", m_it("x"), m_sub("i"), ", ", m_it("y"), m_sub("i"), ", ", m_it("t"), m_sub("i"), ", ", m_it("d"), m_sub("i"),
        "), where ", m_it("r"), m_sub("i"), " is the unique recommendationid, ", m_it("g"), m_sub("i"), " ∈ ", m_it("G"),
        " is the game appid, ", m_it("u"), m_sub("i"), " is the author steamid, ", m_it("l"), m_sub("i"), " ∈ ", m_it("L"),
        " is the API source language, ", m_it("x"), m_sub("i"), " is the review text, ", m_it("y"), m_sub("i"),
        " ∈ {0, 1} is the binary recommendation label (voted_up), ", m_it("t"), m_sub("i"),
        " ≥ 0 is playtime at review in minutes (converted to ", m_it("h"), m_sub("i"), " = ", m_it("t"), m_sub("i"),
        "/60 hours, with log-transformed playtime ", m_it("z"), m_sub("i"), " = log", m_sub("2"), "(1 + ", m_it("h"),
        m_sub("i"), ") in RQ2/RQ4 and ln(1 + ", m_it("h"), m_sub("i"), ") in RQ3/RQ5), and ", m_it("d"), m_sub("i"),
        " is the UTC creation date. Non-destructive cleaning defines three nested cohorts: ",
        m_it("D"), m_sub("master"), " (19,486), ", m_it("D"), m_sub("assoc"), " (19,395 canonical-author non-empty reviews), "
        "and ", m_it("D"), m_sub("fit"), " (13,149 deduplicated sufficient-information reviews)."
    ])
    doc.add_body([
        "Because individual reviews often discuss multiple aspects, texts are segmented into semantic fragments ",
        m_it("U"), " = {", m_it("s"), m_sub("1"), ", ..., ", m_it("s"), m_sub("M"), "} (", m_it("M"),
        " = 34,491 unique units) and mapped onto ", m_it("K"), " = 8 primary themes ", m_it("T"),
        " = {T01, ..., T08} strictly without accessing ", m_it("y"), m_sub("i"), " or ", m_it("t"), m_sub("i"),
        ". Aggregating matched fragment evidence yields an evidence indicator ", m_it("e"), m_sub("i"),
        " ∈ {0, 1} and, when ", m_it("e"), m_sub("i"), " = 1, a compositional topic weight vector ",
        ("w", True, True, BODY_PT), m_sub("i"), " = (", m_it("w"), m_sub("i,1"), ", ..., ", m_it("w"), m_sub("i,8"),
        ") satisfying ", m_it("w"), m_sub("i,k"), " ≥ 0 and ∑", m_sub("k"), " ", m_it("w"), m_sub("i,k"),
        " = 1. Unmatched reviews (", m_it("e"), m_sub("i"), " = 0) stay in an explicit no-evidence stratum. "
        "Our five objectives are:"
    ])
    doc.add_bullet("RQ1 (Prevalence): ", [
        "Estimate topic shares ", m_it("S"), m_sub("k"), " = (∑", m_sub("i:eᵢ=1"), " ", m_it("w"), m_sub("i,k"),
        ") / ∑", m_sub("i"), " ", m_it("e"), m_sub("i"), " across corpus, genre, game, and language strata, plus coverage ",
        m_it("C"), " = P(", m_it("e"), m_sub("i"), " = 1)."
    ])
    doc.add_bullet("RQ2 (Recommendation): ", [
        "Model P(", m_it("y"), m_sub("i"), " = 1 | ", m_it("g"), m_sub("i"), ", ", m_it("l"), m_sub("i"), ", ",
        m_it("z"), m_sub("i"), ", ", ("w", True, True, BODY_PT), m_sub("i"), ") via game fixed-effects logit with T01 "
        "(Gameplay) omitted as reference, reporting odds ratios (OR) per +10 pp weight shifted from T01 to theme ", m_it("k"), "."
    ])
    doc.add_bullet("RQ3 (Language Gaps): ", [
        "Across bilingual paired games ", m_it("G"), "*", ", estimate equal-weighted gaps Δ", m_sub("k"),
        " = (1/|", m_it("G"), "*|) ∑", m_sub("g∈G*"), " (mean", m_sub("g,ZH"), " - mean", m_sub("g,EN"), ") for "
        "coverage, recommendation, and topic shares, plus theme × language logit interactions."
    ])
    doc.add_bullet("RQ4 (Playtime): ", [
        "Estimate within-game associations of playtime tertiles (Low/Mid/High) and continuous log", m_sub("2"),
        "(1 + ", m_it("h"), m_sub("i"), ") with recommendation ", m_it("y"), m_sub("i"), " (in ", m_it("D"),
        m_sub("assoc"), ") and topic weights ", m_it("w"), m_sub("i,k"), " (for ", m_it("e"), m_sub("i"), " = 1)."
    ])
    doc.add_bullet("RQ5 (Predictive Validation): ", [
        "Audit cross-game author cardinality |{", m_it("g"), m_sub("i"), " : ", m_it("u"), m_sub("i"), " = ", m_it("u"),
        "}| to gate personalized recommendation vs. label prediction; then measure out-of-fold Balanced Accuracy, "
        "Macro-F1, and ROC-AUC gains from adding ", ("w", True, True, BODY_PT), m_sub("i"), " to (", m_it("g"),
        m_sub("i"), ", ", m_it("l"), m_sub("i"), ", ", m_it("z"), m_sub("i"), ") under author-grouped 5-fold CV."
    ])
    doc.add_body(
        "Scope boundaries: All estimates represent exploratory associations within the 50-game sample, not causal "
        "effects. Steam's language tag is an API collection filter rather than verified nationality, and RQ5 evaluates "
        "post-review label prediction (not pre-purchase recommendation)."
    )

    # =========================================================================
    # 4. METHODOLOGY
    # =========================================================================
    doc.add_h1("4. Methodology")
    doc.add_body(
        "Figure 1 summarizes our four-stage pipeline separating immutable data engineering, baseline benchmarking with "
        "a label-blind topic audit, fragment-level multilingual topic extraction, and within-game statistical and "
        "predictive modeling. Recommendation labels, votes, and playtime are strictly excluded from all cleaning, "
        "embedding, clustering, and seed-matching steps to prevent downstream label leakage."
    )
    doc.add_figure(
        fig1_path,
        "Figure 1",
        "Four-stage Steam review data mining workflow: (1) frozen bilingual data acquisition and cleaning; "
        "(2) monolingual NMF and document-level BGE-M3 baselines evaluated via a label-blind audit; (3) fragment-level "
        "BGE-M3 clustering and 8-theme structured weight construction; and (4) RQ1 to RQ5 inference and prediction.",
        width_inches=5.75
    )

    doc.add_h2("4.1 Data Acquisition, Freezing, Auditing, and Cleaning")
    doc.add_body(
        "Reviews were collected via Steam's official IUserReviewsService/GetAppReviews/v1 endpoint [18] (with "
        "rate-limit retries and legacy fallback only on HTTP 404/410) alongside Store appdetails snapshots across "
        "50 games (config/games_clustering.json), targeting 200 English and 200 Simplified Chinese reviews per game "
        "within a uniform 183-day window (2026-05-02 to 2026-11-01 UTC). scripts/freeze_data.py froze all 50 run "
        "directories with SHA-256 checksums (data/freeze_20261101/freeze_manifest.json). For Counter-Strike 2 "
        "(appid 730), reviews before 2023-09-27 UTC were excluded to avoid CS:GO mixing; for Path of Exile, an "
        "unsuccessful cc=cn store lookup transparently fell back to cc=us and was logged in game_meta.csv."
    )
    doc.add_body(
        "scripts/verify_data.py audited every game-language partition for ID uniqueness, CSV/JSONL parity, date "
        "bounds, playtime validity (>10 years flagged as outlier), endpoint health, and text anomalies. Without "
        "modifying frozen files, scripts/clean_reviews.py derived whitespace-normalized text (retaining case, "
        "negation, CJK text, and gaming slang), exact normalized-text duplicate groups with inverse-frequency "
        "weights (1/group_size), short-text flags (<10 chars), and language-specific low-information flags (<3 English "
        "words; <4 CJK characters and <3 English words for Simplified Chinese). scripts/build_metadata.py compiled "
        "same-game EN/ZH UTC overlap windows, official Steam genres, and curated project genres."
    )

    doc.add_h2("4.2 Iterative Topic Discovery and Label-Blind Audit")
    doc.add_bullet("Route A (Monolingual TF-IDF + NMF Baseline): ", [
        "Using ", m_it("D"), m_sub("fit"), " (7,145 EN; 6,004 ZH), separate English "
        "(word tokens) and Chinese (jieba) TF-IDF + NMF models were trained across ", m_it("K"), " ∈ {6, 10, 14} and seeds "
        "{17, 42} (12 runs). An aspect_v2 revision filtered game titles and generic filler words while keeping "
        "negations, normalizing factor scales and assigning weak/zero vectors to no_clear_theme. Independent "
        "monolingual topic IDs cannot be aligned across languages."
    ])
    doc.add_bullet(
        "Route B (Shared BGE-M3 Document Clustering): ",
        "All 19,392 non-empty reviews were encoded with BAAI/bge-m3 [12] (pinned revision 5617a9f6, 1024-d CLS "
        "pooling, L2-normalized, float32, up to 8,192 tokens without silent truncation). We benchmarked KMeans on "
        "13,145 lexical fit reviews (K ∈ {6, 10, 14}, seeds 17/42) and KMeans, Ward (Euclidean), and Average cosine "
        "linkage on a balanced 5,000-review subset (2,500 EN + 2,500 ZH), checking silhouette (common 1,500 subset), "
        "cluster balance, and post-hoc AMI against language, game, and recommendation labels."
    )
    doc.add_bullet(
        "Task 11 Label-Blind Audit & Adjudication: ",
        "Two reviewers (A-Cai and B-Lin) separately coded 300 stratified reviews (multi-label presence across 8 "
        "candidate aspects) and rated 30 anonymized candidate clusters (180 examples from EN NMF, ZH NMF, and shared "
        "BGE KMeans at K=10, seed=17) blind to machine labels and votes. Reviewer B used an AI pre-fill script "
        "followed by item-by-item manual review, whereas Reviewer A's files did not declare whether assistance was "
        "used (recorded as undeclared). Across the 300 reviews, 120 retained both submissions' agreement and 180 "
        "entered adjudication (128 with aspect disagreements or uncertainty); all 30 groups were reviewed (14 type "
        "disagreements, 18 rating disagreements) via split follow-up drafts (90 reviews, 15 groups each) to generate "
        "an AI-assisted rule adjudication (177 with aspects, 115 generic/no-aspect, 8 uncertain), for which only "
        "B-Lin's confirmation is recorded in the repository. Qualitative inspection of the candidate groups showed "
        "that 5 of 10 BGE document clusters were dominated by generic praise or multi-aspect essays, and 90 "
        "resampling plus 20 rework runs confirmed review-level embeddings could not separate compound reviews."
    )
    doc.add_bullet(
        "Fragment-Level Redesign (topics-v1-structured-exploratory-20261125): ",
        "Reviews were segmented into aspect-bearing fragments. An initial Nov 18 handoff of 8,979 deduplicated "
        "fragments (7,269 fit candidates) was encoded with the pinned BGE-M3 snapshot and evaluated via 10 stratified "
        "80% resamples per K (30 total across K ∈ {6, 8, 10}; held-out fragments may share source reviews with "
        "training fragments), selecting K=10 as most stable in mean resampling ARI on those 7,269 fit fragments. A "
        "Nov 25 structured-entry repair for long reviews and Steam checklist templates (e.g., 'Graphics: Beautiful', "
        "'Price: Worth the price') expanded the fragment pool to 34,491 units (7,016 original + 19,929 relaxed + "
        "7,546 new structural units). Carrying forward the Nov 18 K=10 cluster centers and 37 curated multilingual "
        "prototypes (with whole-fragment generic-praise rejection, nearest-cluster agreement, and similarity ≥ 0.65 / "
        "margin ≥ 0.06 on newly added structural units), matched fragments were aggregated into two review-level "
        "scopes within the same Nov 25 delivery: all_T01 to all_T08 (5,301 reviews, 27.2%) and fit_T01 to fit_T08 "
        "(3,996 reviews, 20.5%)."
    )

    doc.add_h2("4.3 Statistical Inference and Predictive Modeling Design")
    doc.add_body([
        "For RQ2, game fixed-effects logistic regressions include T02 to T08 weights (scaled by 10, omitting T01 as "
        "reference) alongside source language and log", m_sub("2"), "(1 + hours), so topic ORs represent shifting "
        "+10 pp weight from T01 to theme ", m_it("k"), " and the playtime term reflects doubling 1 + hours. "
        "Linear-programming checks verify absence of separation before estimation; unanimous-outcome games are "
        "dropped automatically. Inference uses game-clustered finite-sample sandwich SEs (t-quantiles, df = G-1) "
        "[14] and Holm-Bonferroni p-values [15], supplemented by discrete dominant-topic models."
    ])
    doc.add_body([
        "For RQ3, games require ≥50 eligible reviews/language for coverage and recommendation (48 games, 18,941 "
        "reviews) and ≥20 evidenced reviews/language for topic composition (47 games, 5,061 reviews). Equal-weighted "
        "within-game differences (ZH minus EN) are paired with 10,000 paired-game bootstraps (seed 20261119), "
        "Holm-adjusted paired t-tests, and direct theme × language fixed-effects logit interactions (adjusting for "
        "ln(1 + hours)). For RQ4, review-time playtime is modeled via within-game Low/Mid/High tertiles (ties placed "
        "conservatively in the lower group; testing Mid vs. Low and High vs. Low without a separate Mid-vs-High "
        "contrast) and continuous log", m_sub("2"), "(1 + hours) with P99 winsorization/trimming checks; theme shifts "
        "use game-clustered linear models. For RQ5, Task 19 evaluates supervised classifiers under author-grouped 5-fold "
        "CV (StratifiedGroupKFold by steamid; adjusting for ln(1 + hours)) with all supervised encoding, scaling, class "
        "balancing, and inner 3-fold tuning (LogReg C; HistGradientBoosting depth/leaf size) confined strictly inside "
        "outer training folds, using pre-constructed unsupervised topic weights built without recommendation labels; a "
        "cross-game check groups folds and resamples by game (baseline: genre, free status, language, playtime). "
        "Paired cluster bootstraps use 2,000 resamples for main BalAcc/Macro-F1, 1,000 for single-topic additions, "
        "and up to 500 for ROC-AUC."
    ])

    # =========================================================================
    # 5. EXPERIMENTS
    # =========================================================================
    doc.add_h1("5. Experiments")

    doc.add_h2("5.1 Dataset")
    doc.add_body(
        "The frozen corpus (freeze_20261101) covers 50 games across 10 curated genres: Action (19), Strategy (7), "
        "RPG (7), Survival (6), Adventure (3), Simulation (3), Horror (2), Platformer (1), Sandbox (1), and Fighting "
        "(1) (42 paid, 8 free-to-play). English met the 200-review target in all 50 games (10,000 reviews; 86.06% "
        "recommended), while Simplified Chinese met 200 in 46 games (9,486 reviews; 82.61% recommended). Four games "
        "had genuine low Chinese volume within the 183-day window: Path of Exile (22/200), Space Engineers (35/200), "
        "Civilization V (79/200), and Brawlhalla (150/200). Actual date coverage spans 1 to 183 days (median 8 days "
        "EN, 15 days ZH), motivating common-window checks. Review-time playtime across 19,395 eligible reviews is "
        "heavily right-skewed (median 42.6 h, P99 3,936.2 h, max 48,048.0 h; 614 duplicate within-game ties). "
        "Table 1 summarizes the corpus and cleaning cohorts."
    )
    doc.add_table(
        "Table 1",
        "Frozen bilingual Steam review corpus (freeze_20261101), cleaning cohorts, and audit counts.",
        ["Dataset Layer / Metric", "English", "Simplified Chinese", "Combined / Scope"],
        [
            ["Frozen raw reviews (clean_master)", "10,000 (50 games)", "9,486 (46 full, 4 partial)", "19,486 (50 games; 84.38% rec.)"],
            ["Raw recommendation rate", "86.06% (8,606)", "82.61% (7,836)", "84.38% (16,442)"],
            ["Actual UTC date span (median, range)", "8 days (1 to 83)", "15 days (2 to 183)", "12 days (183-day window)"],
            ["Empty text after normalization", "55", "36", "91 (excluded from modeling)"],
            ["Short (<10 chars) / Low-info flags", "Flagged non-destructively", "Flagged non-destructively", "7,185 short / 6,101 low-info"],
            ["Normalized duplicate extra copies", "Weighted 1/group_size", "Weighted 1/group_size", "1,865 copies; 0 dup author/game"],
            ["Structured analysis cohort (association_data)", "9,945", "9,450", "19,395 (19,008 unique authors)"],
            ["Initial topic fitting cohort (topic_fit)", "7,145", "6,004", "13,149 (13,145 lexical fit)"],
            ["Fragment evidenced reviews (all / fit)", "3,025 (30.3%) / 2,331", "2,276 (24.0%) / 1,665", "5,301 (27.2%) / 3,996 (20.5%)"],
        ],
        [3300, 1760, 1920, 2044],
        ["left", "right", "right", "right"],
        font_size=7.9,
        bold_rows=[0, 6, 8],
        keep_together=True
    )

    doc.add_h2("5.2 Experimental Setup")
    doc.add_body(
        "All analyses run deterministically in Python 3.13 (requirements.txt: scikit-learn [16], statsmodels, SciPy, "
        "NumPy, pandas) directly from verified BGE-M3 caches with no GPU required, pinned seeds (17, 42, 20261119), "
        "non-overwrite outputs, SHA-256 manifests, and unit tests. Evaluation covers: (1) unsupervised stability and "
        "balance via seed/resampling ARI [17], held-out ARI, cosine silhouette, and post-hoc AMI; (2) pre-discussion "
        "inter-submission agreement via Cohen's κ [13] on 300 label-blind reviews; and (3) downstream inference and predictive "
        "metrics (cluster-robust ORs, Holm p-values, paired bootstraps, Balanced Accuracy, Macro-F1, ROC-AUC). Each "
        "RQ is stress-tested across 11 to 16 sensitivity checks (fit-only weights, K=8 proxy, removing A01/A02, "
        "common date windows, deduplication, excluding short reviews, one review per author, complete games, P99 "
        "playtime trimming, and cross-game CV)."
    )

    doc.add_h2("5.3 Results and Analysis")

    doc.add_h3("5.3.1 Method Comparison and Topic Audit")
    doc.add_body(
        "Table 2 contrasts all three modeling routes. Monolingual TF-IDF + NMF (aspect_v2) converged cleanly (12/12) "
        "with high seed stability at K=10 (ARI 0.869 EN, 0.959 ZH), but assigned clear themes to only 33.3% EN "
        "(3,313/9,945) and 25.6% ZH (2,415/9,450) reviews with no natural cross-language correspondence. Document-level "
        "BGE-M3 clustering united both languages with minimal game confounding (game AMI 0.021 to 0.037), yet exposed "
        "a striking silhouette trap: Average cosine linkage posted the top silhouette (0.207 at K=10 vs. 0.018 "
        "KMeans, -0.034 Ward) purely by collapsing 4,987 of 5,000 reviews (99.7%) into one mega-cluster plus "
        "singleton outliers (Appendix Figure B1). Even balanced KMeans K=10 showed elevated recommendation AMI "
        "(0.159) due to generic-praise clustering."
    )
    doc.add_body(
        "The Task 11 label-blind audit corroborated these weaknesses. Across 300 reviews (288 common aspect "
        "denominator), pre-discussion agreement between the two submissions (reflecting B's AI pre-fill plus manual "
        "review and A's undeclared assistance status rather than two verified unaided annotators) was high for Story "
        "(κ=0.869, 88.0% positive agreement), Visuals/Sound (κ=0.868, 87.5%), Price (κ=0.750), and Performance/Bugs "
        "(κ=0.747), and moderate for Gameplay (κ=0.527) and Content (κ=0.446), whereas cluster-level agreement was "
        "low (rating κ=0.109, type κ=0.370 across 30 groups); qualitative inspection of those candidate groups showed "
        "that 5 of 10 document BGE K=10 clusters were dominated by generic praise or mixed essays. Redesigning at the "
        "fragment level on the Nov 18 7,269 fit-candidate fragments (10 stratified 80% resamples per K) yielded "
        "cleaner clusters for difficulty, technical bugs, and co-op play (while visuals, pricing, and content still "
        "showed partial mixing): although K=6 had the top seed ARI (0.948), K=10 achieved the top mean resampling "
        "ARI (0.731, range 0.618 to 0.836) and held-out ARI (0.750; held-out fragments may share source reviews with "
        "training fragments) with low game AMI (0.035 to 0.047). These early-stage metrics evaluate only the Nov 18 "
        "7,269 fit fragments and do not evaluate the later Nov 25 34,491-fragment structured pool. Comparing delivery "
        "records before versus after the Nov 25 structured-entry repair (which matched 513 new structural fragments), "
        "total detected reviews moved from 5,442 to 5,301 under the production rule (17 newly detected, 158 lost) or "
        "from 1,899 to 1,978 under a symmetric strict-threshold check. Within this Nov 25 delivery, all-fragment "
        "aggregation covers 5,301 reviews (27.2%) and the narrower fit-only scope covers 3,996 reviews (20.5%)."
    )
    doc.add_table(
        "Table 2",
        "Comparison of topic modeling routes across granularity, seed and 80% resampling ARI ([min-max] range; HO = held-out ARI mean), and diagnostics.",
        ["Modeling Route & Setting", "Unit / Scope", "Seed ARI", "Resamp. ARI", "Balance / Diagnostic Finding"],
        [
            ["NMF aspect_v2 EN (K=10)", "Review (7,145 fit)", "0.869", "0.754 [0.686-0.811]", "3,313/9,945 clear; no ZH link"],
            ["NMF aspect_v2 ZH (K=10)", "Review (6,004 fit)", "0.959", "0.743 [0.567-0.818]", "2,415/9,450 clear; no EN link"],
            ["BGE-M3 Doc Average (K=10)", "Review (5,000 common)", "determ.", "N/A (degenerate)", "Sil=0.207; max cluster 4,987 (99.7%)"],
            ["BGE-M3 Doc Ward (K=10)", "Review (5,000 common)", "determ.", "N/A", "Sil=-0.034; max cluster 791 (15.8%)"],
            ["BGE-M3 Doc KMeans (K=10)", "Review (13,145 fit)", "0.958", "0.889 [0.821-0.932]", "5/10 generic praise; rec AMI 0.159"],
            ["BGE-M3 Fragment KMeans (K=6)", "Nov 18 fit (7,269)", "0.948", "0.650 (HO 0.652)", "23% mixed gameplay/AV/generic cluster"],
            ["BGE-M3 Fragment KMeans (K=8)", "Nov 18 fit (7,269)", "0.889", "0.642 (HO 0.656)", "Weakest cluster match Jaccard <0.001"],
            ["BGE-M3 Fragment KMeans (K=10)", "Nov 18 fit (7,269)", "0.829", "0.731 (HO 0.750)", "Best Nov 18 resamp.; game AMI ≤0.047"],
            ["Structured Package (T01-T08)", "Nov 25 (34,491 units)", "Inherits K=10", "Not re-evaluated", "5,301 all / 3,996 fit; repair 5,442->5,301"],
        ],
        [2420, 1560, 820, 1520, 2704],
        ["left", "left", "right", "right", "left"],
        font_size=7.6,
        bold_rows=[7, 8],
        keep_together=True
    )

    doc.add_h3("5.3.2 RQ1: Topic Discovery and Distribution")
    doc.add_body(
        "Across 5,301 evidenced reviews (27.2% of 19,486), Content & updates (T08, 17.55%), Gameplay & mechanics "
        "(T01, 15.44%), and Story & characters (T04, 15.28%) lead topic shares, followed by Performance & bugs (T03, "
        "14.21%), Visuals & sound (T05, 13.60%), Multiplayer & community (T06, 11.54%), Controls & difficulty (T02, "
        "7.27%), and Price & purchases (T07, 5.10%) (Table 3). The top-three ordering holds under the narrower "
        "fit-only scope of the same delivery (3,996 reviews: T08 19.98%, T01 16.43%, T04 16.11%), while the broader "
        "all-fragment scope shows higher shares for T03 (+2.32 pp) and T05 (+2.83 pp). Genre and title profiles show "
        "strong face validity (Appendix Figures B2 and B5): Horror leads in Multiplayer (37.2%, Phasmophobia 44.4%); "
        "Sandbox leads in Content/mods (32.6%, Bannerlord 35.9%, Garry's Mod 32.6%, Skyrim SE 31.7%); Platformer "
        "leads in Difficulty (26.4%, Celeste 26.4%); RPG leads in Story (25.1%, Persona 5 Royal 36.1%, Baldur's Gate 3 "
        "31.7%); and Survival leads in Performance & bugs (22.7%, alongside shooters Apex Legends 37.5% and "
        "Battlefield 2042 36.1%)."
    )
    doc.add_table(
        "Table 3",
        "Eight primary Steam review themes (T01 to T08): overall weight shares (all vs. fit), top games, and bilingual excerpts.",
        ["ID & Theme", "All / Fit", "Top Games (Share)", "Representative English & Simplified Chinese Fragments"],
        [
            ["T08 Content, mods & updates", "17.5% / 20.0%", "Bannerlord (35.9%), Garry's Mod (32.6%)", "\"The dev supports mods for the game\" / \"更新也相当勤快，游戏内容丰富有趣\""],
            ["T01 Gameplay & mechanics", "15.4% / 16.4%", "Palworld (30.3%), Slay the Spire (28.0%)", "\"Lot of skill and build options too\" / \"还是很好玩，操作空间很大\""],
            ["T04 Story & characters", "15.3% / 16.1%", "Borderlands 3 (37.1%), Persona 5 (36.1%)", "\"Story is great... characters feel grounded\" / \"故事情节很好\""],
            ["T03 Performance & bugs", "14.2% / 11.9%", "Apex Legends (37.5%), BF 2042 (36.1%)", "\"crashing, freezing, and graphics bugs\" / \"老是闪退，垃圾游戏\""],
            ["T05 Visuals & sound", "13.6% / 10.8%", "Hollow Knight (35.2%), RDR2 (30.0%)", "\"The graphics and the music are incredible\" / \"音乐是真的顶级，美术也是非常到位\""],
            ["T06 Multiplayer & community", "11.5% / 11.9%", "Phasmophobia (44.4%), It Takes Two (37.3%)", "\"Game is very fun with friends.\" / \"和朋友一起玩很好玩\""],
            ["T02 Controls & difficulty", "7.3% / 8.0%", "Celeste (26.4%), Darkest Dungeon (24.5%)", "\"The game is difficult\" / \"上手难度挺高的\""],
            ["T07 Price & purchases", "5.1% / 4.9%", "CS2 (13.2%), Slay the Spire (10.7%)", "\"Would recommend paying full price\" / \"你这DLC价格是认真的\""],
        ],
        [1920, 1080, 2144, 3880],
        ["left", "right", "left", "left"],
        font_size=7.6,
        keep_together=True
    )

    doc.add_h3("5.3.3 RQ2: Review Topics and Recommendation Tendency")
    doc.add_body([
        "Adjusting for game fixed effects, source language, and review-time log", m_sub("2"),
        "(1 + hours) playtime across all 50 games (N = 5,301 evidenced reviews), three themes associate robustly with "
        "recommendation odds per +10 pp shifted from T01 (Gameplay) (Figure 2): Performance & bugs (T03) was strongly "
        "associated with lower recommendation odds (OR = 0.752, 95% CI [0.725, 0.781], Holm p < 0.001, ~25% lower "
        "odds per 10 pp), whereas Visuals & sound (T05, OR = 1.310, [1.227, 1.398], Holm p < 0.001) and Story & "
        "characters (T04, OR = 1.120, [1.061, 1.181], Holm p < 0.001) were associated with higher odds. Controls "
        "(0.992), Multiplayer (0.969), Price (0.973), and Content (0.941, Holm p = 0.063) did not clear multiplicity "
        "correction. All three associations hold across 14/14 estimable continuous-weight specifications (including "
        "the primary model, fit-only across 49 games / 3,939 reviews, K=8 proxy, excluding A01/A02, common window, "
        "and deduplication), alongside a separate dominant-topic logit comparing T03-dominant vs. T01-dominant "
        "reviews (OR = 0.080) and T05-dominant vs. T01-dominant (OR = 8.189). Note that evidenced reviews recommend "
        "less often than non-evidenced reviews (72.3% vs. 88.8%), and T05 absorbs some broad aesthetic praise, making "
        "T03 (technical failures) our cleanest headline association."
    ])
    doc.add_figure(
        REPO / "output" / "rq2_rq4" / "topics-v1-structured-exploratory-20261125" / "rq2_topic_odds.png",
        "Figure 2",
        "RQ2 game fixed-effects logit (N = 5,301, 50 games): recommendation ORs (pointwise 95% game-clustered CIs) "
        "per +10 pp shifted from T01 (Gameplay), before (teal) and after (brown) adjusting for log2(1 + hours). "
        "Significance follows Holm-adjusted p-values (T08 CI excludes 1 but Holm p = 0.063).",
        width_inches=4.80
    )

    doc.add_h3("5.3.4 RQ3: Cross-Language Differences (English vs. Simplified Chinese)")
    doc.add_body(
        "Across 48 paired games (≥50 eligible reviews/language; 9,548 EN, 9,393 ZH), Simplified Chinese reviews show "
        "a 6.11 pp lower topic detection rate (24.1% vs. 30.2%, 95% CI [-8.48, -3.62]) and a 3.23 pp lower raw "
        "recommendation rate ([-5.75, -0.82]). Among 47 paired games with ≥20 evidenced reviews/language (2,824 EN, "
        "2,237 ZH; N = 5,061), four large divergences stand out (Figure 3): Chinese evidenced reviews carry higher "
        "weight on Performance & bugs (+15.12 pp, [11.58, 18.80], Holm p < 0.001) and Content & updates (+8.51 pp, "
        "[6.91, 10.11], p < 0.001), whereas English reviews carry higher weight on Visuals & sound (-13.95 pp, "
        "[-16.25, -11.54], p < 0.001) and Multiplayer & community (-9.02 pp, [-13.12, -5.43], p < 0.001), alongside "
        "smaller gaps in Controls (-4.02 pp), Story (+3.18 pp), Gameplay (+2.36 pp), and Price (-2.18 pp)."
    )
    doc.add_figure(
        REPO / "output" / "rq3" / "topics-v1-structured-exploratory-20261125" / "figures" / "topic_language_differences.png",
        "Figure 3",
        "RQ3 equal-weighted within-game paired language differences (Chinese minus English mean topic weight in pp "
        "across 47 paired games, N = 5,061) with 10,000-iteration pointwise 95% paired-game bootstrap intervals.",
        width_inches=4.20
    )
    doc.add_body(
        "T03 (+11.94 to +15.27 pp core; +15.22 to +29.32 pp mapping), T08 (+6.85 to +10.27 pp core), and T05 "
        "(-15.11 to -8.05 pp core) maintain sign and Holm p < 0.05 across all 11 core and 3 mapping specifications, "
        "including the 27-game common UTC date window and its fixed-game original-window control. Conversely, T06 "
        "holds across all 11 core checks (-9.46 to -6.41 pp) but flips to +1.12 pp (Holm p = 1.00) under unrestricted "
        "seed matching, highlighting mapping sensitivity. In the theme × language interaction logit (joint p < 0.001, "
        "47 games; Appendix Figure B3), Chinese reviews show higher relative ORs for Multiplayer (1.242x, [1.149, "
        "1.342], Holm p < 0.001), Visuals (1.305x, p = 0.021), and Price (1.195x, p = 0.004), though the joint test "
        "attenuates (p = 0.076) once A01/A02 fragments are excluded (30 games)."
    )

    doc.add_h3("5.3.5 RQ4: Playtime, Recommendations, and Topic Emphasis")
    doc.add_body(
        "Within-game playtime tertiles across 19,395 eligible reviews (medians: Low 7.8 h, n=6,484; Mid 46.5 h, "
        "n=6,448; High 216.1 h, n=6,463) show raw recommendation rates of 82.2% (Low), 86.0% (Mid, numerically "
        "highest), and 84.8% (High) (Figure 4, right). Controlling for game and language, Mid exceeds Low with "
        "OR = 1.386 (95% CI [1.130, 1.699], Holm p = 0.005), surviving all 8 sensitivity checks (OR 1.378 to 1.693, "
        "including common window, deduplication, no short reviews, one per author, and P99 trimming). By contrast, "
        "neither High vs. Low (OR = 1.235 [0.902, 1.690], p = 0.183; significant in 2/8 checks) nor continuous "
        "doubling of 1 + hours (OR = 1.043 [0.979, 1.111], p = 0.189) yields a consistent positive association. "
        "Because no direct contrast between Mid and High was tested, the data support higher adjusted recommendation "
        "odds in Mid relative to Low without establishing a statistically confirmed drop from Mid to High. Among "
        "5,301 evidenced reviews (Figure 4, left), High-playtime reviews emphasize Content & updates more (+3.69 pp "
        "vs. Low, Holm p = 0.003; +0.72 pp/doubling, p = 0.002; 10/13 checks) and Price less (-1.83 pp, p = 0.029; "
        "6/13 checks); both attenuate in the narrower fit subset as coverage rises from 24.3% (Low) to 30.4% (High)."
    )
    doc.add_figure(
        REPO / "output" / "rq2_rq4" / "topics-v1-structured-exploratory-20261125" / "rq4_playtime_groups.png",
        "Figure 4",
        "RQ4 within-game playtime tertiles across 50 games. Left: mean theme weights among evidenced reviews "
        "(N = 5,301). Right: recommendation rates (95% game-bootstrap CIs) for all eligible (teal) and evidenced "
        "(brown) cohorts.",
        width_inches=4.80
    )

    doc.add_h3("5.3.6 RQ5: Feasibility Audit and Post-Review Label Prediction")
    doc.add_body(
        "Task 18 audited cross-game author density before modeling any recommender: across 19,395 eligible reviews "
        "(19,008 unique authors), 98.52% (18,727) reviewed only one game, only 281 reviewed ≥2 games, and just 232 "
        "(57 evidenced) had ≥2 distinct positive games. Under uniform 50%/70%/80% temporal cutoffs, only 29/25/19 "
        "authors overall (10/7/7 evidenced) remained evaluable, ruling out reliable personalized Recall@5/NDCG@5. "
        "We therefore executed Task 19: post-review label prediction under strict author-grouped 5-fold CV (Table 4)."
    )
    doc.add_table(
        "Table 4",
        "RQ5 out-of-fold post-review recommendation label prediction under author-grouped 5-fold CV (2,000 paired bootstraps for BalAcc/Macro-F1, up to 500 for AUC; *95% CI excludes 0 for both BalAcc and Macro-F1 vs. preceding reference).",
        ["Cohort & Model", "Balanced Acc [95% CI]", "Macro-F1 [95% CI]", "AUC", "Gain vs. Reference"],
        [
            ["Main (N=5,301): Majority baseline", "50.00% [50.00, 50.00]", "41.97% [41.57, 42.39]", "0.50", "Reference floor"],
            ["Main: Structured (Game+Lang+Time, LogReg)", "69.22% [67.79, 70.54]", "66.23% [64.86, 67.50]", "0.76", "Structured baseline"],
            ["Main: Structured + 8 Topics (LogReg)", "77.20% [75.90, 78.41]", "74.94% [73.70, 76.11]", "0.86", "+7.97 pp BalAcc / +8.71 pp F1*"],
            ["Main: Structured (Game+Lang+Time, HGB)", "69.65% [68.24, 71.05]", "66.77% [65.42, 68.07]", "0.77", "Non-linear baseline"],
            ["Main: Structured + 8 Topics (HGB)", "79.12% [77.82, 80.35]", "77.74% [76.45, 78.97]", "0.87", "+9.46 pp BalAcc / +10.96 pp F1*"],
            ["Full (N=19,395): Structured (LogReg)", "67.23% [66.33, 68.16]", "59.31% [58.58, 60.09]", "0.74", "Full-cohort baseline"],
            ["Full: Structured + Coverage Flag", "70.77% [69.86, 71.60]", "62.25% [61.48, 62.99]", "0.77", "+3.54 pp BalAcc (coverage)"],
            ["Full: Structured + Coverage + 8 Topics", "73.18% [72.26, 74.03]", "66.58% [65.82, 67.37]", "0.81", "+2.42 pp BalAcc / +4.33 pp F1*"],
        ],
        [2780, 1660, 1660, 620, 2304],
        ["left", "right", "right", "right", "left"],
        font_size=7.7,
        bold_rows=[2, 4, 7],
        keep_together=True
    )
    doc.add_body(
        "In the main evidenced cohort (N = 5,301; 5,218 authors), adding all eight topic weights (T01 to T08) boosts "
        "Logistic Regression by +7.97 pp Balanced Accuracy (to 77.20%) and +8.71 pp Macro-F1 (AUC 0.76 to 0.86), "
        "while HistGradientBoosting reaches 79.12% Balanced Accuracy (+9.46 pp) and 77.74% Macro-F1 (+10.96 pp, "
        "AUC 0.87). In the full 19,395-review cohort, adding the eight topic weights on top of the coverage indicator "
        "(+3.54 pp BalAcc) yields an additional +2.42 pp Balanced Accuracy ([1.90, 2.95]) and +4.33 pp Macro-F1 "
        "([3.90, 4.75]). When added individually to the structured LogReg baseline (Figure 5, left; 1,000 paired "
        "bootstraps), T03 (+6.35 pp [5.00, 7.68], +8.04 pp F1), T04 (+2.48 pp [1.53, 3.35]), and T05 (+2.38 pp "
        "[1.51, 3.30]) each improve Balanced Accuracy while the 95% CIs for the other five themes include zero, "
        "echoing RQ2 on the shared corpus; however, because topic weights are compositional and subset-vs-full "
        "ablations were not tested, these single-topic additions cannot attribute the entire 8-topic gain solely to "
        "T03, T04, and T05. Gains hold across all 11 specifications in Figure 5, right (primary plus 10 sensitivity "
        "and held-out checks; +6.73 to +9.93 pp BalAcc, all 95% CIs exclude 0), including cross-game GroupKFold CV "
        "on held-out games with fixed topic features (+9.93 pp BalAcc, +11.78 pp F1 over a genre, free-status, "
        "language, and playtime baseline)."
    )
    doc.add_figure(
        REPO / "output" / "rq5" / "topics-v1-structured-exploratory-20261125" / "rq5_ablation_and_sensitivity.png",
        "Figure 5",
        "RQ5 diagnostics. Left: single-topic incremental Balanced Accuracy over structured baseline (95% CIs exclude 0 "
        "for T03, T04, T05; 1,000 paired bootstraps). Right: all 11 specifications including primary and cross-game held-out CV.",
        width_inches=5.50
    )

    doc.add_h3("5.3.7 Consolidated Sensitivity and Robustness Summary")
    doc.add_table(
        "Table 5",
        "Cross-RQ sensitivity summary distinguishing invariant headline findings from specification-sensitive patterns.",
        ["Research Question & Claim", "Primary Estimate", "Sensitivity / Stress-Test Result", "Verdict"],
        [
            ["RQ1: Top-3 themes (T08, T01, T04)", "17.5%, 15.4%, 15.3%", "Same top-3 in fit (20.0%, 16.4%, 16.1%); K=8 reorders", "Top-3 stable; #1 varies by K"],
            ["RQ2: T03 bugs -> lower rec. odds", "OR = 0.75 [0.73, 0.78]", "14/14 cont. checks sig (0.722-0.758); dom. OR=0.080", "Strongest invariant association"],
            ["RQ2: T05 visuals & T04 story -> higher", "OR = 1.31 / 1.12", "Both 14/14 cont. checks sig; T05 absorbs broad praise", "Invariant; note T05 mix"],
            ["RQ3: ZH > EN (T03, T08); EN > ZH (T05)", "+15.1, +8.5, -14.0 pp", "11/11 core + 3/3 mapping sig (incl. 27-game window)", "Highly robust (evidenced)"],
            ["RQ3: EN > ZH (T06); T06 × Lang OR", "-9.0 pp; 1.24x ratio", "11/11 core sig; T06 flips (+1.1 pp) on open seeds", "Mapping-sensitive caveat"],
            ["RQ4: Mid > Low playtime recommend", "OR = 1.39 [1.13, 1.70]", "8/8 checks sig (1.38-1.69); High vs Low inconclusive", "Mid > Low robust; Mid-High untested"],
            ["RQ4: High playtime T08+ / T07-", "+3.69 pp / -1.83 pp", "10/13 & 6/13 checks sig; attenuates in fit cohort", "Directional; coverage-linked"],
            ["RQ5: Topic weights boost prediction", "+7.97 / +9.46 pp BalAcc", "11/11 specs CI > 0 (+6.73 to +9.93 pp); +2.42 pp over cov.", "Robust (fixed topic features)"],
        ],
        [2440, 1520, 3224, 1840],
        ["left", "left", "left", "left"],
        font_size=7.6,
        bold_rows=[1, 3, 5, 7],
        keep_together=True
    )

    # =========================================================================
    # 6. CONCLUSION AND LIMITATIONS
    # =========================================================================
    doc.add_h1("6. Conclusion and Limitations")
    doc.add_body(
        "Integrating reproducible bilingual data curation, audited fragment-level multilingual embeddings, "
        "within-game cluster-robust inference, and author-isolated predictive modeling across 50 PC games yields "
        "five clear conclusions. First, fragment-level BGE-M3 clustering with generic-praise rejection outperforms "
        "monolingual NMF and review-level clustering by cleanly decomposing multi-aspect essays and checklist "
        "templates without silhouette-driven degeneracy. Second, Performance & bugs (T03, OR = 0.75 per 10 pp) is "
        "the sharpest negative correlate of recommendation, while Visuals & sound (T05, OR = 1.31) and Story (T04, "
        "OR = 1.12) correlate positively across all 14 checks. Third, within identical games, Simplified Chinese "
        "evidenced reviews emphasize technical issues (+15.1 pp) and content/support (+8.5 pp) more and visuals "
        "(-14.0 pp) less than English reviews. Fourth, middle-playtime reviews show higher adjusted recommendation "
        "odds than low-playtime reviews (raw 86.0% vs. 82.2%, OR = 1.39, 8/8 checks), whereas high-versus-low and "
        "continuous playtime associations are inconclusive (and Mid vs. High was not directly tested). Fifth, adding "
        "all eight topic weights raises post-review label prediction by +7.97 pp (LogReg) to +9.46 pp (HGB; +9.93 pp "
        "on unseen games), with single-topic additions showing standalone gains for T03, T04, and T05 (though the "
        "full 8-topic gain cannot be attributed solely to those three). For game studios, tracking fragment-level "
        "bug complaints by language and monitoring content-update feedback offer concrete diagnostics hidden by "
        "aggregate thumbs-up scores."
    )
    doc.add_body("Key limitations bound these claims and define immediate next steps:")
    doc.add_bullet(
        "Partial topic coverage and selection asymmetry: ",
        "Only 27.2% of reviews (5,301/19,486) contain detected aspect evidence (24.1% ZH vs. 30.2% EN in matched "
        "games), and evidenced reviews recommend less often than non-evidenced ones (72.3% vs. 88.8%). Topic "
        "findings apply strictly to evidenced reviews rather than all player opinions."
    )
    doc.add_bullet(
        "Exploratory topic status and residual T05 mixing: ",
        "The 2026-11-25 structured package (including 4 candidate subtopics and the localization watchlist) awaits a "
        "final two-reviewer blind freeze on the 112-unit sample; T05 still absorbs some broad praise, and strict "
        "margin gating conservatively rejects some checklist entries."
    )
    doc.add_bullet(
        "Observational scope, source-language proxy, and post-review boundary: ",
        "Steam's language tag is an API filter (not verified nationality or pure script), the 50 games are a "
        "purposive sample, and all regressions reflect non-causal associations. RQ5 evaluates post-review label "
        "prediction (not pre-purchase recommendation), with unsupervised BGE-M3 representations fitted without labels "
        "prior to CV splits. Future work should freeze the subtopics, elevate localization tracking from the A04 "
        "watchlist, and collect denser multi-game user histories if personalized recommendation is pursued."
    )

    # =========================================================================
    # PAGE BREAK BEFORE EXCLUDED SECTIONS (7. Disclosures, References, Appendix)
    # =========================================================================
    doc.add_page_break()

    # =========================================================================
    # 7. DISCLOSURES
    # =========================================================================
    doc.add_h1("7. Disclosures")
    doc.add_h2("External Collaborators")
    doc.add_body(
        "No external collaborators outside Group 4 (Wenjun Lu, Xunzhi Cai, and Zihan Lin) participated in data "
        "collection, modeling, annotation, analysis, or report preparation. All public APIs, open-source packages, "
        "pretrained weights (BAAI/bge-m3), and reference benchmarks (UCSD Steam dataset) are cited in References."
    )
    doc.add_h2("AIGC Use")
    doc.add_body("We disclose all uses of AI-generated content (AIGC) and LLM tools across the project:")
    doc.add_bullet(
        "Code engineering and verification: ",
        "AI coding assistants helped scaffold Python scripts for data auditing, cleaning, BGE-M3 caching, statistical "
        "modeling, unit testing, and plotting. All scripts were inspected, executed, and checked against deterministic "
        "SHA-256 manifests and automated tests by team members."
    )
    doc.add_bullet(
        "Task 11 label-blind audit and adjudication: ",
        "As logged in docs/review/README.md and human_confirmation.json, Reviewer B used an AI pre-fill script "
        "followed by item-by-item manual review on the 300-review / 30-group audit, whereas Reviewer A's files did "
        "not specify whether any AI assistance was used (recorded as undeclared, not verified unaided). Agreement "
        "metrics describe those two submissions before adjudication. AI-assisted rule adjudication used both "
        "reviewers' submitted follow-up drafts, and the repository records only B-Lin's confirmation of the resulting "
        "180 review decisions and 30 candidate-group decisions."
    )
    doc.add_bullet(
        "Task 12 fragment inspection and exploratory topic package: ",
        "Task 12 used AI-assisted qualitative inspection of fragment clusters and prototype examples; the resulting "
        "2026-11-25 structured topic package remains exploratory pending a final two-reviewer freeze."
    )
    doc.add_bullet(
        "Report drafting and language editing: ",
        "AI assistance helped synthesize repository artifacts into this English draft and tighten prose. Draft "
        "numbers, tables, methodological claims, and citations were checked against repository outputs and primary "
        "literature, and remain subject to each owning member's final verification and sign-off before PDF submission."
    )

    # =========================================================================
    # REFERENCES
    # =========================================================================
    doc.add_h1("References")
    refs = [
        "[1] D. Lin, C.-P. Bezemer, Y. Zou, and A. E. Hassan, \"An Empirical Study of Game Reviews on the Steam Platform,\" Empirical Software Engineering, vol. 24, no. 1, pp. 170-207, 2019.",
        "[2] A. Pathak, K. Gupta, and J. McAuley, \"Generating and Personalizing Bundle Recommendations on Steam,\" in Proc. 40th Int. ACM SIGIR Conf. (SIGIR), 2017, pp. 1073-1076.",
        "[3] M. Wan and J. McAuley, \"Item Recommendation on Monotonic Behavior Chains,\" in Proc. 12th ACM Conf. Recommender Systems (RecSys), 2018, pp. 86-94.",
        "[4] W.-C. Kang and J. McAuley, \"Self-Attentive Sequential Recommendation,\" in Proc. IEEE Int. Conf. Data Mining (ICDM), 2018, pp. 197-206.",
        "[5] J. Ma and H. B. Jenkel, \"Cultural Insights in Game Reception: A Cross-Language Analysis of User Reviews on Steam,\" Int. J. Gaming and Computer-Mediated Simulations (IJGCMS), vol. 17, no. 1, 2025.",
        "[6] Z. Yang and C. Xiao, \"Deciphering the Babel of Play: A Human-AI Collaborative Approach for Large-Scale Cross-Language Analysis of Game Reviews,\" arXiv preprint arXiv:2609.23104, 2026.",
        "[7] D. D. Lee and H. S. Seung, \"Learning the Parts of Objects by Non-Negative Matrix Factorization,\" Nature, vol. 401, no. 6755, pp. 788-791, 1999.",
        "[8] D. M. Blei, A. Y. Ng, and M. I. Jordan, \"Latent Dirichlet Allocation,\" Journal of Machine Learning Research (JMLR), vol. 3, pp. 993-1022, 2003.",
        "[9] N. Reimers and I. Gurevych, \"Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks,\" in Proc. EMNLP-IJCNLP, 2019, pp. 3982-3992.",
        "[10] N. Reimers and I. Gurevych, \"Making Monolingual Sentence Embeddings Multilingual using Knowledge Distillation,\" in Proc. EMNLP, 2020, pp. 4512-4525.",
        "[11] M. Grootendorst, \"BERTopic: Neural Topic Modeling with a Class-Based TF-IDF Procedure,\" arXiv preprint arXiv:2203.05794, 2022.",
        "[12] J. Chen, S. Xiao, P. Zhang, K. Luo, D. Lian, and Z. Liu, \"M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation,\" in Findings of ACL 2024, 2024.",
        "[13] J. Cohen, \"A Coefficient of Agreement for Nominal Scales,\" Educational and Psychological Measurement, vol. 20, no. 1, pp. 37-46, 1960.",
        "[14] A. C. Cameron and D. L. Miller, \"A Practitioner's Guide to Cluster-Robust Inference,\" Journal of Human Resources, vol. 50, no. 2, pp. 317-372, 2015.",
        "[15] S. Holm, \"A Simple Sequentially Rejective Multiple Test Procedure,\" Scandinavian Journal of Statistics, vol. 6, no. 2, pp. 65-70, 1979.",
        "[16] F. Pedregosa et al., \"Scikit-learn: Machine Learning in Python,\" Journal of Machine Learning Research (JMLR), vol. 12, pp. 2825-2830, 2011.",
        "[17] L. Hubert and P. Arabie, \"Comparing Partitions,\" Journal of Classification, vol. 2, no. 1, pp. 193-218, 1985.",
        "[18] Valve Corporation, \"Steamworks Web API Documentation: IUserReviewsService (GetAppReviews) and ISteamNews,\" accessed October-November 2026. Available: https://partner.steamgames.com/doc/webapi/IUserReviewsService",
    ]
    for ref in refs:
        doc.add_p([(ref, False, False, 8.6, "111111")], align="both", space_before=0, space_after=26, line=212, left_indent=320, hanging=320)

    # =========================================================================
    # APPENDIX
    # =========================================================================
    doc.add_page_break()
    doc.add_h1("Appendix")

    doc.add_h2("Appendix A. Full Topic Taxonomy, Candidate Subtopics, and Auxiliary Routing")
    doc.add_table(
        "Table A1",
        "Complete taxonomy specification from topics-v1-structured-exploratory-20261125/topic_v1.json.",
        ["Code", "Name (EN / ZH)", "Core Scope & Inclusion Criteria", "Explicit Exclusion Boundary"],
        [
            ["T01", "Gameplay & mechanics / 玩法与机制", "Core loop, levels, combat, strategy, exploration, builds, progression/grind.", "Generic 'fun'/'addictive' praise without concrete mechanics."],
            ["T02", "Controls & difficulty / 操作、难度与平衡", "Input responsiveness, controls, tutorials, learning curve, combat difficulty & balance.", "Frame drops, crashes, or network latency (routed to T03)."],
            ["T03", "Performance & bugs / 性能、稳定性与故障", "FPS, stutter, crashes, startup failure, hardware compatibility, server/network tech bugs.", "Social multiplayer fun, matchmaking fairness, or community tone."],
            ["T04", "Story & characters / 剧情与角色", "Narrative arc, writing, dialogue, pacing, character development.", "Isolated character names or unexplained quotes."],
            ["T05", "Visuals & sound / 画面、美术、音乐与音效", "Art style, graphics, animation, soundtrack, sound effects, checklist AV ratings.", "Unelaborated 'immersion' or general praise lacking AV cues."],
            ["T06", "Multiplayer & community / 联机、匹配、作弊与社区", "Co-op with friends, PvP matchmaking, fairness, cheaters/anti-cheat bans, community.", "Isolated profanity without multiplayer context; pure tech lag."],
            ["T07", "Price & purchases / 价格、付费与DLC收费", "Price-to-value, discounts, microtransactions, pay-to-win, DLC pricing.", "Substantive DLC content size or quest quality (routed to T08)."],
            ["T08", "Content, mods & updates / 内容量、重玩、MOD与更新维护", "Content volume, map/quest scale, replayability, modding ecosystem, patch cadence.", "Raw playtime bragging alone; crashes caused by updates (T03)."],
            ["Sub-1..4", "4 Proposed Subtopics (Pending Freeze)", "T01 Progression & grind; T02 Onboarding & learning curve; T08 Content & replayability; T08 Updates & long-term support.", "Not yet separately weighted; pending double-blind freeze."],
            ["Watch", "A04 Localization & language support", "Available languages, translation quality, subtitles, native voice-over.", "Monitored in A04 watchlist; not a standalone primary weight."],
            ["A01-A04", "Auxiliary Routes (Non-Primary)", "A01 generic praise/criticism; A02 multi-aspect summary; A03 low-info/uncertain; A04 other concrete aspects.", "Excluded from primary theme denominator; audited in sensitivity."],
        ],
        [920, 1980, 3224, 2900],
        ["left", "left", "left", "left"],
        font_size=7.6,
        keep_together=True
    )

    doc.add_h2("Appendix B. Supplementary Diagnostic Figures")
    doc.add_figure(
        REPO / "output" / "clustering-bge" / "freeze_20261101-v1" / "algorithm_comparison.png",
        "Figure B1",
        "Document-level BGE-M3 clustering on the balanced 5,000-review common subset (K=10). Average cosine linkage "
        "collapses 4,987 reviews into cluster 0 while recording the highest silhouette (0.207).",
        width_inches=5.5
    )
    doc.add_figure(
        REPO / "output" / "rq1" / "topics-v1-structured-exploratory-20261125" / "genre_topic_heatmap.png",
        "Figure B2",
        "RQ1 topic weight distribution across the 10 curated primary game genres (N = 5,301 evidenced reviews).",
        width_inches=5.4
    )
    doc.add_figure(
        REPO / "output" / "rq3" / "topics-v1-structured-exploratory-20261125" / "figures" / "topic_language_interactions.png",
        "Figure B3",
        "RQ3 theme × language interaction ratios (Chinese OR / English OR per +10 pp shifted from T01; 47 games, N = 5,061).",
        width_inches=5.2
    )
    doc.add_figure(
        REPO / "output" / "rq5" / "topics-v1-structured-exploratory-20261125" / "rq5_model_comparison.png",
        "Figure B4",
        "RQ5 out-of-fold Balanced Accuracy and Macro-F1 across model families in the main cohort (N = 5,301) and full cohort (N = 19,395).",
        width_inches=6.15
    )
    doc.add_figure(
        REPO / "output" / "rq1" / "topics-v1-structured-exploratory-20261125" / "game_topic_heatmap.png",
        "Figure B5",
        "Full 50-game by 8-topic weight share heatmap sorted by game evidence count.",
        width_inches=5.75,
        max_height_inches=6.50
    )

    doc.add_h2("Appendix C. Complete Primary Parameter Estimates (RQ2, RQ3, and RQ4)")
    doc.add_table(
        "Table C1",
        "Complete primary model estimates for RQ2 (N=5,301, 50 games), RQ3 paired differences (47 games, N=5,061) and interactions, and RQ4 High-vs-Low playtime shifts.",
        ["Theme", "RQ2 Adj. OR [95% CI] (Holm p)", "RQ3 ZH-EN pp [95% CI] (Holm p)", "RQ3 ZH/EN OR Ratio (Holm p)", "RQ4 High-Low pp (Holm p)"],
        [
            ["T01 Gameplay", "1.000 (Reference)", "+2.36 [0.16, 4.58] (0.045)", "1.000 (Reference)", "+2.74 (0.088)"],
            ["T02 Controls & diff.", "0.992 [0.949, 1.037] (0.714)", "-4.02 [-5.39, -2.67] (<0.001)", "1.025 (1.000)", "-2.96 (0.088)"],
            ["T03 Perf. & bugs", "0.752 [0.725, 0.781] (<0.001)", "+15.12 [11.58, 18.80] (<0.001)", "1.109 (0.096)", "-3.02 (0.523)"],
            ["T04 Story & char.", "1.120 [1.061, 1.181] (<0.001)", "+3.18 [1.43, 5.02] (0.003)", "1.032 (1.000)", "+3.95 (0.057)"],
            ["T05 Visuals & sound", "1.310 [1.227, 1.398] (<0.001)", "-13.95 [-16.25, -11.54] (<0.001)", "1.305 (0.021)", "-0.87 (0.998)"],
            ["T06 Multiplayer", "0.969 [0.921, 1.019] (0.627)", "-9.02 [-13.12, -5.43] (<0.001)", "1.242 (<0.001)", "-1.71 (0.523)"],
            ["T07 Price & purch.", "0.973 [0.926, 1.022] (0.627)", "-2.18 [-3.39, -0.96] (0.003)", "1.195 (0.004)", "-1.83 (0.029)"],
            ["T08 Content & upd.", "0.941 [0.897, 0.988] (0.063)", "+8.51 [6.91, 10.11] (<0.001)", "1.035 (1.000)", "+3.69 (0.003)"],
        ],
        [1520, 2120, 2160, 1624, 1600],
        ["left", "right", "right", "right", "right"],
        font_size=7.6,
        bold_rows=[2, 3, 4, 7],
        keep_together=True
    )

    doc.add_h2("Appendix D. Reproducibility Commands and Environment Verification")
    doc.add_p(
        "All results can be reproduced on Windows (Python 3.13) without GPU or re-encoding BGE-M3 weights by reusing "
        "the verified vector caches and frozen manifests:",
        align="both", space_before=0, space_after=55, line=240, keep_next=True
    )
    doc.add_code_block([
        "# 1. Create environment and verify repository test suite",
        "powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\setup-local.ps1",
        ".\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v",
        "",
        "# 2. Verify frozen data, cleaning reconciliation, and cached BGE-M3 vectors",
        ".\\.venv\\Scripts\\python.exe scripts/verify_data.py",
        ".\\.venv\\Scripts\\python.exe -B scripts/embedding_bge.py verify",
        ".\\.venv\\Scripts\\python.exe -B scripts/embedding_bge_sentences.py verify",
        "",
        "# 3. Reproduce RQ1 through RQ5 on topics-v1-structured-exploratory-20261125",
        "$v = 'topics-v1-structured-exploratory-20261125'",
        ".\\.venv\\Scripts\\python.exe -B scripts/analyze_rq1.py --topic-package \"output/topic_selection/$v\" --primary-scope all --output \"output/rq1/repro\"",
        ".\\.venv\\Scripts\\python.exe -B scripts/analyze_rq2_rq4.py --topic-version $v --output \"output/rq2_rq4/repro\"",
        ".\\.venv\\Scripts\\python.exe -B scripts/analyze_rq3.py --config config/rq3_structured_exploratory.json --verify-output",
        ".\\.venv\\Scripts\\python.exe -B scripts/analyze_rq5.py --topic-version $v --output \"output/rq5/repro\"",
        "",
        "# 4. Rebuild Figure 1 and report draft (.docx) from template and repo figures",
        ".\\.venv\\Scripts\\python.exe -X utf8 -B scripts/build_report_fig1.py",
        ".\\.venv\\Scripts\\python.exe -X utf8 -B scripts/build_report_docx.py",
    ])

    doc.save(out_docx)
    print(f"Generated: {out_docx} ({out_docx.stat().st_size:,} bytes)")
    return out_docx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Group 4 report .docx from Report_Template_v2.docx.")
    parser.add_argument("--template", type=Path, default=TEMPLATE, help="Path to Report_Template_v2.docx.")
    parser.add_argument("--output", type=Path, default=OUT_DOCX, help="Output .docx path.")
    parser.add_argument("--fig1", type=Path, default=DEFAULT_FIG1, help="Path to Figure 1 PNG.")
    parser.add_argument("--regenerate-fig1", action="store_true", help="Regenerate Figure 1 before building .docx.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_report(
        template_path=args.template,
        out_docx=args.output,
        fig1_path=args.fig1,
        regenerate_fig1=args.regenerate_fig1,
    )
