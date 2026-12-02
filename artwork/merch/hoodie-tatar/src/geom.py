"""Curve helpers: smooth closed/open Catmull-Rom splines -> SVG cubic paths and polylines."""
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union


def _pt(p):
    return (float(p[0]), float(p[1]))


def _is_corner(p):
    return len(p) > 2 and p[2] == "c"


def bezier_segments(pts, closed=True, tension=1.0):
    """Return list of (p0, c1, c2, p1) cubic segments through pts (Catmull-Rom).
    A point given as (x, y, 'c') is a sharp corner."""
    n = len(pts)
    segs = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[(i + 1) % n]
        a, b, c, d = _pt(p0), _pt(p1), _pt(p2), _pt(p3)
        t = tension / 6.0
        if _is_corner(p1):
            c1 = b
        else:
            c1 = (b[0] + (c[0] - a[0]) * t, b[1] + (c[1] - a[1]) * t)
        if _is_corner(p2):
            c2 = c
        else:
            c2 = (c[0] - (d[0] - b[0]) * t, c[1] - (d[1] - b[1]) * t)
        segs.append((b, c1, c2, c))
    return segs


def path_d(pts, closed=True, tension=1.0):
    segs = bezier_segments(pts, closed, tension)
    if not segs:
        return ""
    out = ["M%.2f,%.2f" % segs[0][0]]
    for _, c1, c2, p in segs:
        out.append("C%.2f,%.2f %.2f,%.2f %.2f,%.2f" % (c1 + c2 + p))
    if closed:
        out.append("Z")
    return " ".join(out)


def sample(pts, closed=True, n=14, tension=1.0):
    res = []
    for p0, c1, c2, p1 in bezier_segments(pts, closed, tension):
        for k in range(n):
            t = k / n
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * c1[0] + 3 * mt * t * t * c2[0] + t**3 * p1[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * c1[1] + 3 * mt * t * t * c2[1] + t**3 * p1[1]
            res.append((x, y))
    if not closed:
        res.append(_pt(pts[-1]))
    return res


def polygon(pts):
    poly = Polygon(sample(pts, True))
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def poly_d(geom):
    """Shapely (Multi)Polygon -> SVG path d (straight segments, fine sampling)."""
    geoms = getattr(geom, "geoms", [geom])
    out = []
    for g in geoms:
        if g.is_empty:
            continue
        for ring in [g.exterior] + list(g.interiors):
            cs = list(ring.coords)
            out.append("M" + " L".join("%.2f,%.2f" % c for c in cs) + " Z")
    return " ".join(out)


def line_d(geom):
    geoms = getattr(geom, "geoms", [geom])
    out = []
    for g in geoms:
        cs = list(g.coords)
        if cs:
            out.append("M" + " L".join("%.2f,%.2f" % c for c in cs))
    return " ".join(out)


def union(polys):
    return unary_union(polys)
