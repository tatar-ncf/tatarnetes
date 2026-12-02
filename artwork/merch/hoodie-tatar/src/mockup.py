"""Garment mockups: hoodie in 6 colourways, crewneck knit variant, close-ups."""
import subprocess
import sys

import design as D
import render as R
import wordmark as W

THREADS_HEX = {k: v[1] for k, v in D.THREADS.items()}

# ------------------------------------------------------------------ placement (size M, mm)
# HPS = high point shoulder, y measured down from the HPS line, x from centre front.
FIG_TOP_FROM_HPS_M = 120.0          # top of the cap (artwork top) below HPS, size M
import specs as _S
_FB = _S.figure_bounds()
ART_TOP = _FB["cap_top"]                       # artwork y of the highest point (cap after tilt)
ART_AXIS_X = 80.0 * D.ART_SCALE                    # body axis of the figure -> centre front
ART_BOTTOM = _FB["sole"]                   # lowest point (boot sole)
WORDMARK_GAP = 20.0                  # boot sole -> wordmark baseline... letters sit below sole by this + x-height


def fig_transform():
    return "translate(%.2f,%.2f)" % (-ART_AXIS_X, FIG_TOP_FROM_HPS_M - ART_TOP)


def wordmark_baseline():
    m = W.metrics()
    return FIG_TOP_FROM_HPS_M - ART_TOP + ART_BOTTOM + WORDMARK_GAP + m["t_height"] * 0 + 0.0


# ------------------------------------------------------------------ garment shapes (mm, size M)
HOOD_OUT = "M-95,0 C-140,-40 -152,-130 -128,-190 C-104,-236 -50,-250 0,-250 C50,-250 104,-236 128,-190 C152,-130 140,-40 95,0 Z"
HOOD_IN = ("M-80,6 C-108,-45 -112,-125 -90,-172 C-68,-206 -32,-214 0,-214 C32,-214 68,-206 90,-172 "
           "C112,-125 108,-45 80,6 C58,40 25,78 0,96 C-25,78 -58,40 -80,6 Z")
HOOD_EDGE_L = "M-80,6 C-108,-45 -112,-125 -90,-172 C-68,-206 -32,-214 0,-214"
HOOD_EDGE_R = "M80,6 C108,-45 112,-125 90,-172 C68,-206 32,-214 0,-214"
BODY = ("M-95,0 C-60,22 -30,30 0,98 C30,30 60,22 95,0 L262,38 C272,120 280,200 284,252 "
        "L286,632 L-286,632 L-284,252 C-280,200 -272,120 -262,38 Z")
SLEEVE_R = "M262,38 C300,70 322,140 338,240 L372,602 L330,606 L300,330 C292,300 288,276 284,252 C280,200 272,120 262,38 Z"
CUFF_R = "M330,606 L372,602 L374,676 L334,680 Z"
HEM = "M-286,632 L286,632 L280,706 L-280,706 Z"
POCKET = "M-150,485 L150,485 C160,510 176,535 188,565 L188,632 L-188,632 L-188,565 C-176,535 -160,510 -150,485 Z"


def mirror(d):
    import re
    return re.sub(r"(-?\d+\.?\d*),(-?\d+\.?\d*)", lambda m: "%s,%s" % (_neg(m.group(1)), m.group(2)), d)


def _neg(v):
    f = -float(v)
    return ("%g" % f)


def fleece_filter(cw, fid="fleece"):
    heather = cw["key"] == "heather"
    return (
        '<filter id="%s" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
        '<feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="3" seed="9" result="n"/>'
        '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  %s" result="dk"/>'
        '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  %s" result="lt"/>'
        '<feComposite in="dk" in2="SourceAlpha" operator="in" result="dk2"/>'
        '<feComposite in="lt" in2="SourceAlpha" operator="in" result="lt2"/>'
        '<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="dk2"/><feMergeNode in="lt2"/></feMerge></filter>'
        % (fid, "2.6" if heather else "2.4", "-1.5 0 0 0 0.75" if heather else "-1.2 0 0 0 0.6",
           "1.4 0 0 0 -0.7" if heather else "0.9 0 0 0 -0.45"))


