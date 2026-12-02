"""Tiubeteika (Kazan kälapüş): sizes, materials, threads and the embroidery layout.

Units: millimetres. Band artwork: x along the band from the centre back seam
(x = 0 and x = L), centre front at x = L / 2; y from the crown seam (0) down to
the lower edge (H). Crown artwork: centred at (0, 0); +y points to the front.
"""
import math
import os
import re

from geom import path_d, sample

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SIZES = [540, 550, 560, 570, 580, 590, 600, 610, 620]   # head circumference, mm
BASE_SIZE = 570
EASE = 6.0             # finished inner circumference = head + ease
BAND_H = 60.0          # finished band height (all sizes)
SA = 10.0              # seam allowance on velvet and lining
SA_TOP_TURN = 15.0     # lower edge of velvet band: turned over the buckram edge
BUCKRAM_T = 1.0        # mm, stiffening thickness


def band_len(size):
    return size + EASE


def crown_r(size):
    return band_len(size) / (2 * math.pi)


# ------------------------------------------------------------------ materials
FABRICS = {
    "velvet": dict(name="Хлопковый бархат (ворс 1,5–2 мм)", comp="100% хлопок, ворс хлопок", gsm=300,
                   hex="#124a2c", ref="Pantone 19-6311 TCX Greener Pastures (ближайший)"),
    "lining": dict(name="Подкладочный сатин", comp="100% вискоза или 100% хлопок (сатин)", gsm=95,
                   hex="#c9a23a", ref="Pantone 15-0948 TCX Golden Spice (ближайший), допускается тёмно-зелёный в цвет бархата"),
    "buckram": dict(name="Шляпный бакрам (каркасная бортовка), клеевой с одной стороны", comp="хлопок, пропитка крахмалом/ПВА",
                    gsm=380, hex="#f3efe2", ref="натуральный белый"),
    "interfacing": dict(name="Клеевой дублерин тонкий (под вышивку и стёжку)", comp="100% ПЭ, нетканый", gsm=35,
                        hex="#ffffff", ref="белый"),
    "sweatband": dict(name="Репсовая лента (впитывающая), 25 мм", comp="хлопок/вискоза", gsm=0, hex="#0d3a22",
                      ref="тёмно-зелёный"),
    "cord": dict(name="Шнур кручёный металлизированный Ø 2,5 мм (кант)", comp="ПЭ + люрекс", gsm=0, hex="#d4a43a",
                 ref="золото"),
}

THREADS = {
    "gold_metal": ("Золото металлик (тамбур, контуры, ислими)", "#d4a43a", "Madeira Metallic 40 col. 6 (Gold 4)",
                   "Gunold Metallic 40 Gold (ближайший)"),
    "gold_satin": ("Золото металлик для глади (тюльпаны)", "#dcae45", "Madeira Metallic FS 20 col. 6 (Gold 4)",
                   "Gunold Metallic 30 Gold (ближайший)"),
    "gold_poly": ("Золото полиэстер (надпись, запасной вариант для глади)", "#d9a62e", "Madeira Polyneon 40 #1624",
                  "Gunold Poly 40 #61071 (ближайший)"),
    "k8s_blue": ("Синий Kubernetes", "#326ce5", "Madeira Polyneon 40, ближайший к #326CE5 (Pantone 2727 C) — подобрать по карте",
                 "Gunold Poly 40, ближайший к #326CE5 — подобрать по карте"),
    "white": ("Белый", "#ffffff", "Madeira Polyneon 40 #1801", "Gunold Poly 40 #61001"),
    "green_dark": ("Тёмно-зелёный (стёжка, нижняя нить)", "#0d3a22", "Madeira Polyneon 40 #1703",
                   "Gunold Poly 40 #61270 (ближайший)"),
}

# ------------------------------------------------------------------ Kubernetes logo (official)
K8S_SVG = os.path.join(ROOT, "assets", "k8s", "kubernetes-icon-color.svg")
K8S_SOURCE = "https://github.com/cncf/artwork/tree/main/projects/kubernetes/icon/color"
K8S_W = 62.0           # width of the heptagon on the crown, mm (all sizes)


