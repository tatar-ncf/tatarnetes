"""Production artwork at 1:1 (mm): assembly, pieces, embroidery, wordmark, cutting tiles."""
import math
import os
import subprocess

from pypdf import PdfWriter, PdfReader

import design as D
import render as R
import specs as S
import wordmark as W
from geom import path_d, poly_d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = 'font-family="Lato, sans-serif"'
THREADS_HEX = {k: v[1] for k, v in D.THREADS.items()}


def out(*p):
    path = os.path.join(ROOT, *p)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def svg_doc(w, h, body, defs=""):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%.1fmm" height="%.1fmm" viewBox="0 0 %.1f %.1f">'
            '<defs>%s</defs>%s</svg>' % (w, h, w, h, defs, body))


def to_pdf(svg_path, pdf_path):
    subprocess.run(["rsvg-convert", "-f", "pdf", svg_path, "-o", pdf_path], check=True)


def text(x, y, s, size=3.0, anchor="start", weight="normal", fill="#222"):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return '<text x="%.2f" y="%.2f" font-size="%.2f" text-anchor="%s" font-weight="%s" fill="%s" %s>%s</text>' % (
        x, y, size, anchor, weight, fill, FONT, s)


def scale_square(x, y, size=50.0):
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#000" stroke-width="0.3"/>'
            '<path d="M%.1f,%.1f h%.1f M%.1f,%.1f v%.1f" stroke="#000" stroke-width="0.15"/>' % (
                x, y, size, size, x, y + size / 2, size, x + size / 2, y, size)
            + text(x + size / 2, y + size + 4, "контроль масштаба: %d × %d мм" % (size, size), 2.6, "middle"))


