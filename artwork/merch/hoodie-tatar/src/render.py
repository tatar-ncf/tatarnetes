"""SVG rendering of the character: realistic (textured) and technical (flat)."""
import math
import random

from shapely.geometry import LineString, Point

import design as D
from geom import path_d, sample, polygon, poly_d, line_d, union


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(h, f):
    """f<1 darker, f>1 lighter (towards white)."""
    r, g, b = hexrgb(h)
    if f <= 1:
        r, g, b = r * f, g * f, b * f
    else:
        t = f - 1
        r, g, b = r + (1 - r) * t, g + (1 - g) * t, b + (1 - b) * t
    return "#%02x%02x%02x" % tuple(int(max(0, min(1, c)) * 255) for c in (r, g, b))


def lum(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hexrgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def thread_hex(k):
    return D.THREADS[k][1]


# --------------------------------------------------------------- textures
def _noise_filter(fid, freq, octaves, kd, kl, seed=2, relief=0.0, spec=0.0, freq2=None, kind="fractalNoise",
                  blur_alpha=0.7):
    """Texture filter that keeps the source colour and modulates it with noise.
    relief: diffuse lighting on blurred alpha (padded appliqué look);
    spec: specular highlight strength (leather / sateen / metal)."""
    f = ['<filter id="%s" x="-8%%" y="-8%%" width="116%%" height="116%%" color-interpolation-filters="sRGB">' % fid]
    f.append('<feTurbulence type="%s" baseFrequency="%s" numOctaves="%d" seed="%d" result="n1"/>'
             % (kind, freq, octaves, seed))
    if freq2:
        f.append('<feTurbulence type="%s" baseFrequency="%s" numOctaves="%d" seed="%d" result="n2"/>'
                 % (kind, freq2, octaves, seed + 7))
        f.append('<feComposite in="n1" in2="n2" operator="arithmetic" k2="0.5" k3="0.5" result="n"/>')
    else:
        f.append('<feColorMatrix in="n1" type="identity" result="n"/>')
    f.append('<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  %.3f 0 0 0 %.3f" result="dk"/>'
             % (-kd, 0.5 * kd))
    f.append('<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  %.3f 0 0 0 %.3f" result="lt"/>'
             % (kl, -0.5 * kl))
    f.append('<feComposite in="dk" in2="SourceAlpha" operator="in" result="dk2"/>')
    f.append('<feComposite in="lt" in2="SourceAlpha" operator="in" result="lt2"/>')
    f.append('<feMerge result="tex"><feMergeNode in="SourceGraphic"/><feMergeNode in="dk2"/><feMergeNode in="lt2"/></feMerge>')
    last = "tex"
    if relief:
        f.append('<feGaussianBlur in="SourceAlpha" stdDeviation="%.2f" result="ba"/>' % blur_alpha)
        f.append('<feDiffuseLighting in="ba" surfaceScale="%.2f" diffuseConstant="1" lighting-color="#ffffff" result="dl">'
                 '<feDistantLight azimuth="235" elevation="48"/></feDiffuseLighting>' % relief)
        f.append('<feComposite in="dl" in2="SourceAlpha" operator="in" result="dl2"/>')
        f.append('<feBlend in="%s" in2="dl2" mode="multiply" result="rl"/>' % last)
        # multiply darkens overall; brighten back a bit
        f.append('<feComponentTransfer in="rl" result="rl2"><feFuncR type="linear" slope="1.28"/>'
                 '<feFuncG type="linear" slope="1.28"/><feFuncB type="linear" slope="1.28"/></feComponentTransfer>')
        last = "rl2"
    if spec:
        f.append('<feGaussianBlur in="SourceAlpha" stdDeviation="%.2f" result="bs"/>' % (blur_alpha * 1.4))
        f.append('<feSpecularLighting in="bs" surfaceScale="3" specularConstant="%.2f" specularExponent="18" '
                 'lighting-color="#ffffff" result="sp"><feDistantLight azimuth="235" elevation="40"/></feSpecularLighting>' % spec)
        f.append('<feComposite in="sp" in2="SourceAlpha" operator="in" result="sp2"/>')
        f.append('<feComposite in="%s" in2="sp2" operator="arithmetic" k2="1" k3="0.55" result="spec"/>' % last)
        last = "spec"
    f.append('<feComposite in="%s" in2="SourceAlpha" operator="in"/>' % last)
    f.append("</filter>")
    return "\n".join(f)


def texture_defs(scale_hint=1.0):
    """Texture filters. Frequencies are per mm (figure user space)."""
    s = scale_hint
    out = [
        _noise_filter("t_velvet", "%.2f" % (4.5 * s), 2, 1.3, 0.9, seed=5, relief=2.6, blur_alpha=1.1),
        _noise_filter("t_linen", "%.2f %.2f" % (2.4 * s, 0.14 * s), 2, 1.5, 1.1, seed=11,
                      freq2="%.2f %.2f" % (0.14 * s, 2.4 * s), relief=1.6),
        _noise_filter("t_wool", "%.2f" % (3.4 * s), 3, 1.7, 1.0, seed=21, relief=2.2, blur_alpha=0.9),
        _noise_filter("t_twill", "%.2f" % (3.0 * s), 2, 1.2, 0.6, seed=31, relief=1.6),
        _noise_filter("t_felt", "%.2f" % (4.5 * s), 2, 0.5, 0.3, seed=41, relief=2.2, blur_alpha=0.9),
        _noise_filter("t_leather", "%.2f" % (0.6 * s), 2, 0.7, 0.5, seed=51, relief=2.4, spec=0.75, blur_alpha=0.8),
        _noise_filter("t_leather_metal", "%.2f" % (0.7 * s), 3, 1.4, 2.0, seed=57, relief=2.0, spec=1.5, blur_alpha=0.6),
        _noise_filter("t_sateen", "%.2f %.2f" % (0.3 * s, 2.0 * s), 2, 0.9, 1.0, seed=61, relief=2.0, spec=0.9),
        _noise_filter("t_suede", "%.2f" % (3.6 * s), 3, 1.4, 0.9, seed=71, relief=2.8, blur_alpha=1.2),
        _noise_filter("t_sash", "%.2f %.2f" % (2.4 * s, 0.3 * s), 2, 1.8, 1.2, seed=81, relief=1.2),
        # appliqué lift shadow
        '<filter id="lift" x="-10%" y="-10%" width="125%" height="125%" color-interpolation-filters="sRGB">'
        '<feGaussianBlur in="SourceAlpha" stdDeviation="0.55"/><feOffset dx="0.35" dy="0.6" result="o"/>'
        '<feFlood flood-color="#000" flood-opacity="0.45"/><feComposite in2="o" operator="in" result="s"/>'
        '<feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        # strong shadow for free-hanging 3D parts
        '<filter id="hang" x="-40%" y="-20%" width="200%" height="150%" color-interpolation-filters="sRGB">'
        '<feGaussianBlur in="SourceAlpha" stdDeviation="1.6"/><feOffset dx="2.2" dy="3.0" result="o"/>'
        '<feFlood flood-color="#000" flood-opacity="0.55"/><feComposite in2="o" operator="in" result="s"/>'
        '<feGaussianBlur in="SourceAlpha" stdDeviation="0.4"/><feOffset dx="0.4" dy="0.7" result="o2"/>'
        '<feFlood flood-color="#000" flood-opacity="0.5"/><feComposite in2="o2" operator="in" result="s2"/>'
        '<feMerge><feMergeNode in="s"/><feMergeNode in="s2"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<filter id="stitchshadow" x="-10%" y="-10%" width="120%" height="120%">'
        '<feGaussianBlur in="SourceAlpha" stdDeviation="0.18"/><feOffset dx="0.12" dy="0.2" result="o"/>'
        '<feFlood flood-color="#000" flood-opacity="0.5"/><feComposite in2="o" operator="in" result="s"/>'
        '<feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<radialGradient id="coin" cx="0.38" cy="0.32" r="0.75">'
        '<stop offset="0" stop-color="#fff6d0"/><stop offset="0.35" stop-color="#e0b84a"/>'
        '<stop offset="0.75" stop-color="#a87a1c"/><stop offset="1" stop-color="#6b4a0c"/></radialGradient>',
        '<linearGradient id="velvetSheen" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0.28"/><stop offset="0.45" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset="0.8" stop-color="#000" stop-opacity="0.25"/></linearGradient>',
    ]
    return "\n".join(out)


def twill_pattern(pid, base, stripe):
    """Yarn-dyed pinstripe twill: diagonal wale + milk pinstripe every 4 mm."""
    return ('<pattern id="%s" patternUnits="userSpaceOnUse" width="4" height="4">'
            '<rect width="4" height="4" fill="%s"/>'
            '<path d="M-1,1 L1,-1 M-1,3 L3,-1 M-1,5 L5,-1 M1,5 L5,1 M3,5 L5,3" stroke="%s" stroke-width="0.35" opacity="0.6"/>'
            '<rect x="1.8" y="0" width="0.4" height="4" fill="%s" opacity="0.55"/></pattern>'
            % (pid, base, shade(base, 0.72), stripe))


def fabric_fill(fk, defs, prefix):
    fab = D.FABRICS[fk]
    tex = fab["tex"]
    if tex == "twill":
        pid = "%s_tw_%s" % (prefix, fk)
        defs.append(twill_pattern(pid, fab["hex"], "#e9e1cc"))
        return "url(#%s)" % pid
    return fab["hex"]


TEX_FILTER = {"velvet": "t_velvet", "linen": "t_linen", "wool": "t_wool", "twill": "t_twill", "felt": "t_felt",
              "leather": "t_leather", "leather_metal": "t_leather_metal", "sateen": "t_sateen", "suede": "t_suede",
              "sash": "t_sash"}


# --------------------------------------------------------------- stitches
def _resample(pts, closed, step):
    poly = sample(pts, closed, 16)
    if closed:
        poly = poly + [poly[0]]
    ls = LineString(poly)
    n = max(2, int(ls.length / step))
    return [ls.interpolate(i * ls.length / n) for i in range(n + 1)], ls


def stitch_svg(e, realistic=True):
    col = thread_hex(e["thread"])
    t = e["type"]
    pts = e["pts"]
    closed = e["closed"]
    d = path_d(pts, closed)
    out = []
    if t == "satin":
        w = e["w"]
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" stroke-linejoin="round"/>'
                   % (d, shade(col, 0.8), w))
        if realistic:
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-dasharray="0.22 0.16" opacity="0.75"/>'
                       % (d, shade(col, 1.35), w * 0.9))
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" opacity="0.5"/>'
                       % (d, shade(col, 1.5), w * 0.25))
    elif t in ("run", "triple"):
        w = 0.42 if t == "run" else 0.65
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" %s/>'
                   % (d, col, w, 'stroke-dasharray="1.6 0.45"' if realistic else ""))
    elif t == "chain":
        w = e["w"]
        if realistic:
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" stroke-dasharray="0.55 0.45"/>'
                       % (d, shade(col, 0.7), w))
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linecap="round" stroke-dasharray="0.4 0.6"/>'
                       % (d, shade(col, 1.45), w * 0.5))
        else:
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f"/>' % (d, col, w))
    elif t == "fill":
        op = 0.55 if e["thread"] == "blush" else 1.0
        out.append('<path d="%s" fill="%s" fill-opacity="%.2f"/>' % (d, col, op))
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" opacity="0.6"/>'
                   % (d, shade(col, 0.7), 0.15 if realistic else 0.12))
    elif t == "cross":
        w = e["w"]
        ps, _ = _resample(pts, False, w * 1.05)
        h = w * 0.42
        segs = []
        for p in ps:
            segs.append("M%.2f,%.2f L%.2f,%.2f M%.2f,%.2f L%.2f,%.2f" % (p.x - h, p.y - h, p.x + h, p.y + h,
                                                                       p.x - h, p.y + h, p.x + h, p.y - h))
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.38" stroke-linecap="round"/>'
                   % (" ".join(segs), col))
    elif t == "zigzag":
        w = e["w"]
        ps, ls = _resample(pts, False, 0.7)
        zz = []
        for i, p in enumerate(ps):
            a = ls.interpolate(max(0, ls.project(p) - 0.2))
            b = ls.interpolate(min(ls.length, ls.project(p) + 0.2))
            dx, dy = b.x - a.x, b.y - a.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            s = (w / 2) * (1 if i % 2 else -1)
            zz.append((p.x + nx * s, p.y + ny * s))
        out.append('<path d="M%s" fill="none" stroke="%s" stroke-width="0.35" stroke-linejoin="bevel"/>'
                   % (" L".join("%.2f,%.2f" % z for z in zz), col))
    g = "\n".join(out)
    if realistic:
        return '<g filter="url(#stitchshadow)">%s</g>' % g
    return g