def rib_pattern(cw, pid="rib"):
    return ('<pattern id="%s" patternUnits="userSpaceOnUse" width="3.2" height="10">'
            '<rect width="3.2" height="10" fill="%s"/><rect x="2.2" width="1" height="10" fill="#000" opacity="0.28"/>'
            '<rect x="0.4" width="0.7" height="10" fill="#fff" opacity="0.07"/></pattern>' % (pid, cw["hex"]))


def knit_pattern(cw, pid="knit"):
    """Jersey knit face: columns of V-stitches, ~7 gauge (3.6 mm wide, 3 mm high)."""
    c = R.shade(cw["hex"], 0.7)
    l = R.shade(cw["hex"], 1.18) if R.lum(cw["hex"]) < 0.5 else R.shade(cw["hex"], 1.06)
    return ('<pattern id="%s" patternUnits="userSpaceOnUse" width="3.6" height="3.0">'
            '<rect width="3.6" height="3.0" fill="%s"/>'
            '<ellipse cx="0.95" cy="1.5" rx="0.75" ry="1.45" transform="rotate(-24 0.95 1.5)" fill="%s"/>'
            '<ellipse cx="2.65" cy="1.5" rx="0.75" ry="1.45" transform="rotate(24 2.65 1.5)" fill="%s"/>'
            '<path d="M0,0 H3.6" stroke="%s" stroke-width="0.25"/></pattern>' % (pid, c, l, l, c))


def knit_overlay_pattern(pid="knitov"):
    """Transparent V-stitch relief laid over the intarsia figure."""
    return ('<pattern id="%s" patternUnits="userSpaceOnUse" width="3.6" height="3.0">'
            '<ellipse cx="0.95" cy="1.5" rx="0.75" ry="1.45" transform="rotate(-24 0.95 1.5)" fill="#fff" opacity="0.16"/>'
            '<ellipse cx="2.65" cy="1.5" rx="0.75" ry="1.45" transform="rotate(24 2.65 1.5)" fill="#fff" opacity="0.16"/>'
            '<path d="M0,0 H3.6 M1.8,0 V3" stroke="#000" stroke-width="0.35" opacity="0.32"/></pattern>' % pid)


SHADING = (
    '<linearGradient id="sideShade" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#000" stop-opacity="0.32"/><stop offset="0.18" stop-color="#000" stop-opacity="0.05"/>'
    '<stop offset="0.5" stop-color="#fff" stop-opacity="0.06"/><stop offset="0.82" stop-color="#000" stop-opacity="0.05"/>'
    '<stop offset="1" stop-color="#000" stop-opacity="0.34"/></linearGradient>'
    '<linearGradient id="vShade" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#fff" stop-opacity="0.05"/><stop offset="1" stop-color="#000" stop-opacity="0.18"/></linearGradient>'
    '<linearGradient id="sleeveShade" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#000" stop-opacity="0.30"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.05"/>'
    '<stop offset="1" stop-color="#000" stop-opacity="0.30"/></linearGradient>'
    '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>'
    '<filter id="garmentShadow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur in="SourceAlpha" stdDeviation="9"/>'
    '<feOffset dx="4" dy="10"/><feComponentTransfer><feFuncA type="linear" slope="0.35"/></feComponentTransfer>'
    '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
)


def seam(d, cw, w=1.0):
    dark = R.shade(cw["hex"], 0.6) if R.lum(cw["hex"]) > 0.05 else R.shade(cw["hex"], 1.6)
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-dasharray="3 1.6" opacity="0.8"/>'
            % (d, dark, w))


