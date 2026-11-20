"""Build the PRISM-HGS presentation on the HUST template.

Run from the repository root:
    python3 slides/build_deck.py
Input:  slides/_render/hust.pptx (copy of "HUST PPT Template 2020 ( Blue 16x9).pptx")
Output: slides/PRISM-HGS_slides.pptx
All numbers come from results/summary.md, results/summary_all112_v4.md and PROGRESS.md.
"""
import re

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
OUT = "slides/PRISM-HGS_slides.pptx"

NAVY = RGBColor(0x00, 0x33, 0x66)
RED = RGBColor(0xC0, 0x20, 0x34)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x5B, 0x65, 0x73)
TINT = RGBColor(0xEE, 0xF2, 0xF7)
REDTINT = RGBColor(0xFB, 0xEA, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xC9, 0xD2, 0xDE)
BASE_COLORS = [RGBColor(0x7F, 0x8F, 0xA6), RGBColor(0xA9, 0xB7, 0xC9), RGBColor(0xD0, 0xD7, 0xE1)]
FONT = "Arial"

prs = Presentation(TEMPLATE)
LAYOUTS = {l.part.partname: l for m in prs.slide_masters for l in m.slide_layouts}


def layout(n):
    return LAYOUTS["/ppt/slideLayouts/slideLayout%d.xml" % n]


# ---------------------------------------------------------------- helpers

def style_run(run, size, color=INK, bold=False, italic=False):
    f = run.font
    f.name = FONT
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
                          opt.get("bold", item.get("bold", False)), opt.get("italic", item.get("italic", False)))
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


def table(slide, x, y, w, rows, col_w, size=13, head_size=14, row_h=0.42, bold_first_col=False, highlight=None):
    nr, nc = len(rows), len(rows[0])
    shp = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    tbl = shp.table
    tblPr = tbl._tbl.tblPr
    for child in list(tblPr):
        if child.tag == qn("a:tableStyleId"):
            tblPr.remove(child)
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i in range(nr):
        tbl.rows[i].height = Inches(row_h)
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
text(s, 0.75, 1.75, 7.0, 0.9, [{"text": "PRISM-HGS", "size": 44, "bold": True, "color": NAVY, "space": 0}])
text(s, 0.75, 2.65, 6.9, 1.9, [{"text": "Thuật toán tiến hoá lai cho bài toán định tuyến phối hợp xe tải – drone "
                                       "hai mục tiêu (makespan, năng lượng) trong giao hàng cứu trợ khẩn cấp",
                               "size": 22, "color": NAVY, "space": 0}])
text(s, 0.75, 4.55, 6.9, 1.4, [
    {"text": "Học phần: Tính toán tiến hoá", "size": 16, "color": INK, "space": 4},
    {"text": "Sinh viên: Nguyễn Văn Phú Thái — MSSV 20235214", "size": 16, "color": INK, "space": 4},
    {"text": "Hà Nội, 11/2026", "size": 16, "color": MUTED, "space": 0},
])
notes(s, "Giới thiệu đề tài: thuật toán PRISM-HGS cho bài toán xe tải – drone hai mục tiêu.")

# ---------------------------------------------------------------- agenda
s = content("Nội dung")
items = ["Giới thiệu vấn đề nghiên cứu", "Các nghiên cứu liên quan", "Bài toán nghiên cứu",
         "Hướng tiếp cận và đề xuất", "Thiết kế thử nghiệm và đánh giá", "Kết quả", "Bình luận"]