# --------------------------------------------------------------- sash
def sash_centre_band():
    return list(D.SASH_BAND_CENTRE)


def tape_stroke(pts, realistic, width=D.SASH_TAPE_W, curl=True):
    d = path_d(pts, False)
    w = width
    out = ['<path d="%s" fill="none" stroke="#d9a62e" stroke-width="%.2f"/>' % (d, w),
           '<path d="%s" fill="none" stroke="#c21f2c" stroke-width="%.2f"/>' % (d, w * 0.74),
           '<path d="%s" fill="none" stroke="#1f8a4c" stroke-width="%.2f"/>' % (d, w * 0.16),
           '<path d="%s" fill="none" stroke="#e8c25a" stroke-width="%.2f" stroke-dasharray="0.6 0.6"/>' % (d, w * 0.06)]
    if realistic:
        # weave rib
        out.append('<path d="%s" fill="none" stroke="#000" stroke-opacity="0.18" stroke-width="%.2f" stroke-dasharray="0.18 0.32"/>'
                   % (d, w))
    return out


def end_geometry(end):
    """Polygon of free end (tape) and fringe lines."""
    c = sample(end["centre"], False, 16)
    ls = LineString(c)
    poly = ls.buffer(D.SASH_TAPE_W / 2, cap_style=2, join_style=1)
    # end direction
    p1, p0 = c[-1], c[-4]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    return ls, poly, (p1, (ux, uy))


