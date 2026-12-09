"""Small WordprocessingML generator for filling the Phase 2 template."""
import re
import struct
from xml.sax.saxutils import escape

TEXT_W = 9026
BORDER = ('<w:tcBorders><w:top w:val="single" w:color="000000" w:sz="4"/><w:left w:val="single" '
          'w:color="000000" w:sz="4"/><w:bottom w:val="single" w:color="000000" w:sz="4"/>'
          '<w:right w:val="single" w:color="000000" w:sz="4"/></w:tcBorders>')
MARGIN = ('<w:tcMar><w:top w:type="dxa" w:w="60"/><w:left w:type="dxa" w:w="100"/>'
          '<w:bottom w:type="dxa" w:w="60"/><w:right w:type="dxa" w:w="100"/></w:tcMar>')

_TOKEN = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|`[^`]+`|\[TO DO[^\]]*\]|_\{[^}]+\}|\^\{[^}]+\})")


def esc(text):
    return escape(text)


def run(text, bold=False, italic=False, size=None, font=None, highlight=None, color=None,
        vert=None):
    props = []
    if font:
        props.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:eastAsia="{font}"/>')
    if bold:
        props.append("<w:b/><w:bCs/>")
    if italic:
        props.append("<w:i/><w:iCs/>")
    if color:
        props.append(f'<w:color w:val="{color}"/>')
    if size:
        props.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    if highlight:
        props.append(f'<w:highlight w:val="{highlight}"/>')
    if vert:
        props.append(f'<w:vertAlign w:val="{vert}"/>')
    rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>'


def rich(text, size=None, font=None, bold=False, italic=False):
    """Inline markup: **bold**, *italic*, `code`, [TO DO ...], _{sub}, ^{sup}."""
    out = []
    for part in _TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append(run(part[2:-2], bold=True, italic=italic, size=size, font=font))
        elif part.startswith("`") and part.endswith("`"):
            out.append(run(part[1:-1], size=size or 22, font="Consolas", bold=bold))
        elif part.startswith("[TO DO"):
            out.append(run(part, bold=True, size=size, highlight="yellow"))
        elif part.startswith("_{"):
            out.append(run(part[2:-1], size=size, font=font, bold=bold, italic=italic, vert="subscript"))
        elif part.startswith("^{"):
            out.append(run(part[2:-1], size=size, font=font, bold=bold, italic=italic, vert="superscript"))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append(run(part[1:-1], italic=True, bold=bold, size=size, font=font))
        else:
            out.append(run(part, size=size, font=font, bold=bold, italic=italic))
    return "".join(out)


def para(text="", style=None, align=None, keep_next=False, after=120, before=0, line=None,
         size=None, font=None, bold=False, italic=False, num=None, indent=None, raw=None,
         page_break_before=False):
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if page_break_before:
        ppr.append("<w:pageBreakBefore/>")
    if num is not None:
        ppr.append(f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>')
    spacing = f'<w:spacing w:before="{before}" w:after="{after}"'
    if line:
        spacing += f' w:line="{line}" w:lineRule="auto"'
    ppr.append(spacing + "/>")
    if indent:
        ppr.append(f'<w:ind w:left="{indent}"/>')
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    body = raw if raw is not None else rich(text, size=size, font=font, bold=bold, italic=italic)
    return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{body}</w:p>"


def h1(text, page_break=False):
    return para(text, style="Heading1", keep_next=True, page_break_before=page_break, after=160, before=360)


def h2(text):
    return para(text, style="Heading2", keep_next=True, after=100, before=240)


def h3(text):
    return para(text, keep_next=True, bold=True, after=80, before=180)


def bullets(items):
    return "".join(para(t, num=1, after=60) for t in items)


def _cell(content_xml, width, fill=None):
    shd = f'<w:shd w:fill="{fill}" w:color="auto" w:val="clear"/>' if fill else ""
    return (f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{width}"/>{BORDER}{shd}{MARGIN}'
            f'<w:vAlign w:val="top"/></w:tcPr>{content_xml}</w:tc>')


def _cell_paras(text, bold=False, size=20):
    parts = text.split("\n") if text else [""]
    return "".join(
        f'<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="252" w:lineRule="auto"/></w:pPr>'
        f"{rich(p, size=size, bold=bold)}</w:p>" for p in parts)


def table(headers, rows, widths, size=20, caption=None):
    assert abs(sum(widths) - TEXT_W) <= 2, (sum(widths), headers)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    out = [f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{sum(widths)}"/>'
           '<w:tblLayout w:type="fixed"/></w:tblPr>'
           f"<w:tblGrid>{grid}</w:tblGrid>"]
    out.append('<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' +
               "".join(_cell(_cell_paras(h, bold=True, size=size), w, "E7E7E7")
                       for h, w in zip(headers, widths)) + "</w:tr>")
    for row in rows:
        out.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' +
                   "".join(_cell(_cell_paras(str(c), size=size), w) for c, w in zip(row, widths)) +
                   "</w:tr>")
    out.append("</w:tbl>")
    xml = "".join(out)
    if caption:
        xml = para(caption, italic=True, size=20, keep_next=True, after=60, before=120) + xml
    return xml + para("", after=0, line=240)


def code_block(lines, caption=None, size=17):
    paras = "".join(
        f'<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="240" w:lineRule="auto"/></w:pPr>'
        f"{run(l if l else ' ', size=size, font='Consolas')}</w:p>" for l in lines)
    xml = ('<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="9026"/><w:tblLayout w:type="fixed"/></w:tblPr>'
           '<w:tblGrid><w:gridCol w:w="9026"/></w:tblGrid><w:tr>'
           + _cell(paras, 9026, "F4F6F8") + "</w:tr></w:tbl>")
    if caption:
        xml = para(caption, bold=True, size=21, keep_next=True, after=60, before=120) + xml
    return xml + para("", after=0, line=240)


def png_size(path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    return struct.unpack(">II", head[16:24])


class Images:
    def __init__(self):
        self.items = []  # (rid, name, path)
        self.counter = 100

    def add(self, path, width_cm, caption):
        self.counter += 1
        rid = f"rId{self.counter}"
        name = f"report_fig{self.counter}.png"
        self.items.append((rid, name, path))
        w_px, h_px = png_size(path)
        cx = int(width_cm * 360000)
        cy = int(cx * h_px / w_px)
        pid = self.counter
        drawing = (
            f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{pid}" name="Figure {pid}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{pid}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
        return (para(raw=drawing, align="center", keep_next=True, after=60, before=120, line=240)
                + para(caption, italic=True, size=20, align="center", after=200))
