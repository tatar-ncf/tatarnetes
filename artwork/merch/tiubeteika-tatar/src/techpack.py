"""Tech pack PDF (Russian) for the hat workshop. Font: Lato."""
import datetime
import math
import os
import subprocess

import numpy as np
from PIL import Image as PI
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from shapely.geometry import Polygon

import art
import build_art as B
import design as D
import wordmark as W
from geom import sample

ROOT = D.ROOT
FD = os.path.expanduser("~/Library/Fonts")
pdfmetrics.registerFont(TTFont("Lato", os.path.join(FD, "Lato-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Lato-Bold", os.path.join(FD, "Lato-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Lato-Italic", os.path.join(FD, "Lato-Italic.ttf")))
pdfmetrics.registerFontFamily("Lato", normal="Lato", bold="Lato-Bold", italic="Lato-Italic", boldItalic="Lato-Bold")

GREEN = colors.HexColor("#0f5c34")
GOLD = colors.HexColor("#d9a62e")

st = {
    "h1": ParagraphStyle("h1", fontName="Lato-Bold", fontSize=17, leading=21, textColor=GREEN, spaceAfter=6, spaceBefore=4),
    "h2": ParagraphStyle("h2", fontName="Lato-Bold", fontSize=12.5, leading=16, textColor=GREEN, spaceBefore=8, spaceAfter=4),
    "p": ParagraphStyle("p", fontName="Lato", fontSize=9.3, leading=13, alignment=TA_LEFT, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Lato", fontSize=7.8, leading=9.8),
    "cellb": ParagraphStyle("cellb", fontName="Lato-Bold", fontSize=7.8, leading=9.8),
    "cap": ParagraphStyle("cap", fontName="Lato-Italic", fontSize=8, leading=10, textColor=colors.HexColor("#555555"), spaceAfter=6),
    "title": ParagraphStyle("title", fontName="Lato-Bold", fontSize=26, leading=31, textColor=GREEN),
    "sub": ParagraphStyle("sub", fontName="Lato", fontSize=12, leading=16, textColor=colors.HexColor("#333333")),
}


def P(t, s="p"):
    return Paragraph(t, st[s])


def table(rows, widths, header=True):
    data = [[c if not isinstance(c, str) else P(c, "cellb" if (header and i == 0) else "cell") for c in r]
            for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b8b2a2")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
             ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3eee6")))
    for i in range(2, len(rows), 2):
        style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#faf8f2")))
    t.setStyle(TableStyle(style))
    return t


def img(path, width_mm, max_h_mm=None):
    w, h = PI.open(path).size
    W_, H_ = width_mm * mm, width_mm * mm * h / w
    if max_h_mm and H_ > max_h_mm * mm:
        H_ = max_h_mm * mm
        W_ = H_ * w / h
    return Image(path, width=W_, height=H_)


def header_footer(canvas, doc):
    canvas.saveState()
    logo = os.path.expanduser("~/projects/tatarnetes-family/tatarnetes/brand/tatar-ncf-logo.png")
    if os.path.exists(logo):
        canvas.drawImage(logo, 15 * mm, A4[1] - 17 * mm, 10 * mm, 10 * mm, mask="auto")
    canvas.setFont("Lato-Bold", 8.5)
    canvas.setFillColor(GREEN)
    canvas.drawString(28 * mm, A4[1] - 11.5 * mm, "Техническое задание: тюбетейка бархатная с золотой вышивкой")
    canvas.setFont("Lato", 7.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(28 * mm, A4[1] - 15 * mm, "Артикул TNCF-TB-01 · версия 1.0 · %s" % datetime.date.today().strftime("%d.%m.%Y"))
    canvas.setStrokeColor(GOLD)
    canvas.setLineWidth(1.2)
    canvas.line(15 * mm, A4[1] - 19 * mm, A4[0] - 15 * mm, A4[1] - 19 * mm)
    canvas.drawRightString(A4[0] - 15 * mm, 10 * mm, "стр. %d" % doc.page)
    canvas.drawString(15 * mm, 10 * mm, "Все размеры в миллиметрах, если не указано иное. Масштаб лекал — 1:1.")
    canvas.restoreState()


# ------------------------------------------------------------------ estimates
def _len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _pts(el):
    if el.get("raw"):
        p = [(q[0], q[1]) for q in el["pts"]]
        return p + ([p[0]] if el["closed"] else [])
    p = sample(el["pts"], el["closed"])
    return p + ([p[0]] if el["closed"] else [])


def logo_areas():
    """Blue and white areas of the official icon at K8S_W, and gold area of the wordmark, by rasterising (mm²)."""
    px = 20
    svg, h = D.k8s_svg(D.K8S_W / 2, D.K8S_W / 2, D.K8S_W)
    doc = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %g %g"><rect width="100%%" height="100%%" fill="#000"/>%s</svg>'
           % (D.K8S_W * px, D.K8S_W * px, D.K8S_W, D.K8S_W, svg))
    p = os.path.join(ROOT, "build", "k8s_area.svg")
    open(p, "w").write(doc)
    subprocess.run(["rsvg-convert", p, "-o", p[:-4] + ".png"], check=True)
    a = np.asarray(PI.open(p[:-4] + ".png").convert("RGB")).astype(int)
    blue = ((a[..., 2] > 150) & (a[..., 0] < 120)).sum() / px ** 2
    white = ((a[..., 0] > 200) & (a[..., 1] > 200) & (a[..., 2] > 200)).sum() / px ** 2
    wm = W.svg_group(0, 0, art.THREAD_HEX, realistic=False, thread="gold_poly")
    k = D.WORDMARK_W / W.WIDTH_MM
    doc = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="-45 -14 90 20"><rect x="-45" y="-14" width="90" height="20" fill="#000"/>'
           '<g transform="scale(%.4f)">%s</g></svg>' % (90 * px, 20 * px, k, wm))
    open(p, "w").write(doc)
    subprocess.run(["rsvg-convert", p, "-o", p[:-4] + ".png"], check=True)
    a = np.asarray(PI.open(p[:-4] + ".png").convert("RGB")).astype(int)
    gold = (a.sum(axis=2) > 150).sum() / px ** 2
    return blue, white, gold, h


def stitch_estimate(size):
    """Rough stitch counts: chain 2.2 mm per stitch, satin 0.45 mm spacing at mean width, tatami 0.42 × 3.5 mm."""
    els_b, n = D.band_elements(size)
    res = {}
    for name, els in (("band", els_b), ("crown", D.crown_elements(size))):
        chain = sum(_len(_pts(e)) for e in els if e["kind"] in ("chain", "run"))
        satin = sum(Polygon(_pts(e)).area for e in els if e["kind"] == "satin_fill")
        res[name] = dict(chain_len=chain, chain_st=chain / 2.2, satin_area=satin, satin_st=satin / (0.45 * 2.6) * 1.25)
    blue, white, gold, h = logo_areas()
    res["k8s"] = dict(blue=blue, white=white, st=blue / (0.42 * 3.5) * 1.2 + white / (0.4 * 2.4) * 1.3, h=h)
    res["wordmark"] = dict(area=gold, st=gold / (0.4 * 1.7) * 1.3)
    res["modules"] = n
    return res


# ------------------------------------------------------------------ figures
def placement_png(dst):
    s = D.BASE_SIZE
    b, L, H = art.band_svg(s, realistic=False)
    cf = L / 2
    blue = "#0055cc"
    ann = []

    def t(x, y, s_, anchor="middle", size=3.2):
        ann.append('<text x="%.1f" y="%.1f" font-family="Lato" font-size="%.1f" fill="%s" text-anchor="%s">%s</text>' % (x, y, size, blue, anchor, s_))

    def hl(x1, x2, y, label):
        ann.append('<path d="M%.1f,%.1f H%.1f M%.1f,%.1f v-2 v4 M%.1f,%.1f v-2 v4" stroke="%s" stroke-width="0.3"/>' % (x1, y, x2, x1, y, x2, y, blue))
        t((x1 + x2) / 2, y - 1.2, label)

    def vl(x, y1, y2, label):
        ann.append('<path d="M%.1f,%.1f V%.1f M%.1f,%.1f h-2 h4 M%.1f,%.1f h-2 h4" stroke="%s" stroke-width="0.3"/>' % (x, y1, y2, x, y1, x, y2, blue))
        t(x + 1.5, (y1 + y2) / 2 + 1, label, "start", 2.8)

    x0, x1 = cf - 150, cf + 150
    hl(cf - D.FRONT_PANEL / 2, cf + D.FRONT_PANEL / 2, -4, "рамка %.0f" % D.FRONT_PANEL)
    hl(cf + 4 - D.WORDMARK_W / 2, cf + 4 + D.WORDMARK_W / 2, H + 6, "буквы %.0f (центр +4 от CF)" % D.WORDMARK_W)
    vl(x0 + 3, 0, 37, "37 до базовой линии")
    vl(x0 + 30, 0, 4, "4")
    vl(x0 + 30, H - 4, H, "4")
    xt = cf + D.FRONT_PANEL / 2 + 3 + (L / 2 - D.FRONT_PANEL / 2 - 3) / D.band_elements(s)[1] / 2
    vl(xt + 9, H - 13.5 - 30 * 0.98, H - 13.5, "тюльпан 30")
    vl(x1 - 8, 0, H, "60")
    body = ('<rect x="%.1f" y="-14" width="310" height="%.1f" fill="#fff"/><clipPath id="cc"><rect x="%.1f" y="-14" width="305" height="%.1f"/></clipPath>'
            '<g clip-path="url(#cc)">%s<rect width="%.1f" height="%.1f" fill="none" stroke="#999" stroke-width="0.2"/></g>'
            '<path d="M%.1f,-12 V%.1f" stroke="#0a8" stroke-width="0.4" stroke-dasharray="1.2 0.8"/>%s'
            % (x0 - 5, H + 28, x0, H + 28, b, L, H, cf, H + 12, "".join(ann)))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%.1f -14 310 %.1f"><defs>%s</defs>%s</svg>'
           % (310 * 8, (H + 28) * 8, x0 - 5, H + 28, art.DEFS, body))
    p = dst[:-4] + ".svg"
    open(p, "w").write(svg)
    subprocess.run(["rsvg-convert", p, "-o", dst], check=True)
    return dst


def crown_placement_png(dst):
    s = D.BASE_SIZE
    c, R = art.crown_svg(s, realistic=False)
    blue = "#0055cc"
    k8h = D.k8s_svg(0, 0, D.K8S_W)[1]
    ann = ('<path d="M%.1f,%.1f H%.1f M%.1f,%.1f v-2 v4 M%.1f,%.1f v-2 v4" stroke="%s" stroke-width="0.4"/>'
           '<text x="0" y="%.1f" font-family="Lato" font-size="4" fill="%s" text-anchor="middle">Kubernetes %.0f × %.1f</text>'
           '<path d="M%.1f,0 H%.1f" stroke="%s" stroke-width="0.4"/>'
           '<text x="%.1f" y="-2" font-family="Lato" font-size="3.6" fill="%s" text-anchor="middle">R %.1f</text>'
           '<text x="0" y="%.1f" font-family="Lato" font-size="4" fill="#0a8" text-anchor="middle">↓ перед</text>'
           % (-D.K8S_W / 2, -k8h / 2 - 4, D.K8S_W / 2, -D.K8S_W / 2, -k8h / 2 - 4, D.K8S_W / 2, -k8h / 2 - 4, blue,
              -k8h / 2 - 6, blue, D.K8S_W, k8h, 43, R, blue, (43 + R) / 2, blue, R, R + 8))
    m = 14
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%.1f %.1f %.1f %.1f"><defs>%s</defs>'
           '<rect x="-200" y="-200" width="400" height="400" fill="#fff"/>%s'
           '<circle r="%.1f" fill="none" stroke="#999" stroke-width="0.3"/>%s</svg>'
           % ((2 * R + 2 * m) * 6, (2 * R + 2 * m) * 6, -R - m, -R - m, 2 * R + 2 * m, 2 * R + 2 * m, art.DEFS, c, R, ann))
    p = dst[:-4] + ".svg"
    open(p, "w").write(svg)
    subprocess.run(["rsvg-convert", p, "-o", dst], check=True)
    return dst


def prep_images():
    b = os.path.join(ROOT, "build", "tp")
    os.makedirs(b, exist_ok=True)
    out = {"band": placement_png(os.path.join(b, "band_place.png")), "crown": crown_placement_png(os.path.join(b, "crown_place.png"))}
    for k in ("tiubeteika-3q-front", "tiubeteika-3q-back", "tiubeteika-top", "closeup-wordmark", "closeup-kubernetes"):
        dst = os.path.join(b, k + ".jpg")
        subprocess.run(["magick", os.path.join(ROOT, "mockups", k + ".png"), "-resize", "1400x1400>", "-quality", "88", dst], check=True)
        out[k] = dst
    subprocess.run(["pdftoppm", "-r", "30", "-png", "-singlefile", os.path.join(ROOT, "patterns", "patterns-all-sizes-1to1.pdf"),
                    os.path.join(b, "patterns")], check=True)
    out["patterns"] = os.path.join(b, "patterns.png")
    return out


# ------------------------------------------------------------------ document
def build(path):
    im = prep_images()
    est = stitch_estimate(D.BASE_SIZE)
    wm = W.metrics()
    k = D.WORDMARK_W / W.WIDTH_MM
    s = []

    # 1. cover
    s += [Spacer(1, 6 * mm), P("Тюбетейка бархатная «tatarnetes»", "title"), Spacer(1, 2 * mm),
          P("Казанский кәләпүш: плоское круглое донце и цилиндрический околыш из тёмно-зелёного хлопкового бархата, "
            "золотая вышивка тюльпанами (ләлә) и завитками ислими, надпись tatarnetes на переде околыша и знак Kubernetes "
            "в центре донца", "sub"), Spacer(1, 5 * mm),
          img(im["tiubeteika-3q-front"], 180, 120), P("Рис. 1. Вид три четверти спереди, размер 57", "cap"),
          table([["Параметр", "Значение"],
                 ["Артикул", "TNCF-TB-01"],
                 ["Размеры", "по окружности головы 54–62 см с шагом 1 см (9 размеров), базовый — 57"],
                 ["Конструкция", "донце Ø %.0f мм и околыш высотой %.0f мм (размер 57), каркас из шляпного бакрама, подкладка, репсовая лента по низу, "
                                 "золотой кант по шву донца и низу околыша" % (2 * D.crown_r(D.BASE_SIZE), D.BAND_H)],
                 ["Вышивка", "машинная, тамбур и гладь металлизированной нитью; знак Kubernetes — синим и белым полиэстером"],
                 ["Состав комплекта файлов", "макеты, лекала 1:1, файлы вышивки 1:1 по всем размерам, листы раскроя A4/A3, это техзадание"]],
                [45, 135])]
    s.append(PageBreak())

    # 2. views
    s += [P("1. Внешний вид", "h1"),
          P("Тюбетейка повторяет классическую казанскую форму: донце плоское, околыш прямой, без сужения кверху. Ворс бархата на околыше "
            "направлен вниз, а на донце — к переду, чтобы при взгляде спереди ткань выглядела глубокой и ровной. Надпись на переде "
            "читается, когда человек стоит лицом к собеседнику, а знак Kubernetes виден сверху и в три четверти."),
          Table([[img(im["tiubeteika-3q-back"], 86), img(im["tiubeteika-top"], 86)]], colWidths=[90 * mm, 90 * mm]),
          P("Рис. 2. Вид сзади (задний шов околыша по центру) и вид сверху", "cap"),
          Table([[img(im["closeup-wordmark"], 86), img(im["closeup-kubernetes"], 86)]], colWidths=[90 * mm, 90 * mm]),
          P("Рис. 3. Крупные планы: надпись на околыше и знак Kubernetes на донце", "cap"),
          P("Макеты построены проекцией плоских файлов вышивки на цилиндр, поэтому раскладка орнамента на них совпадает с файлами. "
            "Освещение и фактура бархата условны: блеск металлизированной нити и глубину ворса нужно оценить по пробному образцу.", "cap")]
    s.append(PageBreak())

    # 3. sizes
    rows = [["Размер", "Окр. головы", "Околыш готовый", "Донце Ø по шву", "Околыш бархат, крой", "Околыш подкл., крой",
             "Бакрам околыш", "Бакрам донце Ø", "Донце крой Ø", "Лента", "Кант", "Модулей с каждой стороны"]]
    for sz in D.SIZES:
        dd = B.dims(sz)
        rows.append(["%d" % (sz // 10), "%d" % sz, "%.0f × %.0f" % (dd["L"], D.BAND_H), "%.1f" % dd["D"],
                     "%.0f × %.0f" % dd["band_cut"], "%.0f × %.0f" % dd["band_lining_cut"], "%.0f × %.0f" % dd["band_buckram"],
                     "%.1f" % (2 * dd["crown_buckram_r"]), "%.1f" % (2 * dd["crown_cut_r"]), "%.0f" % dd["sweatband"],
                     "%.0f" % dd["cord"], "%d" % D.band_elements(sz)[1]])
    s += [P("2. Размеры и детали кроя", "h1"),
          P("Готовая внутренняя окружность околыша на 6 мм больше окружности головы: этот запас уходит на толщину бакрама, подкладки "
            "и репсовой ленты, и тюбетейка садится плотно, но не давит. Высота околыша одинакова во всех размерах и равна %.0f мм. "
            "Диаметр донца по линии шва равен длине околыша, делённой на π, поэтому донце и околыш сходятся без посадки." % D.BAND_H),
          table(rows, [12, 14, 17, 15, 18, 18, 17, 15, 15, 12, 12, 15]),
          P("Крой бархата и подкладки дан с припуском 10 мм по шву донца и заднему шву; низ околыша из бархата имеет 15 мм на подгиб "
            "за край бакрама. Подкладка околыша на 4 мм короче и на 5 мм ниже бархата, чтобы она не морщила внутри. Бакрам режется "
            "в чистый размер без припусков: околыш стыкуется встык, донце на 1,5 мм меньше линии шва. Длина ленты включает 20 мм "
            "на соединение, длина канта — по 25 мм на заделку концов.", "cap"),
          table([["№", "Деталь", "Материал", "Кол-во", "Примечание"],
                 ["1", "Донце", "бархат", "1", "ворс к переду; вышивка до кроя, на заготовке с запасом 30 мм"],
                 ["2", "Донце", "подкладочный сатин", "1", "по лекалу 1"],
                 ["3", "Донце", "бакрам", "1", "без припусков"],
                 ["4", "Околыш", "бархат", "1", "один задний шов; ворс вниз; вышивка до кроя"],
                 ["5", "Околыш", "подкладочный сатин", "1", "в варианте Б — со стёжкой через 5 мм"],
                 ["6", "Околыш", "бакрам", "1", "концы встык, соединить полоской бакрама 25 мм"],
                 ["7", "Лента", "репс 25 мм", "1", "по нижнему краю изнутри"],
                 ["8", "Кант", "кручёный шнур Ø 2,5 мм", "1", "шов донца и низ околыша"]],
                [8, 22, 38, 14, 98]),
          Spacer(1, 3 * mm), img(im["patterns"], 90, 72), P("Рис. 4. Вложенные лекала всех размеров (файл patterns/patterns-all-sizes-1to1.pdf)", "cap")]
    s.append(PageBreak())

    # 4. materials
    rows = [["Материал", "Состав", "Плотность", "Цвет / ориентир", "Расход на изделие (р. 57)"]]
    dd = B.dims(D.BASE_SIZE)
    usage = {"velvet": "заготовки под вышивку: околыш %.0f × 120, донце 250 × 250" % (dd["band_cut"][0] + 60),
             "lining": "%.0f × 80 и 220 × 220" % (dd["band_lining_cut"][0] + 20),
             "buckram": "%.0f × 60 и Ø %.0f" % (dd["band_buckram"][0], 2 * dd["crown_buckram_r"]),
             "interfacing": "под бархат на всю заготовку околыша и донца",
             "sweatband": "%.0f мм" % dd["sweatband"], "cord": "%.0f мм" % dd["cord"]}
    for key, f in D.FABRICS.items():
        rows.append([f["name"], f["comp"], ("%d г/м²" % f["gsm"]) if f["gsm"] else "—", f["ref"], usage[key]])
    rows += [["Стабилизатор отрывной/отрезной", "нетканый, 80 г/м²", "—", "белый", "под каждую пяльцовку"],
             ["Водорастворимая плёнка (топпинг)", "ПВС, 20–25 мкм", "—", "прозрачная", "поверх бархата при вышивке"],
             ["Нить швейная", "ПЭ армированная, 120 текс", "—", "тёмно-зелёная в цвет бархата", "≈ 15 м"],
             ["Этикетка", "тканая, 40 × 15 мм", "—", "знак TNCF, состав, уход, размер", "1 шт, по заднему шву под лентой"]]
    s += [P("3. Материалы", "h1"),
          P("Бархат нужен хлопковый с плотным коротким ворсом: на вискозном бархате металлическая нить проваливается в ворс, а вышитый "
            "край тянется. Перед вышивкой бархат дублируют тонким клеевым дублерином с изнанки при низкой температуре, через "
            "игольную доску или махровое полотенце, чтобы не примять ворс."),
          table(rows, [42, 36, 18, 44, 40]),
          P("Номера Pantone подобраны по экрану как ближайшие; цвет бархата и подкладки утверждается по физическому образцу ткани.", "cap")]

    # 5. threads
    rows = [["Нить", "Цвет", "Madeira", "Gunold", "Где"]]
    where = {"gold_metal": "тамбурные контуры, бордюры, стебли, ислими", "gold_satin": "гладь тюльпанов и листочков ислими",
             "gold_poly": "надпись tatarnetes и знак-тюльпан перед ней", "k8s_blue": "семиугольник Kubernetes (татами)",
             "white": "штурвал и белая обводка Kubernetes (гладь)", "green_dark": "нижняя нить, стёжка околыша (вариант Б)"}
    for key, t in D.THREADS.items():
        rows.append([t[0], t[1].upper(), t[2], t[3], where[key]])
    s += [P("4. Нити", "h2"), table(rows, [38, 16, 46, 40, 40]),
          P("Надпись вышивается полиэстером Polyneon 1624, а не металликом: буквы высотой %.1f мм (строчные) и %.1f мм (буква t) "
            "с узкими штрихами металлик рвёт и выкладывает неровно. Оттенок 1624 подобран к золоту металлика, поэтому надпись "
            "читается как часть орнамента." % (wm["x_height"] * k, wm["t_height"] * k)),
          P("Синий для знака Kubernetes подбирается по карте Polyneon к #326CE5 (ориентир Pantone 2727 C); номер вписать после "
            "сравнения с картой и утвердить на пробном образце.")]
    s.append(PageBreak())

    # 6. embroidery spec
    s += [P("5. Вышивка", "h1"),
          P("Решение по знаку Kubernetes. Знак взят из официального репозитория CNCF (github.com/cncf/artwork, projects/kubernetes/icon/color) "
            "без перерисовки: в файлы вышивки вставлен исходный вектор с его собственными пропорциями. Знак вышивается в официальных "
            "цветах — синий семиугольник и белый штурвал с белой обводкой. Правила бренда Kubernetes допускают только официальный цветной "
            "или одноцветный вариант, а золотой одноцветный знак на золотом орнаменте сливается с тюльпанами и перестаёт быть узнаваемым. "
            "Синий на тёмно-зелёном бархате отделён белой обводкой из оригинального файла, поэтому знак остаётся контрастным и опознаётся "
            "издалека, а орнамент вокруг него выполнен в одном золоте и не спорит с ним."),
          img(im["crown"], 110), P("Рис. 5. Донце, размер 57: знак Kubernetes в центре, внутреннее кольцо R 40 и R 43, восемь тюльпанов, "
                                   "первый смотрит к переду, внешний бордюр в 4 и 7,2 мм от шва", "cap"),
          img(im["band"], 180), P("Рис. 6. Перед околыша, размер 57: рамка, надпись и первый модуль орнамента. Зелёный пунктир — середина переда", "cap")]
    rows = [["Элемент", "Стежок", "Плотность / длина", "Подклад", "Нить"],
            ["Бордюры, рамка, стебли, контуры тюльпанов и листьев, ислими", "тамбур (chain) или имитация тамбура двойным прямым",
             "стежок 2,2–2,5 мм, ширина следа ≈ 1 мм", "нет", "Metallic 40 №6"],
            ["Тюльпаны, листочки ислими", "гладь (satin) по диагонали 30°", "0,45–0,5 мм; при ширине > 7 мм — разбить на два ряда",
             "контурная прострочка + зигзаг 2 мм", "Metallic FS 20 №6"],
            ["Надпись tatarnetes и тюльпан-знак", "гладь, наклон по ходу штриха", "0,40 мм, компенсация растяжения +0,25 мм",
             "контурная прострочка", "Polyneon 1624"],
            ["Семиугольник Kubernetes", "татами 45°", "0,42 мм, длина 3,5 мм", "татами 90°, 2,5 мм", "Polyneon, синий"],
            ["Штурвал и обводка Kubernetes", "гладь", "0,40 мм", "контурная прострочка + центральная", "Polyneon 1801"],
            ["Верхний слой на бархате", "—", "водорастворимая плёнка по всему полю", "—", "—"]]
    s += [table(rows, [46, 32, 44, 30, 28]),
          P("Порядок вышивки: синее татами, белая гладь и обводка знака, затем гладь тюльпанов, затем тамбурные контуры поверх края глади, "
            "в последнюю очередь бордюры. Надпись вышивается после рамки, чтобы рамка не сдвинула её."),
          table([["Деталь (р. 57)", "Тамбур, длина", "Тамбур, стежков", "Гладь, площадь", "Гладь и татами, стежков"],
                 ["Околыш", "%.0f мм" % est["band"]["chain_len"], "≈ %d" % round(est["band"]["chain_st"], -2), "%.0f мм²" % est["band"]["satin_area"],
                  "≈ %d" % round(est["band"]["satin_st"] + est["wordmark"]["st"], -2)],
                 ["Донце", "%.0f мм" % est["crown"]["chain_len"], "≈ %d" % round(est["crown"]["chain_st"], -2), "%.0f мм²" % est["crown"]["satin_area"],
                  "≈ %d" % round(est["crown"]["satin_st"], -2)],
                 ["Знак Kubernetes", "—", "—", "синий %.0f мм², белый %.0f мм²" % (est["k8s"]["blue"], est["k8s"]["white"]),
                  "≈ %d" % round(est["k8s"]["st"], -2)]],
                [34, 30, 30, 44, 42]),
          P("Число стежков — оценка по площадям и длинам из файлов, точное значение даст программа дигитайзера.", "cap")]
    s.append(PageBreak())

    s += [P("6. Размещение", "h1"),
          table([["Что", "Где", "Размер"],
                 ["Надпись tatarnetes", "перед околыша; центр букв смещён на 4 мм вправо от середины переда, чтобы вместе с тюльпаном-знаком "
                  "слева композиция стояла по центру; базовая линия в 37 мм от шва донца", "ширина букв %.0f мм (те же буквы Lato Bold, что на худи, "
                  "масштаб %.3f), строчные %.1f мм" % (D.WORDMARK_W, k, wm["x_height"] * k)],
                 ["Рамка вокруг надписи", "по центру переда, от 11 до 48 мм по высоте", "ширина %.0f мм" % D.FRONT_PANEL],
                 ["Бордюры околыша", "две пары тамбурных линий: 4 и 7,2 мм от шва донца, 4 и 7,2 мм от нижнего края", "на всю длину до заднего шва"],
                 ["Модули орнамента", "тюльпан высотой 30 мм (основание в 46,5 мм от шва донца), между модулями — ислими; число модулей "
                  "подбирается по размеру (таблица в разделе 2)", "шаг ≈ 48 мм"],
                 ["Знак Kubernetes", "центр донца; вершина семиугольника направлена к заднему шву, как в оригинале знака при взгляде с переда",
                  "%.0f × %.1f мм во всех размерах" % (D.K8S_W, est["k8s"]["h"])],
                 ["Кольца и тюльпаны донца", "кольцо R 40 и R 43 вокруг знака; 8 тюльпанов от R 48; бордюр в 4 и 7,2 мм от шва",
                  "высота тюльпана — до 26 мм, в малых размерах меньше"]],
                [36, 92, 52]),
          P("Файлы вышивки в масштабе 1:1 лежат в папке embroidery: отдельные SVG околыша и донца размера 57 и общий PDF по всем размерам, "
            "где каждый размер занимает две страницы. Середина переда отмечена зелёной линией, задний шов околыша приходится на концы "
            "рисунка, и орнамент к нему не подходит ближе 3 мм.")]

    # 7. stiffening
    s += [P("7. Каркас и подкладка", "h1"),
          P("Основной вариант (А) — шляпный бакрам плотностью около 380 г/м². Околыш из бакрама соединяют встык и подклеивают полоской "
            "бакрама шириной 25 мм, донце вырезают на 1,5 мм меньше линии шва, чтобы шов не ложился на жёсткий край. Бакрам вставляют "
            "между вышитым бархатом и подкладкой, нижний припуск бархата 15 мм заворачивают за край бакрама и приклеивают или "
            "приметывают."),
          P("Вариант Б — традиционная стёжка вместо бакрама: бархат околыша, два слоя бортовки и подкладку простёгивают вертикальными "
            "строчками через 5 мм тёмно-зелёной нитью (линии нанесены на лекало подкладки околыша). Тюбетейка выходит мягче и "
            "легче, но строчки видны с лица между элементами орнамента. Выбор варианта — открытый вопрос для цеха и заказчика."),
          P("Подкладка — сатин в цвет золота или в цвет бархата. Её вставляют отдельным мешком: околыш подкладки сшивают по заднему шву, "
            "втачивают донце подкладки и вкладывают в тюбетейку изнанкой к бакраму.")]
    s.append(PageBreak())

    # 8. operations
    ops = ["Продублировать заготовки бархата (околыш %.0f × 120 мм, донце 250 × 250 мм) тонким дублерином через игольную доску." % (dd["band_cut"][0] + 60),
           "Нанести мелом середину переда, задний шов и линии шва по лекалу; ворс околыша вниз, донца — к переду.",
           "Вышить донце: стабилизатор в пяльцах, бархат на клеевом стабилизаторе без зажима в пяльцах (чтобы пяльцы не примяли ворс), сверху водорастворимая плёнка.",
           "Вышить околыш: за одну пяльцовку в рамке для бордюров или за 2–3 пяльцовки с совмещением по меткам на границах модулей; первой — перед с надписью.",
           "Удалить плёнку влажной губкой, стабилизатор обрезать в 2–3 мм от вышивки, восстановить ворс паром на весу.",
           "Выкроить детали по лекалам с припусками; проверить совпадение середины переда с надписью и центра донца со знаком.",
           "Стачать задний шов околыша из бархата, припуски разутюжить через игольную доску.",
           "Вклеить или приметать бакрам околыша, завернуть нижний припуск 15 мм за край бакрама.",
           "Положить кант по шву донца, совместить четыре надсечки донца с надсечками околыша, втачать донце с бакрамом.",
           "Собрать подкладку (задний шов, донце), вложить в тюбетейку, закрепить по шву донца в 4 точках.",
           "Пришить кант по нижнему краю, затем репсовую ленту изнутри потайным стежком; вшить этикетку под ленту у заднего шва.",
           "Отформовать на шляпной болванке нужного размера паром, сушить на болванке не менее 2 ч.",
           "Удалить нитки, проверить по чек-листу ОТК, упаковать в коробку с бумажным валиком внутри."]
    s += [P("8. Порядок операций", "h1"), table([["№", "Операция"]] + [[str(i + 1), o] for i, o in enumerate(ops)], [10, 170])]

    # 9. care
    s += [P("9. Уход", "h1"),
          P("Тюбетейку не стирают: вода размягчает бакрам и сбивает ворс. Пятна чистят локально мягкой щёткой или сухой чисткой "
            "в мастерской (символ P). Гладить нельзя: металлизированная нить темнеет, а ворс сминается; примятый ворс поднимают "
            "паром на расстоянии 10–15 см. Хранить на болванке или с бумажным валиком внутри, вдали от прямого солнца."),
          table([["Символ на этикетке", "Значение"], ["Стирка запрещена", "не стирать"], ["Отбеливание запрещено", "не отбеливать"],
                 ["Глажение запрещено", "не гладить, только отпаривать на весу"], ["P в круге", "профессиональная сухая чистка"],
                 ["Барабанная сушка запрещена", "не сушить в машине"]], [60, 120])]
    s.append(PageBreak())

    # 10. QC
    qc = ["Окружность околыша изнутри по ленте равна окружности головы + 6 мм, допуск ±3 мм.",
          "Высота околыша 60 мм по всей длине, разница не более 1,5 мм.",
          "Донце плоское, без провисания; шов донца не уходит к переду или назад, кант лежит ровно.",
          "Середина надписи совпадает с серединой переда (центр букв +4 мм), отклонение не больше 2 мм; базовая линия горизонтальна.",
          "Знак Kubernetes в центре донца с отклонением не больше 2 мм; пропорции не искажены; синий соответствует утверждённому образцу.",
          "Белая обводка знака сплошная, без просветов бархата; отверстие в ступице штурвала не затянуто.",
          "Металлизированная нить без петель, обрывов и затяжек; тамбур ровный, без пропусков.",
          "Орнамент не заходит в припуски, не ближе 3 мм к заднему шву и к канту.",
          "Ворс бархата не примят следом пялец, направление ворса одинаковое на всех деталях.",
          "Подкладка не морщит и не выглядывает из-под ленты; этикетка вшита.",
          "Остатки стабилизатора и водорастворимой плёнки удалены, концы нитей закреплены и подрезаны."]
    s += [P("10. Чек-лист ОТК", "h1"), table([["", "Проверка"]] + [["□", q] for q in qc], [8, 172])]

    # 11. open points
    op = ["Каркас: бакрам (вариант А) или традиционная стёжка (вариант Б). Нужны образцы обоих вариантов на размере 57.",
          "Вышивка околыша: какой рамкой цех вышивает полосу %.0f × 60 мм — бордюрной или в несколько пяльцовок, и как совмещать участки." % (dd["band_cut"][0]),
          "Тамбур: вышивается на тамбурной (chenille/chain) голове или имитируется двойным прямым стежком на обычной машине.",
          "Синий Kubernetes: номер Polyneon по карте и утверждение по пробному образцу на бархате.",
          "Металлик: проверить, держит ли Metallic FS 20 гладь шириной до 7 мм на бархате без провалов; при проблемах — Polyneon 1624 для глади.",
          "Подкладка: золотая или тёмно-зелёная — решить по образцам ткани.",
          "Бархат: подтвердить поставщика хлопкового бархата нужного оттенка, плотность и наличие в метраже.",
          "Машинные файлы DST/PES делает дигитайзер цеха по SVG из папки embroidery; в комплекте их нет.",
          "Минимальная партия, цена и сроки пробного образца."]
    s += [P("11. Открытые вопросы для цеха", "h1"), table([["№", "Вопрос"]] + [[str(i + 1), o] for i, o in enumerate(op)], [10, 170]),
          P("12. Файлы", "h1"),
          table([["Файл", "Что внутри"],
                 ["mockups/*.png", "виды три четверти спереди, сзади, слева, вид сверху, крупные планы надписи и знака"],
                 ["patterns/patterns-all-sizes-1to1.svg, .pdf", "вложенные лекала всех размеров 54–62, М 1:1"],
                 ["cutting/cutting-templates-a4.pdf, -a3.pdf", "те же лекала, разбитые на листы с нахлёстом 10 мм и контрольным квадратом"],
                 ["embroidery/embroidery-all-sizes-1to1.pdf", "вышивка околыша и донца по всем размерам, М 1:1"],
                 ["embroidery/embroidery-band-57-1to1.svg, embroidery-crown-57-1to1.svg", "векторные файлы базового размера для дигитайзера"],
                 ["embroidery/embroidery-logos-1to1.svg, .pdf", "надпись и знак Kubernetes отдельно, М 1:1"],
                 ["assets/k8s/*.svg", "исходные файлы знака Kubernetes из cncf/artwork"]], [70, 110])]

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=24 * mm, bottomMargin=16 * mm,
                            title="Техзадание: тюбетейка tatarnetes", author="Tatar Native Computing Foundation")
    doc.build(s, onFirstPage=header_footer, onLaterPages=header_footer)


if __name__ == "__main__":
    build(os.path.join(ROOT, "techpack-tiubeteika.pdf"))