def fringe_svg(end, realistic=True):
    ls, poly, (p1, (ux, uy)) = end_geometry(end)
    nx, ny = -uy, ux
    rnd = random.Random(hash(end["id"]) & 0xffff)
    out = []
    w = D.SASH_TAPE_W
    L = end["fringe"]
    # 4 knotted bundles
    for b in range(4):
        off = (-w / 2 + w * (b + 0.5) / 4)
        kx, ky = p1[0] + nx * off + ux * 3.2, p1[1] + ny * off + uy * 3.2
        for s in range(7):
            o2 = off + (s - 3) * 0.42
            sx, sy = p1[0] + nx * o2, p1[1] + ny * o2
            col = ["#c21f2c", "#d9a62e", "#c21f2c", "#1f8a4c", "#c21f2c", "#d9a62e", "#c21f2c"][s]
            spread = (s - 3) * 0.35 + rnd.uniform(-0.3, 0.3)
            ex = kx + ux * (L - 3.2) + nx * spread * 1.6 + rnd.uniform(-0.5, 0.5)
            ey = ky + uy * (L - 3.2) + ny * spread * 1.6
            out.append('<path d="M%.2f,%.2f L%.2f,%.2f L%.2f,%.2f" fill="none" stroke="%s" stroke-width="0.38" stroke-linecap="round"/>'
                       % (sx, sy, kx + nx * (s - 3) * 0.12, ky + ny * (s - 3) * 0.12, ex, ey, col))
        out.append('<circle cx="%.2f" cy="%.2f" r="0.9" fill="#b81c28" stroke="#6b0f16" stroke-width="0.2"/>' % (kx, ky))
    # fringe base: overlocked / stitched line
    out.append('<path d="M%.2f,%.2f L%.2f,%.2f" stroke="#e8c25a" stroke-width="0.8" stroke-dasharray="0.25 0.2"/>'
               % (p1[0] - nx * w / 2, p1[1] - ny * w / 2, p1[0] + nx * w / 2, p1[1] + ny * w / 2))
    return "\n".join(out)