for k, it in enumerate(items):
    col, row = (0, k) if k < 4 else (1, k - 4)
    x, y = 0.9 + col * 6.1, 1.45 + row * 1.2
    badge(s, x, y, 0.72, "%02d" % (k + 1), fill=NAVY if k % 2 == 0 else RED, size=18)
    text(s, x + 0.95, y + 0.08, 4.9, 0.6, [{"text": it, "size": 22, "bold": True, "color": INK, "space": 0}],
         anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Bảy phần, theo đúng trình tự: vấn đề → nghiên cứu liên quan → bài toán → đề xuất → thử nghiệm → kết quả → bình luận.")

# ================================================================ 01
divider("01", "Giới thiệu vấn đề nghiên cứu", "Vì sao cứu trợ khẩn cấp cần xe tải và drone phối hợp")

s = content("Bối cảnh: cứu trợ khẩn cấp cần phối hợp mặt đất – trên không")
text(s, 0.5, 1.0, 6.3, 0.5, [{"text": "Hệ thống cứu trợ truyền thống có 4 hạn chế", "size": 19, "bold": True,
                               "color": NAVY, "space": 0}])
lim = [("Phản ứng chậm", "đường bộ khó vào vùng lõi thảm hoạ trong “thời gian vàng”"),
       ("Độ phủ hạn chế", "địa hình phức tạp tạo ra các “điểm mù” cứu trợ"),
       ("Phân bổ kém", "thiếu thông tin thời gian thực → cung cầu lệch nhau"),
       ("Phối hợp lỗi thời", "luồng thông tin giữa các cơ quan kém, lãng phí nguồn lực")]
for k, (h, b) in enumerate(lim):
    y = 1.62 + k * 1.12
    badge(s, 0.55, y + 0.05, 0.6, str(k + 1), fill=RED, size=16)
    text(s, 1.35, y - 0.02, 5.4, 1.0, [{"text": h, "size": 16, "bold": True, "color": INK, "space": 2},
                                        {"text": b, "size": 14, "color": MUTED, "space": 0}])
card(s, 7.2, 1.05, 5.6, 1.55, "Xe tải", ["Tải lớn, chạy lâu; mang theo drone và sạc pin cho drone"])
card(s, 7.2, 2.8, 5.6, 1.55, "Drone (UAV)", ["Nhanh, vượt địa hình, tới được vùng bị cô lập; tầm bay và pin hạn chế"])
box(s, 7.2, 4.55, 5.6, 1.65, fill=REDTINT)
text(s, 7.35, 4.65, 5.3, 1.5, [
    {"text": "Bổ trợ nhau → xu hướng tất yếu", "size": 17, "bold": True, "color": RED, "space": 6},
    {"text": "Xu hướng thuật toán: tối ưu lai (hybrid), nhiều UAV phối hợp, AI, thích ứng thời gian thực",
     "size": 14, "color": INK, "space": 0}])
source(s, "Nguồn: Wang, Li, Yang, Peng. UAV–Ground Vehicle Collaborative Delivery in Emergency Response: "
          "A Review of Key Technologies and Future Trends. Appl. Sci. 2025, 15, 9803 (mục 1.1).")
notes(s, "Bài review của Wang và cộng sự (2025) chỉ ra 4 hạn chế của hệ thống cứu trợ truyền thống. "
         "Xe tải và drone bổ trợ nhau: xe tải mạnh về tải và độ bền, drone mạnh về tốc độ và khả năng tiếp cận. "
         "Review cũng nêu xu hướng dùng thuật toán tối ưu lai.")

s = content("Vấn đề nghiên cứu: nhanh hay tiết kiệm năng lượng?")
card(s, 0.5, 1.05, 3.9, 2.25, "f₁ — Makespan  ↓",
     ["Thời điểm xe cuối cùng về depot (phút)", "Dùng nhiều xe và nhiều chuyến drone → nhanh hơn"])
card(s, 4.75, 1.05, 3.9, 2.25, "f₂ — Năng lượng  ↓",
     ["Diesel của xe tải + điện của drone (quy về số pin đầy)", "Ít xe, ít quãng đường → tiết kiệm hơn"])
badge(s, 4.27, 1.83, 0.6, "⇄", fill=RED, size=18)
text(s, 0.5, 3.55, 8.15, 0.45, [{"text": "Ràng buộc thực tế làm bài toán khó", "size": 18, "bold": True,
                                  "color": NAVY, "space": 0}])
text(s, 0.5, 4.0, 8.15, 2.3, [
    {"text": "Pin drone hữu hạn, sạc từng phần trên xe tải; phải đồng bộ điểm phóng / thu hồi", "bullet": True, "size": 15},
    {"text": "Điểm hạ linh hoạt: drone có thể hạ ở điểm không phải khách hàng", "bullet": True, "size": 15},
    {"text": "Cửa sổ thời gian mềm: tổng thời gian trễ không vượt ngưỡng ε_{L}", "bullet": True, "size": 15},
    {"text": "Có khách bị cắt đường bộ: chỉ drone phục vụ được", "bullet": True, "size": 15},
])
box(s, 9.0, 1.05, 3.85, 5.15, fill=NAVY)
text(s, 9.2, 1.25, 3.45, 4.8, [
    {"text": "Câu hỏi nghiên cứu", "size": 19, "bold": True, "color": WHITE, "space": 12},
    {"text": "Thiết kế một thuật toán tiến hoá tìm tập Pareto (makespan, năng lượng) tốt hơn các MOEA chuẩn "
             "NSGA-II, NSGA-III, MOEA/D khi có cùng thời gian chạy?", "size": 16, "color": WHITE, "space": 12},
    {"text": "→ Đầu ra là cả một tập lời giải để người điều phối chọn theo tình huống.", "size": 14,
     "color": RGBColor(0xCA, 0xDC, 0xFC), "space": 0},
])
notes(s, "Hai mục tiêu mâu thuẫn: muốn nhanh thì dùng nhiều xe, nhiều chuyến drone, nhưng tốn năng lượng. "
         "Vì vậy ta tìm cả mặt Pareto chứ không tìm một lời giải. Các ràng buộc pin, điểm hẹn, cửa sổ thời gian "
         "và khách chỉ drone tới được làm việc giữ lời giải khả thi rất khó.")

s = content("Đóng góp của nghiên cứu")
contrib = [("Bộ benchmark", "112 instance trên dữ liệu Solomon gốc; mọi tham số drone và xe tải có nguồn "
                            "(DJI FlyCart 30, Zhen 2022, Stolaroff 2018, …)"),
           ("Thuật toán PRISM-HGS", "Hybrid Genetic Search + Route DP + Outer Split + ε-set-partitioning; "
                                    "mỗi tập route cho cả một front lời giải"),
           ("Route DP", "Quy hoạch động theo nhãn chọn tối ưu xe tải / drone, điểm hạ và lượng sạc cho một "
                        "route cố định; khớp simulator 100%"),
           ("Đánh giá công bằng", "Cùng thời gian, cùng máy, 10 seed, Wilcoxon; validator độc lập chạy lại mọi "
                                  "lời giải; không sửa code baseline")]
for k, (h, b) in enumerate(contrib):
    x, y = 0.5 + (k % 2) * 6.25, 1.1 + (k // 2) * 2.6
    box(s, x, y, 6.0, 2.35)
    badge(s, x + 0.25, y + 0.3, 0.75, str(k + 1), fill=RED if k == 1 else NAVY, size=20)
    text(s, x + 1.2, y + 0.22, 4.65, 2.05, [{"text": h, "size": 20, "bold": True, "color": NAVY, "space": 6},
                                           {"text": b, "size": 17, "color": INK, "space": 0}])
notes(s, "Bốn đóng góp: bộ benchmark có tham số thật, thuật toán PRISM-HGS, bộ giải mã Route DP, "
         "và quy trình đánh giá công bằng có kiểm chứng độc lập.")

# ================================================================ 02
divider("02", "Các nghiên cứu liên quan", "Từ FSTSP tới bài toán nhiều xe, đa mục tiêu, có cửa sổ thời gian")

s = content("Dòng nghiên cứu định tuyến xe tải – drone")
timeline = [("2015", "Murray & Chu", "FSTSP: mô hình MILP đầu tiên cho 1 xe tải + 1 drone"),
            ("2019", "Sacramento et al.", "ALNS cho VRP với drone, nhiều xe tải, tới 100 khách"),
            ("2020", "Murray & Raj", "mFSTSP: nhiều drone, đồng bộ phóng / thu hồi"),
            ("2021", "Dukkanci et al.", "Năng lượng drone theo tốc độ bay (SOCP)"),
            ("2022", "Salama & Srinivas", "Điểm phóng / thu hồi linh hoạt ngoài khách hàng"),
            ("2022", "Lu et al.", "Đa mục tiêu cho cứu trợ nhân đạo (HMOEA)"),
            ("2023", "Yin et al.", "Cửa sổ thời gian; branch-and-price-and-cut, gán nhãn hai chiều")]
y0 = 3.62
ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.5), Inches(y0), Inches(12.85), Inches(y0))
ln.line.color.rgb = NAVY
ln.line.width = Pt(2.5)
for k, (yr, who, what) in enumerate(timeline):
    cx = 1.85 + k * 1.6
    badge(s, cx - 0.17, y0 - 0.17, 0.34, "", fill=RED if k % 2 else NAVY)
    up = k % 2 == 0
    ty = 1.0 if up else 3.95
    text(s, cx - 1.3, ty, 2.6, 2.4, [
        {"text": yr, "size": 22, "bold": True, "color": RED if k % 2 else NAVY, "align": PP_ALIGN.CENTER, "space": 2},
        {"text": who, "size": 15, "bold": True, "color": INK, "align": PP_ALIGN.CENTER, "space": 4},
        {"text": what, "size": 14, "color": MUTED, "align": PP_ALIGN.CENTER, "space": 0}],
        anchor=MSO_ANCHOR.BOTTOM if up else MSO_ANCHOR.TOP)