# ------------------------------------------------------------------ assembly
def assembly_svg():
    pcs = S.pieces()
    W_, H_ = 340.0, 375.0
    ox, oy = 10.0, 15.0
    b = ['<rect width="100%" height="100%" fill="#fff"/>',
         text(10, 9, "Худи «Татарин с кушаком» — сборка аппликации, М 1:1, размеры в мм", 4.2, weight="bold")]
    g = []
    for p in pcs:
        col = D.FABRICS[p["fabric"]]["hex"]
        g.append('<path d="%s" fill="%s" fill-opacity="0.55" stroke="none"/>' % (poly_d(p["fin"]), col))
    for p in pcs:
        g.append('<path d="%s" fill="none" stroke="#000" stroke-width="0.25"/>' % poly_d(p["fin"]))
    for p in pcs:
        if not p["leather"] and p["cut_from_roll"]:
            g.append('<path d="%s" fill="none" stroke="#d0021b" stroke-width="0.15" stroke-dasharray="1 0.8"/>' % poly_d(p["cut"]))
    # 3D elements
    for e in D.SASH_ENDS:
        ls, poly, _ = R.end_geometry(e)
        g.append('<path d="%s" fill="#c21f2c" fill-opacity="0.25" stroke="#0055cc" stroke-width="0.3" stroke-dasharray="2 1"/>' % poly_d(poly))
    g.append('<path d="%s" fill="#c21f2c" fill-opacity="0.35" stroke="#0055cc" stroke-width="0.3" stroke-dasharray="2 1"/>'
             % path_d(D.KNOT["pts"]))
    for (x, y) in D.BUTTONS:
        g.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#d4a43a" stroke="#0055cc" stroke-width="0.3"/>' % (x, y, D.BUTTON_D / 2))
    ax, ay = D.TASSEL["anchor"]
    g.append('<circle cx="%.2f" cy="%.2f" r="1.8" fill="#d4a43a" stroke="#0055cc" stroke-width="0.3"/>' % (ax, ay))
    # bartacks (closure tacks) at knot
    for (x1, y1, x2, y2) in bartacks():
        g.append('<path d="M%.2f,%.2f L%.2f,%.2f" stroke="#0055cc" stroke-width="1.2"/>' % (x1, y1, x2, y2))
    # labels
    for p in pcs:
        rp = p["visible"].representative_point() if not p["visible"].is_empty else p["fin"].representative_point()
        g.append('<circle cx="%.2f" cy="%.2f" r="2.4" fill="#fff" stroke="#000" stroke-width="0.2"/>' % (rp.x, rp.y))
        g.append(text(rp.x, rp.y + 1.05, str(p["n"]), 2.8, "middle", "bold"))
    labels3d = [("3D-1", D.KNOT["pts"][2]), ("3D-2", D.SASH_ENDS[0]["centre"][-1]), ("3D-3", D.SASH_ENDS[1]["centre"][-1]),
                ("3D-4", D.BUTTONS[0]), ("3D-5", D.TASSEL["anchor"])]
    for lab, (x, y, *_) in labels3d:
        g.append('<rect x="%.2f" y="%.2f" width="9" height="4.2" rx="1" fill="#0055cc"/>' % (x + 3, y - 3))
        g.append(text(x + 7.5, y + 0.1, lab, 2.6, "middle", "bold", "#fff"))
    # axis
    g.append('<path d="M%.1f,10 V%.1f" stroke="#0a8" stroke-width="0.2" stroke-dasharray="4 2"/>' % (80 * D.ART_SCALE, D.ART_H))
    g.append(text(80 * D.ART_SCALE + 1, 13, "ось фигуры = середина переда (CF)", 2.4, fill="#0a8"))
    b.append('<g transform="translate(%.1f,%.1f)">%s</g>' % (ox - 30, oy - 10, "".join(g)))
    # legend
    lx, ly = 215.0, 22.0
    b.append(text(lx, ly, "Порядок слоёв (снизу вверх) = порядок пришивания", 3.2, weight="bold"))
    for i, p in enumerate(pcs):
        b.append(text(lx, ly + 6 + i * 4.6, "%2d  %s" % (p["n"], p["ru"]), 2.8))
    y2 = ly + 6 + len(pcs) * 4.6 + 4
    b.append(text(lx, y2, "Объёмные элементы — пришиваются последними", 3.2, weight="bold"))
    for i, s in enumerate(["3D-1  Узел кушака (настрочной, объёмный)", "3D-2  Длинный свободный конец кушака",
                           "3D-3  Короткий свободный конец кушака", "3D-4  Пуговицы-монеты, 3 шт., Ø %.0f мм" % D.BUTTON_D,
                           "3D-5  Кисточка тюбетейки (опция)"]):
        b.append(text(lx, y2 + 6 + i * 4.6, s, 2.8))
    y3 = y2 + 6 + 5 * 4.6 + 4
    for i, (sty, s) in enumerate([("stroke=\"#000\" stroke-width=\"0.25\"", "чистовой контур (линия настила, tack-down)"),
                                  ("stroke=\"#d0021b\" stroke-width=\"0.3\" stroke-dasharray=\"1 0.8\"", "линия кроя ткани: +1,5 мм под сатиновую кромку"),
                                  ("stroke=\"#0055cc\" stroke-width=\"0.3\" stroke-dasharray=\"2 1\"", "объёмный элемент"),
                                  ("stroke=\"#0055cc\" stroke-width=\"1.2\"", "закрепка (bartack)")]):
        b.append('<path d="M%.1f,%.1f h10" %s/>' % (lx, y3 + i * 5, sty))
        b.append(text(lx + 13, y3 + i * 5 + 1, s, 2.6))
    b.append(text(lx, y3 + 24, "Кожа и замша кроятся по чистовому контуру (не осыпаются).", 2.6))
    b.append(scale_square(lx, H_ - 75, 50))
    return svg_doc(W_, H_, "".join(b))


def bartacks():
    """Bartacks (mm): through knot + both ends + band + garment."""
    k = D.KNOT["pts"]
    cx = sum(p[0] for p in k) / len(k)
    cy = sum(p[1] for p in k) / len(k)
    return [(cx - 5, cy + 6.5, cx + 5, cy + 6.5),   # across both ends where they leave the knot
            (cx - 4, cy - 6.5, cx + 4, cy - 6.5)]   # top of the knot


# ------------------------------------------------------------------ pieces sheet
def layout_pieces(page_w=400.0, gap=10.0):
    pcs = [p for p in S.pieces() if p["cut_from_roll"]]
    x, y, rowh = gap, 28.0, 0
    placed = []
    for p in pcs:
        w, h = p["turned"].bounds[2] - p["turned"].bounds[0], p["turned"].bounds[3] - p["turned"].bounds[1]
        if x + w + gap > page_w:
            x, y, rowh = gap, y + rowh + 16, 0
        placed.append((p, x - p["turned"].bounds[0], y - p["turned"].bounds[1]))
        x += max(w, 52.0) + gap + 4
        rowh = max(rowh, h)
    return placed, y + rowh + 30