def sash_end_svg(end, realistic=True, swing=0.0):
    parts = tape_stroke(end["centre"], realistic)
    if realistic:
        # curl shading: highlight on one edge, shade on the other
        ls, poly, _ = end_geometry(end)
        left = ls.parallel_offset(D.SASH_TAPE_W * 0.34, "left", join_style=1)
        right = ls.parallel_offset(D.SASH_TAPE_W * 0.34, "right", join_style=1)
        parts.append('<path d="%s" fill="none" stroke="#fff" stroke-opacity="0.32" stroke-width="2.4"/>' % line_d(left))
        parts.append('<path d="%s" fill="none" stroke="#000" stroke-opacity="0.32" stroke-width="3.2"/>' % line_d(right))
    parts.append(fringe_svg(end, realistic))
    x0, y0 = end["centre"][0][:2]
    return '<g transform="rotate(%.1f %.2f %.2f)"><g filter="url(#hang)">%s</g></g>' % (swing, x0, y0, "\n".join(parts))


def knot_svg(realistic=True):
    d = path_d(D.KNOT["pts"], True)
    out = ['<path d="%s" fill="#7d1019"/>' % d]
    # folds and stripes
    out.append('<g transform="scale(%.4f)">' % D.ART_SCALE)
    # the wrap: a short piece of the same tape wound vertically around band and ends
    out.extend(tape_stroke([(65.0, 111.0), (65.0, 119.0), (65.0, 127.6)], realistic, width=10.6))
    out.append('<path d="M59.8,112.6 C63,114.2 67,114.2 70.2,112.6" fill="none" stroke="#000" stroke-opacity="0.45" stroke-width="0.9"/>')
    out.append('<path d="M59.8,126.4 C63,128.2 67,128.2 70.2,126.4" fill="none" stroke="#000" stroke-opacity="0.45" stroke-width="0.9"/>')
    out.append('<path d="M60.2,116 C63,117.2 67,117.2 69.8,116" fill="none" stroke="#fff" stroke-opacity="0.25" stroke-width="0.6"/>')
    out.append('</g>')
    if realistic:
        return '<g filter="url(#hang)"><g filter="url(#t_sash)">%s</g></g>' % "\n".join(out)
    return "\n".join(out)