source(s, "Các công trình được tổng hợp trong Wang et al. 2025 (Appl. Sci. 15, 9803), tài liệu [10], [13], [19], [21], [22], [42], [46].")
notes(s, "Từ FSTSP của Murray và Chu 2015, bài toán được mở rộng dần: nhiều xe, nhiều drone, năng lượng, "
         "điểm hạ linh hoạt, đa mục tiêu và cửa sổ thời gian. Mỗi công trình xử lý một vài khía cạnh.")

s = content("Khoảng trống nghiên cứu và thuật toán nền")
text(s, 0.5, 1.0, 6.4, 0.5, [{"text": "Khoảng trống", "size": 19, "bold": True, "color": RED, "space": 0}])
gaps = ["Ít công trình xét đồng thời: hai mục tiêu thời gian – năng lượng, điểm hạ linh hoạt, sạc từng phần, "
        "cửa sổ thời gian và khách chỉ drone tới được",
        "Chưa có bộ instance chung cho VRP-drone có cửa sổ thời gian; review đề xuất cần bộ chỉ số đánh giá "
        "chuẩn (Wang 2025, mục 4.6)",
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
notes(s, "Khoảng trống: chưa có công trình gộp đủ các ràng buộc thực tế với hai mục tiêu, chưa có benchmark chung, "
         "và cách mã hoá của MOEA tổng quát khó giữ khả thi. PRISM-HGS dựa trên HGS, Split, ALNS và SREX; "
         "baseline là NSGA-II, NSGA-III và MOEA/D.")

# ================================================================ 03
divider("03", "Bài toán nghiên cứu", "Định tuyến xe tải – drone hai mục tiêu với điểm hẹn linh hoạt, sạc từng phần, cửa sổ thời gian mềm")

s = content("Mô tả bài toán")
text(s, 0.5, 1.05, 5.75, 5.2, [
    {"text": "Depot, 100 khách (dữ liệu Solomon), 10 điểm hạ linh hoạt; M = 25 cặp xe tải – drone", "bullet": True, "size": 16, "space": 10},
    {"text": "Mỗi khách được phục vụ đúng một lần, bởi xe tải hoặc drone; mỗi chuyến drone phục vụ 1 khách", "bullet": True, "size": 16, "space": 10},
    {"text": "Drone phóng ở điểm dừng h, hạ ở điểm dừng h+1 của cùng xe (khách, depot hoặc điểm linh hoạt); bên đến trước phải chờ", "bullet": True, "size": 16, "space": 10},
    {"text": "Sạc từng phần khi drone ở trên xe (cả lúc xe chạy và lúc dừng); không sạc khi bay; pin luôn ≥ 20%", "bullet": True, "size": 16, "space": 10},
    {"text": "Cửa sổ thời gian mềm tính tại lúc bắt đầu phục vụ; tổng trễ ≤ ε_{L} = 50 phút", "bullet": True, "size": 16, "space": 0},
])
picture(s, "slides/figs/route_R201_A.png", 6.5, 0.95, h=5.4)
notes(s, "Hình bên phải là một lời giải thật của PRISM-HGS trên R201_A: 6 xe tải, 34 chuyến drone. "
         "Đường liền là xe tải, đường đứt là drone, tam giác đỏ là điểm hạ linh hoạt.")

s = content("Mô hình hai mục tiêu")
card(s, 0.5, 1.05, 6.05, 1.45, "f_{1} = T_{max} = max_{k} A_{k,end}",
     ["Makespan: thời điểm xe cuối cùng về depot (phút)"], head_size=22)
card(s, 6.8, 1.05, 6.05, 1.45, "f_{2} = E_{truck} + E_{drone} / η_{c}",
     ["Tổng năng lượng (số pin đầy, 1 = 3.97 kWh); η_{c} = 0.81 là hiệu suất sạc"], head_size=22)
rows = [["Thành phần", "Công thức"],
        ["Năng lượng một chuyến drone i → j → g", "E = (P_{0} + α·d_{j})·τ_{ij} + P_{0}·τ_{jg} + P_{hover}·H"],
        ["Đồng bộ xe tải – drone", "H = max(0, Δ^{T} − Δ^{D})  (drone lơ lửng chờ);   W = max(0, Δ^{D} − Δ^{T})  (xe chờ)"],
        ["Pin trước khi phóng", "B_{h} + q_{h} ≥ E + B_{min},     B_{h} + q_{h} ≤ B_{max}"],
        ["Lượng sạc", "q_{h} ≤ η_{c} · ρ · (thời gian dừng + thời gian chạy khi drone ở trên xe)"],
        ["Cửa sổ thời gian mềm", "Σ_{i} max(0, S_{i} − l_{i}) ≤ ε_{L}"]]
table(s, 0.5, 2.8, 12.35, rows, [4.1, 8.25], size=16, head_size=16, row_h=0.6, bold_first_col=True)
notes(s, "f1 là makespan, f2 là tổng năng lượng. Năng lượng drone tuyến tính theo tải (Dorling 2017), "
         "bay bằng và lơ lửng có cùng công suất. Pin phải đủ cho chuyến bay cộng mức an toàn 20%.")

s = content("Benchmark và tham số")
card(s, 0.5, 1.05, 4.6, 1.75, "Biến thể A — Solomon nguyên vẹn",
     ["Xe tải đi đường thẳng Euclid (hệ số đường vòng 1.0)"], size=17, head_size=18)
card(s, 0.5, 3.0, 4.6, 1.75, "Biến thể B — có khách chỉ drone tới",
     ["Như A, thêm 15 khách bị cắt đường bộ (chọn ngẫu nhiên, seed theo tên instance)"], size=17, head_size=18)
box(s, 0.5, 4.95, 4.6, 1.3, fill=REDTINT)
text(s, 0.65, 5.02, 4.3, 1.2, [
    {"text": "56 file Solomon × 2 = 112 instance", "size": 17, "bold": True, "color": RED, "space": 4},
    {"text": "C: khách theo cụm · R: ngẫu nhiên · RC: hỗn hợp; loại 1 cửa sổ hẹp, loại 2 cửa sổ rộng", "size": 15, "color": INK, "space": 0}])
rows = [["Tham số", "Giá trị", "Nguồn"],
        ["Tốc độ xe tải", "30 km/h", "Zhen et al. 2022"],
        ["Tốc độ drone", "15 m/s", "DJI FlyCart 30"],
        ["Tải trọng drone", "30 kg", "DJI FlyCart 30"],
        ["Pin drone", "2 × 1984 Wh", "DJI DB2000"],
        ["Lơ lửng tối đa", "29 phút (rỗng) / 18 phút (30 kg)", "DJI FlyCart 30"],
        ["Mức pin tối thiểu", "20%", "Dukkanci et al. 2021"],
        ["Sạc; hiệu suất", "1C; η_{c} = 0.81", "DJI; Stolaroff et al. 2018"],
        ["Năng lượng xe tải", "0.10 L/km × 8.9 kWh/L", "Zhen et al. 2022; AFDC"]]
table(s, 5.4, 1.05, 7.45, rows, [2.2, 2.85, 2.4], size=15, head_size=16, row_h=0.6, bold_first_col=True)
notes(s, "Dữ liệu khách hàng là 56 file Solomon gốc, không sửa. Phần drone thêm vào với tham số có nguồn. "
         "1 đơn vị khoảng cách = 0.5 km, 1 đơn vị thời gian = 1 phút, nên tốc độ xe tải 30 km/h khớp đúng Solomon.")

# ================================================================ 04
divider("04", "Hướng tiếp cận và đề xuất", "PRISM-HGS: tách “thứ tự khách” khỏi “cách phục vụ”")

s = content("Ý tưởng chính: tách thứ tự khỏi cách phục vụ")
card(s, 0.5, 1.1, 5.85, 2.85, "MOEA chuẩn (baseline)", [
    {"text": "Nhiễm sắc thể = hoán vị khách + gene phương thức, cặp xe, điểm hạ, mức sạc", "bullet": True, "size": 18, "space": 12},
    {"text": "Lai ghép / đột biến dễ phá vỡ khả thi (pin, đồng bộ, trễ)", "bullet": True, "size": 18, "space": 12},
    {"text": "Một nhiễm sắc thể → một lời giải", "bullet": True, "size": 18, "space": 12}], head_color=MUTED)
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
        ("Chọn bước", "HGS 65% · ALNS 20%\nGap 10% · Spread 5%"),
        ("Giải mã", "tham lam → khả thi?\n→ Route DP + Outer Split"),
        ("Archive Pareto", "lời giải không bị trội\n(cả front của Route DP)")]