def piece_group(p, dx, dy, show_turned=True):
    fab = D.FABRICS[p["fabric"]]
    g = ['<g transform="translate(%.2f,%.2f)">' % (dx, dy)]
    g.append('<path d="%s" fill="%s" fill-opacity="0.18"/>' % (poly_d(p["fin"]), fab["hex"]))
    if show_turned and not p["leather"]:
        g.append('<path d="%s" fill="none" stroke="#888" stroke-width="0.2" stroke-dasharray="0.4 0.8"/>' % poly_d(p["turned"]))
    g.append('<path d="%s" fill="none" stroke="#000" stroke-width="0.3"/>' % poly_d(p["fin"]))
    if not p["leather"]:
        g.append('<path d="%s" fill="none" stroke="#d0021b" stroke-width="0.35"/>' % poly_d(p["cut"]))
    minx, miny, maxx, maxy = p["fin"].bounds
    cx = (minx + maxx) / 2
    # grain line / nap arrow
    if not p["leather"] and (maxy - miny) > 9:
        L = min(24, (maxy - miny) * 0.55)
        cy = (miny + maxy) / 2
        g.append('<path d="M%.2f,%.2f V%.2f M%.2f,%.2f l-1.2,-2.4 M%.2f,%.2f l1.2,-2.4 M%.2f,%.2f l-1.2,2.4 M%.2f,%.2f l1.2,2.4" '
                 'stroke="#0a6" stroke-width="0.3" fill="none"/>' % (cx, cy - L / 2, cy + L / 2, cx, cy + L / 2, cx, cy + L / 2,
                                                                      cx, cy - L / 2, cx, cy - L / 2))
    g.append(text(minx, maxy + (8 if not p["leather"] else 4.5), "%d. %s" % (p["n"], p["ru"]), 2.5, weight="bold"))
    g.append(text(minx, maxy + (11 if not p["leather"] else 7.5), "%s; %d шт." % (fab["name"].split(" (")[0], 1), 2.1, fill="#444"))
    g.append("</g>")
    return "".join(g)


def pieces_svg():
    placed, H_ = layout_pieces()
    W_ = 400.0
    b = ['<rect width="100%" height="100%" fill="#fff"/>',
         text(10, 10, "Детали аппликации, М 1:1 (мм). Чёрный — чистовой контур; красный — линия кроя (+1,5 мм); "
                      "серый пунктир — припуск 5 мм для ручной аппликации с подгибом; зелёная стрелка — долевая нить.", 3.0),
         text(10, 15.5, "Бархат: ворс направлен вниз по фигуре. Кожа и замша — без припуска, крой по чистовому контуру. "
                        "Кушак, узел, пуговицы и кисточка — фурнитура, см. техзадание.", 3.0)]
    for p, dx, dy in placed:
        b.append(piece_group(p, dx, dy))
    b.append(scale_square(W_ - 65, H_ - 70, 50))
    return svg_doc(W_, H_ + 10, "".join(b)), W_, H_ + 10