def hoodie_svg(cw, px_per_mm=3.0, view=(-430, -200, 860, 930), knit=False, show_label=True, swing=(7.0, -4.0)):
    vx, vy, vw, vh = view
    defs = [R.texture_defs(), SHADING, fleece_filter(cw), rib_pattern(cw)]
    fdefs, fbody = R.figure_svg(cw, realistic=True, prefix="m", swing=swing)
    defs.append(fdefs)
    if knit:
        defs.append(knit_pattern(cw))
        defs.append(knit_overlay_pattern())
    g = []
    col = cw["hex"]
    fill = "url(#knit)" if knit else col
    inner = R.shade(col, 0.72) if R.lum(col) > 0.05 else R.shade(col, 1.10)
    if not knit:
        g.append('<g filter="url(#garmentShadow)">')
        g.append('<path d="%s" fill="%s" filter="url(#fleece)"/>' % (HOOD_OUT, col))
        g.append('<path d="%s" fill="%s" filter="url(#fleece)"/>' % (HOOD_IN, inner))
        g.append('<path d="%s" fill="url(#vShade)" opacity="0.6"/>' % HOOD_IN)
        g.append('</g>')
    g.append('<g filter="url(#garmentShadow)">')
    for sl, cf in ((SLEEVE_R, CUFF_R), (mirror(SLEEVE_R), mirror(CUFF_R))):
        g.append('<path d="%s" fill="%s" %s/>' % (sl, fill, "" if knit else 'filter="url(#fleece)"'))
        g.append('<path d="%s" fill="url(#sleeveShade)"/>' % sl)
        g.append('<path d="%s" fill="url(#rib)"/>' % cf)
        g.append('<path d="%s" fill="url(#sleeveShade)" opacity="0.6"/>' % cf)
    if knit:
        body = ("M-95,0 C-60,10 -30,14 0,16 C30,14 60,10 95,0 L262,38 C272,120 280,200 284,252 "
                "L286,632 L-286,632 L-284,252 C-280,200 -272,120 -262,38 Z")
    else:
        body = BODY
    g.append('<path d="%s" fill="%s" %s/>' % (body, fill, "" if knit else 'filter="url(#fleece)"'))
    g.append('<path d="%s" fill="url(#sideShade)"/>' % body)
    g.append('<path d="%s" fill="url(#vShade)"/>' % body)
    g.append('<path d="%s" fill="url(#rib)"/>' % HEM)
    g.append('<path d="%s" fill="url(#vShade)"/>' % HEM)
    g.append('</g>')
    # soft folds
    for d in ("M-250,300 C-230,380 -238,470 -250,560", "M240,320 C222,400 230,480 246,570",
              "M-120,560 C-60,575 40,572 120,560", "M-200,120 C-180,160 -175,200 -190,240"):
        g.append('<path d="%s" fill="none" stroke="#000" stroke-opacity="0.18" stroke-width="10" filter="url(#soft)"/>' % d)
    # seams
    g.append(seam("M95,0 L262,38", cw) + seam("M-95,0 L-262,38", cw))
    g.append(seam("M262,38 C272,120 280,200 284,252", cw) + seam("M-262,38 C-272,120 -280,200 -284,252", cw))
    if knit:
        neck = "M-95,0 C-60,10 -30,14 0,16 C30,14 60,10 95,0 C70,-12 30,-16 0,-16 C-30,-16 -70,-12 -95,0 Z"
        collar = ("M-112,4 C-70,24 -30,30 0,32 C30,30 70,24 112,4 L95,0 C60,10 30,14 0,16 C-30,14 -60,10 -95,0 Z")
        g.append('<path d="M-95,0 C-70,-14 -30,-22 0,-22 C30,-22 70,-14 95,0 C60,10 30,14 0,16 C-30,14 -60,10 -95,0 Z" fill="%s"/>'
                 % R.shade(col, 0.55))
        g.append('<path d="M-118,2 C-80,-22 -40,-34 0,-34 C40,-34 80,-22 118,2 C80,26 40,36 0,38 C-40,36 -80,26 -118,2 Z '
                 'M-95,0 C-60,10 -30,14 0,16 C30,14 60,10 95,0 C70,-12 30,-22 0,-22 C-30,-22 -70,-12 -95,0 Z" '
                 'fill="url(#rib)" fill-rule="evenodd"/>')
    else:
        # kangaroo pocket
        g.append('<path d="%s" fill="%s" filter="url(#fleece)"/>' % (POCKET, col))
        g.append('<path d="%s" fill="url(#vShade)" opacity="0.8"/>' % POCKET)
        g.append('<path d="M-150,485 C-160,510 -176,535 -188,565" fill="none" stroke="#000" stroke-opacity="0.45" stroke-width="3"/>')
        g.append('<path d="M150,485 C160,510 176,535 188,565" fill="none" stroke="#000" stroke-opacity="0.45" stroke-width="3"/>')
        g.append(seam("M-146,491 L146,491", cw) + seam("M-144,485 C-154,510 -170,535 -182,565", cw)
                 + seam("M144,485 C154,510 170,535 182,565", cw))
        # hood edge band (double needle) — no drawstrings
        g.append('<path d="%s" fill="none" stroke="%s" stroke-width="22" opacity="0.35"/>' % (HOOD_EDGE_L, R.shade(col, 1.15)))
        g.append('<path d="%s" fill="none" stroke="%s" stroke-width="22" opacity="0.35"/>' % (HOOD_EDGE_R, R.shade(col, 1.15)))
        g.append(seam(HOOD_EDGE_L, cw) + seam(HOOD_EDGE_R, cw))
        g.append('<path d="M-84,6 C-60,40 -25,80 0,98 C25,80 60,40 84,6" fill="none" stroke="#000" stroke-opacity="0.35" stroke-width="2.5"/>')
    g.append(seam("M-286,632 L286,632", cw, 1.2))
    # figure
    fig = '<g transform="%s">%s</g>' % (fig_transform(), fbody)
    g.append(fig)
    if knit:
        # intarsia: knit relief over flat figure pieces (3D parts re-drawn on top in figure_svg order is fine)
        g.append('<g transform="%s" opacity="0.9"><path d="%s" fill="url(#knitov)"/></g>'
                 % (fig_transform(), R.poly_d(R.silhouette())))
    # wordmark
    g.append(W.svg_group(0, wordmark_baseline(), THREADS_HEX, thread=cw["wordmark"]))
    if not knit:
        g.append(sleeve_wordmark())
    # woven label near hem (side seam, wearer's left = viewer's right)
    if show_label:
        g.append(hem_label(232, 650))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" '
           'viewBox="%g %g %g %g"><defs>%s</defs><rect x="%g" y="%g" width="%g" height="%g" fill="#f4f2ee"/>%s</svg>'
           % (vw * px_per_mm, vh * px_per_mm, vx, vy, vw, vh, "\n".join(defs), vx, vy, vw, vh, "\n".join(g)))
    return svg