def tassel_svg(realistic=True):
    ax, ay = D.TASSEL["anchor"]
    L = D.TASSEL["length"]
    out = ['<circle cx="%.2f" cy="%.2f" r="1.5" fill="#d9a62e" stroke="#8a6414" stroke-width="0.3"/>' % (ax, ay)]
    for i in range(9):
        a = math.radians(-20 + i * 3.2)
        ex, ey = ax + 4.5 + math.sin(a) * L * 0.4 + i * 0.25, ay + 1 + L * math.cos(a) * 0.55
        out.append('<path d="M%.2f,%.2f Q%.2f,%.2f %.2f,%.2f" fill="none" stroke="%s" stroke-width="0.4"/>'
                   % (ax, ay, ax + 4, ay - 1, ex, ey, ["#d9a62e", "#e8c25a", "#b8862a"][i % 3]))
    out.append('<path d="M%.2f,%.2f l2.2,0.8" stroke="#8a6414" stroke-width="1.2"/>' % (ax + 3.6, ay + 0.1))
    g = "\n".join(out)
    return '<g filter="url(#hang)">%s</g>' % g if realistic else g


def button_svg(x, y, realistic=True):
    r = D.BUTTON_D / 2
    if not realistic:
        return '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="#d4a43a" stroke="#6b4a0c" stroke-width="0.3"/>' % (x, y, r)
    out = ['<circle cx="%.2f" cy="%.2f" r="%.2f" fill="url(#coin)" stroke="#5a3e0a" stroke-width="0.25"/>' % (x, y, r),
           '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="#8a6414" stroke-width="0.25" stroke-dasharray="0.3 0.25"/>'
           % (x, y, r * 0.78),
           # embossed tulip on the coin
           '<path d="M%.2f,%.2f c-0.9,-0.6 -1.0,-1.6 -0.7,-2.0 c0.3,0.35 0.5,0.5 0.7,0.25 c0.2,0.25 0.4,0.1 0.7,-0.25 c0.3,0.4 0.2,1.4 -0.7,2.0 z" '
           'fill="#9b6f15" opacity="0.8"/>' % (x, y + 1.2),
           '<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="#fff" opacity="0.55"/>' % (x - 0.9, y - 1.0, 0.8, 0.45)]
    return '<g filter="url(#hang)">%s</g>' % "\n".join(out)


# --------------------------------------------------------------- figure
CONTOUR_EXEMPT = {"hair"}  # inner pieces framed by the face: keep the tonal border
LOW_CONTRAST = 1.6  # WCAG ratio piece vs garment below which the border switches to the contour thread

def piece_fabric(p, cw):
    fk = p["fabric"]
    if cw:
        fk = cw["swaps"].get(fk, fk)
    return fk


