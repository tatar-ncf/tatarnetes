"""1:1 patterns (graded nests for head sizes 54–62), embroidery artwork, cutting tiles."""
import math
import os
import subprocess

from pypdf import PdfReader, PdfWriter

import art
import design as D

ROOT = D.ROOT
FONT = 'font-family="Lato, sans-serif"'
SIZE_COL = ["#1b5e20", "#0055cc", "#b71c1c", "#6a1b9a", "#000000", "#e65100", "#00838f", "#5d4037", "#ad1457"]


def out(*p):
    path = os.path.join(ROOT, *p)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def text(x, y, s, size=3.0, anchor="start", weight="normal", fill="#222", rot=None):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    tr = ' transform="rotate(%g %.2f %.2f)"' % (rot, x, y) if rot else ""
    return '<text x="%.2f" y="%.2f" font-size="%.2f" text-anchor="%s" font-weight="%s" fill="%s" %s%s>%s</text>' % (
        x, y, size, anchor, weight, fill, FONT, tr, s)


def svg_doc(w, h, body, defs=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%.1fmm" height="%.1fmm" viewBox="0 0 %.1f %.1f">'
            '<defs>%s</defs>%s</svg>' % (w, h, w, h, defs, body))


def to_pdf(svg_path, pdf_path):
    subprocess.run(["rsvg-convert", "-f", "pdf", svg_path, "-o", pdf_path], check=True)


def scale_square(x, y, size=50.0):
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#000" stroke-width="0.3"/>'
            '<path d="M%.1f,%.1f h%.1f M%.1f,%.1f v%.1f" stroke="#000" stroke-width="0.15"/>' % (
                x, y, size, size, x, y + size / 2, size, x + size / 2, y, size)
            + text(x + size / 2, y + size + 4, "контроль масштаба: %d × %d мм" % (size, size), 2.6, "middle"))


# ------------------------------------------------------------------ piece dimensions
def dims(size):
    L, R = D.band_len(size), D.crown_r(size)
    return dict(
        size=size, L=L, R=R, D=2 * R,
        crown_cut_r=R + D.SA,
        crown_lining_cut_r=R - 1.0 + D.SA,
        crown_buckram_r=R - 1.5,
        band_cut=(L + 2 * D.SA, D.BAND_H + D.SA + D.SA_TOP_TURN),
        band_lining_cut=(L - 4.0 + 2 * D.SA, D.BAND_H - 5.0 + 2 * D.SA),
        band_buckram=(L - 3.0, D.BAND_H),
        sweatband=L + 20.0,
        cord=2 * math.pi * (R + 1) + L + 2 * 25.0,
    )


