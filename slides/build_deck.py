"""Build the PRISM-HGS presentation on the HUST template.

Run from the repository root:
    python3 slides/build_deck.py
Input:  slides/_render/hust.pptx (copy of "HUST PPT Template 2020 ( Blue 16x9).pptx")
Output: slides/PRISM-HGS_slides_v4.pptx, the full deck (v1, v2 and v3 are kept)
Main-set numbers come from results/summary_main_lit_ga3.md (PRISM-HGS, NSGA-II+, NSGA-III+, MOEA/D+;
normalised HV = HV / 1.21); Route DP checks from PROGRESS.md.
Figures: slides/make_figures2.py and slides/make_figures3.py.
"""
import re

from PIL import Image

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.packuri import PackURI
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TEMPLATE = "slides/_render/hust.pptx"
OUT = "slides/PRISM-HGS_slides_v6.pptx"     # v1 to v5 are kept; v4 holds the user's own edits of 21/12

NAVY = RGBColor(0x00, 0x33, 0x66)
RED = RGBColor(0xC0, 0x20, 0x34)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x5B, 0x65, 0x73)
TINT = RGBColor(0xEE, 0xF2, 0xF7)
REDTINT = RGBColor(0xFB, 0xEA, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xC9, 0xD2, 0xDE)
BASE_COLORS = [RGBColor(0x5B, 0x65, 0x73), RGBColor(0x7F, 0x8F, 0xA6), RGBColor(0xA9, 0xB7, 0xC9),
               RGBColor(0xD0, 0xD7, 0xE1)]
FONT = "Arial"
MONO = "Courier New"

prs = Presentation(TEMPLATE)
LAYOUTS = {l.part.partname: l for m in prs.slide_masters for l in m.slide_layouts}


def layout(n):
    return LAYOUTS["/ppt/slideLayouts/slideLayout%d.xml" % n]


# ---------------------------------------------------------------- helpers

def style_run(run, size, color=INK, bold=False, italic=False, font=None):
    f = run.font
    f.name = font or FONT
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color


def fill_frame(tf, paras, size=16, color=INK, align=PP_ALIGN.LEFT, space=6, anchor=MSO_ANCHOR.TOP):
    """paras: list of items. Item = str, or dict(text|runs, size, color, bold, bullet, level, align, space)."""
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for k, item in enumerate(paras):
        if isinstance(item, str):
            item = {"text": item}
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = item.get("align", align)
        p.space_after = Pt(item.get("space", space))
        runs = item.get("runs") or [(item["text"], {})]
        for text, opt in runs:
            # "_{x}" -> subscript, "^{x}" -> superscript
            for piece in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", text):
                if not piece:
                    continue
                shift = None
                if piece.startswith("_{"):
                    piece, shift = piece[2:-1], "-25000"
                elif piece.startswith("^{"):
                    piece, shift = piece[2:-1], "30000"
                r = p.add_run()
                r.text = piece
                style_run(r, opt.get("size", item.get("size", size)), opt.get("color", item.get("color", color)),
                          opt.get("bold", item.get("bold", False)), opt.get("italic", item.get("italic", False)),
                          opt.get("font", item.get("font")))
                if shift:
                    r._r.get_or_add_rPr().set("baseline", shift)
        if item.get("bullet"):
            level = item.get("level", 0)
            pPr = p._p.get_or_add_pPr()
            indent = Inches(0.28)
            pPr.set("marL", str(int(indent * (level + 1))))
            pPr.set("indent", str(-int(indent)))
            buClr = etree.SubElement(pPr, qn("a:buClr"))
            clr = etree.SubElement(buClr, qn("a:srgbClr"))
            clr.set("val", "C02034" if level == 0 else "5B6573")
            buFont = etree.SubElement(pPr, qn("a:buFont"))
            buFont.set("typeface", FONT)
            bu = etree.SubElement(pPr, qn("a:buChar"))
            bu.set("char", "•" if level == 0 else "–")


def text(slide, x, y, w, h, paras, **kw):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_frame(tb.text_frame, paras, **kw)
    return tb