def silhouette():
    polys = [polygon(p["pts"]) for p in D.PIECES] + [polygon(D.KNOT["pts"])]
    return union(polys)


def figure_svg(cw=None, realistic=True, prefix="f", contour=False, show_tassel=True, mustache=True, swing=(0.0, 0.0)):
    """Return (defs, body) in mm coordinates (160 x 232 artboard)."""
    defs = []
    body = []
    by_after = {}
    for e in D.EMB:
        if e["id"] == "mustache" and not mustache:
            continue
        by_after.setdefault(e["after"], []).append(e)

    if contour and cw:
        sil = silhouette().buffer(1.4, join_style=1)
        col = thread_hex(cw["contour"])
        body.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.9" stroke-dasharray="%s" stroke-linejoin="round"/>'
                    % (poly_d(sil), col, "1.4 0.35" if realistic else "none"))

    for p in D.PIECES:
        fk = piece_fabric(p, cw)
        fab = D.FABRICS[fk]
        d = path_d(p["pts"], True)
        if p["id"] == "sash":
            # sash band is woven tape: draw as tape, clipped to its piece outline
            cid = "%s_clip_sash" % prefix
            defs.append('<clipPath id="%s"><path d="%s"/></clipPath>' % (cid, d))
            tape = tape_stroke(sash_centre_band(), realistic, width=13.2 * D.ART_SCALE)
            inner = '<g clip-path="url(#%s)">%s</g>' % (cid, "".join(tape))
            if realistic:
                inner = '<g filter="url(#t_sash)">%s</g>' % inner
            border = '<path d="%s" fill="none" stroke="%s" stroke-width="0.9" stroke-dasharray="0.2 0.14"/>' % (
                d, thread_hex(p["border"]))
            body.append('<g id="%s_%s" %s>%s%s</g>' % (prefix, p["id"], 'filter="url(#lift)"' if realistic else "",
                                                     inner, border))
        else:
            fill = fabric_fill(fk, defs, prefix)
            if realistic:
                g = ['<path d="%s" fill="%s" filter="url(#%s)"/>' % (d, fill, TEX_FILTER[fab["tex"]])]
                if fab["tex"] == "velvet":
                    g.append('<path d="%s" fill="url(#velvetSheen)"/>' % d)
                bcol = thread_hex(p["border"])
                bw = 1.1 if fab["tex"] in ("felt",) else 1.5
                low = cw is not None and p["id"] not in CONTOUR_EXEMPT and contrast(fab["hex"], cw["hex"]) < LOW_CONTRAST
                if low:
                    bcol = thread_hex(cw["contour"])
                    bw = 1.4
                if (fab["tex"].startswith("leather") or fab["tex"] == "suede") and not low:
                    # leather pieces: edge-stitched (straight stitch 2 mm in), no satin
                    inner = polygon(p["pts"]).buffer(-0.9)
                    g.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.32" stroke-dasharray="1.1 0.4"/>'
                             % (poly_d(inner), shade(fab["hex"], 0.55) if fk != "leather_gold" else "#8a6414"))
                else:
                    g.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-linejoin="round"/>'
                             % (d, shade(bcol, 0.9), bw))
                    g.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-dasharray="0.2 0.14" opacity="0.7"/>'
                             % (d, shade(bcol, 1.3), bw * 0.85))
                body.append('<g id="%s_%s" filter="url(#lift)">%s</g>' % (prefix, p["id"], "".join(g)))
            else:
                body.append('<path id="%s_%s" d="%s" fill="%s" stroke="%s" stroke-width="0.8"/>'
                            % (prefix, p["id"], d, fill, thread_hex(p["border"])))
        for e in by_after.get(p["id"], []):
            body.append(stitch_svg(e, realistic))
        if p["id"] == "kamzol":
            for (x, y) in D.BUTTONS:
                body.append(button_svg(x, y, realistic))
        if p["id"] == "echpochmak":
            # sash ends hang over trousers & under the right sleeve; knot on top
            for end, sw in reversed(list(zip(D.SASH_ENDS, swing))):
                body.append(sash_end_svg(end, realistic, sw))
            body.append(knot_svg(realistic))
        if p["id"] == "tiubeteika" and show_tassel:
            body.append(tassel_svg(realistic))
    return "\n".join(defs), "\n".join(body)