def tamga(cx, cy, s, col):
    """TNCF tamga: cap over chip with echpochmak (simplified brand mark)."""
    return ('<g transform="translate(%.2f,%.2f) scale(%.3f)">'
            '<rect x="-5" y="-3" width="10" height="9" rx="1.2" fill="none" stroke="%s" stroke-width="1.1"/>'
            '<path d="M0,-1 L3,4 L-3,4 Z" fill="%s"/>'
            '<path d="M-4.6,-4.2 Q0,-10 4.6,-4.2 Q0,-5.8 -4.6,-4.2 Z" fill="%s"/>'
            '<path d="M-7,-1 h2 M-7,2 h2 M5,-1 h2 M5,2 h2" stroke="%s" stroke-width="0.8"/></g>'
            % (cx, cy, s, col, col, col, col))


# sleeve wordmark: wearer's left sleeve (viewer's right), along the forearm
CUFF_SEAM_MID = (351.0, 604.0)
SLEEVE_DIR = (-29.0, -289.0)


def sleeve_wordmark_pose():
    import math
    L = math.hypot(*SLEEVE_DIR)
    ux, uy = SLEEVE_DIR[0] / L, SLEEVE_DIR[1] / L
    d = W.SLEEVE_FROM_CUFF + W.sleeve_total_length() / 2
    cx, cy = CUFF_SEAM_MID[0] + ux * d, CUFF_SEAM_MID[1] + uy * d
    ang = math.degrees(math.atan2(uy, ux))
    return cx, cy, ang


