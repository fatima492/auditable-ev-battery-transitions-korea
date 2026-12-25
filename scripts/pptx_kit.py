"""Small drawing kit for figures built as native PowerPoint shapes.

Everything placed by this module is a PowerPoint object that can be selected,
moved, recoloured or retyped: rectangles, freeforms, connectors glued to their
shapes, text boxes, and pictograms converted from font outlines. No picture is
inserted. Coordinates are canvas units, 65 across the text width and y upward;
the slide is drawn at twice the printed size, so 16 pt on the slide prints at
8 pt.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ASSETS = Path(__file__).resolve().parent / "assets"
FA = json.loads((ASSETS / "fa_codepoints.json").read_text())

FONT = "Times New Roman"                  # default face; a figure may set its own
MATH = "Cambria Math"
U = 0.2                                   # slide inches per canvas unit
SLIDE_W, SLIDE_H = 13.0, 10.2             # inches
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
# connection sites as fractions of the frame, counter-clockwise from the top
_D = 0.5 - 0.5 ** 1.5
RECT_SITES = [(.5, 0), (0, .5), (.5, 1), (1, .5)]
OVAL_SITES = [(.5, 0), (_D, _D), (0, .5), (_D, 1 - _D), (.5, 1),
              (1 - _D, 1 - _D), (1, .5), (1 - _D, _D)]
_ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
_ANCH = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def deck():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    cp = prs.core_properties
    cp.author = cp.last_modified_by = cp.title = cp.comments = ""
    for rid, rel in list(prs.part.package._rels.items()):
        if rel.reltype.endswith("/thumbnail"):       # the template's own
            prs.part.package._rels.pop(rid)
    return prs


def runs(s):
    """Split light markup into (text, style) runs.

    *x* italic, **x** bold, _{x} subscript, ^{x} superscript, `x` maths font.
    """
    out, bold, ital, i = [], False, False, 0
    buf = ""

    def flush(base=0, math=False):
        nonlocal buf
        if buf:
            out.append((buf, dict(b=bold, i=ital, base=base, math=math)))
            buf = ""
    while i < len(s):
        if s.startswith("**", i):
            flush(); bold = not bold; i += 2
        elif s[i] == "*":
            flush(); ital = not ital; i += 1
        elif s.startswith("_{", i) or s.startswith("^{", i):
            base = -25000 if s[i] == "_" else 30000
            flush(); j = s.index("}", i); inner = s[i + 2:j]
            keep = ital
            if inner.startswith("/"):
                ital, inner = True, inner[1:]
            buf = inner; flush(base); ital = keep; i = j + 1
        elif s[i] == "`":
            flush(); j = s.index("`", i + 1)
            buf = s[i + 1:j]; flush(math=True); i = j + 1
        else:
            buf += s[i]; i += 1
    flush()
    return out


@lru_cache(None)
def _font(bold, ital, px, face):
    from matplotlib.font_manager import FontProperties, findfont
    from PIL import ImageFont
    fam = {"Arial": ["Arial", "Liberation Sans", "DejaVu Sans"]}.get(
        face, ["Times New Roman", "Tinos", "Liberation Serif", "STIXGeneral"])
    fp = FontProperties(family=fam,
                        weight="bold" if bold else "normal",
                        style="italic" if ital else "normal")
    return ImageFont.truetype(findfont(fp), px)


def width(s, fs, bold=False):
    """Width in canvas units of marked-up text at `fs` printed points."""
    w = 0.0
    for t, st in runs(s):
        k = 0.66 if st["base"] else 1.0
        w += _font(bold or st["b"], st["i"], 100,
                   FONT).getlength(t) * k
    return w / 100 * fs / 72 * 10


def wrapped(s, fs, w, bold=False):
    n = 0
    for para in s.split("\n"):
        line, n = "", n + 1
        for word in para.split(" "):
            trial = f"{line} {word}".strip()
            if line and width(trial, fs, bold) > w:
                n, line = n + 1, word
            else:
                line = trial
    return n


@lru_cache(None)
def _outline(name):
    """Glyph outline of the bundled Font Awesome face as cubic commands."""
    from fontTools.pens.basePen import decomposeQuadraticSegment
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    font = TTFont(ASSETS / "fa-solid-900.ttf")
    gs = font.getGlyphSet()
    g = gs[font.getBestCmap()[int(FA[name], 16)]]
    pen, bp = DecomposingRecordingPen(gs), BoundsPen(gs)
    g.draw(pen); g.draw(bp)
    out, cur = [], None
    for op, a in pen.value:
        if op == "moveTo":
            out.append(["M", a[0]]); cur = a[0]
        elif op == "lineTo":
            out.append(["L", a[0]]); cur = a[0]
        elif op == "curveTo":
            out.append(["C", *a]); cur = a[-1]
        elif op == "qCurveTo":
            for q, e in decomposeQuadraticSegment(a):
                out.append(["C", *[tuple(u + (v - u) * 2 / 3 for u, v in
                                         zip(r, q)) for r in (cur, e)], e])
                cur = e
        else:
            out.append(["Z"])
    return out, bp.bounds


class Fig:
    """One figure on one slide; H is its printed height in inches."""

    def __init__(self, prs, stem, H, note="", font="Times New Roman"):
        global FONT
        FONT = font
        self.s = prs.slides.add_slide(prs.slide_layouts[6])
        self.stem, self.H = stem, H
        self.y0 = (SLIDE_H - 2 * H) / 2
        self.texts, self.boxes = [], {}
        if note:
            self.s.notes_slide.notes_text_frame.text = note

    # ---- coordinates
    def X(self, x):
        return Emu(int(round(x * U * 914400)))

    def Y(self, y):
        return Emu(int(round((self.y0 + (self.H * 10 - y) * U) * 914400)))

    @staticmethod
    def L(v):
        return Emu(int(round(v * U * 914400)))

    # ---- paint
    @staticmethod
    def _paint(sh, fc, ec, lw, dash, alpha=None):
        if fc is None:
            sh.fill.background()
        else:
            sh.fill.solid()
            sh.fill.fore_color.rgb = RGBColor.from_string(fc)
            if alpha is not None:
                clr = sh.fill._xPr.find(qn("a:solidFill"))[0]
                etree.SubElement(clr, qn("a:alpha")).set("val",
                                                         str(int(alpha * 1e5)))
        if ec is None:
            sh.line.fill.background()
        else:
            Fig._line(sh, ec, lw, dash)

    @staticmethod
    def _line(sh, ec, lw, dash=None, head=False):
        sh.line.color.rgb = RGBColor.from_string(ec)
        sh.line.width = Pt(2 * lw)
        ln = sh.line._get_or_add_ln()
        if dash:
            d = etree.SubElement(ln, qn("a:prstDash"))
            d.set("val", dash)
        if head:
            e = etree.SubElement(ln, qn("a:tailEnd"))
            e.set("type", "triangle"); e.set("w", "med"); e.set("len", "med")

    @staticmethod
    def _plain(sh):
        st = sh._element.find(qn("p:style"))
        if st is not None:
            sh._element.remove(st)

    def shape(self, kind, x, y, w, h, fc="FFFFFF", ec="222222", lw=0.7,
              dash=None, name=None, adj=None, alpha=None):
        """`x, y` is the lower-left corner."""
        sh = self.s.shapes.add_shape(getattr(MSO_SHAPE, kind), self.X(x),
                                     self.Y(y + h), self.L(w), self.L(h))
        self._plain(sh)
        if adj is not None:
            for i, v in enumerate(adj):
                sh.adjustments[i] = v
        self._paint(sh, fc, ec, lw, dash, alpha)
        if name:
            sh.name = name
        return sh

    def text(self, x, y, w, h, s, fs=8.0, c="222222", b=False, al="l",
             an="m", gap=0.0, bullet=None, name=None, fill=None, rot=0,
             ls=None, check=True):
        """Text box with lower-left corner (x, y); newlines start paragraphs,
        `gap` is the space between them in printed points."""
        tb = self.s.shapes.add_textbox(self.X(x), self.Y(y + h), self.L(w),
                                       self.L(h))
        if rot:
            tb.rotation = rot
        if fill:
            tb.fill.solid()
            tb.fill.fore_color.rgb = RGBColor.from_string(fill)
        tf = tb.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.word_wrap = True
        tf.vertical_anchor = _ANCH[an]
        for i, para in enumerate(s.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = _ALIGN[al]
            if gap and i:
                p.space_before = Pt(2 * gap)
            if ls:
                p.line_spacing = ls
            if "`" in para:            # maths fonts carry very tall line boxes
                p.line_spacing = Pt(2 * fs * 1.15)
            if bullet:
                pPr = p._p.get_or_add_pPr()
                ind = int(self.L(0.95))
                pPr.set("marL", str(ind)); pPr.set("indent", str(-ind))
                bc = etree.SubElement(pPr, qn("a:buClr"))
                etree.SubElement(bc, qn("a:srgbClr")).set("val", bullet)
                etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
                etree.SubElement(pPr, qn("a:buChar")).set("char", "\u2022")
            for t, st in runs(para):
                r = p.add_run()
                r.text = t
                f = r.font
                f.size, f.bold, f.italic = Pt(2 * fs), b or st["b"], st["i"]
                f.name = MATH if st["math"] else FONT
                f.color.rgb = RGBColor.from_string(c)
                rPr = r._r.get_or_add_rPr()
                rPr.set("lang", "en-GB")
                if st["base"]:
                    rPr.set("baseline", str(st["base"]))
        tb.name = name or re.sub(r"[*_^{}`/\n]+", " ", s).strip()[:40]
        iw = w - (0.95 if bullet else 0)
        n = wrapped(s, fs, iw, b)
        need = (n * fs * 1.15 * (ls or 1) + gap * s.count("\n")) / 7.2
        wide = max(width(q, fs, b) for q in s.split("\n"))
        self.texts.append(dict(s=s, x=x, y=y, w=w, h=h, need=need, n=n,
                               used=min(wide, iw) + (w - iw), al=al, an=an,
                               rot=rot, check=check))
        return tb

    def poly(self, cmds, fc=None, ec=None, lw=0.8, dash=None, head=False,
             alpha=None, name=None, parent=None, raw=False):
        """Freeform from M/L/C/Z commands in canvas units."""
        pts = [q for c in cmds for q in c[1:]]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        lo, hi = min(p[1] for p in pts), max(p[1] for p in pts)
        px = (lambda p: (int(self.X(p[0]) - self.X(x0)),
                         int(self.Y(p[1]) - self.Y(hi))))
        W = max(int(self.X(x1) - self.X(x0)), 1)
        H = max(int(self.Y(lo) - self.Y(hi)), 1)
        sh = (parent or self.s).shapes.add_shape(
            MSO_SHAPE.RECTANGLE, self.X(x0), self.Y(hi), W, H)
        self._plain(sh)
        spPr = sh._element.spPr
        old = spPr.find(qn("a:prstGeom"))
        geo = etree.Element(qn("a:custGeom"))
        for t in ("avLst", "gdLst", "ahLst", "cxnLst"):
            etree.SubElement(geo, qn(f"a:{t}"))
        rc = etree.SubElement(geo, qn("a:rect"))
        for k, v in zip("ltrb", "ltrb"):
            rc.set(k, v)
        path = etree.SubElement(etree.SubElement(geo, qn("a:pathLst")),
                                qn("a:path"))
        path.set("w", str(W)); path.set("h", str(H))
        if fc is None:
            path.set("fill", "none")
        tag = {"M": "moveTo", "L": "lnTo", "C": "cubicBezTo", "Z": "close"}
        for c in cmds:
            e = etree.SubElement(path, qn(f"a:{tag[c[0]]}"))
            for q in c[1:]:
                a, b_ = px(q)
                pt = etree.SubElement(e, qn("a:pt"))
                pt.set("x", str(a)); pt.set("y", str(b_))
        spPr.replace(old, geo)
        self._paint(sh, fc, None, lw, None, alpha)
        if ec:
            self._line(sh, ec, lw, dash, head)
        if name:
            sh.name = name
        return sh

    def glyph(self, x, y, name, size, c="222222"):
        """Font Awesome pictogram centred on (x, y) as one freeform; `size` is
        its longer side."""
        cmds, (x0, y0, x1, y1) = _outline(name)
        k = size / max(x1 - x0, y1 - y0)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        return self.poly([[q[0]] + [(x + (p[0] - mx) * k, y + (p[1] - my) * k)
                                    for p in q[1:]] for q in cmds],
                         fc=c, name=f"pictogram: {name}")

    def link(self, a, sa, b, sb, c="222222", lw=0.8, dash=None):
        """Straight connector glued to connection sites of two shapes."""
        ends = []
        for sh, i in ((a, sa), (b, sb)):
            oval = sh.auto_shape_type == MSO_SHAPE.OVAL
            fx, fy = (OVAL_SITES if oval else RECT_SITES)[i]
            ends += [int(sh.left + fx * sh.width), int(sh.top + fy * sh.height)]
        cn = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *ends)
        cn._connect_begin_to(a, sa)
        cn._connect_end_to(b, sb)
        self._plain(cn)
        self._line(cn, c, lw, dash, True)
        cn.name = "arrow"
        return cn

    def arrow(self, p, q, c="222222", lw=0.8, dash=None, head=True):
        cn = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, self.X(p[0]),
                                         self.Y(p[1]), self.X(q[0]),
                                         self.Y(q[1]))
        self._plain(cn)
        self._line(cn, c, lw, dash, head)
        cn.name = "arrow" if head else "line"
        return cn

    # ---- layout audit, used by the tests
    def audit(self):
        bad, ext = [], []
        for t in self.texts:
            if t["need"] > t["h"] + 0.05 and not t["rot"]:
                bad.append(f"{self.stem}: {t['s'][:40]!r} needs "
                           f"{t['need']:.1f} of {t['h']:.1f} units")
            if t["rot"] or not t["check"]:
                continue
            x = {"l": t["x"], "c": t["x"] + (t["w"] - t["used"]) / 2,
                 "r": t["x"] + t["w"] - t["used"]}[t["al"]]
            y = {"b": t["y"], "m": t["y"] + (t["h"] - t["need"]) / 2,
                 "t": t["y"] + t["h"] - t["need"]}[t["an"]]
            ext.append((x, y, x + t["used"], y + t["need"], t["s"][:30]))
            if x < 0 or x + t["used"] > 65 or y < 0 or \
                    y + t["need"] > self.H * 10:
                bad.append(f"{self.stem}: {t['s'][:40]!r} leaves the canvas")
        for i, a in enumerate(ext):
            for b in ext[i + 1:]:
                if min(a[2], b[2]) - max(a[0], b[0]) > 0.1 and \
                        min(a[3], b[3]) - max(a[1], b[1]) > 0.25:
                    bad.append(f"{self.stem}: {a[4]!r} overlaps {b[4]!r}")
        return bad
