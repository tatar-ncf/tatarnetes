"""Flat SVG rendering of band and crown: realistic (for mockups) and technical (for embroidery files)."""
import subprocess

import design as D
import wordmark as W
from geom import path_d

THREAD_HEX = {k: v[1] for k, v in D.THREADS.items()}


def shade(h, f):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if f <= 1:
        r, g, b = r * f, g * f, b * f
    else:
        t = f - 1
        r, g, b = r + (1 - r) * t, g + (1 - g) * t, b + (1 - b) * t
    return "#%02x%02x%02x" % tuple(int(max(0, min(1, c)) * 255) for c in (r, g, b))


DEFS = """
<filter id="velvet" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency="5.5" numOctaves="2" seed="4" result="fine"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.09 0.2" numOctaves="3" seed="9" result="crush"/>
  <feColorMatrix in="fine" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1.4 0 0 0 0.7" result="fd"/>
  <feColorMatrix in="fine" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.9 0 0 0 -0.45" result="fl"/>
  <feColorMatrix in="crush" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.55 0 0 0 -0.26" result="cl"/>
  <feColorMatrix in="crush" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -0.7 0 0 0 0.34" result="cd"/>
  <feComposite in="fd" in2="SourceAlpha" operator="in" result="fd2"/>
  <feComposite in="fl" in2="SourceAlpha" operator="in" result="fl2"/>
  <feComposite in="cl" in2="SourceAlpha" operator="in" result="cl2"/>
  <feComposite in="cd" in2="SourceAlpha" operator="in" result="cd2"/>
  <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="cd2"/><feMergeNode in="cl2"/><feMergeNode in="fd2"/><feMergeNode in="fl2"/></feMerge>
</filter>
<filter id="stitchshadow" filterUnits="userSpaceOnUse" x="-1000" y="-1000" width="3000" height="3000">
  <feGaussianBlur in="SourceAlpha" stdDeviation="0.25"/><feOffset dx="0.18" dy="0.3" result="o"/>
  <feFlood flood-color="#000" flood-opacity="0.65"/><feComposite in2="o" operator="in" result="s"/>
  <feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<linearGradient id="goldfill" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#f6dc8a"/><stop offset="0.35" stop-color="#d9a62e"/>
  <stop offset="0.65" stop-color="#b7862a"/><stop offset="1" stop-color="#f0cf6e"/>
</linearGradient>
"""


def _d(el):
    if el.get("raw"):
        pts = el["pts"]
        return "M" + " L".join("%.2f,%.2f" % (p[0], p[1]) for p in pts) + (" Z" if el["closed"] else "")
    return path_d(el["pts"], el["closed"])