def sleeve_wordmark():
    cx, cy, ang = sleeve_wordmark_pose()
    return '<g transform="translate(%.2f,%.2f) rotate(%.2f)">%s</g>' % (cx, cy, ang, W.sleeve_group(THREADS_HEX))


def hem_label(x, y):
    """Small woven label 30x16 mm sewn into the hem rib: green ground, gold TNCF tamga."""
    return ('<g filter="url(#stitchshadow)"><rect x="%.1f" y="%.1f" width="30" height="16" rx="1" fill="#0f5c34"/>'
            '<rect x="%.1f" y="%.1f" width="28" height="14" fill="none" stroke="#e3a81a" stroke-width="0.4"/>%s</g>'
            % (x - 15, y - 8, x - 14, y - 7, tamga(x, y + 0.5, 1.05, "#e3a81a")))


def render(svg, out_png, keep_svg=None):
    path = out_png[:-4] + ".svg" if keep_svg is None else keep_svg
    with open(path, "w") as f:
        f.write(svg)
    subprocess.run(["rsvg-convert", path, "-o", out_png], check=True)
    return path


def fig_to_garment(x, y):
    """artwork mm -> garment mm (CF/HPS origin)."""
    return x - ART_AXIS_X, y + FIG_TOP_FROM_HPS_M - ART_TOP


def build_all(out_dir="mockups", fast=False):
    import os
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs("build/svg", exist_ok=True)
    ppm = 1.2 if fast else 2.5
    made = []
    for cw in D.COLOURWAYS:
        png = "%s/hoodie-%s.png" % (out_dir, cw["key"])
        render(hoodie_svg(cw, px_per_mm=ppm), png, keep_svg="build/svg/hoodie-%s.svg" % cw["key"])
        made.append(png)
    if fast:
        return made
    # crewneck knit variant (milk)
    cw = D.CW_BY_KEY["cream"]
    render(hoodie_svg(cw, px_per_mm=ppm, knit=True, view=(-430, -80, 860, 810), show_label=True),
           "%s/crewneck-knit-cream.png" % out_dir, keep_svg="build/svg/crewneck.svg")
    # close-up: hanging kushak (black)
    kx, ky = fig_to_garment(*D.KNOT["pts"][0][:2])
    render(hoodie_svg(D.CW_BY_KEY["black"], px_per_mm=11, view=(kx - 62, ky - 30, 150, 195), swing=(11.0, -6.0)),
           "%s/closeup-kushak.png" % out_dir, keep_svg="build/svg/closeup-kushak.svg")
    # close-up: face, cap, piala (forest green: black velvet cap swap)
    hx, hy = fig_to_garment(82, 18)
    render(hoodie_svg(D.CW_BY_KEY["forest"], px_per_mm=10, view=(hx, hy, 105, 122)),
           "%s/closeup-face-cap.png" % out_dir, keep_svg="build/svg/closeup-face.svg")
    # close-up: sleeve wordmark (black + cream)
    for key in ("black", "cream"):
        render(hoodie_svg(D.CW_BY_KEY[key], px_per_mm=9, view=(268, 420, 140, 270)),
               "%s/closeup-sleeve-%s.png" % (out_dir, key), keep_svg="build/svg/closeup-sleeve-%s.svg" % key)
    # close-up: wordmark (heather + navy)
    wb = wordmark_baseline()
    for key in ("heather", "navy"):
        render(hoodie_svg(D.CW_BY_KEY[key], px_per_mm=16, view=(-55, wb - 42, 110, 54)),
               "%s/closeup-wordmark-%s.png" % (out_dir, key), keep_svg="build/svg/closeup-wm-%s.svg" % key)
    return made


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "all":
        build_all()
    elif len(sys.argv) > 1 and sys.argv[1] == "fast":
        build_all("build/fast", fast=True)
    else:
        key = sys.argv[1] if len(sys.argv) > 1 else "black"
        render(hoodie_svg(D.CW_BY_KEY[key], px_per_mm=2.0), "build/hoodie_%s.png" % key)