# ------------------------------------------------------------------ embroidery
def embroidery_svg():
    """Machine-embroidery artwork: placement lines, satin covers per piece, all detail stitching."""
    W_, H_ = 270.0, 375.0
    defs = []
    g = []
    from shapely.ops import unary_union
    from geom import line_d
    polys = [S.polygon(q["pts"]) for q in D.PIECES]
    for i, p in enumerate(D.PIECES):
        d = path_d(p["pts"])
        g.append('<path d="%s" fill="none" stroke="#9a9a9a" stroke-width="0.15" stroke-dasharray="0.6 0.6"/>' % d)
        later = unary_union(polys[i + 1:]) if i + 1 < len(polys) else None
        fab = D.FABRICS[p["fabric"]]
        if p["fabric"] in S.LEATHER:
            inner = polys[i].buffer(-1.2).boundary
            vis = inner.difference(later) if later is not None else inner
            g.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.3"/>' % (line_d(vis), THREADS_HEX[p["border"]]))
        else:
            vis = polys[i].boundary.difference(later) if later is not None else polys[i].boundary
            w = 1.1 if fab["tex"] == "felt" else (0.9 if p["id"] == "sash" else 1.5)
            g.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-opacity="0.85"/>'
                     % (line_d(vis), THREADS_HEX[p["border"]], w))
    for e in D.EMB:
        if e["id"] == "mustache":
            g.append('<path d="%s" fill="none" stroke="#999" stroke-width="0.3" stroke-dasharray="0.8 0.6"/>' % path_d(e["pts"], False))
            continue
        g.append(R.stitch_svg(e, realistic=False))
    for (x1, y1, x2, y2) in bartacks():
        g.append('<path d="M%.2f,%.2f L%.2f,%.2f" stroke="#0055cc" stroke-width="1.2"/>' % (x1, y1, x2, y2))
    b = ['<rect width="100%" height="100%" fill="#fff"/>',
         text(8, 9, "Вышивка фигуры, М 1:1 (мм): серый пунктир — линии настила; сплошные цвета — нити (см. легенду)", 3.4, weight="bold"),
         '<g transform="translate(-30,0)">%s</g>' % "".join(g)]
    # thread legend
    used = sorted({e["thread"] for e in D.EMB} | {p["border"] for p in D.PIECES})
    lx, ly = 182.0, 24.0
    b.append(text(lx, ly, "Нити", 3.4, weight="bold"))
    for i, k in enumerate(used):
        name, hx, mad, gun = D.THREADS[k]
        y = ly + 6 + i * 9.5
        b.append('<rect x="%.1f" y="%.1f" width="6" height="6" fill="%s" stroke="#000" stroke-width="0.15"/>' % (lx, y - 4.5, hx))
        b.append(text(lx + 8, y - 1, "%s %s" % (name, hx), 2.4, weight="bold"))
        b.append(text(lx + 8, y + 2.2, mad, 2.1, fill="#444"))
    b.append(text(lx, ly + 10 + len(used) * 9.5, "Серый пунктир у рта — усы (опция).", 2.4))
    b.append(text(lx, ly + 14 + len(used) * 9.5, "Синие черты — закрепки кушака.", 2.4))
    b.append(scale_square(lx, H_ - 70, 50))
    return svg_doc(W_, H_, "".join(b), "".join(defs))


def wordmark_svg():
    W_, H_ = 120.0, 108.0
    m = W.metrics()
    b = ['<rect width="100%" height="100%" fill="#fff"/>',
         text(6, 8, "Вышивка «tatarnetes», М 1:1 — гладь (сатин), Lato Bold, строчные", 3.2, weight="bold"),
         W.svg_group(62, 30, THREADS_HEX, realistic=False, thread="gold_poly"),
         W.svg_group(62, 48, THREADS_HEX, realistic=False, thread="green_dark"),
         text(6, 58, "Ширина букв %.0f мм, высота «t» %.1f мм, x-высота %.1f мм; тюльпан-ләлә слева %.1f мм" % (
             m["width"], m["t_height"], m["x_height"], m["t_height"] * 0.95), 2.6),
         text(6, 62.5, "Верх: золото Madeira Polyneon 1624 (чёрный, зелёный, бордовый, синий трикотаж)", 2.6),
         text(6, 67, "Низ: тёмно-зелёный Madeira Polyneon 1703 (серый меланж, молочный)", 2.6),
         '<path d="M%.1f,22 V52" stroke="#0a8" stroke-width="0.2" stroke-dasharray="2 1"/>' % 62.0,
         text(63, 21, "CF", 2.2, fill="#0a8"),
         '<rect x="6" y="73" width="108" height="16" rx="1" fill="#2a2a2c"/>',
         '<g transform="translate(60,81)">%s</g>' % W.sleeve_group(THREADS_HEX, realistic=False),
         text(6, 95, "Рукав: белый Madeira Polyneon 1801, длина знака %.0f мм (буквы %.0f мм), высота «t» %.1f мм;" % (
             W.sleeve_total_length(), W.SLEEVE_LETTERS_W, m["t_height"] * W.SLEEVE_LETTERS_W / W.WIDTH_MM), 2.6),
         text(6, 99.5, "левый рукав (по носке), вдоль предплечья по средней линии лицевой стороны рукава,", 2.6),
         text(6, 104, "начало знака (тюльпан) в %.0f мм от шва манжеты, читается от манжеты к локтю." % W.SLEEVE_FROM_CUFF, 2.6)]
    return svg_doc(W_, H_, "".join(b))


