"""Derived production numbers: piece outlines, cut lines, overlaps, tape lengths."""
from shapely.geometry import LineString
from shapely.ops import unary_union

import design as D
from geom import polygon, sample

RAW_EDGE_ALLOW = 1.5      # mm: cut line beyond the finished line, hidden under the satin border
TURNED_ALLOW = 5.0        # mm: alternative hand / turned-edge appliqué allowance
LEATHER = {"leather_green", "leather_red", "leather_gold", "leather_milk", "suede_bake"}

# pieces that are not cut from yardage
NOT_CUT = {"sash"}


def is_leather(p):
    return p["fabric"] in LEATHER


def pieces():
    """List of dicts with geometry for each cut piece, numbered in sewing order."""
    out = []
    polys = {p["id"]: polygon(p["pts"]) for p in D.PIECES}
    order = [p["id"] for p in D.PIECES]
    for n, p in enumerate(D.PIECES, start=1):
        fin = polys[p["id"]]
        cut = fin if is_leather(p) else fin.buffer(RAW_EDGE_ALLOW, join_style=1)
        turned = fin.buffer(TURNED_ALLOW, join_style=1)
        later = [polys[q] for q in order[order.index(p["id"]) + 1:]]
        under = [q for q in order[order.index(p["id"]) + 1:] if polys[q].intersects(fin) and polys[q].intersection(fin).area > 1.0]
        over = [q for q in order[:order.index(p["id"])] if polys[q].intersection(fin).area > 1.0]
        visible = fin.difference(unary_union(later)) if later else fin
        minx, miny, maxx, maxy = cut.bounds
        out.append(dict(n=n, id=p["id"], ru=p["ru"], fabric=p["fabric"], border=p["border"], fin=fin, cut=cut,
                         turned=turned, under=under, over=over, visible=visible,
                         w=maxx - minx, h=maxy - miny, area_cm2=cut.area / 100.0, leather=is_leather(p),
                         cut_from_roll=p["id"] not in NOT_CUT))
    return out


def figure_bounds():
    polys = [polygon(p["pts"]) for p in D.PIECES]
    sil = unary_union(polys)
    minx, miny, maxx, maxy = sil.bounds
    # free ends + fringe
    for e in D.SASH_ENDS:
        ls = LineString(sample(e["centre"], False, 16))
        b = ls.buffer(D.SASH_TAPE_W / 2).bounds
        minx, miny = min(minx, b[0]), min(miny, b[1])
        maxx, maxy = max(maxx, b[2]), max(maxy, b[3] + e["fringe"])
    return dict(minx=minx, miny=miny, maxx=maxx, maxy=maxy, w=maxx - minx, h=maxy - miny,
                sole=sil.bounds[3], cap_top=sil.bounds[1], body_w=sil.bounds[2] - sil.bounds[0])


def sash_lengths():
    band = LineString(sample(D.SASH_BAND_CENTRE, False, 16)).length
    ends = []
    for e in D.SASH_ENDS:
        L = LineString(sample(e["centre"], False, 16)).length
        ends.append(dict(id=e["id"], ru=e["ru"], visible=L, hidden=12.0, fringe=e["fringe"],
                         total=L + 12.0 + e["fringe"]))
    knot_wrap = 64.0
    return dict(band_visible=band, band_total=band + 2 * 8.0, ends=ends, knot_wrap=knot_wrap,
                total=band + 16 + sum(x["total"] for x in ends) + knot_wrap)


def knee_check():
    out = []
    for e in D.SASH_ENDS:
        tip = e["centre"][-1][1]
        out.append((e["ru"], tip, tip - D.KNEE_Y, tip + e["fringe"] - D.KNEE_Y))
    return out


if __name__ == "__main__":
    fb = figure_bounds()
    print("figure", {k: round(v, 1) for k, v in fb.items()})
    print("sash", sash_lengths())
    print("knee", knee_check())
    for p in pieces():
        print(p["n"], p["id"], round(p["w"], 1), round(p["h"], 1), round(p["area_cm2"], 1), p["under"])