def element_svg(el, realistic, uid):
    k = el["kind"]
    if k == "wordmark":
        scale = el["width"] / W.WIDTH_MM
        inner = W.svg_group(0, 0, THREAD_HEX, realistic=realistic, thread=el["thread"])
        return '<g transform="translate(%.2f,%.2f) scale(%.4f)">%s</g>' % (el["cx"], el["baseline"], scale, inner)
    if k == "k8s":
        svg, h = D.k8s_svg(el["cx"], el["cy"], el["width"], "color")
        if not realistic:
            return svg
        w = el["width"]
        # satin direction lines over the logo + raised shadow
        lines = " ".join("M%.2f,%.2f l%.2f,%.2f" % (el["cx"] - w + i * 0.38, el["cy"] - h, w * 0.6, h * 2)
                         for i in range(int(w * 2 / 0.38)))
        clip = '<clipPath id="k8sclip%s">%s</clipPath>' % (uid, "".join(
            '<path d="%s" transform="translate(%.3f,%.3f) scale(%.5f)"/>' % (
                d, el["cx"] - w / 2 - D.k8s_parts()[0][0] * w / D.k8s_parts()[0][2],
                el["cy"] - h / 2 - D.k8s_parts()[0][1] * w / D.k8s_parts()[0][2], w / D.k8s_parts()[0][2])
            for d, _ in D.k8s_parts()[1]))
        return ('<g filter="url(#stitchshadow)">%s%s<path d="%s" stroke="#fff" stroke-width="0.11" opacity="0.28" '
                'clip-path="url(#k8sclip%s)"/></g>' % (clip, svg, lines, uid))
    col = THREAD_HEX[el["thread"]]
    d = _d(el)
    if k == "chain":
        if not realistic:
            return '<path d="%s" fill="none" stroke="%s" stroke-width="0.9"/>' % (d, col)
        return ('<g filter="url(#stitchshadow)"><path d="%s" fill="none" stroke="%s" stroke-width="1.05" stroke-linecap="round" '
                'stroke-dasharray="0.62 0.5"/><path d="%s" fill="none" stroke="%s" stroke-width="0.45" stroke-linecap="round" '
                'stroke-dasharray="0.3 0.82"/></g>' % (d, shade(col, 0.72), d, shade(col, 1.55)))
    if k == "run":
        return '<path d="%s" fill="none" stroke="%s" stroke-width="0.4" %s/>' % (
            d, col, 'stroke-dasharray="1.6 0.4"' if realistic else "")
    if k == "satin_fill":
        if not realistic:
            return '<path d="%s" fill="%s" fill-opacity="0.85"/>' % (d, col)
        cid = "sc%s" % uid
        return ('<g filter="url(#stitchshadow)"><clipPath id="%s"><path d="%s"/></clipPath><path d="%s" fill="url(#goldfill)"/>'
                '<g clip-path="url(#%s)"><path d="%s" stroke="#fff3c4" stroke-width="0.12" opacity="0.5"/>'
                '<path d="%s" stroke="#7a5a10" stroke-width="0.1" opacity="0.4"/></g></g>'
                % (cid, d, d, cid, _hatch(el["pts"], 0.34, 0.0), _hatch(el["pts"], 0.34, 0.17)))
    raise ValueError(k)


def _hatch(pts, step, off):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 2
    out = []
    x = x0 + off
    while x < x1 + (y1 - y0):
        out.append("M%.2f,%.2f L%.2f,%.2f" % (x, y0, x - (y1 - y0) * 0.35, y1))
        x += step
    return " ".join(out)


def band_svg(size, realistic=True, with_bg=True):
    L, H = D.band_len(size), D.BAND_H
    els, n = D.band_elements(size)
    body = []
    if with_bg:
        body.append('<rect width="%.2f" height="%.2f" fill="%s" %s/>' % (
            L, H, D.FABRICS["velvet"]["hex"], 'filter="url(#velvet)"' if realistic else 'fill-opacity="0.15"'))
    for i, el in enumerate(els):
        body.append(element_svg(el, realistic, "b%d" % i))
    return "".join(body), L, H


def crown_svg(size, realistic=True, with_bg=True):
    R = D.crown_r(size)
    body = []
    if with_bg:
        body.append('<circle r="%.2f" fill="%s" %s/>' % (R, D.FABRICS["velvet"]["hex"],
                                                         'filter="url(#velvet)"' if realistic else 'fill-opacity="0.15"'))
    for i, el in enumerate(D.crown_elements(size)):
        body.append(element_svg(el, realistic, "c%d" % i))
    return "".join(body), R


def doc(w, h, body, units="mm", px=None, vb=None):
    vb = vb or (0, 0, w, h)
    if px:
        size = 'width="%d" height="%d"' % (int(w * px), int(h * px))
    else:
        size = 'width="%.2fmm" height="%.2fmm"' % (w, h)
    return ('<svg xmlns="http://www.w3.org/2000/svg" %s viewBox="%g %g %g %g"><defs>%s</defs>%s</svg>'
            % (size, vb[0], vb[1], vb[2], vb[3], DEFS, body))


def render_png(svg, path):
    with open(path[:-4] + ".svg", "w") as f:
        f.write(svg)
    subprocess.run(["rsvg-convert", path[:-4] + ".svg", "-o", path], check=True)


def textures(size=D.BASE_SIZE, px=10, out="build"):
    b, L, H = band_svg(size)
    render_png(doc(L, H, b, px=px), "%s/band_tex.png" % out)
    c, R = crown_svg(size)
    render_png(doc(2 * R, 2 * R, c, px=px, vb=(-R, -R, 2 * R, 2 * R)), "%s/crown_tex.png" % out)
    return L, H, R


if __name__ == "__main__":
    print(textures(px=6))