def k8s_parts():
    """viewBox and paths of the official icon with fills resolved from its CSS classes."""
    s = open(K8S_SVG).read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', s).group(1).split()]
    fills = {"cls-1": "#ffffff", "cls-2": "#326ce5"}
    paths = [(m.group(1), fills[m.group(2)]) for m in re.finditer(r'<path d="([^"]+)"[^>]*class="(cls-\d)"', s)]
    return vb, paths


def k8s_svg(cx, cy, width, mode="color"):
    """Official icon placed with exact proportions. mode: color | gold | tech."""
    vb, paths = k8s_parts()
    h = width * vb[3] / vb[2]
    out = ['<svg x="%.3f" y="%.3f" width="%.3f" height="%.3f" viewBox="%s" overflow="visible">'
           % (cx - width / 2, cy - h / 2, width, h, " ".join("%g" % v for v in vb))]
    for d, f in paths:
        if mode == "gold":
            f = "#d9a62e" if f == "#ffffff" else "none"
        out.append('<path d="%s" fill="%s"/>' % (d, f))
    out.append("</svg>")
    return "".join(out), h


# ------------------------------------------------------------------ ornament primitives
TULIP = [(0, 0, "c"), (-2.3, -1.8), (-3.7, -5.4), (-4.3, -10.2, "c"), (-1.5, -6.6, "c"), (0, -11.8, "c"),
         (1.5, -6.6, "c"), (4.3, -10.2, "c"), (3.7, -5.4), (2.3, -1.8)]


def xform(pts, cx, cy, k, deg=0.0):
    a = math.radians(deg)
    out = []
    for q in pts:
        x, y = q[0] * k, q[1] * k
        out.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) + tuple(q[2:]))
    return out


def leaf(side):
    """Leaf of the tulip stem, side = -1 left, +1 right (unit: tulip height 11.8)."""
    s = side
    return [(0, 1.2, "c"), (3.2 * s, 0.6), (6.2 * s, -1.8), (7.4 * s, -4.6, "c"), (4.6 * s, -3.4), (1.6 * s, -1.4)]