xs = [0.5, 3.7, 6.9, 10.1]
for k, (h, b) in enumerate(flow):
    fill = REDTINT if k == 2 else TINT
    box(s, xs[k], 1.35, 2.75, 1.95, fill=fill)
    text(s, xs[k] + 0.1, 1.45, 2.55, 1.8, [
        {"text": h, "size": 17, "bold": True, "color": RED if k == 2 else NAVY, "align": PP_ALIGN.CENTER, "space": 6},
        {"text": b, "size": 14, "color": INK, "align": PP_ALIGN.CENTER, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
    if k < 3:
        arrow(s, xs[k] + 2.8, 2.32, xs[k + 1] - 0.05, 2.32)
box(s, 10.1, 4.05, 2.75, 1.95, fill=NAVY)
text(s, 10.2, 4.15, 2.55, 1.8, [
    {"text": "ε-SP master", "size": 17, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space": 6},
    {"text": "mỗi 1000 bước: ghép lại route trong pool (MILP, HiGHS)", "size": 13, "color": WHITE,
     "align": PP_ALIGN.CENTER, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 11.25, 3.35, 11.25, 4.0)
arrow(s, 11.75, 4.0, 11.75, 3.35)
box(s, 0.5, 4.05, 9.25, 1.95)
text(s, 0.7, 4.15, 8.9, 1.8, [
    {"text": "Vòng phản hồi", "size": 17, "bold": True, "color": NAVY, "space": 6},
    {"text": "Con của HGS / ALNS thay cá thể thua trong tournament nếu tốt hơn", "bullet": True, "size": 16, "space": 8},
    {"text": "Gap và Spread lấy điểm xuất phát từ archive (khe HV lớn nhất; lời giải makespan nhỏ nhất)", "bullet": True, "size": 16, "space": 8},
    {"text": "Ngân sách: thời gian thực (60 s); dừng và trả về archive", "bullet": True, "size": 16, "space": 8}])
notes(s, "Mỗi bước chọn một trong bốn kiểu sinh con, giải mã con, rồi đưa vào archive. Bộ giải mã chạy Route DP "
         "chỉ khi bản giải mã tham lam khả thi. Mỗi 1000 bước, ε-SP master ghép lại các route tốt từ archive.")

s = content("Route DP: giải mã tối ưu cho một route cố định")
text(s, 0.5, 1.0, 7.4, 5.3, [
    {"runs": [("Nhãn ", {"bold": True}), ("ℓ = (A thời điểm sẵn sàng, B pin, E năng lượng, L trễ)", {})], "size": 17, "space": 6},
    {"runs": [("Trạng thái ", {"bold": True}), ("(p, v): đã xử lý p khách đầu, xe đang đứng ở v", {})], "size": 17, "space": 10},
    {"text": "Bốn bước chuyển cho khách tiếp theo j", "size": 18, "bold": True, "color": NAVY, "space": 6},
    {"runs": [("T", {"bold": True}), (": xe tải tới phục vụ j", {})], "bullet": True, "size": 17},
    {"runs": [("D-C", {"bold": True}), (": drone phục vụ j, hạ ở khách kế tiếp", {})], "bullet": True, "size": 17},
    {"runs": [("D-F", {"bold": True}), (": drone phục vụ j, hạ ở một điểm linh hoạt", {})], "bullet": True, "size": 17},
    {"runs": [("F-jump", {"bold": True}), (": xe chạy tới điểm linh hoạt gần j rồi mới phóng", {})], "bullet": True, "size": 17, "space": 10},
    {"runs": [("Trội ", {"bold": True}), ("(cùng trạng thái): A ≤, B ≥, E ≤, L ≤ → bỏ nhãn bị trội", {})], "size": 17, "space": 6},
    {"runs": [("Giới hạn ", {"bold": True}), ("3 điểm linh hoạt gần nhất, ≤ 16 nhãn mỗi trạng thái (route > 15 khách: 2 và 8); có cache theo route", {})], "size": 17, "space": 0},
])
stats = [("0", "sai lệch so với simulator trên 1093 phương án DP"),
         ("136/172", "route: DP tốt hơn hẳn giải mã tham lam"),
         ("13.0", "điểm mỗi front (baseline: 2.1–2.5)")]
for k, (n, lab) in enumerate(stats):
    y = 1.05 + k * 1.75
    box(s, 8.3, y, 4.55, 1.55, fill=NAVY if k == 0 else TINT)
    text(s, 8.45, y + 0.1, 4.25, 1.4, [
        {"text": n, "size": 36, "bold": True, "color": WHITE if k == 0 else RED, "space": 0},
        {"text": lab, "size": 14, "color": WHITE if k == 0 else INK, "space": 0}])
notes(s, "Route DP duyệt thứ tự khách cố định, mỗi khách có 4 lựa chọn phục vụ. Nhãn bị trội trên cùng trạng thái "
         "được bỏ. Kết quả DP được kiểm tra lại bằng simulator: 0 sai lệch trên 1093 phương án.")

s = content("Outer Split, giải mã có cổng, khách chỉ drone")
three = [("Outer Split", RED, ["Ghép front của các route:",
                               "(T, E, L) ⊕ (t, e, l) = (max(T, t), E + e, L + l)",
                               "Bỏ tổ hợp có L > ε_{L}; giữ ≤ 64 tổ hợp không bị trội",
                               "→ front của một tập route"]),
         ("Giải mã có cổng", NAVY, ["Giải mã tham lam trước",
                                    "Chỉ chạy Route DP khi bản tham lam khả thi → pha tìm khả thi vẫn nhanh",
                                    "Cá thể vào quần thể = lời giải ít năng lượng nhất; phần còn lại vào archive"]),
         ("Khách chỉ drone (B)", NAVY, ["F-jump trong giải mã tham lam: xe chạy tới điểm linh hoạt gần khách",
                                       "Khi chèn khách (tw_insert): phạt 10⁵ cho mỗi khách chỉ-drone bị đẩy vào vị trí drone không tới được"])]
for k, (h, col, body) in enumerate(three):
    x = 0.5 + k * 4.18
    box(s, x, 1.1, 3.95, 3.85, fill=REDTINT if k == 0 else TINT)
    paras = [{"text": h, "size": 20, "bold": True, "color": col, "space": 10}]
    paras += [{"text": b, "bullet": True, "size": 16, "space": 8} for b in body]
    text(s, x + 0.15, 1.25, 3.65, 3.6, paras)
box(s, 0.5, 5.2, 12.35, 1.05, fill=NAVY)
text(s, 0.75, 5.25, 11.9, 0.95, [
    {"runs": [("Tác dụng đo được: ", {"bold": True}),
              ("bỏ Route DP → HV 0.948 → 0.669;  bỏ xử lý khách chỉ-drone → 0.847 (R202_B chỉ khả thi 1/3)", {})],
     "size": 16, "color": WHITE, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Outer Split ghép front của từng route thành front của cả lời giải. Cổng giúp không tốn thời gian chạy DP "
         "cho lời giải chưa khả thi. Với biến thể B, F-jump và hàm phạt giữ cho khách chỉ-drone luôn tới được.")

s = content("Các bước tìm kiếm")
steps = [("65%", "HGS", "Tournament; lai SREX (xác suất 0.3); đột biến relocate / swap / 2-opt* chọn thích nghi"),
         ("20%", "ALNS", "Phá 5–15 khách (ngẫu nhiên / liên quan); chèn lại theo quãng đường + 10 × trễ"),
         ("10%", "Gap", "Phá – sửa từ đầu mút của khe HV lớn nhất trong archive"),
         ("5%", "Spread", "Từ lời giải makespan nhỏ nhất: chuyển khách khỏi route dài nhất, cho mở thêm 1 xe (v4)")]
for k, (pct, h, b) in enumerate(steps):
    x = 0.5 + k * 3.13
    box(s, x, 1.1, 2.95, 3.45, fill=REDTINT if h == "Spread" else TINT)
    text(s, x + 0.15, 1.2, 2.65, 3.3, [
        {"text": pct, "size": 36, "bold": True, "color": RED, "space": 0},
        {"text": h, "size": 20, "bold": True, "color": NAVY, "space": 6},
        {"text": b, "size": 16, "color": INK, "space": 0}])
box(s, 0.5, 4.8, 12.35, 1.4, fill=NAVY)
text(s, 0.75, 4.88, 11.9, 1.25, [
    {"text": "ε-SP master (mỗi 1000 bước, ≤ 2 s)", "size": 17, "bold": True, "color": WHITE, "space": 4},
    {"text": "min Σ E_{r}·x_{r}  với: mỗi khách được phủ đúng 1 lần, Σ x_{r} ≤ M, Σ L_{r}·x_{r} ≤ ε_{L}, chỉ dùng route có T_{r} ≤ τ "
             "(τ lấy từ các makespan của archive); giải bằng scipy milp / HiGHS",
     "size": 16, "color": WHITE, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Bốn kiểu bước: HGS là chính; ALNS phá và sửa; Gap lấp khe lớn nhất của front; Spread được thêm ở vòng 4 "
         "để mở rộng đầu makespan nhỏ. ε-SP master giải bài toán phủ tập trên pool route.")

s = content("Quá trình cải tiến: v1 → v4")
rows = [["Phiên bản", "Thay đổi", "Bằng chứng khi chọn", "Bộ chính (thắng/hoà/thua)"],
        ["v1", "Route DP có cổng + Outer Split", "HV dev: 0.371 → 0.809", "23 / 1 / 0"],
        ["v2", "+ F-jump, phạt khách chỉ-drone", "R202_B khả thi 2/4 → 4/4; HV 0.781 → 0.871", "24 / 0 / 0"],
        ["v3", "Cá thể = lời giải ít năng lượng nhất", "HV dev 0.831 → 0.886", "24 / 0 / 0"],
        ["v4 (cuối)", "+ bước Spread 5%", "HV dev 0.758 → 0.842 (4 thắng, 0 thua)", "24 / 0 / 0"]]
table(s, 0.5, 1.1, 12.35, rows, [1.6, 3.85, 4.4, 2.5], size=15, head_size=15, row_h=0.62, bold_first_col=True, highlight=[4])
box(s, 0.5, 4.5, 12.35, 1.7)
text(s, 0.7, 4.6, 11.95, 1.5, [
    {"text": "Thử rồi bỏ (đo được, không cải thiện)", "size": 18, "bold": True, "color": NAVY, "space": 6},
    {"text": "Route DP ở mọi lần giải mã (quá chậm với route dài) · polish cuối ngân sách (+0.01, trong nhiễu) · "
             "cổng “battery” (0.825 so với 0.925) · cột Route DP trong ε-SP (0.758 so với 0.833) · "
             "quần thể 50 · bỏ lai SREX (0.852 so với 0.859)", "size": 16, "color": INK, "space": 0}])
source(s, "Mỗi vòng chọn trên instance ngoài bộ chính (trừ v1: chọn trên 6 instance thuộc bộ chính, seed 1–3, 30 s).")
notes(s, "Bốn phiên bản, mỗi phiên bản có giả thuyết và thí nghiệm riêng. Những thay đổi không cải thiện rõ "
         "đều được ghi lại và bỏ.")

# ================================================================ 05
divider("05", "Thiết kế thử nghiệm và đánh giá", "Cùng thời gian, cùng máy, nhiều seed, kiểm định thống kê")

s = content("Thiết lập thử nghiệm")
setup = [("Instance", ["Bộ chính 24: file thứ 1 và 5 của mỗi họ C1, C2, R1, R2, RC1, RC2 × (A, B); quy tắc chọn cố định trước khi chạy",
                       "Bộ rộng: cả 112 instance"]),
         ("Ngân sách", ["Cùng thời gian thực mỗi lần chạy: 60 s (bộ chính), 30 s (bộ rộng)",
                        "Cùng máy Apple M4 Pro, 6 tiến trình song song"]),
         ("Seed", ["10 seed (bộ chính), 5 seed (bộ rộng)", "Báo cáo mọi lần chạy, không chọn seed"]),
         ("Baseline", ["NSGA-II, NSGA-III, MOEA/D", "Cùng simulator, mã hoá và toán tử dùng chung; không sửa code baseline"])]
for k, (h, body) in enumerate(setup):
    x, y = 0.5 + (k % 2) * 6.25, 1.1 + (k // 2) * 2.6
    card(s, x, y, 6.0, 2.35, h, [{"text": b, "bullet": True, "size": 17} for b in body], head_size=20)
notes(s, "So sánh công bằng theo thời gian chạy vì PRISM-HGS có bước đắt hơn; số lần đánh giá vẫn được ghi lại "
         "(PRISM-HGS khoảng 17 nghìn so với 118–142 nghìn của baseline trong 60 s).")

s = content("Chỉ số đánh giá")
rows = [["Chỉ số", "Ý nghĩa", "Tốt hơn"],
        ["HV (chuẩn hoá)", "Diện tích bị front trội tới điểm tham chiếu (1.1, 1.1); tối đa 1.21", "Cao"],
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
notes(s, "HV là chỉ số chính, chuẩn hoá theo front tham chiếu của từng instance. Kiểm định Wilcoxon rank-sum trên HV "
         "của từng instance. Mọi lời giải được chạy lại bằng một validator độc lập.")

# ================================================================ 06
divider("06", "Kết quả", "Bộ chính 24 instance × 10 seed × 60 s và bộ rộng 112 instance")

s = content("Bộ chính: PRISM-HGS thắng ở 24/24 instance")
big = [("24/24", "instance thắng có ý nghĩa so với mỗi baseline (0 hoà, 0 thua)", True),
       ("1.137", "HV trung bình — NSGA-II 0.365 · NSGA-III 0.366 · MOEA/D 0.299", False),
       ("239/240", "lần chạy có lời giải khả thi — baseline 209 · 207 · 193", False),
       ("−45%", "năng lượng nhỏ nhất so với baseline tốt nhất (trung bình; 22–70%)", False),
       ("13.0", "điểm mỗi front — baseline 2.1–2.5", False),
       ("−1.9%", "makespan nhỏ nhất (trung bình; tệ nhất +1.0% ở R205_B)", False)]
for k, (n, lab, hl) in enumerate(big):
    x, y = 0.5 + (k % 3) * 4.18, 1.1 + (k // 3) * 2.6
    box(s, x, y, 3.95, 2.35, fill=NAVY if hl else TINT)
    text(s, x + 0.2, y + 0.15, 3.6, 2.1, [
        {"text": n, "size": 48, "bold": True, "color": WHITE if hl else RED, "space": 4},
        {"text": lab, "size": 16, "color": WHITE if hl else INK, "space": 0}])
source(s, "24 instance × 10 seed × 60 s; Wilcoxon rank-sum trên HV, α = 0.05. Nguồn: results/summary.md.")
notes(s, "PRISM-HGS thắng có ý nghĩa thống kê ở cả 24 instance. Ưu thế lớn nhất ở đầu năng lượng: thấp hơn "
         "baseline tốt nhất 45% trung bình. Ở đầu makespan, PRISM-HGS ngang hoặc tốt hơn một chút, trừ R205.")

s = content("HV theo họ instance")
fam = [("C1", 1.202, 1.197, 0.531, 0.150, 0.542, 0.102, 0.409, 0.155),
       ("C2", 1.198, 1.187, 0.538, 0.202, 0.538, 0.185, 0.365, 0.093),
       ("R1", 1.084, 1.065, 0.267, 0.214, 0.289, 0.231, 0.200, 0.114),
       ("R2", 1.111, 1.113, 0.560, 0.464, 0.575, 0.457, 0.585, 0.449),
       ("RC1", 1.155, 1.134, 0.540, 0.234, 0.510, 0.251, 0.422, 0.160),
       ("RC2", 1.133, 1.068, 0.474, 0.209, 0.479, 0.231, 0.464, 0.169)]
cd = CategoryChartData()
cd.categories = [f[0] for f in fam]
names = ["PRISM-HGS", "NSGA-II", "NSGA-III", "MOEA/D"]
for a, name in enumerate(names):
    cd.add_series(name, [round((f[1 + 2 * a] + f[2 + 2 * a]) / 2, 3) for f in fam])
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
ch.chart_title.text_frame.text = "HV trung bình (A và B), 10 seed × 60 s"
for r in ch.chart_title.text_frame.paragraphs[0].runs:
    style_run(r, 14, INK, True)
va = ch.value_axis
va.maximum_scale = 1.3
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
plot.gap_width = 60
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
    {"text": "PRISM-HGS cao nhất ở mọi họ (1.07–1.20)", "bullet": True, "size": 16, "space": 10},
    {"text": "Biến thể B là nơi baseline yếu nhất: thường không tìm được lời giải khả thi (C1_B: HV 0.10–0.16)", "bullet": True, "size": 16, "space": 10},
    {"text": "R2 (cửa sổ rộng) là họ baseline mạnh nhất (≈ 0.51)", "bullet": True, "size": 16, "space": 0}])
notes(s, "Biểu đồ gộp biến thể A và B theo họ. Khoảng cách lớn nhất ở họ C và ở biến thể B, nơi baseline "
         "khó giữ khả thi khi có khách chỉ drone tới được.")

s = content("Hình dạng front Pareto")
picture(s, "results/figures/main10_v4/pareto_C101_B.png", 0.6, 0.95, w=5.95)
picture(s, "results/figures/main10_v4/pareto_R205_A.png", 6.8, 0.95, w=5.95)
text(s, 0.5, 5.3, 12.35, 1.0, [
    {"runs": [("C101_B: ", {"bold": True}), ("baseline chỉ có vài điểm năng lượng cao; NSGA-III không có lần chạy trung vị khả thi. ", {}),
              ("R205_A: ", {"bold": True}), ("front PRISM-HGS dài và thấp; baseline nhỉnh hơn vài phút ở đầu makespan.", {})],
     "size": 14, "space": 0}])
source(s, "Mỗi thuật toán vẽ lần chạy có HV trung vị (không chọn seed tốt nhất); đường xám là front tham chiếu.")
notes(s, "Hai ví dụ. C101_B: PRISM-HGS tìm được lời giải năng lượng thấp hơn khoảng 3 lần. R205_A: front của "
         "PRISM-HGS trải rộng, nhưng ở đầu makespan nhỏ nhất baseline vẫn tốt hơn vài phút.")

s = content("Bộ rộng: 112 instance × 5 seed × 30 s")
rows = [["So với", "Thắng", "Hoà", "Thua"],
        ["NSGA-II", "110", "2", "0"],
        ["NSGA-III", "111", "1", "0"],
        ["MOEA/D", "110", "2", "0"]]
table(s, 0.5, 1.1, 5.9, rows, [2.45, 1.15, 1.15, 1.15], size=16, head_size=16, row_h=0.6, bold_first_col=True)
text(s, 0.5, 3.75, 5.9, 2.5, [
    {"text": "Hoà ở C104_A và RC206_B (PRISM-HGS khả thi 3/5)", "bullet": True, "size": 16, "space": 10},
    {"text": "Không có instance nào PRISM-HGS thua có ý nghĩa", "bullet": True, "size": 16, "space": 10},
    {"text": "Validator: 0 lỗi trên 10 225 lời giải của PRISM-HGS", "bullet": True, "size": 16, "space": 0}])
stats = [("1.095", "HV trung bình — 0.306 · 0.303 · 0.290"),
         ("558/560", "lần chạy khả thi — 494 · 490 · 451"),
         ("15/112", "instance baseline còn có makespan nhỏ hơn (v3: 32)")]
for k, (n, lab) in enumerate(stats):
    y = 1.1 + k * 1.75
    box(s, 6.85, y, 6.0, 1.55, fill=REDTINT if k == 2 else TINT)
    text(s, 7.05, y + 0.1, 5.6, 1.4, [{"text": n, "size": 36, "bold": True, "color": RED, "space": 0},
                                      {"text": lab, "size": 16, "color": INK, "space": 0}])
notes(s, "Trên toàn bộ 112 instance kết quả giữ nguyên xu hướng. Điểm yếu còn lại: ở 15 instance cửa sổ rộng, "
         "baseline dùng nhiều xe hơn nên có makespan nhỏ hơn.")

s = content("Đóng góp từng thành phần (ablation)")
abl = [("Bản đầy đủ (v3)", 0.948), ("Bỏ Route DP", 0.669), ("Bỏ bước Gap", 0.582), ("Bỏ xử lý khách chỉ-drone", 0.847),
       ("Bỏ ε-SP", 0.939), ("Bỏ ALNS", 0.967), ("Bỏ lai SREX", 0.967)]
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
ch.chart_title.text_frame.text = "HV trung bình, 10 instance ngoài bộ chính, seed 1–3, 30 s"
for r in ch.chart_title.text_frame.paragraphs[0].runs:
    style_run(r, 14, INK, True)
va = ch.value_axis
va.minimum_scale = 0
va.maximum_scale = 1.1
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
    pt.format.fill.fore_color.rgb = NAVY if name.startswith("Bản") else (RED if v < 0.9 else BASE_COLORS[0])
ser.data_labels.show_value = True
ser.data_labels.number_format = "0.000"
ser.data_labels.number_format_is_linked = False
ser.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ser.data_labels.font.size = Pt(12)
ser.data_labels.font.color.rgb = INK
box(s, 8.4, 1.05, 4.45, 5.2)
text(s, 8.6, 1.2, 4.1, 5.0, [
    {"text": "Nhận xét", "size": 17, "bold": True, "color": NAVY, "space": 8},
    {"text": "Route DP và bước Gap là hai thành phần quyết định", "bullet": True, "size": 16, "space": 9},
    {"text": "Bỏ ALNS: HV nhỉnh hơn nhưng R202_B chỉ khả thi 1/3 → giữ", "bullet": True, "size": 16, "space": 9},
    {"text": "Bỏ SREX: seed 1–6 cho 0.852 so với 0.859 — không khác biệt", "bullet": True, "size": 16, "space": 9},
    {"text": "Spread (v4): 0.758 → 0.842 trên 10 instance dev, 4 thắng / 0 thua", "bullet": True, "size": 16, "space": 0}])
notes(s, "Bỏ Route DP hoặc bước Gap làm HV giảm mạnh nhất. ε-SP và lai SREX đóng góp nằm trong nhiễu ở ngân sách này. "
         "Bước Spread của v4 được đo riêng trên bộ dev.")

s = content("Tốc độ hội tụ của PRISM-HGS")
picture(s, "results/figures/main10_v4/convergence_prism.png", 0.5, 1.0, w=7.9)
box(s, 8.6, 1.05, 4.25, 5.2)
text(s, 8.8, 1.2, 3.9, 5.0, [
    {"text": "Nhận xét", "size": 17, "bold": True, "color": NAVY, "space": 8},
    {"text": "Phần lớn HV đạt được trong 10–20 s đầu", "bullet": True, "size": 16, "space": 9},
    {"text": "Sau đó front tiếp tục được mở rộng chậm", "bullet": True, "size": 16, "space": 9},
    {"text": "RC201_B chậm nhất: khó tìm lời giải khả thi (1/10 lần chạy không tìm được)", "bullet": True, "size": 16, "space": 9},
    {"text": "Baseline không ghi lịch sử nên không vẽ được cùng hình", "bullet": True, "size": 16, "space": 0}])
notes(s, "HV của archive theo thời gian, trung bình các seed. Thuật toán hội tụ nhanh; RC201_B là ca khó nhất.")

# ================================================================ 07
divider("07", "Bình luận", "Vì sao hiệu quả, hạn chế và hướng phát triển")

s = content("Vì sao PRISM-HGS vượt trội")
why = [("Giải mã thay vì mã hoá",
        "Route DP chọn tối ưu cách phục vụ cho mỗi route → một tập route cho cả front. Bỏ Route DP: HV 0.948 → 0.669."),
       ("Giữ được khả thi",
        "Chèn theo cửa sổ thời gian, F-jump và hàm phạt khách chỉ-drone → khả thi 99.6% so với 80–87% ở baseline."),
       ("Tìm kiếm có định hướng trên archive",
        "Gap lấp khe lớn nhất, Spread mở rộng đầu makespan. Mỗi bước đắt hơn (ít hơn ~7 lần số đánh giá) "
        "nhưng hiệu quả hơn trong cùng thời gian.")]
for k, (h, b) in enumerate(why):
    y = 1.1 + k * 1.72
    box(s, 0.5, y, 12.35, 1.5, fill=REDTINT if k == 0 else TINT)
    badge(s, 0.75, y + 0.35, 0.8, str(k + 1), fill=RED if k == 0 else NAVY, size=22)
    text(s, 1.85, y + 0.08, 10.85, 1.36, [{"text": h, "size": 20, "bold": True, "color": NAVY, "space": 4},
                                          {"text": b, "size": 17, "color": INK, "space": 0}], anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Ba lý do chính. Quan trọng nhất là chuyển phần ràng buộc khó vào bộ giải mã chính xác, thay vì để "
         "toán tử di truyền phải tự giữ khả thi.")

s = content("Hạn chế và mối đe doạ tính hợp lệ")
lims = [("Đầu makespan", "Baseline dùng nhiều xe hơn vẫn có makespan nhỏ hơn ở 15/112 instance (ví dụ R211_A: 589 so với 521 phút)."),
        ("Ngân sách thử nghiệm", "30–60 s × 5–10 seed, ngắn hơn giao thức 600 s × 30 lần; mới có Solomon 100 khách, chưa có Homberger."),
        ("Chọn cấu hình", "Cấu hình v1 chọn trên 6 instance thuộc bộ chính; các vòng sau chọn ngoài bộ chính nhưng nằm trong bộ 112."),
        ("Giả định mô hình", "Giờ đóng depot không là ràng buộc cứng (12/3120 điểm về muộn); drone không tốn năng lượng khi chờ / phục vụ; "
                             "f₂ cộng kWh diesel với kWh điện; biến thể A dùng hệ số đường vòng 1.0.")]
for k, (h, b) in enumerate(lims):
    x, y = 0.5 + (k % 2) * 6.25, 1.1 + (k // 2) * 2.6
    card(s, x, y, 6.0, 2.35, h, [{"text": b, "size": 17}], head_color=RED, head_size=20)
notes(s, "Báo cáo trung thực các điểm yếu: đầu makespan, ngân sách ngắn, cách chọn cấu hình và các giả định của mô hình.")

s = content("Kết luận và hướng phát triển")
box(s, 0.5, 1.05, 6.0, 5.2, fill=NAVY)
text(s, 0.75, 1.2, 5.55, 5.0, [
    {"text": "Kết luận", "size": 19, "bold": True, "color": WHITE, "space": 10},
    {"text": "PRISM-HGS tách thứ tự khách khỏi quyết định phục vụ và giải phần sau bằng Route DP", "size": 18, "color": WHITE, "space": 14},
    {"text": "Thắng có ý nghĩa NSGA-II, NSGA-III, MOEA/D ở 24/24 instance bộ chính và 110–111/112 instance bộ rộng", "size": 18, "color": WHITE, "space": 14},
    {"text": "Lợi thế lớn nhất ở năng lượng (−45%) và ở biến thể có khách chỉ drone tới được", "size": 18, "color": WHITE, "space": 0}])
box(s, 6.85, 1.05, 6.0, 5.2)
text(s, 7.1, 1.2, 5.55, 5.0, [
    {"text": "Hướng phát triển", "size": 19, "bold": True, "color": NAVY, "space": 10},
    {"text": "Thu hẹp khoảng cách ở đầu makespan: Spread theo cận dưới, ε-SP với τ dưới makespan hiện có", "bullet": True, "size": 17, "space": 10},
    {"text": "Chạy theo giao thức đầy đủ (600 s, 30 lần) và bộ Homberger 200+ khách", "bullet": True, "size": 17, "space": 10},
    {"text": "Ablation đầy đủ cho v4", "bullet": True, "size": 17, "space": 10},
    {"text": "Mở rộng sang môi trường động / bất định (thời tiết, đường bị cắt thay đổi) — hướng được review nhấn mạnh", "bullet": True, "size": 17, "space": 0}])
notes(s, "Tóm tắt kết luận và các hướng tiếp theo.")

# ---------------------------------------------------------------- move thank-you slide to the end
sld = prs.slides._sldIdLst
thank = list(sld)[2]
sld.remove(thank)
sld.append(thank)
notes(prs.slides[len(prs.slides) - 1], "Cảm ơn. Sẵn sàng trả lời câu hỏi.")

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
