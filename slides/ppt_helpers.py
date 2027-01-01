from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

NAVY = RGBColor(11, 31, 51)
NAVY2 = RGBColor(18, 52, 77)
TEAL = RGBColor(14, 124, 134)
TEAL2 = RGBColor(22, 163, 168)
ORANGE = RGBColor(242, 165, 65)
CORAL = RGBColor(228, 87, 86)
GREEN = RGBColor(42, 157, 143)
MUTED = RGBColor(107, 124, 147)
LIGHT = RGBColor(244, 247, 251)
SOFT = RGBColor(238, 245, 248)
WHITE = RGBColor(255, 255, 255)
DARKTEXT = RGBColor(29, 49, 68)

FONT = "Microsoft YaHei"


def set_font(run, size=12, color=NAVY, bold=False, font=FONT, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", font)


def add_text(slide, x, y, w, h, text, size=12, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, line_spacing=1.12, font=FONT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run(); r.text = str(text); set_font(r, size, color, bold, font)
    return tb


def add_rich(slide, x, y, w, h, parts, size=12, color=NAVY, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, line_spacing=1.12):
    """parts: list of (text, bold, color_or_None)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align; p.line_spacing = line_spacing
    for text, bold, c in parts:
        r = p.add_run(); r.text = text; set_font(r, size, c or color, bold)
    return tb


def add_paragraphs(slide, x, y, w, h, items, size=12, color=DARKTEXT, bullet="• ",
                   bullet_color=TEAL, line_spacing=1.25, space_after=6, title_size=None):
    """items: list of (bold_lead, rest) or str; optional. Returns textbox."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        if isinstance(item, tuple):
            lead, rest = item
            rb = p.add_run(); rb.text = bullet; set_font(rb, size, bullet_color, True)
            r1 = p.add_run(); r1.text = lead; set_font(r1, size, NAVY, True)
            if rest:
                r2 = p.add_run(); r2.text = rest; set_font(r2, size, color, False)
        else:
            rb = p.add_run(); rb.text = bullet; set_font(rb, size, bullet_color, True)
            r = p.add_run(); r.text = str(item); set_font(r, size, color, False)
    return tb


def add_rect(slide, x, y, w, h, fill, line=None, radius=True, transparency=0.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            s.adjustments[0] = 0.08
        except Exception:
            pass
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if transparency:
        s.fill.transparency = transparency
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def add_line(slide, x1, y1, x2, y2, color=TEAL, width=2):
    s = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    s.line.color.rgb = color; s.line.width = Pt(width)
    return s


def add_header(slide, title, subtitle=None, tag=None, num=None):
    add_rect(slide, 0.55, 0.43, 0.08, 0.46, TEAL, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 0.78, 0.32, 9.9, 0.55, title, 23, NAVY, True)
    if subtitle:
        add_text(slide, 0.78, 0.90, 10.8, 0.32, subtitle, 10.5, MUTED, False)
    if tag:
        add_tag(slide, 11.05, 0.42, 1.72, tag)


def add_tag(slide, x, y, w, text, fill=SOFT, color=TEAL, size=9):
    s = add_rect(slide, x, y, w, 0.30, fill)
    tf = s.text_frame; tf.clear(); tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text; set_font(r, size, color, True)
    return s


def add_footer(slide, num=None, text="人工智能与计算科学 A · 期末考核 · 题目三（拓展题）"):
    add_line(slide, 0.55, 7.02, 12.78, 7.02, RGBColor(230, 237, 245), 0.8)
    add_text(slide, 0.55, 7.10, 8.8, 0.22, text, 8, MUTED)
    if num is not None:
        add_text(slide, 12.3, 7.10, 0.48, 0.22, str(num), 8.5, MUTED, False, PP_ALIGN.RIGHT)


def add_picture(slide, path, x, y, w=None, h=None, border=True):
    kwargs = {}
    if w is not None: kwargs["width"] = Inches(w)
    if h is not None: kwargs["height"] = Inches(h)
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kwargs)
    if border:
        pic.line.color.rgb = RGBColor(220, 230, 240)
        pic.line.width = Pt(0.8)
    return pic


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=9, header_size=9,
              header_fill=TEAL, first_col_bold=False, row_height=0.30, header_height=0.34,
              highlight_rows=None, highlight_fill=RGBColor(239, 250, 247), align_center=False):
    nrows = len(rows) + 1; ncols = len(headers)
    shape = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    table.first_row = True
    table.horz_banding = False
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(w * cw / total)
    table.rows[0].height = Inches(header_height)
    for i in range(1, nrows):
        table.rows[i].height = Inches(row_height)
    highlight_rows = set(highlight_rows or [])
    for c, text in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
        cell.margin_left = Inches(0.04); cell.margin_right = Inches(0.04)
        cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame; tf.clear(); tf.word_wrap = True
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER if align_center else PP_ALIGN.LEFT
        r = p.add_run(); r.text = str(text); set_font(r, header_size, WHITE, True)
    for ri, row in enumerate(rows, start=1):
        fill = highlight_fill if ri-1 in highlight_rows else (WHITE if ri % 2 else RGBColor(249, 252, 254))
        for ci, val in enumerate(row):
            cell = table.cell(ri, ci)
            cell.fill.solid(); cell.fill.fore_color.rgb = fill
            cell.margin_left = Inches(0.04); cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.015); cell.margin_bottom = Inches(0.015)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.clear(); tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if (align_center or ci > 0) else PP_ALIGN.LEFT
            r = p.add_run(); r.text = str(val)
            set_font(r, font_size, NAVY, (first_col_bold and ci == 0))
    return table


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def new_slide(prs, bg=WHITE):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bgshape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bgshape.fill.solid(); bgshape.fill.fore_color.rgb = bg
    bgshape.line.fill.background()
    bgshape.shadow.inherit = False
    # move background to back
    sp = bgshape._element
    sp.getparent().remove(sp)
    slide.shapes._spTree.insert(2, sp)
    return slide