def spiral(cx, cy, r0, turns, direction=1, start_deg=0.0, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        a = math.radians(start_deg) + direction * t * turns * 2 * math.pi
        r = r0 * (1 - 0.82 * t)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def tulip_motif(cx, base_y, height, deg=0.0):
    """A lälä: tulip head (satin), stem and two leaves (chain outline). Returns list of elements."""
    k = height / 20.0
    head = xform(TULIP, 0, -8.2, 1.0)
    els = []
    head_pts = xform(head, cx, base_y, k, deg)
    els.append(dict(kind="satin_fill", thread="gold_satin", pts=head_pts, closed=True))
    els.append(dict(kind="chain", thread="gold_metal", pts=head_pts, closed=True))
    stem = xform([(0, 0), (0.3, -4.2), (0, -8.2)], cx, base_y, k, deg)
    els.append(dict(kind="chain", thread="gold_metal", pts=stem, closed=False))
    for s in (-1, 1):
        lf = xform(leaf(s), cx, base_y - 1.5 * k, k, deg)
        els.append(dict(kind="chain", thread="gold_metal", pts=lf, closed=True))
    # centre vein of the tulip head
    vein = xform([(0, -9.0), (0, -17.0)], cx, base_y, k, deg)
    els.append(dict(kind="run", thread="gold_metal", pts=vein, closed=False))
    return els


def scroll_s(x0, y0, x1, y1, amp, curl):
    """Islimi S-scroll from (x0,y0) to (x1,y1) ending in two curls."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    main = [(x0, y0), (x0 + dx * 0.25 + nx * amp, y0 + dy * 0.25 + ny * amp), (mx, my),
            (x0 + dx * 0.75 - nx * amp, y0 + dy * 0.75 - ny * amp), (x1, y1)]
    ang0 = math.degrees(math.atan2(ny, nx))
    c0 = spiral(x0 + nx * curl, y0 + ny * curl, curl, 0.85, 1, ang0 + 180)
    c1 = spiral(x1 - nx * curl, y1 - ny * curl, curl, 0.85, 1, ang0)
    # a small leaf at the middle of the S
    lf = xform([(0, 0, "c"), (1.6, -1.2), (3.6, -1.0, "c"), (1.8, 0.4)], mx, my, max(0.8, amp / 3.0),
               math.degrees(math.atan2(ny, nx)) + 40)
    return [dict(kind="chain", thread="gold_metal", pts=main, closed=False),
            dict(kind="satin_fill", thread="gold_satin", pts=lf, closed=True),
            dict(kind="chain", thread="gold_metal", pts=c0, closed=False, raw=True),
            dict(kind="chain", thread="gold_metal", pts=c1, closed=False, raw=True)]


# ------------------------------------------------------------------ band layout
WORDMARK_W = 72.0      # letters, mm (canonical lettering scaled from 64 mm)
FRONT_PANEL = 104.0    # width of the front cartouche around the wordmark


def band_elements(size):
    L = band_len(size)
    H = BAND_H
    cf = L / 2
    els = []
    # borders: double chain lines top and bottom, with a row of small tulip buds between
    for y in (4.0, 7.2, H - 7.2, H - 4.0):
        els.append(dict(kind="chain", thread="gold_metal", pts=[(1.5, y), (L - 1.5, y)], closed=False, raw=True))
    # front cartouche: arch frame with scrolls
    hw = FRONT_PANEL / 2
    frame = [(cf - hw, H - 12), (cf - hw, 20), (cf - hw + 12, 12.5), (cf, 11.0, "c"), (cf + hw - 12, 12.5),
             (cf + hw, 20), (cf + hw, H - 12)]
    els.append(dict(kind="chain", thread="gold_metal", pts=frame, closed=False))
    els.append(dict(kind="chain", thread="gold_metal", pts=[(cf - hw, H - 12), (cf + hw, H - 12)], closed=False, raw=True))
    els.append(dict(kind="wordmark", thread="gold_poly", cx=cf + 4.0, baseline=37.0, width=WORDMARK_W))
    # small tulip on the arch top
    els += tulip_motif(cf, 21.5, 9.0)
    # modules from the panel to the back seam, both sides
    span = L / 2 - hw - 3.0
    n = max(2, round(span / 48.0))
    w = span / n
    for side in (-1, 1):
        for i in range(n):
            c = cf + side * (hw + 3.0 + w * (i + 0.5))
            els += tulip_motif(c, H - 13.5, 30.0)
            # islimi between modules (and next to the panel)
            if i > 0:
                xb = cf + side * (hw + 3.0 + w * i)
                els += scroll_s(xb - 6.0, 22.0, xb + 6.0, 40.0, 4.0, 4.6)
    # back seam ornament ends: a scroll on each side of CB
    return els, n


# ------------------------------------------------------------------ crown layout
def crown_elements(size):
    R = crown_r(size)
    els = []
    for r in (R - 4.0, R - 7.2, 40.0, 43.0):
        circle = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(0, 360, 6)]
        els.append(dict(kind="chain", thread="gold_metal", pts=circle, closed=True))
    th = min(26.0, R - 12.0 - 48.0)
    for i in range(8):
        a = 90 + i * 45  # first tulip points to the front (+y)
        bx, by = 48.0 * math.cos(math.radians(a)), 48.0 * math.sin(math.radians(a))
        els += tulip_motif(bx, by, th, deg=a + 90)
        # islimi arc between tulips
        a2 = math.radians(a + 22.5)
        rr = 48.0 + th * 0.62
        p0 = (rr * math.cos(a2 - 0.16), rr * math.sin(a2 - 0.16))
        p1 = (rr * math.cos(a2 + 0.16), rr * math.sin(a2 + 0.16))
        els += scroll_s(p0[0], p0[1], p1[0], p1[1], 2.4, 3.4)
    els.append(dict(kind="k8s", cx=0.0, cy=0.0, width=K8S_W))
    return els


# quilting (optional variant B): vertical lines on the band lining + interlining
QUILT_STEP = 5.0