# ------------------------------------------------------------------ cutting tiles
def tiles(sheet_svg_body, sw, sh, page, name):
    pw, ph = page
    margin = 12.0
    cw, ch = pw - 2 * margin, ph - 2 * margin
    overlap = 10.0
    nx = max(1, math.ceil((sw - overlap) / (cw - overlap)))
    ny = max(1, math.ceil((sh - overlap) / (ch - overlap)))
    pdfs = []
    tmp = out("build", "tiles")
    os.makedirs(tmp, exist_ok=True)
    # cover page: how to assemble
    cover = ['<rect width="100%" height="100%" fill="#fff"/>',
             text(margin, margin + 6, "Лекала аппликации, М 1:1 — %s, %d × %d листов" % (name, nx, ny), 5, weight="bold"),
             text(margin, margin + 14, "Печатать БЕЗ масштабирования («Фактический размер» / 100 %).", 3.6),
             text(margin, margin + 20, "Проверить квадрат 50 × 50 мм линейкой. Листы склеить по рамкам с нахлёстом %d мм," % overlap, 3.6),
             text(margin, margin + 26, "совместив крестики. Код листа: строка-столбец (A1 — левый верхний).", 3.6),
             scale_square(margin, margin + 36, 50.0), scale_square(margin + 70, margin + 36, 100.0)]
    # mini map
    mx, my, ms = margin, margin + 160, min((pw - 2 * margin) / sw, 80 / sh)
    cover.append('<g transform="translate(%.1f,%.1f) scale(%.4f)">%s</g>' % (mx, my, ms, sheet_svg_body))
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
                    '<g clip-path="url(#c)"><g transform="translate(%.2f,%.2f)">%s</g></g>' % (margin - x0, margin - y0, sheet_svg_body),
                    '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#0055cc" stroke-width="0.3"/>' % (margin, margin, cw, ch),
                    '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#0055cc" stroke-width="0.15" stroke-dasharray="2 2"/>'
                    % (margin + overlap, margin + overlap, cw - 2 * overlap, ch - 2 * overlap)]
            for (cx, cy) in ((margin, margin), (margin + cw, margin), (margin, margin + ch), (margin + cw, margin + ch)):
                body.append('<path d="M%.1f,%.1f h8 m-4,-4 v8" transform="translate(-4,0)" stroke="#000" stroke-width="0.2"/>' % (cx, cy))
            body.append(text(margin, margin - 4, "Лист %s  (%d из %d)   М 1:1" % (code, i * nx + j + 1, nx * ny), 3.2, weight="bold"))
            body.append('<rect x="%.1f" y="%.1f" width="10" height="10" fill="none" stroke="#000" stroke-width="0.25"/>'
                        % (pw - margin - 10, ph - margin + 1))
            body.append(text(pw - margin - 12, ph - margin + 8, "10 мм", 2.6, "end"))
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
    a = out("art", "figure-assembly-1to1.svg")
    open(a, "w").write(assembly_svg())
    to_pdf(a, a[:-4] + ".pdf")
    psvg, pw, ph = pieces_svg()
    p = out("art", "pieces-1to1.svg")
    open(p, "w").write(psvg)
    e = out("embroidery", "embroidery-figure-1to1.svg")
    open(e, "w").write(embroidery_svg())
    to_pdf(e, e[:-4] + ".pdf")
    wm = out("embroidery", "embroidery-wordmark-1to1.svg")
    open(wm, "w").write(wordmark_svg())
    to_pdf(wm, wm[:-4] + ".pdf")
    # cutting body = pieces sheet without the background rect / title
    _, _, _ = None, None, None
    placed, H_ = layout_pieces()
    body = "".join(piece_group(pp, dx, dy) for pp, dx, dy in placed)
    r4 = tiles(body, 400.0, H_, (210.0, 297.0), "A4")
    r3 = tiles(body, 400.0, H_, (297.0, 420.0), "A3")
    print("pieces sheet", pw, ph, "tiles", r4, r3)


if __name__ == "__main__":
    main()