def box(slide, x, y, w, h, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06, line=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def card(slide, x, y, w, h, head, body, fill=TINT, head_color=NAVY, size=16, head_size=19):
    box(slide, x, y, w, h, fill)
    paras = [{"text": head, "size": head_size, "bold": True, "color": head_color, "space": 8}]
    paras += [b if isinstance(b, dict) else {"text": b, "size": size} for b in body]
    text(slide, x + 0.15, y + 0.12, w - 0.3, h - 0.2, paras)


def badge(slide, x, y, d, label, fill=NAVY, size=16):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    fill_frame(tf, [{"text": label, "size": size, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space": 0}],
               anchor=MSO_ANCHOR.MIDDLE)
    return s


def arrow(slide, x1, y1, x2, y2, color=MUTED, width=2.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    return c


def title(slide, t):
    text(slide, 0.45, 0.05, 12.4, 0.62, [{"text": t, "size": 24, "bold": True, "color": WHITE, "space": 0}],
         anchor=MSO_ANCHOR.MIDDLE)


def source(slide, t):
    text(slide, 0.5, 6.38, 12.3, 0.32, [{"text": t, "size": 10, "color": MUTED, "italic": True, "space": 0}])


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def content(t):
    s = prs.slides.add_slide(layout(25))
    title(s, t)
    return s


def picture(slide, path, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(path, Inches(x), Inches(y), **kw)


def table(slide, x, y, w, rows, col_w, size=13, head_size=14, row_h=0.42, bold_first_col=False, highlight=None,
          head_h=None):
    nr, nc = len(rows), len(rows[0])
    head_h = head_h or row_h
    shp = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(head_h + row_h * (nr - 1)))
    tbl = shp.table
    tblPr = tbl._tbl.tblPr
    for child in list(tblPr):
        if child.tag == qn("a:tableStyleId"):
            tblPr.remove(child)
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i in range(nr):
        tbl.rows[i].height = Inches(head_h if i == 0 else row_h)
        for j in range(nc):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = NAVY
            elif highlight is not None and i in highlight:
                cell.fill.fore_color.rgb = REDTINT
            else:
                cell.fill.fore_color.rgb = WHITE if i % 2 else TINT
            val = rows[i][j]
            color = WHITE if i == 0 else INK
            bold = i == 0 or (bold_first_col and j == 0)
            tf = cell.text_frame
            fill_frame(tf, [{"text": str(val), "size": head_size if i == 0 else size, "color": color,
                             "bold": bold, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
    return tbl


KEYWORDS = re.compile(r"\b(for each|for|to|do|if|then|return|and|not|exists|in|is|of|by)\b")


def code(slide, x, y, w, h, lines, size=13):
    """Pseudocode box: keywords bold navy, '// comments' grey italic, header line bold red."""
    box(slide, x, y, w, h, fill=TINT)
    paras = []
    for ln in lines:
        body, sep, comment = ln.partition("//")
        body = body.replace(" ", "\u00a0")
        if ln.startswith("Algorithm"):
            runs = [(body, {"bold": True, "color": RED})]
        else:
            runs = []
            for piece in KEYWORDS.split(body.replace("\u00a0", " ")):
                if not piece:
                    continue
                opt = {"bold": True, "color": NAVY} if KEYWORDS.fullmatch(piece) else {}
                runs.append((piece.replace(" ", "\u00a0"), opt))
        if sep:
            runs.append(("//" + comment.replace(" ", "\u00a0"), {"color": MUTED, "italic": True}))
        if not runs:
            runs = [("\u00a0", {})]
        paras.append({"runs": runs, "size": size, "font": MONO, "space": 1})
    text(slide, x + 0.15, y + 0.1, w - 0.3, h - 0.2, paras)


def eqpic(slide, name, x, y, scale=0.75, center_w=None):
    """Formula image rendered at 300 dpi by make_figures2.py; placed at its natural size times scale."""
    path = "slides/figs/%s.png" % name
    pw, ph = Image.open(path).size
    wi, hi = pw / 300 * scale, ph / 300 * scale
    if center_w:
        x = x + (center_w - wi) / 2
    slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(wi), Inches(hi))
    return wi, hi


def divider(num, head, sub):
    s = prs.slides.add_slide(layout(61))
    text(s, 5.2, 1.85, 7.6, 1.1, [{"text": num, "size": 66, "bold": True, "color": RED, "space": 0}])
    text(s, 5.2, 3.05, 7.6, 1.3, [{"text": head, "size": 34, "bold": True, "color": NAVY, "space": 0}])
    text(s, 5.2, 4.45, 7.4, 1.0, [{"text": sub, "size": 18, "color": MUTED, "space": 0}])
    return s


# ---------------------------------------------------------------- template slides
sld = prs.slides._sldIdLst
for el in list(sld)[2:8]:          # drop the empty sample slides 3-8, keep cover, title, thank-you
    prs.part.drop_rel(el.rId)
    sld.remove(el)
# New slides are named slide<count+1>.xml; move the thank-you part out of the way.
prs.slides[2].part.partname = PackURI("/ppt/slides/slide900.xml")

# Slide 2: title
s = prs.slides[1]
text(s, 0.75, 1.5, 7.0, 0.9, [{"text": "PRISM-HGS", "size": 44, "bold": True, "color": NAVY, "space": 0}])
text(s, 0.75, 2.38, 6.6, 1.5, [{"text": "Thuật toán tiến hoá lai cho bài toán định tuyến xe tải – drone hai mục tiêu "
                                       "(makespan, năng lượng) trong giao hàng cứu trợ",
                               "size": 20, "color": NAVY, "space": 0}])
text(s, 0.75, 3.85, 6.6, 0.4, [{"text": "Học phần: Tính toán tiến hoá  ·  Hà Nội, 11/2026", "size": 15,
                               "color": MUTED, "space": 0}])
text(s, 0.75, 4.3, 4.0, 0.4, [{"text": "Nhóm thực hiện", "size": 16, "bold": True, "color": RED, "space": 0}])
members = [("Nguyễn Văn Phú Thái", "20235214"), ("Nguyễn Đức Quý", "20235207"),
           ("Đào Kiều Thịnh Quang", "20235202"), ("Nguyễn Ngọc Lê Minh", "20235162"),
           ("Trần Đình Tùng", "20235240")]
text(s, 0.75, 4.68, 2.9, 1.8, [{"text": n, "size": 15, "color": INK, "space": 3} for n, _ in members])
text(s, 3.6, 4.68, 1.3, 1.8, [{"text": m, "size": 15, "color": MUTED, "space": 3} for _, m in members])
notes(s, "Giới thiệu đề tài và các thành viên nhóm.")

# ---------------------------------------------------------------- agenda
s = content("Nội dung")
items = ["Giới thiệu vấn đề nghiên cứu", "Các nghiên cứu liên quan", "Bài toán nghiên cứu",
         "Hướng tiếp cận và đề xuất", "Thử nghiệm và kết quả", "Bình luận"]
for k, it in enumerate(items):
    col, row = (0, k) if k < 3 else (1, k - 3)
    x, y = 0.9 + col * 6.1, 1.8 + row * 1.45
    badge(s, x, y, 0.72, "%02d" % (k + 1), fill=NAVY if k % 2 == 0 else RED, size=18)
    text(s, x + 0.95, y + 0.08, 4.9, 0.6, [{"text": it, "size": 22, "bold": True, "color": INK, "space": 0}],
         anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Sáu phần, theo đúng trình tự: vấn đề → nghiên cứu liên quan → bài toán → đề xuất → thử nghiệm và kết quả → bình luận.")

# ================================================================ 01
divider("01", "Giới thiệu vấn đề nghiên cứu", "Giao hàng cứu trợ khi đường bộ bị cắt")

s = content("Bối cảnh: giao hàng cứu trợ khi đường bộ bị cắt")
text(s, 0.5, 1.1, 6.2, 3.0, [
    {"runs": [("Xe tải ", {"bold": True, "color": NAVY}),
              ("chở được nhiều hàng nhưng không vào được vùng bị cô lập khi đường bộ bị cắt", {})],
     "bullet": True, "size": 18, "space": 16},
    {"runs": [("Drone ", {"bold": True, "color": RED}),
              ("bay qua được chỗ đường bị cắt, nhưng chỉ chở tối đa 30 kg và bay khoảng 18–29 phút "
               "mỗi lần sạc (DJI FlyCart 30)", {})], "bullet": True, "size": 18, "space": 16},
    {"runs": [("Kết hợp: ", {"bold": True, "color": NAVY}),
              ("xe tải chở drone tới gần, drone cất cánh từ xe giao hàng rồi hạ xuống để xe đón và sạc tiếp", {})],
     "bullet": True, "size": 18, "space": 16},
])
box(s, 0.5, 4.2, 6.25, 2.05, fill=TINT)
text(s, 0.65, 4.27, 6.0, 1.95, [
    {"text": "Bài gốc của đề tài: Wang, Li, Yang, Peng (2025)", "size": 15, "bold": True, "color": NAVY, "space": 3},
    {"text": "“UAV–Ground Vehicle Collaborative Delivery in Emergency Response: A Review of Key Technologies "
             "and Future Trends”, Applied Sciences 15(17), 9803 (ĐH Đồng Tế, Thượng Hải)", "size": 13, "italic": True,
     "space": 4},
    {"text": "Đây là bài tổng quan, không có mô hình hay số liệu: hệ thống lại 8 hướng nghiên cứu về giao hàng khẩn "
             "cấp bằng UAV. Nhóm chọn hướng thứ 5 (§2.5): định tuyến xe mặt đất phối hợp với UAV, rồi tự xây mô hình; "
             "tham số lấy từ thông số thật (DJI FlyCart 30, các bài ở trang tài liệu tham khảo)", "size": 13, "space": 0},
])
picture(s, "slides/figs/concept.png", 6.95, 1.15, w=5.9)
source(s, "Nguồn: Wang et al., Appl. Sci. 2025, 15(17), 9803, doi 10.3390/app15179803. Thông số drone: DJI FlyCart 30.")
notes(s, "Đi thẳng vào vấn đề: khi đường bộ bị cắt, xe tải không vào được, drone thì chở ít và pin ngắn. "
         "Hình bên phải đọc theo 3 bước: (1) xe tải đi vòng từ depot, dừng ở một điểm và phóng drone; (2) con đường "
         "duy nhất vào vùng bị cô lập đã bị cắt (dấu X), nên chỉ drone bay qua được để giao cho khách ở đó; "
         "(3) trong lúc drone bay, xe tải đi tiếp tới điểm hạ linh hoạt (tam giác), đón drone, sạc pin, rồi chạy tiếp về depot.")

s = content("Vấn đề nghiên cứu")
rows3 = [("Cho", "Depot, 100 khách (vị trí, nhu cầu, cửa sổ thời gian), M cặp xe tải – drone, 10 điểm hạ linh hoạt"),
         ("Quyết định", "Route của từng xe tải · khách nào giao bằng drone · phóng và hạ drone ở đâu · "
                        "sạc pin bao nhiêu ở mỗi điểm dừng"),
         ("Mục tiêu", "Đồng thời giảm makespan (lúc xe cuối cùng về depot) và tổng năng lượng (diesel + điện)"),
         ("Khó ở chỗ", "Hai mục tiêu mâu thuẫn: nhanh hơn cần nhiều xe, nhiều chuyến drone → tốn năng lượng hơn. "
                       "Pin, đồng bộ xe – drone, cửa sổ thời gian và khách chỉ drone tới được ràng buộc lẫn nhau")]
for k, (h, b) in enumerate(rows3):
    y = 1.05 + k * 1.33
    box(s, 0.5, y, 1.95, 1.15, fill=RED if k == 3 else NAVY)
    text(s, 0.55, y, 1.85, 1.15, [{"text": h, "size": 18, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER,
                                   "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 2.55, y, 6.1, 1.15, fill=REDTINT if k == 3 else TINT)
    text(s, 2.7, y, 5.85, 1.15, [{"text": b, "size": 16, "color": INK, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
box(s, 9.0, 1.05, 3.85, 5.14, fill=NAVY)
text(s, 9.2, 1.25, 3.45, 4.8, [
    {"text": "Câu hỏi nghiên cứu", "size": 20, "bold": True, "color": WHITE, "space": 14},
    {"text": "Làm sao tìm được cả tập Pareto (makespan, năng lượng) tốt hơn NSGA-II, NSGA-III "
             "và MOEA/D trong cùng thời gian chạy?", "size": 18, "color": WHITE, "space": 16},
    {"text": "→ Người điều phối chọn một phương án trên tập đó theo tình huống: cần nhanh hay cần tiết kiệm.",
     "size": 16, "color": RGBColor(0xCA, 0xDC, 0xFC), "space": 0},
])
notes(s, "Bài toán: cho dữ liệu khách và đội xe, quyết định route, phương tiện, điểm phóng/hạ và lượng sạc. "
         "Hai mục tiêu mâu thuẫn nên đầu ra là cả một tập Pareto.")

s = content("Đóng góp của nghiên cứu")
contrib = [("Tách thứ tự khỏi cách phục vụ", "Cá thể chỉ là danh sách route. Mọi quyết định về drone (phương tiện, "
                                              "điểm phóng / hạ, lượng sạc) do bộ giải mã tính"),
           ("Route DP", "Quy hoạch động gán nhãn tìm mọi phương án không bị trội cho một route cố định; "
                        "khớp simulator 100% (0 sai lệch / 1093 phương án)"),
           ("Outer Split", "Ghép front của từng route thành front của cả lời giải: một tập route cho trung bình "
                           "13 điểm Pareto (baseline: 4.1–4.6)"),
           ("Tìm kiếm có định hướng", "Trên archive Pareto: Gap lấp khe lớn nhất, Spread mở rộng đầu makespan, "
                                      "ε-SP master ghép lại các route tốt")]
for k, (h, b) in enumerate(contrib):
    x, y = 0.5 + (k % 2) * 6.25, 1.1 + (k // 2) * 2.6
    box(s, x, y, 6.0, 2.35, fill=REDTINT if k == 0 else TINT)
    badge(s, x + 0.25, y + 0.3, 0.75, str(k + 1), fill=RED if k == 0 else NAVY, size=20)
    text(s, x + 1.2, y + 0.22, 4.65, 2.05, [{"text": h, "size": 20, "bold": True, "color": NAVY, "space": 6},
                                           {"text": b, "size": 17, "color": INK, "space": 0}])
notes(s, "Bốn đóng góp về thuật toán. Quan trọng nhất là cách biểu diễn: tiến hoá chỉ tìm thứ tự khách, "
         "còn phần khó (drone, pin, đồng bộ) được giải chính xác trong bộ giải mã Route DP và Outer Split.")

# ================================================================ 02
divider("02", "Các nghiên cứu liên quan", "Điểm chung và khác biệt so với bài này")

RW = [["Công trình", "Nhiều xe tải", "2 mục tiêu (front Pareto)", "Cửa sổ thời gian", "Điểm hạ linh hoạt",
       "Sạc pin từng phần", "Khách chỉ drone", "Phương pháp"],
      ["Murray & Chu 2015 [8]", "✗", "✗", "✗", "✗", "✗", "✗", "MILP + heuristic"],
      ["Sacramento et al. 2019 [9]", "✓", "✗", "✗", "✗", "✗", "✗", "ALNS"],
      ["Salama & Srinivas 2022 [10]", "✗", "✗", "✗", "✓", "✗", "✗", "SA + VNS"],
      ["Yin et al. 2023 [11]", "✓", "✗", "✓", "✗", "✗", "✗", "Branch-and-price-and-cut, gán nhãn"],
      ["Zhang et al. 2026 [21]", "✓", "✓", "✗", "✗", "✗", "✗", "ε-AMOSA-ALNS"],
      ["Bài này", "✓", "✓", "✓", "✓", "✓", "✓", "PRISM-HGS"]]
s = content("Các nghiên cứu liên quan: giống ✓, khác ✗ so với bài này")
tbl = table(s, 0.5, 1.0, 12.35, RW, [2.95, 1.1, 1.3, 1.1, 1.2, 1.2, 1.1, 2.4], size=14, head_size=14,
            row_h=0.62, head_h=0.75, bold_first_col=True, highlight=[6])
GREEN = RGBColor(0x1B, 0x7F, 0x3B)
for i in range(1, len(RW)):
    for j in range(1, 7):
        cell = tbl.cell(i, j)
        para = cell.text_frame.paragraphs[0]
        para.alignment = PP_ALIGN.CENTER
        for r in para.runs:
            r.font.size = Pt(22)
            r.font.bold = True
            r.font.color.rgb = GREEN if RW[i][j] == "✓" else RED
for j in range(1, 7):
    tbl.cell(0, j).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
for r in tbl.cell(6, 7).text_frame.paragraphs[0].runs:
    r.font.bold = True
    r.font.color.rgb = RED
text(s, 0.5, 5.8, 12.35, 0.55, [{"runs": [
    ("Mỗi công trình chỉ xét 1–2 yếu tố; ", {"bold": True, "color": NAVY}),
    ("Zhang 2026 gần bài này nhất (nhiều xe tải + front Pareto), nhưng không có cửa sổ thời gian, "
     "điểm hạ linh hoạt và sạc từng phần.", {})], "size": 15, "space": 0}])
source(s, "Mỗi cột: công trình có xét yếu tố đó (✓) hay không (✗). Số trong ngoặc là số thứ tự ở trang tài liệu tham khảo.")
notes(s, "Đọc theo cột: Murray & Chu là bài gốc 1 xe tải + 1 drone; Sacramento mở rộng ra nhiều xe tải; Salama & Srinivas "
         "đưa ra điểm hạ linh hoạt (điểm dừng không phải khách); Yin thêm cửa sổ thời gian và dùng thuật toán gán nhãn "
         "giống Route DP; Zhang 2026 tìm cả front Pareto cho nhiều xe tải. Không bài nào có đủ 6 yếu tố "
         "cùng lúc, đó là chỗ bài này đóng góp. Slide sau nói kỹ hơn về Zhang 2026.")

s = content("Zhang, Pan & Gen (2026): bài toán và kết quả")
rows = [["", "Zhang et al. 2026 (MOVRPD-UTs)", "Bài này"],
        ["Bối cảnh", "Cứu trợ sau động đất, dữ liệu quận Kartal (Thổ Nhĩ Kỳ)", "Cứu trợ khi đường bộ bị cắt, dữ liệu Solomon"],
        ["Hai mục tiêu", "Thời gian giao hàng · chi phí di chuyển", "Makespan · năng lượng"],
        ["Bất định", "Thời gian xe tải bất định, tối ưu bền vững (budget Γ)", "Tất định"],
        ["Drone", "Nhiều drone mỗi xe, nhiều khách mỗi chuyến", "1 drone mỗi xe, 1 khách mỗi chuyến"],
        ["Nơi hạ drone", "Tại điểm nhu cầu hoặc depot", "Khách, depot hoặc 10 điểm linh hoạt"],
        ["Sạc pin", "Sạc trên xe, bỏ qua thời gian sạc", "Sạc từng phần, có tính thời gian"],
        ["Cửa sổ thời gian", "Không", "Có (mềm)"]]
table(s, 0.5, 1.0, 12.35, rows, [2.1, 5.45, 4.8], size=14.5, head_size=15, row_h=0.42, head_h=0.45, bold_first_col=True)
cards3 = [("8–28%", "chi phí thấp hơn NSGA-II, MOEA/D và SPEA2"),
          ("13–40%", "thời gian giao thấp hơn cùng ba thuật toán đó"),
          ("+9.4%", "HV so với chỉ dùng ALNS (+77.7% so với chỉ dùng AMOSA)")]
for k, (n, lab) in enumerate(cards3):
    x = 0.5 + k * 4.18
    box(s, x, 4.62, 3.99, 1.4, fill=TINT)
    text(s, x + 0.2, 4.67, 3.6, 1.3, [{"text": n, "size": 28, "bold": True, "color": RED, "space": 0},
                                      {"text": lab, "size": 14, "color": INK, "space": 0}])
source(s, "Nguồn: Zhang H., Pan C., Gen M., Swarm Evol. Comput. 101 (2026) 102309 [21]. Số liệu do bài báo công bố trên bộ 20–100 điểm "
          "của họ, không phải bộ test của nhóm.")
notes(s, "Bài gần nhất về bối cảnh: cũng là cứu trợ, nhiều xe tải, hai mục tiêu. Mô hình hai tầng: tầng 1 chia hàng công bằng "
         "(chỉ số Gini), tầng 2 định tuyến với hai mục tiêu thời gian và chi phí. Khác biệt chính: họ có bất định và "
         "nhiều khách mỗi chuyến drone; bài này có cửa sổ thời gian, điểm hạ linh hoạt và sạc từng phần.")

s = content("ε-AMOSA-ALNS (Zhang 2026) và bản chuyển thể của nhóm")
card(s, 0.5, 1.05, 6.0, 3.75, "Thuật toán", [
    {"text": "Khởi tạo: chèn rẻ nhất + 2-opt, sau đó gán chuyến drone", "bullet": True, "size": 15.5, "space": 7},
    {"text": "Mỗi vòng: 1 trong 4 toán tử phá (Shaw, cụm, ngẫu nhiên, tệ nhất) + 1 trong 4 toán tử sửa (regret-2, tham lam, "
             "ưu tiên drone, drone ngẫu nhiên)", "bullet": True, "size": 15.5, "space": 7},
    {"text": "AMOSA: nhận lời giải mới theo mức độ trội và nhiệt độ", "bullet": True, "size": 15.5, "space": 7},
    {"text": "ε-dominance: mỗi ô của không gian mục tiêu chỉ giữ 1 lời giải → archive gọn", "bullet": True, "size": 15.5, "space": 7},
    {"text": "Trọng số toán tử cập nhật mỗi 10 vòng", "bullet": True, "size": 15.5, "space": 0}], head_size=19)
card(s, 6.85, 1.05, 6.0, 3.75, "Bản chuyển thể cho bài toán này", [
    {"text": "Thời gian tất định, 1 drone mỗi xe, 1 khách mỗi chuyến", "bullet": True, "size": 15.5, "space": 7},
    {"text": "3 toán tử phá: ngẫu nhiên, gần nhau, trễ / thiếu pin", "bullet": True, "size": 15.5, "space": 7},
    {"text": "Chèn lại: ưu tiên khách chỉ drone; thử xe tải và drone; xét depot + 2 điểm linh hoạt gần nhất",
     "bullet": True, "size": 15.5, "space": 7},
    {"text": "Pin, sạc từng phần, trễ, tải: dùng chung simulator với PRISM-HGS", "bullet": True, "size": 15.5, "space": 7},
    {"text": "Ô ε rộng 1% giá trị mỗi mục tiêu ở lời giải đầu", "bullet": True, "size": 15.5, "space": 0}],
     head_color=RED, head_size=19)
notes(s, "Bên trái là thuật toán của bài báo, bên phải là những chỗ nhóm phải đổi vì bài toán khác. HV chỉ so được khi mọi "
         "thuật toán dùng chung điểm lý tưởng và giá trị tệ nhất của từng instance; kết quả chạy thử trên cùng thang nằm ở "
         "phần 05.")

s = content("Khoảng trống nghiên cứu và thuật toán nền")
text(s, 0.5, 1.0, 6.4, 0.5, [{"text": "Khoảng trống", "size": 19, "bold": True, "color": RED, "space": 0}])
gaps = ["Không công trình nào ở trên xét cùng lúc: hai mục tiêu thời gian – năng lượng, điểm hạ linh hoạt, "
        "sạc từng phần, cửa sổ thời gian và khách chỉ drone tới được",
        "Công trình đa mục tiêu (Zhang 2026) không có điểm hạ linh hoạt, sạc từng phần và cửa sổ thời gian; "
        "phương pháp chính xác (branch-and-price, Yin 2023) cho một lời giải, không cho cả tập Pareto",
        "MOEA tổng quát mã hoá cả quyết định phục vụ (xe tải / drone, điểm hạ, mức sạc) vào nhiễm sắc thể → "
        "lai ghép và đột biến dễ phá vỡ tính khả thi"]
for k, g in enumerate(gaps):
    y = 1.6 + k * 1.55
    badge(s, 0.55, y + 0.05, 0.55, str(k + 1), fill=RED, size=15)
    text(s, 1.3, y, 5.6, 1.5, [{"text": g, "size": 16, "color": INK, "space": 0}])
box(s, 7.25, 1.05, 5.6, 5.15)
text(s, 7.45, 1.2, 5.25, 4.95, [
    {"text": "Thuật toán nền được dùng lại", "size": 18, "bold": True, "color": NAVY, "space": 8},
    {"runs": [("HGS", {"bold": True}), (" — Vidal et al. 2012: quần thể + giáo dục cục bộ", {})], "bullet": True, "size": 15},
    {"runs": [("Split", {"bold": True}), (" — Prins 2004: giải mã tối ưu bằng quy hoạch động", {})], "bullet": True, "size": 15},
    {"runs": [("ALNS", {"bold": True}), (" — Ropke & Pisinger 2006: phá và sửa thích nghi", {})], "bullet": True, "size": 15},
    {"runs": [("SREX", {"bold": True}), (" — Nagata & Kobayashi 2010: lai ghép theo route", {})], "bullet": True, "size": 15, "space": 14},
    {"text": "Baseline so sánh", "size": 18, "bold": True, "color": NAVY, "space": 8},
    {"runs": [("NSGA-II", {"bold": True}), (" — Deb et al. 2002", {})], "bullet": True, "size": 15},
    {"runs": [("NSGA-III", {"bold": True}), (" — Deb & Jain 2014", {})], "bullet": True, "size": 15},
    {"runs": [("MOEA/D", {"bold": True}), (" — Zhang & Li 2007", {})], "bullet": True, "size": 15},
])
notes(s, "Khoảng trống: chưa có công trình gộp đủ các ràng buộc thực tế với hai mục tiêu thời gian – năng lượng, "
         "và cách mã hoá của MOEA tổng quát khó giữ khả thi. PRISM-HGS dựa trên HGS, Split, ALNS và SREX; "
         "so sánh với ba MOEA tổng quát (NSGA-II, NSGA-III, MOEA/D).")

# ================================================================ 03
divider("03", "Bài toán nghiên cứu", "Định tuyến xe tải – drone hai mục tiêu với điểm hạ linh hoạt, sạc từng phần, cửa sổ thời gian mềm")

s = content("Mô tả bài toán")
text(s, 0.5, 1.0, 6.0, 3.3, [
    {"text": "Depot, 100 khách (dữ liệu Solomon), M = 25 cặp xe tải – drone, mỗi xe chở đúng 1 drone", "bullet": True, "size": 16, "space": 8},
    {"text": "Mỗi khách được phục vụ đúng một lần, bằng xe tải hoặc drone; mỗi chuyến drone giao cho 1 khách (≤ 30 kg)", "bullet": True, "size": 16, "space": 8},
    {"text": "Drone phóng ở điểm dừng h, hạ ở điểm dừng h+1 của cùng xe; bên đến trước phải chờ", "bullet": True, "size": 16, "space": 8},
    {"text": "Sạc từng phần khi drone ở trên xe; không sạc khi bay; pin luôn ≥ 20%", "bullet": True, "size": 16, "space": 8},
    {"text": "Cửa sổ thời gian mềm tại lúc bắt đầu phục vụ; tổng trễ ≤ ε_{L} = 50 phút", "bullet": True, "size": 16, "space": 0},
])
box(s, 0.5, 4.35, 6.0, 1.9, fill=REDTINT)
text(s, 0.65, 4.42, 5.7, 1.8, [
    {"text": "10 điểm hạ linh hoạt (F1–F10) là gì?", "size": 17, "bold": True, "color": RED, "space": 4},
    {"text": "Vị trí không phải khách hàng (ví dụ một bãi trống ven đường) mà xe tải dừng lại chỉ để phóng hoặc "
             "đón drone. Không có hàng, không tốn thời gian phục vụ. Nhờ đó drone không phải hạ đúng ở khách kế "
             "tiếp, và xe có thể phóng drone ở gần khách chỉ drone tới được.", "size": 14, "color": INK, "space": 0}])
picture(s, "slides/figs/route_R201_A.png", 6.75, 0.95, h=5.4)
notes(s, "Điểm hạ linh hoạt: 10 điểm trong mỗi instance, toạ độ sinh ngẫu nhiên đều trong ô [10, 90] × [10, 90] "
         "và cố định theo tên instance. Hình bên phải là một lời giải thật của PRISM-HGS trên R201_A: 6 xe tải, "
         "34 chuyến drone; đường liền là xe tải, đường đứt là drone, tam giác đỏ là điểm hạ linh hoạt.")

s = content("Mô hình hai mục tiêu")
objs = [("f_{1} — Makespan", "eq_f1", "A_{k,H}: thời điểm xe k về lại depot (H: điểm dừng cuối)"),
        ("f_{2} — Năng lượng (đơn vị: pin đầy, 3.97 kWh)", "eq_f2",
         "E^{T}: xe tải, theo quãng đường · E^{D}: một chuyến drone · η_{c} = 0.81")]
for k, (h, eqn, cap) in enumerate(objs):
    x = 0.5 + k * 6.25
    box(s, x, 1.0, 6.0, 1.75, fill=REDTINT if k == 0 else TINT)
    text(s, x + 0.15, 1.05, 5.7, 0.4, [{"text": h, "size": 16, "bold": True, "color": RED if k == 0 else NAVY, "space": 0}])
    eqpic(s, eqn, x, 1.45 if k == 0 else 1.38, scale=0.8, center_w=6.0)
    text(s, x + 0.15, 2.3, 5.7, 0.4, [{"text": cap, "size": 13, "color": MUTED, "space": 0}])
text(s, 0.5, 2.85, 6.0, 0.4, [{"text": "Ràng buộc chính", "size": 18, "bold": True, "color": NAVY, "space": 0}])
cons = [("Năng lượng một chuyến drone i → j → g", ["eq_ed"], "bay có tải tới j, bay rỗng về g, cộng lúc lơ lửng chờ xe"),
        ("Đồng bộ xe tải – drone tại điểm hạ", ["eq_sync", "eq_wait"], None),
        ("Pin và sạc từng phần", ["eq_bat", "eq_chg"], None),
        ("Cửa sổ thời gian mềm", ["eq_tw"], "S_{i}: lúc bắt đầu phục vụ khách i; ε_{L} = 50 phút")]
for k, (h, eqs, cap) in enumerate(cons):
    x, y = 0.5 + (k % 2) * 6.25, 3.3 + (k // 2) * 1.55
    box(s, x, y, 6.0, 1.42, fill=WHITE, line=LINE)
    text(s, x + 0.15, y + 0.05, 5.7, 0.4, [{"text": h, "size": 15, "bold": True, "color": NAVY, "space": 0}])
    yy = y + 0.45
    for e in eqs:
        _, hh = eqpic(s, e, x, yy, scale=0.72, center_w=6.0)
        yy += hh + 0.06
    if cap:
        text(s, x + 0.15, y + 1.0, 5.7, 0.38, [{"text": cap, "size": 12, "color": MUTED, "space": 0}])
source(s, "Ký hiệu: k xe, h điểm dừng; u_{k,h} = 1 nếu chặng h có chuyến drone; D_{k,h}: lúc rời điểm h; Δ^{T}, Δ^{D}: thời gian chặng "
          "của xe / drone; B_{k,h}: pin lúc rời h; q_{k,h}: lượng sạc thêm; ρ: tốc độ sạc (1C); c: thời gian dừng sạc; "
          "τ^{T}: thời gian xe chạy chặng h; r = 1 phút thu hồi. f_{2} quy diesel ra kWh rồi chia 3.97 kWh.")
notes(s, "f1 là makespan, f2 là tổng năng lượng. Năng lượng drone tuyến tính theo tải (Dorling 2017), "
         "bay bằng và lơ lửng cùng công suất. Bên đến điểm hạ trước phải chờ: H là drone lơ lửng chờ, W là xe chờ. "
         "Pin phải đủ cho chuyến bay cộng mức an toàn 20%; lượng sạc bị giới hạn bởi thời gian drone ở trên xe.")

s = content("Hai biến thể của bộ test (ví dụ R201)")
picture(s, "slides/figs/variants_R201.png", 0.45, 0.95, h=5.35)
for k, (h, b) in enumerate([("A — Solomon nguyên vẹn", "Dữ liệu khách giữ nguyên. Khách nặng hơn 30 kg (ô vuông rỗng) "
                                                       "chỉ xe tải giao được; các khách còn lại xe tải hoặc drone đều giao được."),
                            ("B — có khách chỉ drone tới", "Như A, thêm 15 khách bị cắt đường bộ (dấu ×), chọn ngẫu nhiên "
                                                           "trong các khách ≤ 30 kg, cố định theo tên instance → bắt buộc "
                                                           "giao bằng drone.")]):
    y = 1.05 + k * 2.65
    box(s, 8.85, y, 4.0, 2.45, fill=REDTINT if k == 1 else TINT)
    text(s, 9.0, y + 0.1, 3.7, 2.3, [{"text": h, "size": 18, "bold": True, "color": RED if k == 1 else NAVY, "space": 8},
                                     {"text": b, "size": 15, "color": INK, "space": 0}])
notes(s, "Hai biến thể dùng chung toạ độ, nhu cầu, cửa sổ thời gian và 10 điểm hạ linh hoạt. Biến thể B đánh dấu 15 khách "
         "bị cắt đường bộ: xe tải không tới được, chỉ drone giao được. Ô vuông rỗng là khách quá 30 kg, chỉ xe tải giao.")

s = content("Tham số mô hình và bộ test")
rows = [["Tham số", "Giá trị", "Nguồn"],
        ["Tốc độ xe tải", "30 km/h", "Zhen et al. 2022"],
        ["Tốc độ drone", "15 m/s", "DJI FlyCart 30"],
        ["Tải trọng drone", "30 kg", "DJI FlyCart 30"],
        ["Pin drone", "2 × 1984 Wh", "DJI DB2000"],
        ["Lơ lửng tối đa", "29 phút (rỗng) / 18 phút (30 kg)", "DJI FlyCart 30"],
        ["Mức pin tối thiểu", "20%", "Dukkanci et al. 2021"],
        ["Sạc; hiệu suất", "1C; η_{c} = 0.81", "DJI; Stolaroff et al. 2018"],
        ["Năng lượng xe tải", "0.10 L/km × 8.9 kWh/L", "Zhen et al. 2022; AFDC"]]
table(s, 0.5, 1.05, 7.6, rows, [2.25, 2.9, 2.45], size=15, head_size=16, row_h=0.6, bold_first_col=True)
box(s, 8.4, 1.05, 4.45, 5.15)
text(s, 8.6, 1.2, 4.1, 4.9, [
    {"text": "Bộ test", "size": 18, "bold": True, "color": NAVY, "space": 8},
    {"text": "56 file Solomon × 2 biến thể = 112 instance", "bullet": True, "size": 16, "space": 8},
    {"text": "Họ C: khách theo cụm · R: ngẫu nhiên · RC: hỗn hợp", "bullet": True, "size": 16, "space": 8},
    {"text": "Loại 1 (C1, R1, RC1): cửa sổ hẹp, xe nhỏ; loại 2: cửa sổ rộng, xe lớn", "bullet": True, "size": 16, "space": 8},
    {"text": "1 đơn vị khoảng cách = 0.5 km, 1 đơn vị thời gian = 1 phút, nên 30 km/h khớp đúng Solomon",
     "bullet": True, "size": 16, "space": 0}])
notes(s, "Dữ liệu khách hàng là 56 file Solomon gốc, không sửa. Phần drone thêm vào với tham số có nguồn.")

# ================================================================ 04
divider("04", "Hướng tiếp cận và đề xuất", "PRISM-HGS: tách “thứ tự khách” khỏi “cách phục vụ”")

s = content("Ý tưởng chính: tách thứ tự khỏi cách phục vụ")
card(s, 0.5, 1.1, 5.85, 2.85, "Baseline (NSGA-II+, NSGA-III+, MOEA/D+)", [
    {"text": "Cá thể = danh sách route (thứ tự khách)", "bullet": True, "size": 18, "space": 12},
    {"text": "Xếp route xe tải trước, gán drone sau theo quy tắc tiết kiệm tham lam", "bullet": True, "size": 18, "space": 12},
    {"text": "Một tập route → một lời giải", "bullet": True, "size": 18, "space": 12}], head_color=MUTED)
card(s, 7.0, 1.1, 5.85, 2.85, "PRISM-HGS (đề xuất)", [
    {"text": "Cá thể = danh sách route (chỉ thứ tự khách)", "bullet": True, "size": 18, "space": 12},
    {"text": "Bộ giải mã quyết định xe tải / drone, điểm hạ, lượng sạc bằng quy hoạch động", "bullet": True, "size": 18, "space": 12},
    {"text": "Một tập route → cả một front lời giải", "bullet": True, "size": 18, "space": 12}], fill=REDTINT, head_color=RED)
arrow(s, 6.45, 2.5, 6.9, 2.5, color=RED, width=3)
box(s, 0.5, 4.3, 12.35, 1.75, fill=NAVY)
text(s, 0.75, 4.4, 11.9, 1.55, [
    {"runs": [("PRISM-HGS", {"bold": True}), (" = Pareto Resource-constrained Split with Integrated Set-partitioning Master, "
                                              "trong khung Hybrid Genetic Search", {})], "size": 18, "color": WHITE, "space": 6},
    {"text": "Không gian tìm kiếm nhỏ hơn (chỉ thứ tự), phần ràng buộc khó được giải chính xác trong bộ giải mã.",
     "size": 17, "color": RGBColor(0xCA, 0xDC, 0xFC), "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Điểm khác biệt cốt lõi: thuật toán tiến hoá chỉ tìm thứ tự khách trên các route, còn các quyết định "
         "liên quan đến drone được giải tối ưu trong bộ giải mã. Nhờ vậy một tập route cho cả một front.")

s = content("Sơ đồ PRISM-HGS")
flow = [("Quần thể", "100 cá thể\n(danh sách route)"),
        ("Chọn cách sinh con", "HGS 65% · ALNS 20%\nGap 10% · Spread 5%"),
        ("Giải mã", "tham lam → khả thi?\n→ Route DP + Outer Split"),
        ("Archive Pareto", "lời giải không bị trội\n(cả front của Route DP)")]
xs = [0.5, 3.7, 6.9, 10.1]
for k, (h, b) in enumerate(flow):
    fill = REDTINT if k == 2 else TINT
    box(s, xs[k], 1.35, 2.75, 1.95, fill=fill)
    text(s, xs[k] + 0.1, 1.45, 2.55, 1.8, [
        {"text": h, "size": 18, "bold": True, "color": RED if k == 2 else NAVY, "align": PP_ALIGN.CENTER, "space": 6},
        {"text": b, "size": 15, "color": INK, "align": PP_ALIGN.CENTER, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
    if k < 3:
        arrow(s, xs[k] + 2.8, 2.32, xs[k + 1] - 0.05, 2.32)
box(s, 10.1, 4.05, 2.75, 1.95, fill=NAVY)
text(s, 10.2, 4.15, 2.55, 1.8, [
    {"text": "ε-SP master", "size": 18, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space": 6},
    {"text": "mỗi 1000 bước: ghép lại route trong pool (MILP)", "size": 14, "color": WHITE,
     "align": PP_ALIGN.CENTER, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 11.25, 3.35, 11.25, 4.0)
arrow(s, 11.75, 4.0, 11.75, 3.35)
box(s, 0.5, 4.05, 9.25, 1.95)
text(s, 0.7, 4.15, 8.9, 1.8, [
    {"text": "Vòng lặp (lặp tới hết 60 s, trả về archive)", "size": 17, "bold": True, "color": NAVY, "space": 6},
    {"text": "HGS / ALNS: cha mẹ từ quần thể; con thay cá thể thua tournament nếu trội nó", "bullet": True, "size": 15, "space": 5},
    {"text": "Gap / Spread: xuất phát từ archive (khe lớn nhất; makespan nhỏ nhất)", "bullet": True, "size": 15, "space": 5},
    {"text": "Mọi con sau khi giải mã đưa cả front của nó vào archive", "bullet": True, "size": 15, "space": 0}])
notes(s, "Mỗi bước chọn một trong bốn cách sinh con, giải mã con, rồi đưa vào archive. Bộ giải mã chạy Route DP "
         "chỉ khi bản giải mã tham lam khả thi. Mỗi 1000 bước, ε-SP master ghép lại các route tốt từ archive. "
         "Slide sau liệt kê từng thành phần tiến hoá.")

s = content("PRISM-HGS theo các thành phần của thuật toán tiến hoá")
ea = [["Thành phần", "Trong PRISM-HGS"],
      ["Biểu diễn", "Danh sách route: thứ tự khách của từng xe. Không có gene xe tải / drone, điểm hạ hay mức sạc"],
      ["Khởi tạo", "100 cá thể: 4/5 sắp khách theo hạn cửa sổ thời gian (có nhiễu), 1/5 ngẫu nhiên; "
                   "chèn tham lam vào route theo cửa sổ thời gian"],
      ["Đánh giá", "Giải mã → front của cá thể. Cá thể mang điểm ít năng lượng nhất của front; "
                   "các điểm còn lại vào archive"],
      ["Chọn cha mẹ", "Tournament nhị phân: vi phạm nhỏ hơn thắng; cùng vi phạm thì makespan nhỏ hơn thắng"],
      ["Lai ghép", "SREX (xác suất 0.3): ghép các route nguyên vẹn của hai cha mẹ, chèn lại khách bị thiếu"],
      ["Đột biến", "relocate / swap / 2-opt*, chọn bằng bánh xe; điểm toán tử tăng khi con vào được archive"],
      ["Thay thế", "Steady-state: con thay cá thể thua tournament nếu con trội Pareto nó "
                   "(khi chưa khả thi: nếu vi phạm nhỏ hơn)"],
      ["Đa mục tiêu", "Archive ngoài giữ mọi lời giải không bị trội; kết quả trả về là archive"]]
table(s, 0.5, 1.0, 12.35, ea, [2.3, 10.05], size=15, head_size=16, row_h=0.6, head_h=0.45, bold_first_col=True)
notes(s, "Bảng này trả lời câu hỏi: phần tiến hoá nằm ở đâu và xử lý hai mục tiêu thế nào. Quần thể chỉ dùng để "
         "sinh con (chọn theo vi phạm rồi makespan); hai mục tiêu được giữ ở archive ngoài, và mỗi cá thể "
         "đóng góp cả front của nó vào archive nhờ Route DP.")

s = content("Route DP: giải mã tối ưu cho một route cố định")
text(s, 0.5, 0.95, 7.6, 0.45, [{"text": "Thứ tự khách cố định; với khách tiếp theo j có 4 cách phục vụ:",
                                "size": 17, "bold": True, "color": NAVY, "space": 0}])
picture(s, "slides/figs/route_dp_moves.png", 0.8, 1.4, w=7.0)
text(s, 0.5, 4.62, 7.6, 1.7, [
    {"runs": [("Nhãn ", {"bold": True}), ("ℓ = (A lúc sẵn sàng, B pin, E năng lượng, L trễ): một cách phục vụ "
                                         "các khách đã xét", {})], "size": 16, "space": 6},
    {"runs": [("Bỏ nhãn bị trội ", {"bold": True}), ("tại cùng nút: nhãn khác có A ≤, B ≥, E ≤, L ≤", {})], "size": 16, "space": 6},
    {"runs": [("Giới hạn: ", {"bold": True}), ("3 điểm linh hoạt gần nhất, ≤ 16 nhãn mỗi nút "
                                            "(route > 15 khách: 2 và 8); cache theo route", {})], "size": 16, "space": 0},
])
stats = [("0", "sai lệch so với simulator trên 1093 phương án DP"),
         ("136/172", "route (4 instance thử): front DP trội hẳn phương án tham lam; 36 route còn lại không kém hơn"),
         ("13.0", "điểm mỗi front (baseline: 4.1–4.6)")]
for k, (n, lab) in enumerate(stats):
    y = 1.05 + k * 1.75
    box(s, 8.3, y, 4.55, 1.55, fill=NAVY if k == 0 else TINT)
    text(s, 8.45, y + 0.1, 4.25, 1.4, [
        {"text": n, "size": 36, "bold": True, "color": WHITE if k == 0 else RED, "space": 0},
        {"text": lab, "size": 15, "color": WHITE if k == 0 else INK, "space": 0}])
notes(s, "Route DP duyệt thứ tự khách cố định, mỗi khách có 4 lựa chọn phục vụ. Nhãn bị trội trên cùng trạng thái "
         "được bỏ. Kết quả DP được kiểm tra lại bằng simulator: 0 sai lệch trên 1093 phương án.")

s = content("Route DP: mã giả")
code(s, 0.5, 1.0, 12.35, 3.3, [
    "Algorithm 1  RouteDP(r = (j_{1}, …, j_{n}))        // customer order is fixed",
    " 1  S_{0} ← { (node = depot, A = 0, B = B_{max}, E = 0, L = 0) }",
    " 2  for p ← 0 to n − 1 do",
    " 3      j ← j_{p+1};  k ← j_{p+2} (if p + 1 < n)",
    " 4      for each label ℓ in Thin(S_{p}) do          // ≤ 1+F nodes, ≤ K = 16 labels per node",
    " 5          if j is not drone-only then Push(S_{p+1}, Serve(Drive(ℓ, j)))         // T",
    " 6          if j is drone-eligible then",
    " 7              for each launch λ in {ℓ} ∪ {Drive(ℓ, f) : f in Near(ℓ.node, j)} do  // F-jump",
    " 8                  if k exists and k is not drone-only then Push(S_{p+2}, Serve(Fly(λ, j, k)))  // D-C",
    " 9                  for each g in Near(λ.node, j) ∪ ({depot} if p + 1 = n) do",
    "10                      Push(S_{p+1}, Fly(λ, j, g))                                  // D-F",
    "11  return NonDominated({ Drive(ℓ, depot) : ℓ in S_{n} })        // on (A, E, L)",
], size=14)
helpers = [("Drive(ℓ, v)", "Xe chạy tới v. Drone ở trên xe được sạc theo thời gian chạy; cộng năng lượng xe tải."),
           ("Fly(λ, j, g)", "Drone giao j rồi hạ ở g. Sạc thêm khi dừng vừa đủ để B ≥ E^{D} + B_{min} (chia đôi, ≤ I = 45 bước); "
                            "trả về ⊥ nếu không đủ pin."),
           ("Push(S, ℓ)", "Bỏ ℓ nếu ℓ = ⊥ hoặc L > ε_{L}, hoặc bị một nhãn cùng nút trội; xoá các nhãn mà ℓ trội."),
           ("Near(v, j)", "3 điểm linh hoạt có d(v, f) + d(f, j) nhỏ nhất. Thin: giữ tối đa 16 nhãn mỗi nút.")]
for k, (h, b) in enumerate(helpers):
    x = 0.5 + k * 3.13
    box(s, x, 4.45, 2.97, 1.85)
    text(s, x + 0.12, 4.52, 2.75, 1.75, [{"text": h, "size": 15, "bold": True, "color": RED, "font": MONO, "space": 4},
                                        {"text": b, "size": 13, "color": INK, "space": 0}])
notes(s, "Mã giả của Route DP. S_p là tập nhãn sau khi đã xử lý p khách đầu tiên của route. Với mỗi nhãn, "
         "khách tiếp theo j có thể do xe tải giao (T), hoặc drone giao rồi hạ ở khách kế tiếp (D-C) hay ở một điểm "
         "linh hoạt (D-F); trước khi phóng, xe có thể chạy tới điểm linh hoạt gần j (F-jump).")


s = content("Route DP: độ phức tạp và bài nhiều khách hơn")
box(s, 0.5, 0.95, 6.3, 0.85, fill=NAVY)
text(s, 0.7, 0.98, 5.9, 0.8, [
    {"text": "Một route n khách:  O(n · (1+F) · K · s² · I)", "size": 19, "bold": True, "color": WHITE, "space": 0},
    {"text": "tuyến tính theo n; F, K, s, I là hằng số cố định", "size": 13.5, "color": WHITE, "space": 0}],
     anchor=MSO_ANCHOR.MIDDLE)
sym = [["Ký hiệu", "Ý nghĩa (giá trị dùng trong bài)"],
       ["n", "số khách của route"],
       ["1 + F", "số nút ở một vị trí: khách vừa giao hoặc 1 trong F = 10 điểm linh hoạt (đo được: 2–3)"],
       ["K", "nhãn tối đa mỗi nút: 16 (8 nếu route > 15 khách)"],
       ["s²", "nhánh mỗi nhãn ≈ (1+s)(2+s): phóng / hạ ở khách hoặc s điểm gần nhất (s = 3; 2 nếu route > 15)"],
       ["I", "số bước chia đôi tìm thời gian sạc trong Fly: ≤ 45"]]
table(s, 0.5, 1.95, 6.3, sym, [0.95, 5.35], size=12, head_size=12.5, row_h=0.5, head_h=0.36, bold_first_col=True)
text(s, 0.5, 5.12, 6.3, 1.2, [
    {"runs": [("Cả lời giải: ", {"bold": True}), ("tổng các route = N khách → O(N) mỗi lần giải mã, cộng Outer Split "
                                                  "(nhỏ). Chi phí theo tổng số khách, không theo số route.", {})],
     "size": 12.5, "space": 4},
    {"runs": [("Giới hạn K giữ DP tuyến tính; ", {"bold": True, "color": RED}),
              ("không giới hạn thì số nhãn có thể tăng theo hàm mũ. Khi chạm K, DP thành tìm kiếm chùm (xấp xỉ).", {})],
     "size": 12.5, "space": 0}])
meas = [["n khách / route", "C201_A", "R201_A"],
        ["10", "0.4 ms", "1.8 ms"], ["20", "1.3 ms", "12 ms"], ["40", "4.5 ms", "46 ms"],
        ["80", "13 ms", "93 ms"], ["100", "33 ms", "121 ms"]]
text(s, 7.1, 0.98, 5.75, 0.4, [{"text": "Đo trên máy này (một route, trường hợp xấu nhất)", "size": 15, "bold": True,
                                "color": NAVY, "space": 0}])
table(s, 7.1, 1.4, 5.75, meas, [2.15, 1.8, 1.8], size=13, head_size=13, row_h=0.32, head_h=0.36, bold_first_col=True)
notes(s, "Độ phức tạp của Route DP cho một route n khách. Ở mỗi vị trí p, nhãn được gom theo nút: xe có thể đứng ở "
         "khách vừa giao hoặc ở một điểm linh hoạt, nên có tối đa 1 + F nút; mỗi nút giữ tối đa K nhãn; mỗi nhãn sinh "
         "khoảng (1+s)(2+s) con; mỗi lần gọi Fly tốn tối đa I bước chia đôi. Các hệ số này cố định nên thời gian tuyến "
         "tính theo n, và một lần giải mã cả lời giải tuyến tính theo tổng số khách N. Bài nhiều khách hơn vẫn chạy "
         "được; vấn đề là ngân sách thời gian và các toán tử O(N²), không phải DP.")

s = content("Outer Split: ghép front của các route")
picture(s, "slides/figs/outer_split.png", 1.53, 0.92, h=3.0)
text(s, 0.5, 3.98, 12.35, 0.6, [
    {"runs": [("Makespan của lời giải = route về muộn nhất → lấy max; ", {}),
              ("năng lượng và độ trễ cộng dồn → lấy tổng. ", {}),
              ("Mỗi điểm của front ghép = chọn 1 phương án cho mỗi route.", {"bold": True, "color": RED})],
     "size": 15, "space": 0}])
code(s, 0.5, 4.6, 12.35, 1.72, [
    "Algorithm 2  OuterSplit(F_{1}, …, F_{m})                  // F_{r} = Route DP front of route r",
    "1  P ← {(0, 0, 0)}",
    "2  for r ← 1 to m do",
    "3      P ← {(max(T, t), E + e, L + l) : (T, E, L) in P, (t, e, l) in F_{r}, L + l ≤ ε_{L}}",
    "4      P ← NonDominated(P);  if |P| > 64 then keep 64 points spread along T",
    "5  return P                                              // front of the whole solution",
], size=14)
source(s, "Hình minh hoạ với số giả định; độ trễ L không vẽ.")
notes(s, "Mỗi route có front riêng từ Route DP. Outer Split ghép lần lượt từng route: makespan lấy max vì xe về "
         "muộn nhất quyết định, năng lượng và trễ thì cộng. Bỏ tổ hợp vượt ε_L và tổ hợp bị trội, giữ tối đa 64 điểm. "
         "Ví dụ: 3 × 2 = 6 tổ hợp, còn lại 4 điểm không bị trội.")

s = content("Giải mã hai tầng và khách chỉ drone")
two = [("Giải mã hai tầng", NAVY, ["Tầng 1: giải mã tham lam (nhanh)",
                                  "Tầng 2: chỉ khi bản tham lam khả thi mới chạy Route DP + Outer Split → pha tìm khả thi vẫn nhanh",
                                  "Cá thể vào quần thể = lời giải ít năng lượng nhất của front; các điểm còn lại vào archive"]),
       ("Khách chỉ drone (biến thể B)", RED, ["F-jump trong giải mã tham lam: xe chạy tới điểm linh hoạt gần khách rồi phóng",
                                              "Khi chèn lại khách: phạt 10^{5} cho mỗi khách chỉ drone bị đẩy vào vị trí "
                                              "drone không tới được"])]
for k, (h, col, body) in enumerate(two):
    x = 0.5 + k * 6.25
    box(s, x, 1.1, 6.0, 3.85, fill=REDTINT if k == 1 else TINT)
    paras = [{"text": h, "size": 22, "bold": True, "color": col, "space": 14}]
    paras += [{"text": b, "bullet": True, "size": 19, "space": 14} for b in body]
    text(s, x + 0.2, 1.3, 5.6, 3.6, paras)
box(s, 0.5, 5.2, 12.35, 1.05, fill=NAVY)
text(s, 0.75, 5.25, 11.9, 0.95, [
    {"runs": [("Tác dụng đo được: ", {"bold": True}),
              ("bỏ Route DP → HV chuẩn hoá 0.783 → 0.553;  bỏ xử lý khách chỉ drone → 0.700 (R202_B chỉ khả thi 1/3)", {})],
     "size": 16, "color": WHITE, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Tầng 1 lọc trước: không tốn thời gian chạy DP cho lời giải chưa khả thi. Số HV ở đây lấy từ thí nghiệm ablation (slide ablation). Với biến thể B, F-jump và hàm phạt "
         "giữ cho khách chỉ drone luôn tới được.")

s = content("Các bước tìm kiếm")
steps = [("65%", "HGS", "Tournament; lai SREX (xác suất 0.3); đột biến relocate / swap / 2-opt* chọn thích nghi"),
         ("20%", "ALNS", "Phá 5–15 khách (ngẫu nhiên / liên quan); chèn lại theo quãng đường + 10 × trễ"),
         ("10%", "Gap", "Phá – sửa từ đầu mút của khe lớn nhất trong archive"),
         ("5%", "Spread", "Từ lời giải makespan nhỏ nhất: chuyển khách khỏi route về muộn nhất, cho mở thêm 1 xe")]
for k, (pct, h, b) in enumerate(steps):
    x = 0.5 + k * 3.13
    box(s, x, 1.1, 2.95, 3.45, fill=REDTINT if h in ("Gap", "Spread") else TINT)
    text(s, x + 0.15, 1.2, 2.65, 3.3, [
        {"text": pct, "size": 36, "bold": True, "color": RED, "space": 0},
        {"text": h, "size": 20, "bold": True, "color": NAVY, "space": 6},
        {"text": b, "size": 16, "color": INK, "space": 0}])
box(s, 0.5, 4.8, 12.35, 1.4, fill=NAVY)
text(s, 0.75, 4.88, 11.9, 1.25, [
    {"text": "ε-SP master (mỗi 1000 bước, ≤ 2 s)", "size": 18, "bold": True, "color": WHITE, "space": 4},
    {"text": "Chọn lại một tổ hợp route từ pool để tối thiểu năng lượng dưới một ngưỡng makespan τ (bài toán phủ tập, MILP)",
     "size": 16, "color": WHITE, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Bốn kiểu bước: HGS là chính; ALNS phá và sửa; Gap lấp khe lớn nhất của front; Spread mở rộng đầu "
         "makespan nhỏ. ε-SP master giải bài toán phủ tập trên pool route. Hai slide sau có mã giả.")

s = content("SREX: lai ghép bằng cách trao đổi nguyên route")
srex_steps = [("Chọn k route liên tiếp của cha A", "k ngẫu nhiên từ 1 tới một nửa số route"),
              ("Chọn k route của mẹ B trùng nhiều nhất", "route chứa nhiều khách của các route vừa chọn nhất"),
              ("Ghép con", "route còn lại của B (xoá khách đã có trong route của A) + nguyên k route của A"),
              ("Chèn khách bị sót", "mỗi khách chèn ngay sau khách gần nó nhất (theo khoảng cách)")]
for k, (h, b) in enumerate(srex_steps):
    y = 1.05 + k * 0.92
    badge(s, 0.5, y + 0.04, 0.42, str(k + 1), fill=RED, size=16)
    text(s, 1.05, y, 5.1, 0.88, [{"text": h, "size": 17, "bold": True, "color": NAVY, "space": 2},
                                {"text": b, "size": 14, "color": INK, "space": 0}])
ORANGE = RGBColor(0xE0, 0x8A, 0x00)


def chip(slide, x, y, label, fill, color=WHITE):
    c = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(0.36), Inches(0.36))
    c.adjustments[0] = 0.2
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    fill_frame(tf, [{"text": label, "size": 13, "bold": True, "color": color, "align": PP_ALIGN.CENTER, "space": 0}],
               anchor=MSO_ANCHOR.MIDDLE)


def route_row(slide, y, routes, subs=None):
    """routes: list of (name, [(label, fill, text color)], box fill, box line). Returns nothing."""
    x = 6.55
    for k, (name, chips, fill, line) in enumerate(routes):
        w = len(chips) * 0.36 + (len(chips) - 1) * 0.06 + 0.2
        box(slide, x, y, w, 0.52, fill=fill, line=line)
        for t, (label, cf, cc) in enumerate(chips):
            chip(slide, x + 0.1 + t * 0.42, y + 0.08, label, cf, cc)
        text(slide, x - 0.05, y - 0.3, w + 0.1, 0.28, [{"text": name, "size": 12, "bold": True, "color": MUTED,
                                                         "align": PP_ALIGN.CENTER, "space": 0}])
        if subs:
            text(slide, x - 0.15, y + 0.55, w + 0.3, 0.28, [{"text": subs[k], "size": 12, "color": RED if k < 2 else MUTED,
                                                             "align": PP_ALIGN.CENTER, "space": 0}])
        x += w + 0.18


GREYCHIP = RGBColor(0xA9, 0xB7, 0xC9)
FADED = RGBColor(0xDD, 0xE3, 0xEA)


def chips(labels, fill, color=WHITE):
    return [(str(v), fill, color) for v in labels]


text(s, 6.45, 0.95, 6.4, 0.3, [{"text": "Ví dụ: cha A chọn A1, A2 (k = 2)", "size": 14, "bold": True, "color": NAVY, "space": 0}])
route_row(s, 1.55, [("A1", chips([1, 2, 3], RED), REDTINT, RED), ("A2", chips([4, 5, 6], RED), REDTINT, RED),
                    ("A3", chips([7, 8, 9], GREYCHIP), TINT, None), ("A4", chips([10, 11], GREYCHIP), TINT, None)])
text(s, 6.45, 2.2, 6.4, 0.3, [{"text": "Mẹ B: bỏ 2 route trùng nhiều nhất (B1, B2)", "size": 14, "bold": True, "color": NAVY,
                               "space": 0}])
route_row(s, 2.8, [("B1", chips([1, 4, 2], FADED, MUTED), WHITE, LINE), ("B2", chips([3, 5, 7], FADED, MUTED), WHITE, LINE),
                   ("B3", [("6", FADED, MUTED), ("8", NAVY, WHITE)], TINT, None), ("B4", chips([9, 10, 11], NAVY), TINT, None)],
          subs=["trùng 3", "trùng 2", "trùng 1", "trùng 0"])
text(s, 6.45, 3.72, 6.4, 0.3, [{"text": "Con: 6 bị xoá khỏi B3 (đã có ở A2); 7 bị sót → chèn sau 8", "size": 14, "bold": True,
                                "color": NAVY, "space": 0}])
route_row(s, 4.32, [("B3 + 7", [("8", NAVY, WHITE), ("7", ORANGE, WHITE)], TINT, None), ("B4", chips([9, 10, 11], NAVY), TINT, None),
                    ("A1", chips([1, 2, 3], RED), REDTINT, RED), ("A2", chips([4, 5, 6], RED), REDTINT, RED)])
box(s, 0.5, 5.12, 12.35, 1.18, fill=NAVY)
text(s, 0.75, 5.17, 11.9, 1.08, [
    {"runs": [("Trong PRISM-HGS: ", {"bold": True}),
              ("dùng ở 30% số bước HGS (≈ 19.5% tổng số bước); con luôn được đột biến 1 lần rồi mới giải mã. "
               "Giữ nguyên route tốt của cha mẹ, khác BCRC của baseline (bỏ 1 route, chèn lại từng khách).", {})],
     "size": 15, "color": WHITE, "space": 4},
    {"runs": [("Ablation: ", {"bold": True}),
              ("bỏ SREX → HV 0.852 so với 0.859 (10 instance, 6 seed): không khác biệt có ý nghĩa.", {})],
     "size": 15, "color": WHITE, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
source(s, "Bản rút gọn của SREX [7]: route của B chọn theo số khách trùng; khách sót chèn theo khoảng cách, "
          "không xét cửa sổ thời gian. Ví dụ dùng số giả định. Code: truck_drone/prism/operators.py.")
notes(s, "SREX lai ở mức route. Lấy k route liên tiếp của cha A, tìm k route của mẹ B chứa nhiều khách của các route đó "
         "nhất và bỏ chúng. Các route còn lại của B được giữ nhưng xoá những khách đã có trong route của A, rồi thêm "
         "nguyên các route của A. Khách bị sót, như khách 7 trong ví dụ, được chèn ngay sau khách gần nhất. Vì giữ "
         "nguyên route nên route tốt của cha mẹ không bị xé lẻ như khi lai thứ tự từng khách. Trong PRISM-HGS, SREX "
         "chạy ở 30% bước HGS; ablation cho thấy bỏ SREX không làm HV thay đổi có ý nghĩa, phần quyết định là bộ giải "
         "mã Route DP và bước Gap.")

s = content("Bước Gap và bước Spread")
picture(s, "slides/figs/gap_spread.png", 0.6, 0.95, w=5.15)
text(s, 0.5, 5.05, 5.4, 1.25, [
    {"text": "Khe = diện tích hình chữ nhật giữa hai điểm liền kề của archive (sắp theo makespan). "
             "Gap lấp chỗ front còn thưa; Spread kéo front về phía makespan nhỏ.", "size": 14, "color": INK, "space": 0}])
code(s, 6.1, 1.0, 6.75, 5.3, [
    "Algorithm 3  GapStep",
    "1  sort archive A by makespan: a_{1}, …, a_{K}",
    "2  k* ← argmax_{k} (T(a_{k+1}) − T(a_{k})) · (E(a_{k}) − E(a_{k+1}))",
    "3  x ← routes of a_{k*} or a_{k*+1} (random)",
    "4  remove q ∈ [5, 15] customers (random / related)",
    "5  reinsert: distance + 10·tardiness",
    "        + 10^{5} per unreachable drone-only customer",
    "6  decode x; offer its whole front to A",
    "",
    "Algorithm 4  SpreadStep",
    "1  x ← routes of the member of A with least T",
    "2  if x has fewer than M routes then add one empty route",
    "3  r ← route of x that returns last (truck-only time)",
    "4  remove q ∈ [5, 15] random customers of r",
    "5  reinsert each by min-max cost: distance + 10·tardiness",
    "        + 100·(its end time past the other routes)",
    "6  decode x; offer its whole front to A",
], size=13)
notes(s, "Gap: tìm hai điểm liền kề trên front có khe lớn nhất, lấy một trong hai lời giải làm điểm xuất phát, "
         "phá 5–15 khách rồi chèn lại. Spread: lấy lời giải có makespan nhỏ nhất, gỡ khách khỏi route về muộn nhất "
         "và chèn lại với chi phí phạt phần thời gian vượt các route khác, cho phép mở thêm một xe trống.")

s = content("ε-SP master: ghép lại route bằng phủ tập")
box(s, 0.5, 1.0, 12.35, 1.05, fill=NAVY)
eqpic(s, "eq_sp_white", 0.5, 1.2, scale=1.0, center_w=12.35)
code(s, 0.5, 2.25, 7.3, 2.6, [
    "Algorithm 5  ε-SP master      // every 1000 steps, ≤ 2 s",
    "1  Ω ← routes of all feasible archive entrants,",
    "        each with (T_{r}, E_{r}, L_{r}) of its greedy plan",
    "2  τ ← random pick among archive makespans and",
    "        midpoints of neighbouring makespans",
    "3  x ← solve the MILP above (scipy.milp, HiGHS)",
    "4  if x exists then decode its routes; offer to A",
], size=13)
box(s, 8.05, 2.25, 4.8, 4.0)
text(s, 8.25, 2.35, 4.45, 3.85, [
    {"text": "Ý nghĩa", "size": 18, "bold": True, "color": NAVY, "space": 8},
    {"text": "Ghép các route tốt tìm được ở những lời giải khác nhau thành một lời giải mới", "bullet": True, "size": 15, "space": 8},
    {"text": "Chặn makespan bằng τ, tối thiểu năng lượng → một điểm trên front (phương pháp ε-ràng buộc)", "bullet": True, "size": 15, "space": 8},
    {"text": "Đo được: bỏ ε-SP, HV chuẩn hoá 0.783 → 0.776 → chỉ là thành phần phụ", "bullet": True, "size": 15, "space": 0}])
text(s, 0.5, 5.0, 7.3, 1.25, [
    {"text": "Ω: pool route · x_{r} = 1 nếu chọn route r · mỗi khách thuộc đúng 1 route · tối đa M xe · "
             "tổng trễ ≤ ε_{L} · chỉ dùng route có T_{r} ≤ τ", "size": 14, "color": MUTED, "space": 0}])
notes(s, "ε-SP master là một bài toán phủ tập: chọn một tập route từ pool sao cho mỗi khách được phủ đúng một lần, "
         "tối thiểu tổng năng lượng, với điều kiện mỗi route có thời gian không quá τ. Đây là thành phần phụ: "
         "bỏ nó HV chuẩn hoá chỉ giảm từ 0.783 xuống 0.776.")

# ================================================================ 05
divider("05", "Thử nghiệm và kết quả", "Cùng thời gian, cùng máy; 24 instance × 10 seed × 60 s")

s = content("Thiết lập thử nghiệm")
setup = [("Instance", ["24 instance: file thứ 1 và 5 của mỗi họ C1, C2, R1, R2, RC1, RC2 × (A, B)",
                       "Quy tắc chọn cố định trước khi chạy"]),
         ("Ngân sách", ["Cùng thời gian thực mỗi lần chạy: 60 s",
                        "Cùng máy Apple M4 Pro, 6 tiến trình song song"]),
         ("Seed", ["10 seed cho mỗi thuật toán trên mỗi instance", "Báo cáo mọi lần chạy, không chọn seed"]),
         ("Thuật toán so sánh", ["NSGA-II+, NSGA-III+, MOEA/D+",
                                 "Dấu +: đã tăng cường bằng kỹ thuật VRPTW trong tài liệu (slide sau)"])]
for k, (h, body) in enumerate(setup):
    x, y = 0.5 + (k % 2) * 6.25, 1.1 + (k // 2) * 2.6
    card(s, x, y, 6.0, 2.35, h, [{"text": b, "bullet": True, "size": 17} for b in body], head_size=20)
notes(s, "So sánh theo thời gian chạy vì chi phí mỗi bước của các thuật toán khác nhau; số lần đánh giá vẫn được ghi lại "
         "(trong 60 s: PRISM-HGS khoảng 17.5 nghìn, ba baseline khoảng 2.9 nghìn vì mỗi cá thể qua tìm kiếm cục bộ).")


s = content("Ba baseline: NSGA-II+, NSGA-III+, MOEA/D+")
brows = [["Thành phần", "Cách làm", "Nguồn"],
         ["Biểu diễn", "Danh sách route (thứ tự khách của từng xe)", "[14] [15] [16]"],
         ["Khởi tạo", "¼ heuristic chèn I1, ¾ chèn rẻ nhất theo thứ tự ngẫu nhiên", "[13]"],
         ["Lai ghép", "BCRC: bỏ 1 route của cha kia, chèn lại khách vào chỗ rẻ nhất", "[14]"],
         ["Đột biến", "Đảo đoạn 2–3 khách, xác suất 0.1", "[16]"],
         ["Tìm kiếm cục bộ", "Relocate / exchange / 2-opt trên 10 khách gần nhất, xác suất 0.4", "[17] [18]"],
         ["Drone", "Route trước, drone sau: chuyển khách tiết kiệm nhất sang drone nếu không tăng trễ và makespan", "[8]"],
         ["Chọn lọc", "Theo NSGA-II [1], NSGA-III [2], MOEA/D [3]; MOEA/D thay tối đa 2 láng giềng", "[19]"]]
table(s, 0.5, 1.0, 12.35, brows, [2.1, 8.55, 1.7], size=15.5, head_size=15.5, row_h=0.52, head_h=0.48, bold_first_col=True)
box(s, 0.5, 5.4, 12.35, 0.75, fill=REDTINT)
text(s, 0.7, 5.43, 11.95, 0.69, [
    {"text": "Không dùng thành phần nào của PRISM-HGS (Route DP, Outer Split, SREX, Gap, Spread, ε-SP).",
     "size": 16, "bold": True, "color": RED, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
source(s, "Mã: truck_drone/lit_baselines.py. Số trong ngoặc: trang tài liệu tham khảo.")
notes(s, "Ba baseline dùng các kỹ thuật chuẩn của các bài MOEA cho VRPTW: biểu diễn theo route, khởi tạo bằng I1 của Solomon, "
         "lai BCRC, đột biến đảo đoạn, tìm kiếm cục bộ với danh sách láng giềng. Chỉ khác nhau ở phần chọn lọc. "
         "Không có thành phần nào lấy từ PRISM-HGS.")

s = content("Kiểm tra baseline: tắt drone, cửa sổ thời gian cứng (ε_L = 0)")
BKS_MD = "results/summary_nodrone_A_hard.md"
bks_lines = [ln for ln in open(BKS_MD).read().split("\n") if ln.startswith("|")]
bks_head = [c.strip() for c in bks_lines[0].strip("|").split("|")]
keep_cols = [k for k in range(2, len(bks_head)) if bks_head[k] != "NSALNS+"]
brows = [["Instance", "BKS (xe, quãng đường)"] + [bks_head[k] for k in keep_cols]]
for ln in bks_lines[2:]:
    cells = [c.strip() for c in ln.strip("|").split("|")]
    if cells[0].startswith("**"):
        brows.append(["Gap trung bình", ""] + [c.replace("-0.0%", "0.0%") for c in (cells[k] for k in keep_cols)])
        continue
    row = [cells[0], cells[1]]
    for c in (cells[k] for k in keep_cols):
        m = re.match(r"([\d.]+) \((\d+) xe\); tb [\d.]+ \(([-+][\d.]+)%\)", c)
        if m:
            gap = m.group(3).replace("-0.0", "+0.0")
            row.append("%s (%s) · %s%%" % (m.group(1), m.group(2), gap))
        else:
            row.append(c)
    brows.append(row)
ncol = len(brows[0])
widths = [1.2, 1.55] + [(12.35 - 2.75) / (ncol - 2)] * (ncol - 2)
tbl = table(s, 0.5, 0.95, 12.35, brows, widths, size=12.5, head_size=13.5, row_h=0.355, head_h=0.42,
            bold_first_col=True, highlight=[len(brows) - 1])
# best (shortest distance, or lowest average gap) of each row in bold red
for i in range(1, len(brows)):
    values = []
    for j in range(2, ncol):
        m = re.match(r"[−+-]?([\d.]+)", brows[i][j].replace("−", "-"))
        num = float(brows[i][j].split(" ")[0].replace("%", "").replace("−", "-").replace("+", "")) if m else None
        values.append(num)
    best = min(v for v in values if v is not None)
    for j, v in enumerate(values):
        if v is not None and abs(v - best) < 0.05:
            for r in tbl.cell(i, j + 2).text_frame.paragraphs[0].runs:
                r.font.bold = True
                r.font.color.rgb = RED
source(s, "Ô: quãng đường ngắn nhất qua 3 seed (số xe) · gap của trung bình 3 seed; 60 s. BKS xếp theo số xe trước nên lời "
          "giải nhiều xe có thể ngắn hơn (gap âm).")
notes(s, "Kiểm tra độ tin cậy của baseline: tắt drone và dùng cửa sổ thời gian cứng thì bài toán là VRPTW chuẩn, có lời "
         "giải tốt nhất đã biết (BKS). Cả ba baseline đều sát BKS, nên chúng là đối thủ đủ mạnh ở phần xếp route.")

s = content("Chỉ số đánh giá")
rows = [["Chỉ số", "Ý nghĩa", "Tốt hơn"],
        ["HV chuẩn hoá", "Diện tích bị front trội, chia cho giá trị tối đa → ∈ [0, 1]", "Cao"],
        ["IGD+", "Khoảng cách tới front tham chiếu (hợp mọi lần chạy của mọi thuật toán)", "Thấp"],
        ["ε cộng", "Dịch chuyển nhỏ nhất để front phủ front tham chiếu", "Thấp"],
        ["#ND", "Số lời giải không bị trội trong front", "Cao"],
        ["Tỉ lệ khả thi", "Số lần chạy có ít nhất 1 lời giải khả thi", "Cao"],
        ["Wilcoxon rank-sum", "So HV trên từng instance, hai phía, α = 0.05", "Thắng / hoà / thua"]]
table(s, 0.5, 1.1, 12.35, rows, [2.7, 7.55, 2.1], size=15, head_size=15, row_h=0.6, bold_first_col=True)
box(s, 0.5, 5.5, 12.35, 0.75, fill=REDTINT)
text(s, 0.7, 5.55, 11.95, 0.65, [
    {"runs": [("Kiểm chứng độc lập: ", {"bold": True, "color": RED}),
              ("validator chạy lại mọi lời giải trong mọi front (pin, tải, đồng bộ, mục tiêu) — 0 lỗi", {})],
     "size": 15, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "HV là chỉ số chính, chuẩn hoá theo front tham chiếu của từng instance và chia cho 1.21 để nằm trong [0, 1]. Kiểm định Wilcoxon rank-sum trên HV "
         "của từng instance. Mọi lời giải được chạy lại bằng một validator độc lập.")

s = content("HV trên hai instance thật: C101_A và R205_A")
picture(s, "slides/figs/hv_real_v4.png", 0.4, 0.95, h=5.35)
box(s, 9.45, 1.0, 3.4, 5.3)
text(s, 9.6, 1.1, 3.1, 5.15, [
    {"text": "Đọc hình", "size": 17, "bold": True, "color": NAVY, "space": 6},
    {"text": "Trục: makespan và năng lượng co về [0, 1], từ điểm tốt nhất của front tham chiếu (0) tới giá trị tệ nhất "
             "mọi lần chạy tìm thấy (1)", "bullet": True, "size": 13, "space": 6},
    {"text": "HV = diện tích bị front trội, tới điểm (1.1, 1.1); chia 1.21 → HV chuẩn hoá ∈ [0, 1]",
     "bullet": True, "size": 13, "space": 6},
    {"text": "Đỏ: PRISM-HGS; gạch chéo: baseline tốt nhất ở instance đó. Mỗi thuật toán lấy lần chạy có HV "
             "trung vị trong 10 seed", "bullet": True, "size": 13, "space": 6},
    {"text": "C101_A: PRISM-HGS phủ rộng hơn (0.671 so với 0.457). R205_A: ngang nhau; PRISM-HGS hơn ở đầu makespan, "
             "MOEA/D+ hơn ở đầu năng lượng", "bullet": True, "size": 13, "space": 6},
    {"text": "Không khả thi lần nào → front rỗng, HV = 0", "bullet": True, "size": 13, "space": 0}])
source(s, "Số liệu thật từ results/main_lit_cmp_ga3 (60 s/lần chạy); cách tính giống scripts/summarize.py. Hình: slides/make_figures3.py.")
notes(s, "Đây là HV tính trên front thật, không phải hình minh hoạ. Ở C101_A, PRISM-HGS (0.671) có điểm ở cả hai đầu, còn "
         "NSGA-II+ (0.457) chỉ có vài điểm. Ở R205_A hai thuật toán ngang nhau (0.785 và 0.786): PRISM-HGS có makespan nhỏ "
         "hơn, MOEA/D+ có năng lượng thấp hơn.")

def md_table(path, heading):
    """Rows of the markdown table under the given heading: list of cell lists (header and separator dropped)."""
    lines = open(path).read().split("\n")
    k = next(i for i, ln in enumerate(lines) if ln.startswith(heading))
    rows = []
    for ln in lines[k + 1:]:
        if ln.startswith("|"):
            rows.append([c.strip() for c in ln.strip("|").split("|")])
        elif rows:
            break
    return rows[2:]


# ---------------------------------------------------------------- v3: main set (24 instances) vs the strengthened baselines
LIT_MD = "results/summary_main_lit_ga3.md"
import os
if True:        # the main-set run with the strengthened baselines
    ALGP = ["PRISM-HGS", "NSGA-II+", "NSGA-III+", "MOEA/D+"]
    lit_raw = {r[0]: r for r in md_table(LIT_MD, "## HV theo instance")}
    lit_norm = md_table(LIT_MD, "## HV chuẩn hoá theo instance")
    lit_wtl = {r[0]: r[1:] for r in md_table(LIT_MD, "## Thắng / hòa / thua")}
    lit_other = {r[0]: r[1:] for r in md_table(LIT_MD, "## Chỉ số khác")}
    lit_te = md_table(LIT_MD, "## Makespan nhỏ nhất và năng lượng nhỏ nhất")
    n_seeds = int(re.search(r"\((\d+)/(\d+)\)", lit_raw["C101_B"][1]).group(2))
    n_inst = len(lit_te)
    half = (n_inst + 1) // 2

    def bold_best(tbl, rows, smaller_is_better=False):
        """Bold red the best mean of every row (ties included)."""
        for i in range(1, len(rows)):
            means = [float(rows[i][j].split(" ")[0]) for j in range(1, 5)]
            best = min(means) if smaller_is_better else max(means)
            for j in range(1, 5):
                if abs(means[j - 1] - best) < 1e-9:
                    for r in tbl.cell(i, j).text_frame.paragraphs[0].runs:
                        r.font.bold = True
                        r.font.color.rgb = RED

    # HV table, one row per instance, split over two slides
    hv_rows = []
    avg_row = None
    for r in lit_norm:
        if r[0] == "Trung bình":
            avg_row = ["Trung bình %d" % n_inst] + r[1:5]
            continue
        cells = [r[0]]
        for j in range(1, 5):
            val = r[j].replace("*", "")
            raw = lit_raw[r[0]][j]
            feas = re.search(r"\((\d+)/(\d+)\)", raw)
            if feas.group(1) != feas.group(2):
                val += " (%s/%s)" % feas.groups()
            mark = raw.strip()[-1]
            if j > 1 and mark in "+-−":
                val += "  " + ("▲" if mark == "+" else "▼")
            cells.append(val)
        hv_rows.append(cells)
    for part in range(2):
        slide_name = "HV chuẩn hoá từng instance (%d/2)" % (part + 1)
        s = content(slide_name)
        rows = [["Instance"] + ALGP] + hv_rows[part * half:(part + 1) * half]
        if part == 1:
            rows.append(avg_row)
        tbl = table(s, 0.5, 0.95, 12.35, rows, [1.75, 2.65, 2.65, 2.65, 2.65], size=13.5, head_size=13.5, row_h=0.37,
                    head_h=0.42, bold_first_col=True, highlight=[len(rows) - 1] if part == 1 else None)
        bold_best(tbl, rows)
        if part == 1:      # the user removed this line from part 1
            source(s, "Trung bình ± độ lệch chuẩn qua %d seed × 60 s; đỏ đậm = cao nhất mỗi dòng; (k/%d) = số lần chạy khả thi khi dưới "
                      "%d/%d; ▲ PRISM-HGS hơn có ý nghĩa, ▼ kém hơn có ý nghĩa (Wilcoxon, α = 0.05), không dấu = không khác biệt. "
                      "PRISM-HGS: kết quả v4. Nguồn: %s" % (n_seeds, n_seeds, n_seeds, n_seeds, LIT_MD))
        notes(s, "So sánh trên cả 24 instance với ba baseline, 10 seed. Front tham chiếu tính từ "
                 "mọi lần chạy của bốn thuật toán trong bảng. "
                 + ("Ô duy nhất PRISM-HGS thua có ý nghĩa là RC205_A (cửa sổ thời gian rộng)." if part == 1 else ""))

    # PRISM-HGS against the best baseline of every instance, at both ends of the front
    pr_te = []
    for r in lit_te:
        vals = []
        for c in r[1:5]:
            m = re.match(r"([\d.]+) / ([\d.]+)", c)
            vals.append((float(m.group(1)), float(m.group(2))) if m else None)
        others = [v for v in vals[1:] if v]
        if vals[0] and others:
            pr_te.append((r[0], vals[0][0] / min(v[0] for v in others) - 1, vals[0][1] / min(v[1] for v in others) - 1,
                          round(min(v[1] for v in others), 1) < round(vals[0][1], 1)))
    t_mean = sum(x[1] for x in pr_te) / len(pr_te) * 100
    e_mean = sum(x[2] for x in pr_te) / len(pr_te) * 100
    t_worst = max(pr_te, key=lambda x: x[1])
    e_worst = max(pr_te, key=lambda x: x[2])
    losses = [r[0] for r in hv_rows if r[2].endswith("▼")]
    norm_avg = dict(zip(ALGP, avg_row[1:]))
    s = content("Kết quả chính: PRISM-HGS so với ba baseline")
    cards = [("%s / %s / %s" % tuple(lit_wtl[a]), "PRISM-HGS thắng / hoà / thua so với " + a) for a in ALGP[1:]]
    for k, (n, lab) in enumerate(cards):
        x = 0.5 + k * 4.18
        box(s, x, 1.05, 3.99, 1.75, fill=TINT)
        text(s, x + 0.2, 1.15, 3.6, 1.6, [
            {"text": n, "size": 36, "bold": True, "color": RED, "space": 2},
            {"text": lab, "size": 15, "color": INK, "space": 0}])
    stats = [("%s" % norm_avg["PRISM-HGS"], "HV chuẩn hoá trung bình — " + " · ".join("%s %s" % (a, norm_avg[a]) for a in ALGP[1:])),
             ("%s" % lit_other["PRISM-HGS"][0], "lần chạy khả thi — " + " · ".join("%s %s" % (a, lit_other[a][0].split("/")[0]) for a in ALGP[1:])),
             (("%+.1f%%" % e_mean).replace("-", "−"),
              "năng lượng nhỏ nhất của PRISM-HGS so với baseline tốt nhất từng instance (tb); baseline thấp hơn ở %d/%d, "
              "nhiều nhất %+.1f%% ở %s" % (sum(1 for x in pr_te if x[3]), n_inst, e_worst[2] * 100, e_worst[0])),
             (("%+.1f%%" % t_mean).replace("-", "−"),
              "makespan nhỏ nhất, cùng cách so (tb); " + ("không instance nào PRISM-HGS kém hơn" if t_worst[1] <= 1e-9
              else "tệ nhất %+.1f%% ở %s" % (t_worst[1] * 100, t_worst[0])))]
    for k, (n, lab) in enumerate(stats):
        x, y = 0.5 + (k % 2) * 6.25, 3.05 + (k // 2) * 1.62
        box(s, x, y, 6.0, 1.45)
        text(s, x + 0.2, y + 0.08, 5.6, 1.35, [{"text": n, "size": 30, "bold": True, "color": RED, "space": 0},
                                              {"text": lab, "size": 13.5, "color": INK, "space": 0}])
    source(s, "%d instance (A và B) × %d seed × 60 s; thua có ý nghĩa: %s. Năng lượng / makespan nhỏ nhất: trung bình qua các lần "
              "chạy khả thi. Nguồn: %s" % (n_inst, n_seeds, ", ".join(losses) or "không có", LIT_MD))
    notes(s, "Tóm tắt trên cả 24 instance. PRISM-HGS thắng 17–18 instance, hoà 5–6 và thua "
             "ở %s, một instance cửa sổ thời gian rộng; ở đó baseline tìm được đầu năng lượng tốt hơn." % ", ".join(losses))

    # the two ends of the front, per instance: best makespan and best energy of each row in bold red
    te_rows = []
    te_vals = []
    for r in lit_te:
        vals = []
        for c in r[1:5]:
            m = re.match(r"([\d.]+) / ([\d.]+)", c)
            vals.append((round(float(m.group(1))), round(float(m.group(2)), 1)) if m else None)
        te_vals.append(vals)
        te_rows.append([r[0]] + ["%.0f / %.1f" % v if v else "không khả thi" for v in vals])
    e_better = 0
    for vals in te_vals:
        others = [v for v in vals[1:] if v]
        if vals[0] and others and min(v[1] for v in others) < vals[0][1] - 1e-9:
            e_better += 1
    for part in range(2):
        slide_name = "Hai đầu của front: makespan và năng lượng nhỏ nhất (%d/2)" % (part + 1)
        s = content(slide_name)
        rows = [["Instance"] + ALGP] + te_rows[part * half:(part + 1) * half]
        tbl = table(s, 0.5, 0.95, 12.35, rows, [1.75, 2.65, 2.65, 2.65, 2.65], size=13.5, head_size=13.5,
                    row_h=0.37, head_h=0.42, bold_first_col=True)
        for i, vals in enumerate(te_vals[part * half:(part + 1) * half], start=1):
            found = [v for v in vals if v]
            best_t = min(v[0] for v in found)
            best_e = min(v[1] for v in found)
            for j, v in enumerate(vals, start=1):
                if not v:
                    continue
                para = tbl.cell(i, j).text_frame.paragraphs[0]
                for run in list(para.runs):
                    run._r.getparent().remove(run._r)
                for piece, good in (("%.0f" % v[0], v[0] <= best_t + 1e-9), (" / ", False),
                                    ("%.1f" % v[1], v[1] <= best_e + 1e-9)):
                    run = para.add_run()
                    run.text = piece
                    style_run(run, 13.5, RED if good else INK, bold=good)
        source(s, "Ô: makespan nhỏ nhất (phút) / năng lượng nhỏ nhất (số pin đầy, 1 = 3.97 kWh), trung bình qua các lần chạy khả thi của %d seed; đỏ đậm = "
                  "tốt nhất mỗi dòng, tính riêng từng mục tiêu. Baseline có năng lượng nhỏ nhất thấp hơn PRISM-HGS ở %d/%d instance. "
                  "Nguồn: %s" % (n_seeds, e_better, n_inst, LIT_MD))
        notes(s, "Hai đầu của front. Ở đầu makespan nhỏ nhất, PRISM-HGS tốt nhất hoặc hoà ở mọi instance. Ở đầu năng "
                 "lượng nhỏ nhất, baseline thấp hơn PRISM-HGS ở %d/%d instance, phần lớn dưới 3%%; chênh rõ nhất ở "
                 "R205_A và RC205_A (cửa sổ thời gian rộng)." % (e_better, n_inst))
    LIT_SUMMARY = dict(wtl=lit_wtl, norm=norm_avg, e_better=e_better, n=n_seeds)

# the team's own run on all 112 instances (scripts/summarize_team_csv.py)
TEAM_MD = "results/summary_team_csv_112.md"
team = [[c.strip() for c in ln.strip("|\n").split("|")] for ln in open(TEAM_MD) if ln.startswith("|")][2:]
rows = [["Họ", "Số\ninstance", "HV trung bình\nPRISM-HGS", "HV trung bình\nε-AMOSA-ALNS", "Độ lệch chuẩn\nPRISM-HGS",
         "Độ lệch chuẩn\nε-AMOSA-ALNS", "Lần chạy khả thi\nPRISM-HGS", "Lần chạy khả thi\nε-AMOSA-ALNS"]] + team
s = content("PRISM-HGS và ε-AMOSA-ALNS: 112 instance × 5 seed × 60 s")
tbl = table(s, 0.5, 1.0, 12.35, rows, [1.5, 1.0, 1.6, 1.7, 1.6, 1.7, 1.6, 1.65], size=13.5, head_size=12, row_h=0.355,
            head_h=0.6, bold_first_col=True, highlight=[len(rows) - 1])
for i, c in enumerate(team, start=1):      # only the feasible counts are on a common scale
    a, b = int(c[6].split("/")[0]), int(c[7].split("/")[0])
    for j, good in ((6, a >= b), (7, b >= a)):
        for run in tbl.cell(i, j).text_frame.paragraphs[0].runs:
            if good:
                run.font.bold = True
                run.font.color.rgb = RED
box(s, 0.5, 4.95, 6.0, 1.3)
text(s, 0.65, 4.98, 5.7, 1.24, [
    {"text": "PRISM-HGS: HV %s ± %s; ε-AMOSA-ALNS: HV %s ± %s" % (team[-1][2], team[-1][4], team[-1][3], team[-1][5]),
     "bullet": True, "size": 14, "space": 4},
    {"text": "Khả thi: %s so với %s; các lần không khả thi đều ở RC201_B và RC206_B" % (team[-1][6], team[-1][7]),
     "bullet": True, "size": 14, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
box(s, 6.85, 4.95, 6.0, 1.3, fill=REDTINT)
text(s, 7.0, 4.98, 5.7, 1.24, [
    {"runs": [("Cách đọc: ", {"bold": True, "color": RED}),
              ("HV mỗi thuật toán chuẩn hoá theo các lần chạy của chính nó, nên hai cột HV không cùng thang và không dùng để "
               "xếp hạng. So trên cùng thang: slide sau.", {})], "size": 14, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
source(s, "HV chưa chia cho 1.21 (tối đa 1.21). Độ lệch chuẩn: qua 5 seed, lấy trung bình trên các instance. Đỏ đậm = khả thi nhiều hơn. "
          "Nguồn: %s" % TEAM_MD)
notes(s, "Tổng hợp từ hai file hv_summary của nhóm. HV ở đây cho biết các lần chạy gần front tốt nhất của chính thuật toán đó đến đâu: "
         "PRISM-HGS ổn định hơn. Nó không cho biết front nào tốt hơn. Ví dụ RC205_A: theo hai file là 0.959 và 0.528, nhưng trên cùng "
         "thang thì lời giải của ε-AMOSA-ALNS (seed 1, chạy thử) trội mọi front của PRISM-HGS. Muốn xếp hạng trên 112 instance cần file "
         "front gốc của cả hai.")

# one-seed trial of the adapted algorithm of Zhang et al. 2026 (scripts/compare_eps_trial.py)
EPS_MD = "results/summary_eps_trial_6x1.md"
eps_rows = [[c.strip() for c in ln.strip("|\n").split("|")] for ln in open(EPS_MD) if ln.startswith("|")][2:]
rows = [["Instance", "HV PRISM-HGS\ntb 10 seed (min–max)", "HV ε-AMOSA-ALNS\n1 seed", "PRISM-HGS\nT_min / E_min (tb)",
         "ε-AMOSA-ALNS\nlời giải duy nhất T / E", "PRISM-HGS trội\n(số lần chạy)", "Bị trội hết\n(số lần chạy)"]]
for c in eps_rows:
    rows.append([c[0], "%s (%s–%s)" % (c[1], c[2], c[3]), c[4], "%s / %s" % (c[7], c[8]), "%s / %s" % (c[5], c[6]), c[9], c[10]])
hv_p = [float(c[1]) for c in eps_rows]
hv_e = [float(c[4]) for c in eps_rows]
rows.append(["Trung bình", "%.3f" % (sum(hv_p) / len(hv_p)), "%.3f" % (sum(hv_e) / len(hv_e)), "", "", "", ""])
s = content("So với ε-AMOSA-ALNS trên cùng thang HV: chạy thử 6 instance")
tbl = table(s, 0.5, 1.0, 12.35, rows, [1.45, 2.3, 1.75, 1.75, 1.9, 1.75, 1.45], size=13.5, head_size=12, row_h=0.41,
            head_h=0.72, bold_first_col=True, highlight=[len(rows) - 1])
for i, (a, b) in enumerate(zip(hv_p + [sum(hv_p) / len(hv_p)], hv_e + [sum(hv_e) / len(hv_e)]), start=1):
    for j, good in ((1, a >= b), (2, b >= a)):
        for run in tbl.cell(i, j).text_frame.paragraphs[0].runs:
            if good:
                run.font.bold = True
                run.font.color.rgb = RED
n_win = sum(a > b for a, b in zip(hv_p, hv_e))
box(s, 0.5, 4.8, 6.0, 1.3)
text(s, 0.65, 4.83, 5.7, 1.24, [
    {"text": "PRISM-HGS có HV cao hơn ở %d/%d instance; mỗi lần chạy cho cả một front, ε-AMOSA-ALNS chỉ cho 1 lời giải"
             % (n_win, len(hv_p)), "bullet": True, "size": 14, "space": 4},
    {"text": "ε-AMOSA-ALNS tốt hơn ở R205_A và RC205_A (cửa sổ rộng); ở RC205_A nó trội mọi front của PRISM-HGS",
     "bullet": True, "size": 14, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
box(s, 6.85, 4.8, 6.0, 1.3, fill=REDTINT)
text(s, 7.0, 4.83, 5.7, 1.24, [
    {"runs": [("Kết quả sơ bộ: ", {"bold": True, "color": RED}),
              ("ε-AMOSA-ALNS mới chạy 1 seed nên chưa kiểm định thống kê được, chưa kết luận thắng / thua. "
               "Cùng máy, cùng mô hình, 60 s mỗi lần chạy.", {})], "size": 14, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
source(s, "HV chuẩn hoá trên cùng một thang (gộp PRISM-HGS, ba baseline và ε-AMOSA-ALNS). T: phút, E: số pin đầy. Đỏ đậm = HV tốt hơn. "
          "Nguồn: %s" % EPS_MD)
notes(s, "ε-AMOSA-ALNS ở đây là bản nhóm chuyển thể cho bài toán này, không phải mã gốc của tác giả. PRISM-HGS lấy trung bình 10 seed, "
         "ε-AMOSA-ALNS chỉ có seed 1. Ở C101_A và C201_B, cả 10 front của PRISM-HGS đều có lời giải trội lời giải của ε-AMOSA-ALNS. "
         "Trên bộ 112 instance × 5 seed: ε-AMOSA-ALNS khả thi 559/560 lần, PRISM-HGS 555/560; HV của hai đợt đó chuẩn hoá riêng nên không so. "
         "Ở RC205_A thì ngược lại: lời giải của nó tốt hơn mọi front của PRISM-HGS, cùng hướng với điểm yếu ở cửa sổ rộng đã thấy khi so "
         "với ba baseline. Muốn kết luận phải chạy đủ 24 instance × 10 seed.")

s = content("HV theo họ instance")
fam = {}      # normalised HV per family and variant, from the summary
for r in md_table(LIT_MD, "## Trung bình theo họ"):
    if r[1] == "HV chuẩn hoá" and "_" in r[0]:
        fam[r[0]] = [float(v) for v in r[2:6]]
families = ["C1", "C2", "R1", "R2", "RC1", "RC2"]
cd = CategoryChartData()
cd.categories = families
for a, name in enumerate(ALGP):
    cd.add_series(name, [round((fam[f + "_A"][a] + fam[f + "_B"][a]) / 2, 3) for f in families])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.0), Inches(8.3), Inches(5.3), cd)
ch = gf.chart
ch.font.name = FONT
ch.font.size = Pt(12)
ch.font.color.rgb = MUTED
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(13)
ch.has_title = True
ch.chart_title.text_frame.text = "HV chuẩn hoá trung bình (A và B), 10 seed × 60 s"
for r in ch.chart_title.text_frame.paragraphs[0].runs:
    style_run(r, 14, INK, True)
va = ch.value_axis
va.maximum_scale = 1.1
va.minimum_scale = 0
va.major_unit = 0.2
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE7, 0xEC)
va.format.line.fill.background()
va.tick_labels.font.size = Pt(12)
ca = ch.category_axis
ca.tick_labels.font.size = Pt(13)
ca.format.line.color.rgb = LINE
plot = ch.plots[0]
plot.gap_width = 50
plot.overlap = -5
for k, ser in enumerate(plot.series):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = RED if k == 0 else BASE_COLORS[k - 1]
    ser.format.line.fill.background()
ser0 = plot.series[0]
ser0.data_labels.show_value = True
ser0.data_labels.number_format = "0.00"
ser0.data_labels.number_format_is_linked = False
ser0.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ser0.data_labels.font.size = Pt(11)
ser0.data_labels.font.color.rgb = RED
box(s, 9.1, 1.05, 3.75, 5.2)
text(s, 9.3, 1.2, 3.4, 5.0, [
    {"text": "Đọc biểu đồ", "size": 17, "bold": True, "color": NAVY, "space": 8},
    {"text": "PRISM-HGS cao nhất ở cả 6 họ (0.80–0.94)", "bullet": True, "size": 16, "space": 10},
    {"text": "Cách biệt lớn nhất ở họ C; biến thể B của C2 và RC2 là nơi baseline hay không khả thi (C201_B, RC201_B)",
     "bullet": True, "size": 16, "space": 10},
    {"text": "R2 (cửa sổ rộng) là họ sát nhau nhất: 0.81 so với 0.74–0.77", "bullet": True, "size": 16, "space": 0}])
notes(s, "Biểu đồ gộp biến thể A và B theo họ. Khoảng cách lớn nhất ở họ C, nhỏ nhất ở R2. "
         "Số liệu từng biến thể ở results/summary_main_lit_ga3.md.")

s = content("Hình dạng front Pareto")
for k, name in enumerate(("C101_B", "R205_A", "RC205_A")):
    picture(s, "results/figures/main_lit_ga3/pareto_%s.png" % name, 0.4 + k * 4.2, 1.1, w=4.1)
notes_p = [("C101_B — thắng", "Front PRISM-HGS nằm dưới và bên trái mọi baseline"),
           ("R205_A — hoà", "PRISM-HGS hơn ở đầu makespan; baseline thấp hơn ở đầu năng lượng (khoảng 96–98 so với 106)"),
           ("RC205_A — thua", "Makespan nhỏ nhất bằng nhau (899 phút); baseline có năng lượng thấp hơn")]
for k, (h, b) in enumerate(notes_p):
    x = 0.4 + k * 4.2
    box(s, x, 4.35, 4.05, 1.55, fill=REDTINT if k == 2 else TINT)
    text(s, x + 0.15, 4.4, 3.75, 1.45, [{"text": h, "size": 16, "bold": True, "color": RED if k == 2 else NAVY, "space": 3},
                                        {"text": b, "size": 14, "color": INK, "space": 0}])
source(s, "Mỗi thuật toán vẽ lần chạy có HV trung vị (không chọn seed tốt nhất). Đường xám “tham chiếu” = các điểm không "
          "bị trội khi gộp mọi lần chạy (10 seed × 4 thuật toán).")
notes(s, "Ba ví dụ: một thắng, một hoà, một thua. Điểm yếu của PRISM-HGS là đầu năng lượng ở các instance cửa sổ rộng. "
         "Mỗi đường là lần chạy có HV trung vị, không phải lần chạy tốt nhất.")

s = content("Đóng góp từng thành phần (ablation)")
# raw HV of the ablation runs divided by 1.21 (normalised HV)
abl = [("Cấu hình gốc (trước khi thêm Spread)", 0.783), ("Bỏ Route DP", 0.553), ("Bỏ bước Gap", 0.481),
       ("Bỏ xử lý khách chỉ-drone", 0.700), ("Bỏ ε-SP", 0.776), ("Bỏ ALNS", 0.799), ("Bỏ lai SREX", 0.799)]
cd = CategoryChartData()
cd.categories = [a for a, _ in reversed(abl)]
cd.add_series("HV", [v for _, v in reversed(abl)])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.0), Inches(7.6), Inches(5.3), cd)
ch = gf.chart
ch.font.name = FONT
ch.font.size = Pt(13)
ch.font.color.rgb = MUTED
ch.has_legend = False
ch.has_title = True
ch.chart_title.text_frame.text = "HV chuẩn hoá, 10 instance ngoài bộ 24, seed 1–3, 30 s"
for r in ch.chart_title.text_frame.paragraphs[0].runs:
    style_run(r, 14, INK, True)
va = ch.value_axis
va.minimum_scale = 0
va.maximum_scale = 1.0
va.major_unit = 0.2
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE7, 0xEC)
va.format.line.fill.background()
ch.category_axis.format.line.color.rgb = LINE
plot = ch.plots[0]
plot.gap_width = 50
ser = plot.series[0]
ser.format.fill.solid()
ser.format.fill.fore_color.rgb = BASE_COLORS[0]
for idx, (name, v) in enumerate(reversed(abl)):
    pt = ser.points[idx]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = NAVY if name.startswith("Cấu hình") else (RED if v < 0.75 else BASE_COLORS[1])
ser.data_labels.show_value = True
ser.data_labels.number_format = "0.000"
ser.data_labels.number_format_is_linked = False
ser.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ser.data_labels.font.size = Pt(12)
ser.data_labels.font.color.rgb = INK
box(s, 8.4, 1.05, 4.45, 5.2)
text(s, 8.6, 1.2, 4.1, 5.0, [
    {"text": "Nhận xét", "size": 17, "bold": True, "color": NAVY, "space": 8},
    {"text": "Route DP và bước Gap là hai thành phần quyết định (đỏ)", "bullet": True, "size": 15, "space": 8},
    {"text": "Bỏ ALNS: HV nhỉnh hơn nhưng R202_B chỉ khả thi 1/3 → giữ", "bullet": True, "size": 15, "space": 8},
    {"text": "Bỏ SREX: seed 1–6 cho 0.704 so với 0.710 — không khác biệt", "bullet": True, "size": 15, "space": 8},
    {"text": "Spread đo riêng: 0.626 → 0.696 trên 10 instance dev, 4 thắng / 0 thua", "bullet": True, "size": 15, "space": 8},
    {"text": "Front tham chiếu riêng của thí nghiệm này → không so trực tiếp với các bảng HV trước", "size": 13,
     "color": MUTED, "italic": True, "space": 0}])
notes(s, "Mỗi thanh là cấu hình gốc bỏ đi đúng một thành phần. Bỏ Route DP hoặc bước Gap làm HV giảm mạnh nhất. ε-SP và lai SREX đóng góp nằm trong nhiễu ở ngân sách này. "
         "Ablation chạy trên cấu hình chưa có bước Spread; Spread được đo riêng trên bộ dev.")

s = content("Tốc độ hội tụ của PRISM-HGS")
picture(s, "slides/figs/convergence_v4.png", 0.5, 1.0, w=7.9)
box(s, 8.6, 1.05, 4.25, 5.2)
text(s, 8.8, 1.2, 3.9, 5.0, [
    {"text": "Nhận xét", "size": 17, "bold": True, "color": NAVY, "space": 8},
    {"text": "Họ C gần hội tụ sau khoảng 15 s", "bullet": True, "size": 16, "space": 9},
    {"text": "R và RC vẫn tăng chậm tới 60 s: chạy lâu hơn có thể còn tốt hơn", "bullet": True, "size": 16, "space": 9},
    {"text": "RC201_B chậm nhất: khó tìm lời giải khả thi (1/10 lần chạy không tìm được), dừng ở ≈ 0.68", "bullet": True, "size": 16, "space": 9},
    {"text": "Baseline không ghi lịch sử nên không vẽ được cùng hình", "bullet": True, "size": 16, "space": 0}])
notes(s, "HV chuẩn hoá của archive theo thời gian, trung bình 10 seed, 8 trong 24 instance. Họ C hội tụ nhanh, R và RC chậm hơn; RC201_B là ca khó nhất.")

# ================================================================ 06
divider("06", "Bình luận", "Vì sao hiệu quả, hạn chế và hướng phát triển")

s = content("Vì sao PRISM-HGS vượt trội")
why = [("Giải mã thay vì mã hoá",
        "Route DP chọn tối ưu cách phục vụ cho mỗi route → một tập route cho cả front. Bỏ Route DP: HV chuẩn hoá 0.783 → 0.553."),
       ("Giữ được khả thi",
        "Chèn theo cửa sổ thời gian, F-jump và hàm phạt khách chỉ-drone → khả thi 99.6% số lần chạy, baseline 93–95%."),
       ("Tìm kiếm có định hướng trên archive",
        "Gap lấp khe lớn nhất, Spread mở rộng đầu makespan. Trung bình 13 điểm mỗi front, "
        "baseline 4.1–4.6.")]
for k, (h, b) in enumerate(why):
    y = 1.1 + k * 1.72
    box(s, 0.5, y, 12.35, 1.5, fill=REDTINT if k == 0 else TINT)
    badge(s, 0.75, y + 0.35, 0.8, str(k + 1), fill=RED if k == 0 else NAVY, size=22)
    text(s, 1.85, y + 0.08, 10.85, 1.36, [{"text": h, "size": 20, "bold": True, "color": NAVY, "space": 4},
                                          {"text": b, "size": 17, "color": INK, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Ba lý do chính. Quan trọng nhất là chuyển phần ràng buộc khó vào bộ giải mã chính xác, thay vì để "
         "toán tử di truyền phải tự giữ khả thi.")

s = content("Hạn chế và mối đe doạ tính hợp lệ")
lims = [("Chưa thắng mọi nơi", "Hoà 5–6/24 instance, thua RC205_A. Năng lượng nhỏ nhất kém baseline ở 14/24, rõ nhất ở instance "
                                "cửa sổ rộng (R205_A +9.7%, RC205_A +5.7%)."),
        ("Phạm vi thử nghiệm", "24 instance × 10 seed × 60 s, ngắn hơn giao thức 600 s × 30 lần; chỉ Solomon 100 khách. So với "
                               "ε-AMOSA-ALNS trên cùng thang mới có 6 instance × 1 seed; thua ở R205_A và RC205_A."),
        ("Chọn cấu hình", "Một phần cấu hình được chọn trên 6 trong 24 instance so sánh; phần còn lại chọn trên các instance Solomon khác."),
        ("Giả định mô hình", "Giờ đóng depot không là ràng buộc cứng (12/3120 điểm về muộn); drone không tốn năng lượng khi chờ mở cửa sổ / phục vụ tại khách; "
                             "f₂ cộng kWh diesel với kWh điện; biến thể A dùng hệ số đường vòng 1.0.")]
for k, (h, b) in enumerate(lims):
    x, y = 0.5 + (k % 2) * 6.25, 1.1 + (k // 2) * 2.6
    card(s, x, y, 6.0, 2.35, h, [{"text": b, "size": 16}], head_color=RED, head_size=20)
notes(s, "Báo cáo trung thực các điểm yếu: đầu năng lượng ở cửa sổ rộng, phạm vi thử nghiệm, "
         "cách chọn cấu hình và các giả định của mô hình.")

s = content("Kết luận và hướng phát triển")
box(s, 0.5, 1.05, 6.0, 5.2, fill=NAVY)
text(s, 0.75, 1.2, 5.55, 5.0, [
    {"text": "Kết luận", "size": 19, "bold": True, "color": WHITE, "space": 10},
    {"text": "PRISM-HGS tách thứ tự khách khỏi quyết định phục vụ và giải phần sau bằng Route DP", "size": 18, "color": WHITE, "space": 14},
    {"text": "So với NSGA-II+, NSGA-III+, MOEA/D+ (sát BKS khi tắt drone), 24 instance × 10 seed: thắng 17–18, hoà 5–6, "
             "thua 1 (RC205_A); HV 0.84 so với 0.58–0.59", "size": 16, "color": WHITE, "space": 10},
    {"text": "Lợi thế bền nhất: giữ khả thi (239/240 lần chạy) và đầu makespan; ở đầu năng lượng, baseline "
             "nhỉnh hơn ở 14/24 instance", "size": 16, "color": WHITE, "space": 0}])
box(s, 6.85, 1.05, 6.0, 5.2)
text(s, 7.1, 1.2, 5.55, 5.0, [
    {"text": "Hướng phát triển", "size": 19, "bold": True, "color": NAVY, "space": 10},
    {"text": "Cải thiện đầu năng lượng và các instance cửa sổ rộng (R205_A, RC205_A)", "bullet": True, "size": 17, "space": 10},
    {"text": "So với ε-AMOSA-ALNS đủ 24 instance × 10 seed; chạy đủ 112 instance, 600 s × 30 lần, và bộ Homberger 200+ khách", "bullet": True, "size": 17, "space": 10},
    {"text": "Ablation đầy đủ cho cấu hình có Spread", "bullet": True, "size": 17, "space": 10},
    {"text": "Mở rộng sang môi trường động / bất định (thời tiết, đường bị cắt thay đổi) — hướng được review nhấn mạnh", "bullet": True, "size": 17, "space": 0}])
notes(s, "Tóm tắt kết luận và các hướng tiếp theo.")

s = content("Tài liệu tham khảo")
refs = [
    "Deb K., Pratap A., Agarwal S., Meyarivan T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. IEEE TEVC 6(2).",
    "Deb K., Jain H. (2014). An evolutionary many-objective optimization algorithm using reference-point-based "
    "nondominated sorting approach (NSGA-III). IEEE TEVC 18(4).",
    "Zhang Q., Li H. (2007). MOEA/D: A multiobjective evolutionary algorithm based on decomposition. IEEE TEVC 11(6).",
    "Vidal T., Crainic T. G., Gendreau M., Lahrichi N., Rei W. (2012). A hybrid genetic algorithm for multidepot and "
    "periodic vehicle routing problems. Operations Research 60(3).",
    "Prins C. (2004). A simple and effective evolutionary algorithm for the vehicle routing problem. C&OR 31(12).",
    "Ropke S., Pisinger D. (2006). An adaptive large neighborhood search heuristic for the pickup and delivery problem "
    "with time windows. Transportation Science 40(4).",
    "Nagata Y., Kobayashi S. (2010). A memetic algorithm for the pickup and delivery problem with time windows using "
    "selective route exchange crossover. PPSN XI.",
    "Murray C. C., Chu A. G. (2015). The flying sidekick traveling salesman problem. Transp. Res. C 54.",
    "Sacramento D., Pisinger D., Ropke S. (2019). An adaptive large neighborhood search metaheuristic for the vehicle "
    "routing problem with drones. Transp. Res. C 102.",
    "Salama M. R., Srinivas S. (2022). Collaborative truck multi-drone routing and scheduling problem: package delivery "
    "with flexible launch and recovery sites. Transp. Res. E 164.",
    "Yin Y. et al. (2023). A branch-and-price-and-cut algorithm for the truck-based drone delivery routing problem "
    "with time windows. European Journal of Operational Research 309(3).",
    "Wang Y., Li J., Yang X., Peng Q. (2025). UAV–ground vehicle collaborative delivery in emergency response: a review "
    "of key technologies and future trends. Applied Sciences 15(17), 9803.",
    "Solomon M. M. (1987). Algorithms for the vehicle routing and scheduling problems with time window constraints. "
    "Operations Research 35(2). Thông số drone: DJI FlyCart 30, DJI DB2000.",
]
text(s, 0.5, 0.92, 12.35, 5.45, [{"text": "[%d]  %s" % (k + 1, t), "size": 11.5, "color": INK, "space": 3}
                                for k, t in enumerate(refs)])
notes(s, "Tài liệu chính, đánh số theo thứ tự dùng trong slide nghiên cứu liên quan.")

s = content("Tài liệu tham khảo (tiếp)")
refs2 = [
    "Ombuki B., Ross B. J., Hanshar F. (2006). Multi-objective genetic algorithms for vehicle routing problem with time "
    "windows. Applied Intelligence 24(1).",
    "Tan K. C., Chew Y. H., Lee L. H. (2006). A hybrid multiobjective evolutionary algorithm for solving vehicle routing "
    "problem with time windows. Computational Optimization and Applications 34(1).",
    "Garcia-Najera A., Bullinaria J. A. (2011). An improved multi-objective evolutionary algorithm for the vehicle routing "
    "problem with time windows. Computers & Operations Research 38(1).",
    "Toth P., Vigo D. (2003). The granular tabu search and its application to the vehicle-routing problem. "
    "INFORMS Journal on Computing 15(4).",
    "Pan Z., Zhao J., Bai W., Zhang C., Wang X., Zhou T. (2026). A guided-ejection memetic algorithm for the "
    "three-objective VRPTW: fleet, distance and workload balance. Int. J. Industrial Engineering Computations 17, "
    "1649–1670 (baseline NSGA-II/III, MOEA/D có tìm kiếm cục bộ xác suất 0.4).",
    "Li H., Zhang Q. (2009). Multiobjective optimization problems with complicated Pareto sets, MOEA/D and NSGA-II. "
    "IEEE TEVC 13(2).",
    "SINTEF. Solomon benchmark, 100 customers: best known solutions (bảng do nhóm lấy ngày 19/12/2026).",
    "Zhang H., Pan C., Gen M. (2026). A robust bi-objective optimization model and heuristic solution for truck-drone "
    "collaboration in humanitarian logistics under truck travel time uncertainty. Swarm and Evolutionary Computation 101, 102309.",
]
text(s, 0.5, 0.92, 12.35, 5.45, [{"text": "[%d]  %s" % (k + 14, t), "size": 12.5, "color": INK, "space": 5}
                                for k, t in enumerate(refs2)])
notes(s, "Nguồn của các kỹ thuật dùng trong baseline, bài ε-AMOSA-ALNS [21] và của lời giải tốt nhất đã biết (BKS).")

# ---------------------------------------------------------------- move thank-you slide to the end
sld = prs.slides._sldIdLst
thank = list(sld)[2]
sld.remove(thank)
sld.append(thank)
notes(prs.slides[len(prs.slides) - 1], "Cảm ơn. Sẵn sàng trả lời câu hỏi.")


# ---------------------------------------------------------------- the team's own edits (v2copy.pptx, 29/11)
def slide_title(slide):
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip():
            return sh.text_frame.text.strip()
    return ""


def find(title_text):
    return next(el for el, sl in zip(list(sld), prs.slides) if slide_title(sl) == title_text)


for gone in ("Vấn đề nghiên cứu", "Khoảng trống nghiên cứu và thuật toán nền"):   # deleted by the team
    el = find(gone)
    prs.part.drop_rel(el.rId)
    sld.remove(el)
moved = find("Đóng góp của nghiên cứu")      # moved by the team to section 04, after the PRISM-HGS diagram
sld.remove(moved)
find("Sơ đồ PRISM-HGS").addnext(moved)

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
