"""Embroidered wordmark 'tatarnetes': Lato Bold outlines, lowercase, satin stitch.

One thread per colourway, two threads in the whole range: gold (Madeira Polyneon
1624) on black, forest, burgundy and navy fleece; dark green (Polyneon 1703) on
heather grey and milk fleece, where gold loses contrast.
"""
import os


def shade_dark(h):
    h = h.lstrip("#")
    return "#%02x%02x%02x" % tuple(int(int(h[i:i + 2], 16) * 0.7) for i in (0, 2, 4))

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

TEXT = "tatarnetes"
WIDTH_MM = 64.0          # overall width of letters (tulip mark excluded)
TRACKING = 0.06          # extra letter spacing, em
FONT = os.path.expanduser("~/Library/Fonts/Lato-Bold.ttf")
FILL_THREAD = "gold_poly"
GAP_BELOW_FIGURE = 22.0  # mm from the lowest point of the boots to the baseline... see placement()


def _glyphs():
    f = TTFont(FONT)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    return f, gs, cmap, upm


def metrics():
    f, gs, cmap, upm = _glyphs()
    x = 0.0
    for i, ch in enumerate(TEXT):
        g = cmap[ord(ch)]
        x += gs[g].width + (TRACKING * upm if i < len(TEXT) - 1 else 0)
    scale = WIDTH_MM / x
    xh = f["OS/2"].sxHeight * scale
    asc = 0
    for ch in "t":
        # height of 't' (tallest letter in the word)
        from fontTools.pens.boundsPen import BoundsPen
        bp = BoundsPen(gs)
        gs[cmap[ord(ch)]].draw(bp)
        asc = bp.bounds[3] * scale
    return dict(scale=scale, x_height=xh, t_height=asc, width=WIDTH_MM)


def path_d(x0=0.0, baseline=0.0):
    """SVG path (mm) with baseline at y=baseline, starting at x0."""
    f, gs, cmap, upm = _glyphs()
    m = metrics()
    s = m["scale"]
    pen = SVGPathPen(gs)
    x = 0.0
    for i, ch in enumerate(TEXT):
        g = cmap[ord(ch)]
        tp = TransformPen(pen, (s, 0, 0, -s, x0 + x * s, baseline))
        gs[g].draw(tp)
        x += gs[g].width + TRACKING * upm
    return pen.getCommands()


def tulip_d(cx, base, h):
    """Small lälä tulip mark (gold) placed before the word."""
    k = h / 11.6
    from geom import path_d as _pd
    pts = [(0, 0, "c"), (-2.3, -1.8), (-3.7, -5.4), (-4.3, -10.2, "c"), (-1.5, -6.6, "c"), (0, -11.8, "c"),
           (1.5, -6.6, "c"), (4.3, -10.2, "c"), (3.7, -5.4), (2.3, -1.8)]
    return _pd([(cx + q[0] * k, base + q[1] * k) + tuple(q[2:]) for q in pts])


def svg_group(x_centre, baseline, threads, realistic=True, with_tulip=True, thread=FILL_THREAD):
    """Wordmark centred on x_centre (letters only), baseline y. threads: dict key->hex."""
    m = metrics()
    x0 = x_centre - m["width"] / 2
    d = path_d(x0, baseline)
    gold = threads[thread]
    green = shade_dark(gold)
    out = []
    if with_tulip:
        td = tulip_d(x0 - 4.6, baseline, m["t_height"] * 0.95)
        out.append('<path d="%s" fill="%s" stroke="%s" stroke-width="0.18"/>' % (td, gold, green))
    out.append('<path d="%s" fill="%s" stroke="%s" stroke-width="0.18" stroke-linejoin="round"/>' % (d, gold, green))
    if realistic:
        # satin sheen: fine stitch direction lines, clipped to letters
        out.append('<clipPath id="wm_clip_%d"><path d="%s"/></clipPath>' % (int(baseline * 10), d))
        lines = " ".join("M%.2f,%.2f l2.4,-%.2f" % (x0 - 6 + i * 0.32, baseline + 1, m["t_height"] + 2)
                         for i in range(int((m["width"] + 12) / 0.32)))
        out.append('<path d="%s" stroke="#fff6d8" stroke-width="0.1" opacity="0.55" clip-path="url(#wm_clip_%d)"/>'
                   % (lines, int(baseline * 10)))
        return '<g filter="url(#stitchshadow)">%s</g>' % "".join(out)
    return "".join(out)


# ------------------------------------------------------------------ sleeve wordmark
# Second embroidery: white satin along the wearer's left forearm.
SLEEVE_THREAD = "white"
SLEEVE_LETTERS_W = 56.0       # letters only; with the tulip the mark is ~61 mm long
SLEEVE_FROM_CUFF = 40.0       # mm from the cuff rib seam to the start of the mark (tulip end)


def sleeve_total_length():
    k = SLEEVE_LETTERS_W / WIDTH_MM
    return (WIDTH_MM + 4.6 + 3.9) * k  # letters + tulip offset + tulip half-width


def sleeve_group(threads, realistic=True):
    """Mark centred at the origin, baseline along +x, reading left to right, letters' tops toward -y."""
    m = metrics()
    k = SLEEVE_LETTERS_W / WIDTH_MM
    # shift so the whole mark (tulip included) is centred
    shift = (4.6 + 3.9) / 2
    inner = svg_group(shift, m["x_height"] / 2, threads, realistic=realistic, thread=SLEEVE_THREAD)
    return '<g transform="scale(%.4f)">%s</g>' % (k, inner)