# ------------------------------------------------------------------ nests
def crown_nest(cx, cy, key, title, sa_note):
    g = [text(cx, cy - 118, title, 3.4, "middle", "bold"), text(cx, cy - 113, sa_note, 2.5, "middle", fill="#444")]
    for i, s in enumerate(D.SIZES):
        dd = dims(s)
        r = dd[key]
        col = SIZE_COL[i]
        g.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="%s" stroke-width="0.3" %s/>'
                 % (cx, cy, r, col, 'stroke-dasharray="2 1"' if i % 2 else ""))
        a = math.radians(-60 + i * 3.2)
        g.append(text(cx + (r - 2.5) * math.cos(a), cy + (r - 2.5) * math.sin(a) + 1, str(s // 10), 2.4, "middle", "bold", col))
        # notches: front (down), back (up), sides
        for ang in (90, 270, 0, 180):
            t = math.radians(ang)
            x1, y1 = cx + r * math.cos(t), cy + r * math.sin(t)
            x2, y2 = cx + (r - 4) * math.cos(t), cy + (r - 4) * math.sin(t)
            g.append('<path d="M%.2f,%.2f L%.2f,%.2f" stroke="%s" stroke-width="0.3"/>' % (x1, y1, x2, y2, col))
    if key != "crown_buckram_r":
        # seam line for the base size
        r0 = dims(D.BASE_SIZE)["R"] - (1.0 if key == "crown_lining_cut_r" else 0)
        g.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="#999" stroke-width="0.2" stroke-dasharray="0.6 0.8"/>' % (cx, cy, r0))
    g.append('<path d="M%.1f,%.1f V%.1f M%.1f,%.1f H%.1f" stroke="#0a8" stroke-width="0.25"/>' % (cx, cy - 20, cy + 20, cx - 20, cy, cx + 20))
    g.append(text(cx, cy + 26, "↓ перед (CF)", 2.8, "middle", fill="#0a8"))
    g.append(text(cx, cy + 31, "долевая нить ↕ · ворс бархата к переду", 2.4, "middle", fill="#0a8"))
    return "".join(g)


def band_half_nest(x0, y0, key, title, note, quilting=False):
    """Half of the band from centre front (x0) to the back seam, mirror for the other half."""
    g = [text(x0, y0 - 8, title, 3.4, weight="bold"), text(x0, y0 - 3.5, note, 2.5, fill="#444")]
    hmax = max(dims(s)[key][1] for s in D.SIZES)
    for i, s in enumerate(D.SIZES):
        dd = dims(s)
        w, h = dd[key]
        half = w / 2
        col = SIZE_COL[i]
        g.append('<path d="M%.2f,%.2f H%.2f V%.2f H%.2f" fill="none" stroke="%s" stroke-width="0.3"/>'
                 % (x0, y0, x0 + half, y0 + h, x0, col))
        g.append(text(x0 + half - 1.2, y0 + h / 2 + 4 + (i % 3) * 3.2, str(s // 10), 2.4, "end", "bold", col))
        # side notch at a quarter of the finished length
        q = (dd["L"] - (4 if "lining" in key else (3 if "buckram" in key else 0))) / 4
        g.append('<path d="M%.2f,%.2f v3" stroke="%s" stroke-width="0.3"/>' % (x0 + q, y0, col))
    g.append('<path d="M%.2f,%.2f V%.2f" stroke="#0a8" stroke-width="0.5"/>' % (x0, y0 - 1, y0 + hmax + 1))
    g.append(text(x0 + 1.5, y0 + hmax + 5, "середина переда (CF): лекало перевернуть и продолжить зеркально", 2.5, fill="#0a8"))
    if key == "band_cut":
        g.append('<path d="M%.2f,%.2f H%.2f M%.2f,%.2f H%.2f" stroke="#999" stroke-width="0.2" stroke-dasharray="0.6 0.8"/>'
                 % (x0, y0 + D.SA, x0 + 320, x0, y0 + D.SA + D.BAND_H, x0 + 320))
        g.append(text(x0 + 60, y0 + D.SA - 1, "линия шва с донцем", 2.2, fill="#777"))
        g.append(text(x0 + 60, y0 + D.SA + D.BAND_H + 3.5, "линия сгиба низа (подгиб 15 мм за бакрам)", 2.2, fill="#777"))
    if quilting:
        xs = x0 + D.SA
        while xs < x0 + 300:
            g.append('<path d="M%.2f,%.2f V%.2f" stroke="#0055cc" stroke-width="0.12" stroke-dasharray="1 1"/>'
                     % (xs, y0 + D.SA, y0 + hmax - D.SA))
            xs += D.QUILT_STEP
        g.append(text(x0 + 150, y0 + hmax / 2, "вариант Б: стёжка через 5 мм", 2.6, "middle", "bold", "#0055cc"))
    g.append('<path d="M%.2f,%.2f l40,0 m-3,-1.5 l3,1.5 l-3,1.5 M%.2f,%.2f l3,-1.5 m-3,1.5 l3,1.5" stroke="#0a8" stroke-width="0.3" fill="none"/>'
             % (x0 + 120, y0 + hmax / 2 + 12, x0 + 120, y0 + hmax / 2 + 12))
    g.append(text(x0 + 165, y0 + hmax / 2 + 13, "долевая нить вдоль околыша, ворс вниз", 2.3, fill="#0a8"))
    return "".join(g), hmax


def patterns_body():
    b = []
    W_ = 440.0
    b.append(text(10, 10, "Тюбетейка (кәләпүш) — лекала М 1:1, размеры головы 54–62 (вложенная раскладка, мм)", 4.4, weight="bold"))
    b.append(text(10, 16, "Номер у линии = размер головы в см. Припуски включены: бархат и подкладка — 10 мм, низ околыша — 15 мм на подгиб; "
                          "бакрам — без припусков.", 2.8))
    b.append(crown_nest(118, 140, "crown_cut_r", "1. Донце: бархат ×1, подкладка ×1", "припуск 10 мм; пунктир — линия шва р. 57"))
    b.append(crown_nest(330, 140, "crown_buckram_r", "2. Донце: бакрам ×1", "без припуска, на 1,5 мм меньше линии шва"))
    y = 270.0
    body, h = band_half_nest(12, y, "band_cut", "3. Околыш: бархат ×1 (половина лекала)", "припуск: шов 10 мм, низ 15 мм; длина = окружность + 6 мм + 2 × 10 мм")
    b.append(body)
    y += h + 26
    body, h = band_half_nest(12, y, "band_lining_cut", "4. Околыш: подкладка ×1 (половина)", "на 4 мм короче и на 5 мм ниже, чем бархат; припуски 10 мм",
                             quilting=True)
    b.append(body)
    y += h + 26
    body, h = band_half_nest(12, y, "band_buckram", "5. Околыш: бакрам ×1 (половина)", "без припусков; концы встык, соединить лентой 25 мм")
    b.append(body)
    y += h + 20
    b.append(scale_square(W_ - 70, y - 62, 50))
    return "".join(b), W_, y + 6


# ------------------------------------------------------------------ embroidery artwork
def embroidery_docs():
    paths = []
    tmp = out("build", "emb")
    os.makedirs(tmp, exist_ok=True)
    pages = []
    for s in D.SIZES:
        b, L, H = art.band_svg(s, realistic=False)
        W_, H_ = L + 20, H + 34
        legend = (text(10, 9, "Околыш, вышивка М 1:1 — размер головы %d см (длина околыша %.0f мм, высота %.0f мм)" % (s // 10, L, H), 3.6, weight="bold")
                  + text(10, H_ - 5, "Тамбур — золото металлик Madeira Metallic 40 №6; тюльпаны — гладь Metallic FS 20 №6; "
                                     "надпись — гладь Polyneon 1624. Середина переда — зелёная линия; концы — линия заднего шва.", 2.8))
        body = ('<rect width="100%%" height="100%%" fill="#fff"/>%s<g transform="translate(10,16)">'
                '<rect width="%.2f" height="%.2f" fill="none" stroke="#999" stroke-width="0.2" stroke-dasharray="1 1"/>%s'
                '<path d="M%.2f,-3 V%.2f" stroke="#0a8" stroke-width="0.3"/></g>' % (legend, L, H, b, L / 2, H + 3))
        p = os.path.join(tmp, "band_%d.svg" % s)
        open(p, "w").write(svg_doc(W_, H_, body, art.DEFS))
        to_pdf(p, p[:-4] + ".pdf")
        pages.append(p[:-4] + ".pdf")
        if s == D.BASE_SIZE:
            dst = out("embroidery", "embroidery-band-57-1to1.svg")
            open(dst, "w").write(svg_doc(W_, H_, body, art.DEFS))
        c, R = art.crown_svg(s, realistic=False)
        W_ = H_ = 2 * R + 40
        k8s_note = ("Kubernetes — официальный вектор cncf/artwork, %.0f мм по ширине; синий — татами, белый — гладь и обводка" % D.K8S_W)
        body = ('<rect width="100%%" height="100%%" fill="#fff"/>%s%s<g transform="translate(%.2f,%.2f)">'
                '<circle r="%.2f" fill="none" stroke="#999" stroke-width="0.2" stroke-dasharray="1 1"/>%s'
                '<path d="M0,%.2f v8" stroke="#0a8" stroke-width="0.4"/></g>%s' % (
                    text(8, 8, "Донце, вышивка М 1:1 — размер %d см (Ø %.0f мм по шву)" % (s // 10, 2 * R), 3.4, weight="bold"),
                    text(8, H_ - 4, k8s_note, 2.4), W_ / 2, H_ / 2 + 2, R, c, R, text(W_ / 2 + 2, H_ / 2 + R + 9, "перед", 2.6, fill="#0a8")))
        p = os.path.join(tmp, "crown_%d.svg" % s)
        open(p, "w").write(svg_doc(W_, H_, body, art.DEFS))
        to_pdf(p, p[:-4] + ".pdf")
        pages.append(p[:-4] + ".pdf")
        if s == D.BASE_SIZE:
            dst = out("embroidery", "embroidery-crown-57-1to1.svg")
            open(dst, "w").write(svg_doc(W_, H_, body, art.DEFS))
    w = PdfWriter()
    for f in pages:
        for pg in PdfReader(f).pages:
            w.add_page(pg)
    dst = out("embroidery", "embroidery-all-sizes-1to1.pdf")
    with open(dst, "wb") as fh:
        w.write(fh)
    # logos alone
    k8s, h = D.k8s_svg(40, 40, D.K8S_W, "color")
    import wordmark as W
    wm = W.svg_group(0, 0, art.THREAD_HEX, realistic=False, thread="gold_poly")
    body = ('<rect width="100%%" height="100%%" fill="#fff"/>%s%s'
            '<g transform="translate(115,44) scale(%.4f)">%s</g>%s%s' % (
                text(6, 8, "Логотипы М 1:1", 3.6, weight="bold"), k8s,
                D.WORDMARK_W / W.WIDTH_MM, wm,
                text(6, 82, "Kubernetes: %.0f × %.1f мм, официальный вектор (github.com/cncf/artwork, projects/kubernetes/icon/color)" % (D.K8S_W, h), 2.6),
                text(6, 87, "tatarnetes: Lato Bold, строчные, ширина букв %.0f мм — те же буквы, что на худи, масштаб %.3f" % (D.WORDMARK_W, D.WORDMARK_W / W.WIDTH_MM), 2.6)))
    p = out("embroidery", "embroidery-logos-1to1.svg")
    open(p, "w").write(svg_doc(200, 92, body))
    to_pdf(p, p[:-4] + ".pdf")


# ------------------------------------------------------------------ cutting tiles
def tiles(body_svg, sw, sh, page, name):
    pw, ph = page
    margin = 12.0
    cw, ch = pw - 2 * margin, ph - 2 * margin
    overlap = 10.0
    nx = max(1, math.ceil((sw - overlap) / (cw - overlap)))
    ny = max(1, math.ceil((sh - overlap) / (ch - overlap)))
    tmp = os.path.join(ROOT, "build", "tiles"); os.makedirs(tmp, exist_ok=True)
    pdfs = []
    cover = ['<rect width="100%" height="100%" fill="#fff"/>',
             text(margin, margin + 6, "Тюбетейка: лекала М 1:1 — %s, %d × %d листов" % (name, nx, ny), 5, weight="bold"),
             text(margin, margin + 14, "Печатать БЕЗ масштабирования («Фактический размер» / 100 %).", 3.6),
             text(margin, margin + 20, "Проверить квадрат 50 × 50 мм линейкой. Листы склеить с нахлёстом %d мм по рамкам." % overlap, 3.6),
             scale_square(margin, margin + 30, 50.0), scale_square(margin + 70, margin + 30, 100.0)]
    ms = min((pw - 2 * margin) / sw, (ph - 170 - margin) / sh)
    mx, my = margin, margin + 150
    cover.append('<g transform="translate(%.1f,%.1f) scale(%.4f)">%s</g>' % (mx, my, ms, body_svg))
    for i in range(ny):
        for j in range(nx):
            x0, y0 = j * (cw - overlap), i * (ch - overlap)
            cover.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#0055cc" stroke-width="0.4"/>'
                         % (mx + x0 * ms, my + y0 * ms, cw * ms, ch * ms))
            cover.append(text(mx + (x0 + cw / 2) * ms, my + (y0 + ch / 2) * ms, "%s%d" % (chr(65 + i), j + 1), 4, "middle", "bold", "#0055cc"))
    p = os.path.join(tmp, "%s_000.svg" % name)
    open(p, "w").write(svg_doc(pw, ph, "".join(cover)))
    to_pdf(p, p[:-4] + ".pdf")
    pdfs.append(p[:-4] + ".pdf")
    for i in range(ny):
        for j in range(nx):
            x0, y0 = j * (cw - overlap), i * (ch - overlap)
            code = "%s%d" % (chr(65 + i), j + 1)
            body = ['<rect width="100%" height="100%" fill="#fff"/>',
                    '<clipPath id="c"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (margin, margin, cw, ch),
                    '<g clip-path="url(#c)"><g transform="translate(%.2f,%.2f)">%s</g></g>' % (margin - x0, margin - y0, body_svg),
                    '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#0055cc" stroke-width="0.3"/>' % (margin, margin, cw, ch),
                    '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#0055cc" stroke-width="0.15" stroke-dasharray="2 2"/>'
                    % (margin + overlap, margin + overlap, cw - 2 * overlap, ch - 2 * overlap),
                    text(margin, margin - 4, "Лист %s  (%d из %d)   М 1:1" % (code, i * nx + j + 1, nx * ny), 3.2, weight="bold"),
                    '<rect x="%.1f" y="%.1f" width="10" height="10" fill="none" stroke="#000" stroke-width="0.25"/>' % (pw - margin - 10, ph - margin + 1),
                    text(pw - margin - 12, ph - margin + 8, "10 мм", 2.6, "end")]
            p = os.path.join(tmp, "%s_%s.svg" % (name, code))
            open(p, "w").write(svg_doc(pw, ph, "".join(body)))
            to_pdf(p, p[:-4] + ".pdf")
            pdfs.append(p[:-4] + ".pdf")
    w = PdfWriter()
    for f in pdfs:
        for pg in PdfReader(f).pages:
            w.add_page(pg)
    dst = out("cutting", "cutting-templates-%s.pdf" % name.lower())
    with open(dst, "wb") as fh:
        w.write(fh)
    return dst, nx * ny


def main():
    body, W_, H_ = patterns_body()
    p = out("patterns", "patterns-all-sizes-1to1.svg")
    open(p, "w").write(svg_doc(W_, H_, '<rect width="100%" height="100%" fill="#fff"/>' + body))
    to_pdf(p, p[:-4] + ".pdf")
    embroidery_docs()
    r4 = tiles(body, W_, H_, (210.0, 297.0), "A4")
    r3 = tiles(body, W_, H_, (297.0, 420.0), "A3")
    print("patterns", W_, H_, r4, r3)


if __name__ == "__main__":
    main()
