"""Character definition: appliqué pieces, embroidery and 3D elements.

All coordinates are millimetres on a 160 x 232 mm artboard (1:1 at size M).
Layer order = list order (first = sewn first / lowest).
"""

ART_W, ART_H = 160.0, 232.0

# ---------------------------------------------------------------- fabrics
# key -> dict(name_ru, composition, gsm, colour hex, reference, texture)
FABRICS = {
    "velvet_green": dict(
        name="Хлопковый бархат (вельвет без рубчика)", comp="100% хлопок, ворс 1,2–1,5 мм",
        gsm=290, hex="#124a2c", ref="Pantone 19-6311 TCX Greener Pastures (ближайший)",
        tex="velvet"),
    "linen_milk": dict(
        name="Лён костюмный, слаб-пряжа", comp="100% лён, умягчённый (stone wash)",
        gsm=185, hex="#efe7d3", ref="Pantone 11-0507 TCX Winter White (ближайший)",
        tex="linen"),
    "wool_bordo": dict(
        name="Сукно шерстяное (мельтон)", comp="80% шерсть / 20% ПА, валяное",
        gsm=420, hex="#7a1b2a", ref="Pantone 19-1934 TCX Tibetan Red (ближайший)",
        tex="wool"),
    "twill_stripe": dict(
        name="Твил хлопковый с узкой полоской (пряжевое крашение)",
        comp="100% хлопок, саржа 2/1, полоска молочная 0,6 мм через 4 мм",
        gsm=240, hex="#2c3346", ref="Pantone 19-4013 TCX Dark Navy (фон) + 11-0507 TCX (полоска)",
        tex="twill"),
    "felt_skin": dict(
        name="Фетр шерстяной тонкий", comp="70% шерсть / 30% вискоза, 1,0–1,2 мм",
        gsm=300, hex="#e2b08a", ref="Pantone 14-1220 TCX Peach Nougat (ближайший)",
        tex="felt"),
    "felt_hair": dict(
        name="Фетр шерстяной тонкий", comp="70% шерсть / 30% вискоза, 1,0–1,2 мм",
        gsm=300, hex="#3b281d", ref="Pantone 19-1015 TCX Bracken (ближайший, почти чёрный коричневый)",
        tex="felt"),
    "leather_green": dict(
        name="Кожа козья (шевро) или экокожа PU на трикотажной основе", comp="кожа 0,6–0,8 мм / PU 0,7 мм",
        gsm=420, hex="#1f8a4c", ref="Pantone 17-6153 TCX Fern Green (ближайший)",
        tex="leather"),
    "leather_red": dict(
        name="Кожа козья (шевро) или экокожа PU", comp="кожа 0,6–0,8 мм / PU 0,7 мм",
        gsm=420, hex="#b51f2b", ref="Pantone 18-1662 TCX Flame Scarlet (ближайший)",
        tex="leather"),
    "leather_gold": dict(
        name="Кожа металлизированная (золото) или экокожа металлик", comp="кожа 0,6 мм с фольгированием",
        gsm=400, hex="#c99a2e", ref="Pantone 16-0947 TCX Bright Gold (ближайший), металлик",
        tex="leather_metal"),
    "leather_milk": dict(
        name="Кожа козья (шевро) или экокожа PU", comp="кожа 0,6–0,8 мм / PU 0,7 мм",
        gsm=420, hex="#f1e9d6", ref="Pantone 11-0507 TCX Winter White (ближайший)",
        tex="leather"),
    "sateen_white": dict(
        name="Сатин хлопковый (под фарфор)", comp="100% хлопок, сатиновое переплетение",
        gsm=140, hex="#f7f3ea", ref="Pantone 11-0601 TCX Bright White (ближайший)",
        tex="sateen"),
    "suede_bake": dict(
        name="Замша натуральная тонкая или микрозамша", comp="замша 0,6 мм / 100% ПЭ микрофибра",
        gsm=260, hex="#c4893e", ref="Pantone 16-1342 TCX Buckskin (ближайший)",
        tex="suede"),
    "sash_tape": dict(
        name="Тесьма жаккардовая тканая (кушак)",
        comp="100% хлопок мерсеризованный, ширина 12 мм, два кромочных края, полоски: красный фон, золото по краям, зелёная середина",
        gsm=0, hex="#c21f2c", ref="фон Pantone 18-1663 TCX Chinese Red; полоски 16-0947 TCX, 17-6153 TCX",
        tex="sash"),
}

# ---------------------------------------------------------------- threads
# key -> (neutral name, hex, Madeira ref, Gunold ref)
THREADS = {
    "gold_metal": ("Золото металлик", "#d4a43a", "Madeira Metallic No.40 col. 6 (Gold 4)", "Gunold Poly Sparkle / Metallic 40 Gold"),
    "gold_poly": ("Золото (вискоза/полиэстер)", "#d9a62e", "Madeira Polyneon 40 #1624", "Gunold Poly 40 #61071 (ближайший)"),
    "red": ("Красный, светостойкий", "#c41e2a", "Madeira Polyneon 40 #1747", "Gunold Poly 40 #61147 (ближайший)"),
    "milk": ("Молочный", "#f3ead6", "Madeira Polyneon 40 #1671", "Gunold Poly 40 #61001 (ближайший)"),
    "brown_dark": ("Тёмно-коричневый", "#2a1a12", "Madeira Polyneon 40 #1859", "Gunold Poly 40 #61054 (ближайший)"),
    "skin_dark": ("Тон кожи, тёмный", "#b97d58", "Madeira Polyneon 40 #1856", "Gunold Poly 40 #61156 (ближайший)"),
    "blush": ("Румянец", "#d98a76", "Madeira Polyneon 40 #1720", "Gunold Poly 40 #61115 (ближайший)"),
    "green_dark": ("Тёмно-зелёный", "#0d3a22", "Madeira Polyneon 40 #1703", "Gunold Poly 40 #61270 (ближайший)"),
    "bordo_dark": ("Бордо тёмный", "#4e0f19", "Madeira Polyneon 40 #1784", "Gunold Poly 40 #61132 (ближайший)"),
    "navy_dark": ("Тёмно-синий", "#181d2b", "Madeira Polyneon 40 #1843", "Gunold Poly 40 #61259 (ближайший)"),
    "linen_dark": ("Лён тёмный", "#c9bc9c", "Madeira Polyneon 40 #1761", "Gunold Poly 40 #61046 (ближайший)"),
    "steam": ("Пар, светло-серый", "#e6e4df", "Madeira Polyneon 40 #1812", "Gunold Poly 40 #61007 (ближайший)"),
    "bake_dark": ("Корочка, коричневый", "#7a4a1c", "Madeira Polyneon 40 #1858", "Gunold Poly 40 #61064 (ближайший)"),
    "white": ("Белый", "#ffffff", "Madeira Polyneon 40 #1801", "Gunold Poly 40 #61001"),
}

# ---------------------------------------------------------------- pieces
# Each piece: id, ru name, fabric, border thread, points (Catmull-Rom; 'c' = corner)
P = []


def piece(pid, ru, fabric, border, pts, kind="applique", note=""):
    P.append(dict(id=pid, ru=ru, fabric=fabric, border=border, pts=pts, kind=kind, note=note))


piece("trousers", "Штаны", "twill_stripe", "navy_dark", [
    (58, 128, "c"), (103, 128, "c"), (106, 150), (104, 172), (102, 194, "c"),
    (85, 195, "c"), (84, 168), (81, 151, "c"), (78, 168), (77, 195, "c"),
    (59, 194, "c"), (56, 172), (55, 150)])

# right boot (viewer's right; set back), mosaic of 4 pieces
piece("bootR_shaft", "Ичиг правый: голенище", "leather_green", "green_dark", [
    (84, 184, "c"), (101, 184, "c"), (101.5, 205), (102, 214, "c"), (83, 214, "c"), (83.5, 200)])
piece("bootR_vamp", "Ичиг правый: союзка с носком", "leather_red", "bordo_dark", [
    (83, 209, "c"), (102, 209, "c"), (103.5, 219), (101, 223.5, "c"), (80, 223.5), (74, 222),
    (70.5, 217.5, "c"), (76, 218), (81, 215)])
piece("bootR_band", "Ичиг правый: верхняя кайма", "leather_milk", "linen_dark", [
    (83.5, 183, "c"), (101.5, 183, "c"), (101.5, 189, "c"), (83.5, 189, "c")])
piece("bootR_tulip", "Ичиг правый: тюльпан-вставка", "leather_gold", "gold_poly", [(92.5, 206.0, "c"), (90.2, 204.2), (88.8, 200.6), (88.2, 195.8, "c"), (91.0, 199.4, "c"), (92.5, 194.2, "c"), (94.0, 199.4, "c"), (96.8, 195.8, "c"), (96.2, 200.6), (94.8, 204.2)])

piece("bootL_shaft", "Ичиг левый: голенище", "leather_green", "green_dark", [
    (58.5, 184, "c"), (77, 184, "c"), (77.5, 205), (78, 213, "c"), (58, 213, "c"), (58.5, 200)])
piece("bootL_vamp", "Ичиг левый: союзка с носком", "leather_red", "bordo_dark", [
    (58, 208, "c"), (78, 208, "c"), (79.5, 218), (77, 223, "c"), (55, 223), (48, 221),
    (44, 216, "c"), (50, 217), (56, 214)])
piece("bootL_band", "Ичиг левый: верхняя кайма", "leather_milk", "linen_dark", [
    (58, 183, "c"), (77.5, 183, "c"), (77.5, 189, "c"), (58, 189, "c")])
piece("bootL_tulip", "Ичиг левый: тюльпан-вставка", "leather_gold", "gold_poly", [(67.5, 205.5, "c"), (65.2, 203.7), (63.8, 200.1), (63.2, 195.3, "c"), (66.0, 198.9, "c"), (67.5, 193.7, "c"), (69.0, 198.9, "c"), (71.8, 195.3, "c"), (71.2, 200.1), (69.8, 203.7)])

piece("shirt", "Рубаха: перед", "linen_milk", "linen_dark", [
    (58, 71), (70, 67), (79, 70), (88, 67), (100, 70), (105, 80), (104, 114, "c"),
    (57, 114, "c"), (55, 80)])
piece("neck", "Шея", "felt_skin", "skin_dark", [
    (72.5, 56), (86.5, 56), (87.5, 72, "c"), (71.5, 72, "c")])
piece("collar", "Рубаха: воротник-стойка", "linen_milk", "linen_dark", [
    (70.5, 66.5, "c"), (78.5, 69.5), (88, 66, "c"), (89, 71.5, "c"), (78.5, 74.5), (70, 71.5, "c")])
piece("kamzol", "Камзол", "wool_bordo", "bordo_dark", [
    (62, 70.5), (68.5, 69.5, "c"), (74.5, 86, "c"), (86.5, 69.5, "c"), (97, 70.5), (104, 75),
    (105, 92), (102.5, 110), (103, 121), (108.5, 138), (110, 147, "c"), (79, 149.5),
    (49.5, 147, "c"), (51.5, 138), (57, 121), (57.5, 110), (55, 92), (56, 75)])
piece("sash", "Кушак: пояс (настрочной)", "sash_tape", "bordo_dark", [
    (56.5, 112, "c"), (80, 114.5), (103.5, 111, "c"), (104, 123, "c"), (80, 126.5), (57, 124, "c")])
piece("sleeveL", "Рукав левый (опущенный)", "linen_milk", "linen_dark", [
    (61, 70.5), (54, 74), (49, 88), (45.5, 108), (43.5, 126, "c"), (54.5, 127.5, "c"),
    (55.5, 110), (57.5, 92), (61, 80)])
piece("handL", "Кисть левая", "felt_skin", "skin_dark", [
    (44, 125), (54, 126), (55.5, 133), (52.5, 138), (47, 138.5), (43.5, 133)])
piece("echpochmak", "Эчпочмак", "suede_bake", "bake_dark", [
    (36.5, 134.0, "c"), (47.5, 130.0), (58.5, 132.5, "c"), (54.0, 141.0), (48.5, 151.0, "c"), (42.0, 142.0)])
piece("hair", "Волосы (видны из-под тюбетейки)", "felt_hair", "brown_dark", [
    (64, 30), (80, 26), (98, 28), (102.5, 37), (101.5, 49), (98.5, 54), (96, 47), (93, 37),
    (80, 34), (66.5, 38)])
piece("ear", "Ухо", "felt_skin", "skin_dark", [
    (94.5, 41.5), (98.5, 40), (100.5, 44), (99.5, 50), (96.5, 53.5), (94, 52)])
piece("head", "Лицо", "felt_skin", "skin_dark", [
    (66.5, 31), (80, 29), (93.5, 31), (96.5, 40), (96, 50), (92, 59.5), (84, 65.5), (76.5, 66.5),
    (69.5, 62.5), (65.5, 55), (64.5, 46.5), (65, 38)])
piece("tiubeteika", "Тюбетейка", "velvet_green", "green_dark", [
    (61, 36.5, "c"), (61.2, 25.5), (63.5, 19.5), (80, 16.3), (96.5, 17.8), (101, 22.5),
    (101.6, 34.5, "c"), (90.5, 38.3), (80, 39.2), (70, 38.6)])
piece("sleeveR", "Рукав правый (согнутый, с пиалой)", "linen_milk", "linen_dark", [
    (96.5, 70.5), (107, 73), (113, 86), (117, 101), (113.5, 109.5), (104, 108.5), (95, 103.5, "c"),
    (92.5, 95.5, "c"), (103, 94.5), (102.5, 86), (98, 78)])
piece("handR", "Кисть правая", "felt_skin", "skin_dark", [
    (96.0, 94), (100.0, 96.5), (100.5, 101.5), (96.0, 104), (89.5, 102.5), (87.0, 98.5), (91.0, 96.5)])
piece("piala", "Пиала", "sateen_white", "linen_dark", [
    (79.5, 87.5, "c"), (98.5, 87.5, "c"), (97.0, 93), (93.0, 97), (91.5, 99.5, "c"), (86.5, 99.5, "c"),
    (85.0, 97), (81.0, 93)])

PIECES = P
PIECE_BY_ID = {p["id"]: p for p in P}

# ---------------------------------------------------------------- 3D
# sash knot: separate folded piece of the same tape (3D, stitched down)
KNOT = dict(id="knot", ru="Кушак: узел (объёмный)", pts=[
    (59.6, 111.6, "c"), (70.4, 111.6, "c"), (71.2, 119.0), (70.4, 127.6, "c"), (59.6, 127.6, "c"), (58.8, 119.0)])
# free ends: centrelines (mm). width 12 mm tape; fringe length extra
SASH_TAPE_W = 12.0
SASH_ENDS = [
    dict(id="endA", ru="Кушак: длинный свободный конец", centre=[(62.5, 124), (60.5, 148), (55.5, 172), (51.5, 190)],
         fringe=14.0),
    dict(id="endB", ru="Кушак: короткий свободный конец", centre=[(68.5, 125), (70, 146), (72.5, 166), (74, 178)],
         fringe=14.0),
]
KNEE_Y = 168.0

BUTTONS = [(74.6, 91.5), (74.6, 98.5), (74.6, 105.5)]  # centres, Ø 6 mm visible face
BUTTON_D = 6.0
TASSEL = dict(anchor=(81, 17.0), length=13.0)

# ---------------------------------------------------------------- embroidery
# type: satin (w), run (single), triple (bean), chain, cross (row of crosses), fill (tatami)
EMB = []


def emb(eid, ru, typ, thread, pts=None, closed=False, w=1.0, d=None, layer_after=None, note=""):
    EMB.append(dict(id=eid, ru=ru, type=typ, thread=thread, pts=pts, closed=closed, w=w, d=d,
                    after=layer_after, note=note))


# --- tiubeteika: gold chain stitch
emb("tb_top", "Тюбетейка: край донца", "chain", "gold_metal",
    [(61.6, 25.8), (70, 28.6), (80, 29.6), (91, 28.4), (100.8, 23.6)], w=0.9, layer_after="tiubeteika")
emb("tb_hem", "Тюбетейка: нижний край", "chain", "gold_metal",
    [(61.4, 35.6), (70, 37.4), (80, 38.0), (90.5, 37.1), (101.3, 33.6)], w=0.9, layer_after="tiubeteika")
# tulips on band
for i, (x, y, s) in enumerate([(65.0, 32.6, 0.78), (72.2, 33.6, 0.92), (80.0, 34.0, 1.0),
                                (88.0, 33.6, 0.95), (95.6, 32.0, 0.82)]):
    k = 0.55 * s
    base = y + 3.2 * s
    tul = [(x + px * k, base + py * k) + (("c",) if c else ()) for px, py, c in
           [(0, 0, 1), (-2.3, -1.8, 0), (-3.7, -5.4, 0), (-4.3, -10.2, 1), (-1.5, -6.6, 1), (0, -11.8, 1),
            (1.5, -6.6, 1), (4.3, -10.2, 1), (3.7, -5.4, 0), (2.3, -1.8, 0)]]
    emb("tb_tulip%d" % i, "Тюбетейка: тюльпан-ләлә %d" % (i + 1), "chain", "gold_metal", tul,
        closed=True, w=0.7, layer_after="tiubeteika")
# islimi vine on crown
emb("tb_vine", "Тюбетейка: ислими на донце", "chain", "gold_metal",
    [(66, 23.5), (70, 21.0), (74, 23.0), (78, 20.5), (82, 22.6), (86, 20.3), (90, 22.4), (94, 20.4), (97.5, 21.8)],
    w=0.7, layer_after="tiubeteika")

# --- face
emb("brow_l", "Бровь дальняя", "satin", "brown_dark", [(66.6, 41.6), (69.2, 40.0), (72.6, 40.4)], w=1.3, layer_after="head")
emb("brow_r", "Бровь ближняя (приподнята)", "satin", "brown_dark", [(79.2, 39.8), (83.2, 36.6), (88.8, 37.6)], w=1.4, layer_after="head")
emb("eye_l", "Глаз дальний", "fill", "white",
    [(66.8, 45.6, "c"), (69.4, 43.6), (72.4, 44.6, "c"), (69.6, 46.8)], closed=True, layer_after="head")
emb("eye_r", "Глаз ближний", "fill", "white",
    [(79.4, 44.8, "c"), (83.0, 42.4), (87.4, 44.0, "c"), (83.2, 46.6)], closed=True, layer_after="head")
emb("iris_l", "Радужка дальняя", "fill", "brown_dark",
    [(68.4, 44.0), (70.6, 43.9), (71.0, 45.6), (69.6, 46.6), (68.2, 45.8)], closed=True, layer_after="head")
emb("iris_r", "Радужка ближняя", "fill", "brown_dark",
    [(80.8, 43.2), (83.6, 42.8), (84.4, 45.0), (82.8, 46.5), (80.8, 45.6)], closed=True, layer_after="head")
emb("eye_l_hi", "Блик дальний", "fill", "white", [(69.4, 44.4), (70.1, 44.3), (70.1, 44.9), (69.4, 44.9)], closed=True, layer_after="head")
emb("eye_r_hi", "Блик ближний", "fill", "white", [(82.2, 43.6), (83.0, 43.5), (83.0, 44.3), (82.2, 44.3)], closed=True, layer_after="head")
emb("lash_l", "Ресничная линия дальняя", "satin", "brown_dark", [(66.6, 45.6), (69.4, 43.5), (72.6, 44.5)], w=0.6, layer_after="head")
emb("lash_r", "Ресничная линия ближняя", "satin", "brown_dark", [(79.2, 44.8), (83.0, 42.2), (87.6, 43.9)], w=0.7, layer_after="head")
emb("nose", "Нос", "run", "skin_dark", [(76.0, 44.0), (74.8, 49.0), (72.4, 52.6), (73.6, 54.0), (76.8, 53.6)], layer_after="head")
emb("nostril", "Ноздря", "run", "skin_dark", [(75.6, 52.6), (76.8, 53.6)], layer_after="head")
emb("mouth", "Улыбка с хитринкой", "satin", "bordo_dark", [(71.6, 58.2), (75.6, 59.6), (80.4, 58.9), (84.0, 55.8)], w=0.9, layer_after="head")
emb("lip", "Нижняя губа", "run", "skin_dark", [(75.0, 61.2), (78.6, 61.0)], layer_after="head")
emb("dimple", "Ямочка", "run", "skin_dark", [(85.0, 54.4), (85.6, 56.8)], layer_after="head")
emb("blush", "Румянец", "fill", "blush", [(85.6, 49.6), (88.8, 49.2), (90.4, 51.2), (88.0, 52.8), (85.8, 52.0)], closed=True, layer_after="head", note="плотность 40%, по желанию")
emb("ear_in", "Ухо: внутренняя линия", "run", "skin_dark", [(97.5, 43.0), (98.6, 46.5), (97.0, 50.0)], layer_after="ear")
emb("mustache", "Усы (опция)", "satin", "brown_dark", [(72.0, 56.4), (75.5, 55.6), (79.0, 56.0), (82.2, 55.0)], w=1.0, layer_after="head", note="опционально, по согласованию")

# --- shirt
emb("collar_x", "Воротник: крестик", "cross", "red", [(71.5, 69.2), (78.5, 72.0), (88.0, 69.0)], w=1.6, layer_after="collar")
emb("slit", "Разрез рубахи", "run", "red", [(75.0, 74.2), (74.8, 84.0)], layer_after="collar")
emb("cuffL_x", "Манжета левая: крестик", "cross", "red", [(44.2, 123.6), (49.5, 124.1), (54.6, 124.6)], w=1.6, layer_after="sleeveL")
emb("cuffR_x", "Манжета правая: крестик", "cross", "red", [(94.0, 99.6), (95.2, 102.0)], w=1.4, layer_after="sleeveR")
emb("cuffR_x2", "Манжета правая: крестик 2", "cross", "red", [(96.8, 95.6), (98.4, 102.8)], w=1.4, layer_after="sleeveR")
emb("sleeveL_fold", "Рукав левый: складки", "run", "linen_dark", [(51.0, 96.0), (50.5, 104.0), (52.0, 110.0)], layer_after="sleeveL")
emb("sleeveR_fold", "Рукав правый: складка у локтя", "run", "linen_dark", [(106.0, 99.0), (110.0, 103.5), (113.0, 104.0)], layer_after="sleeveR")

# --- kamzol: gold braid (satin imitating couched gimp)
emb("kz_neck", "Камзол: галун по горловине", "satin", "gold_poly", [(68.8, 70.0), (74.5, 85.4), (86.2, 70.0)], w=1.3, layer_after="kamzol")
emb("kz_front", "Камзол: галун по полочке (низ)", "satin", "gold_poly", [(76.0, 126.0), (75.6, 149.0)], w=1.3, layer_after="kamzol")
emb("kz_hem", "Камзол: галун по низу", "satin", "gold_poly", [(50.4, 145.6), (65, 147.4), (79, 148.2), (95, 147.2), (109.2, 145.6)], w=1.3, layer_after="kamzol")
emb("kz_dart", "Камзол: вытачка", "run", "bordo_dark", [(95.5, 88.0), (97.0, 100.0), (97.5, 110.0)], layer_after="kamzol")

# --- hands
emb("handL_f", "Кисть левая: пальцы", "run", "skin_dark", [(47.0, 133.0), (49.0, 136.0)], layer_after="handL")
emb("handL_f2", "Кисть левая: пальцы 2", "run", "skin_dark", [(50.0, 132.5), (51.8, 135.6)], layer_after="handL")
emb("handR_thumb", "Кисть правая: большой палец", "run", "skin_dark", [(91.5, 96.5), (95.5, 97.5)], layer_after="piala")

# --- echpochmak
emb("ech_seam1", "Эчпочмак: шов 1", "zigzag", "bake_dark", [(38.8, 134.8), (43.6, 136.6), (47.4, 138.4)], w=0.9, layer_after="echpochmak")
emb("ech_seam2", "Эчпочмак: шов 2", "zigzag", "bake_dark", [(56.4, 133.4), (52.0, 135.8), (48.8, 138.2)], w=0.9, layer_after="echpochmak")
emb("ech_seam3", "Эчпочмак: шов 3", "zigzag", "bake_dark", [(48.4, 148.6), (48.3, 143.6), (48.2, 140.0)], w=0.9, layer_after="echpochmak")
emb("ech_hole", "Эчпочмак: дырочка", "fill", "bake_dark", [(47.2, 138.0), (49.2, 137.8), (49.2, 139.8), (47.2, 139.8)], closed=True, layer_after="echpochmak")

# --- piala
emb("piala_rim", "Пиала: золотой край", "satin", "gold_poly", [(79.8, 88.3), (89.0, 88.7), (98.2, 88.3)], w=1.1, layer_after="piala")
emb("piala_foot", "Пиала: ножка", "run", "gold_poly", [(86.0, 98.4), (92.0, 98.4)], layer_after="piala")
emb("piala_tulip", "Пиала: красный тюльпан", "fill", "red",
    [(89.0, 95.4, "c"), (87.4, 93.6), (87.4, 91.2), (88.2, 92.2), (89.0, 90.6, "c"), (89.8, 92.2), (90.6, 91.2), (90.6, 93.6)],
    closed=True, layer_after="piala")
emb("steam1", "Пар 1", "triple", "steam", [(86.0, 85.6), (84.6, 82.0), (86.6, 78.6), (85.2, 75.0)], layer_after="piala")
emb("steam2", "Пар 2", "triple", "steam", [(91.6, 85.6), (93.4, 81.8), (91.6, 78.4), (93.6, 74.6), (92.6, 72.2)], layer_after="piala")

# --- boots: gold zigzag on mosaic seams (kayuly technique)
for side, x0, x1, ys in (("L", 58.2, 77.8, 208.6), ("R", 83.2, 102.0, 209.6)):
    emb("boot%s_zz1" % side, "Ичиг %s: зигзаг по шву союзки" % ("левый" if side == "L" else "правый"), "zigzag", "gold_poly",
        [(x0, ys), (x1, ys)], w=1.2, layer_after="boot%s_tulip" % side)
    emb("boot%s_zz2" % side, "Ичиг %s: зигзаг под каймой" % ("левый" if side == "L" else "правый"), "zigzag", "gold_poly",
        [(x0 + 0.3, 189.4), (x1 - 0.3, 189.4)], w=1.2, layer_after="boot%s_tulip" % side)

# --- trousers
emb("tr_inseam", "Штаны: линия шага", "run", "navy_dark", [(81, 151.5), (80.6, 160)], layer_after="trousers")

EMB_BY_ID = {e["id"]: e for e in EMB}


def layer_order():
    """Full sewing/drawing order: pieces with their embroidery after them,
    3D elements at the end (they are attached last)."""
    return [p["id"] for p in PIECES]

# ---------------------------------------------------------------- colour swaps
FABRICS.update({
    "velvet_black": dict(FABRICS["velvet_green"], hex="#18181a",
                         ref="Pantone 19-0303 TCX Jet Black (ближайший)"),
    "wool_ink": dict(FABRICS["wool_bordo"], hex="#24305a",
                     ref="Pantone 19-3933 TCX Medieval Blue (ближайший)"),
    "linen_natural": dict(FABRICS["linen_milk"], name="Лён костюмный суровый (некрашеный), слаб-пряжа",
                          hex="#cdb994", ref="Pantone 15-1214 TCX Warm Sand (ближайший)"),
    "twill_stripe_brown": dict(FABRICS["twill_stripe"], hex="#4b3425",
                               ref="Pantone 19-1217 TCX Mustang (фон, ближайший) + 11-0507 TCX (полоска)"),
})

# garment colourways: key, ru, hex, contour thread, swaps {piece-fabric: replacement}
COLOURWAYS = [
    dict(key="black", wordmark="gold_poly", ru="Чёрный", en="Black", hex="#1d1d1f", contour="gold_poly", swaps={}),
    dict(key="heather", wordmark="green_dark", ru="Серый меланж", en="Heather grey", hex="#a4a4a6", contour="green_dark", swaps={}),
    dict(key="forest", wordmark="gold_poly", ru="Тёмно-зелёный", en="Forest green", hex="#22412f", contour="gold_poly",
         swaps={"velvet_green": "velvet_black"}),
    dict(key="cream", wordmark="green_dark", ru="Молочный", en="Milk / cream", hex="#efe6d1", contour="green_dark",
         swaps={"linen_milk": "linen_natural"}),
    dict(key="burgundy", wordmark="gold_poly", ru="Бордовый", en="Burgundy", hex="#5b1b28", contour="gold_poly",
         swaps={"wool_bordo": "wool_ink"}),
    dict(key="navy", wordmark="gold_poly", ru="Тёмно-синий", en="Navy", hex="#1d2842", contour="gold_poly",
         swaps={"twill_stripe": "twill_stripe_brown"}),
]
CW_BY_KEY = {c["key"]: c for c in COLOURWAYS}



# ---------------------------------------------------------------- pose
# Relaxed contrapposto: weight on the figure's left leg (viewer's right), that
# hip higher, the other leg relaxed and stepping out, arms held away from the
# body so the silhouette has air between arm and torso.
import math as _mp


def _xf(pts, dx=0.0, dy=0.0, deg=0.0, c=(0.0, 0.0)):
    a = _mp.radians(deg)
    out = []
    for q in pts:
        x, y = q[0] - c[0], q[1] - c[1]
        xr, yr = x * _mp.cos(a) - y * _mp.sin(a), x * _mp.sin(a) + y * _mp.cos(a)
        out.append((xr + c[0] + dx, yr + c[1] + dy) + tuple(q[2:]))
    return out


def _set(pid, pts):
    PIECE_BY_ID[pid]["pts"] = pts


_set("trousers", [
    (58, 129, "c"), (104, 127, "c"), (106.5, 150), (104.5, 172), (102.5, 193, "c"),
    (85, 194, "c"), (84, 170), (81, 152, "c"), (73, 169), (67, 191.5, "c"),
    (47.5, 190.5, "c"), (51, 168), (55, 148)])
_set("shirt", [(58, 70), (70, 66.5), (79, 69.5), (88, 67.5), (100, 71.5), (105, 81), (104, 113, "c"),
               (57, 115, "c"), (55, 80)])
_set("kamzol", [
    (62, 70), (68.5, 69.2, "c"), (74.5, 86, "c"), (86.5, 70.2, "c"), (97.5, 72), (104, 77),
    (105, 93), (102.5, 109.5), (103.5, 119.5), (109, 134), (111, 142.5, "c"), (80, 148.5),
    (48.5, 149.5, "c"), (51, 140), (56.5, 123), (57.5, 111), (55, 92), (56, 75)])
_set("sash", [(56.5, 112.6, "c"), (80, 114.2), (103.6, 109.2, "c"), (104.2, 121.4, "c"), (80, 126.2), (57, 124.8, "c")])
SASH_BAND_CENTRE = [(56.8, 118.7), (80, 120.2), (103.9, 115.3)]
_set("sleeveL", [
    (61, 70), (53, 73.5), (46.5, 85), (41.5, 100), (37.5, 113), (33.5, 124.5, "c"), (44.5, 128, "c"),
    (47.5, 115), (51.5, 101), (55.5, 88), (57.5, 80)])
_set("sleeveR", [
    (97.5, 71), (109, 74), (117.5, 87), (124.5, 100), (123, 109.5), (114, 111), (104, 105.5),
    (96.5, 103, "c"), (93.5, 95.5, "c"), (103, 95.2), (111, 98.6), (114, 98.4), (110.5, 90), (106, 82.5), (103, 79)])
for _pid in ("handL", "echpochmak"):
    _set(_pid, _xf(PIECE_BY_ID[_pid]["pts"], -10.0, 0.5))
for _e in EMB:
    if _e["id"] in ("handL_f", "handL_f2", "ech_seam1", "ech_seam2", "ech_seam3", "ech_hole", "cuffL_x"):
        _e["pts"] = _xf(_e["pts"], -10.0, 0.5 if not _e["id"].startswith("cuff") else 1.6)
    if _e["id"] == "sleeveL_fold":
        _e["pts"] = [(44.5, 97.0), (43.0, 105.0), (44.0, 111.0)]
    if _e["id"] == "sleeveR_fold":
        _e["pts"] = [(113.0, 101.0), (117.0, 104.5), (121.0, 105.0)]
    if _e["id"] == "kz_hem":
        _e["pts"] = [(49.4, 148.0), (65, 148.8), (80, 147.6), (96, 145.6), (110.2, 142.2)]
    if _e["id"] == "kz_front":
        _e["pts"] = [(76.0, 126.4), (75.8, 148.2)]
    if _e["id"] == "tr_inseam":
        _e["pts"] = [(81.0, 152.5), (80.2, 160.0)]
# relaxed leg: left boot follows the leg angle and steps forward
_LB = dict(dx=-12.0, dy=3.0, deg=8.0, c=(67.0, 184.0))
for _pid in ("bootL_shaft", "bootL_vamp", "bootL_band", "bootL_tulip"):
    _set(_pid, _xf(PIECE_BY_ID[_pid]["pts"], **_LB))
for _e in EMB:
    if _e["id"].startswith("bootL_zz"):
        _e["pts"] = _xf(_e["pts"], **_LB)
KNOT["pts"] = _xf(KNOT["pts"], 0.0, 1.0)
SASH_ENDS[0]["centre"] = [(62.5, 126), (59.8, 148), (54.2, 172), (48.5, 193)]
SASH_ENDS[1]["centre"] = [(68.5, 127), (70.2, 147), (73.2, 166), (75.2, 180)]

# face: more character — squint of the near eye, arched brow, wider smirk, mustache
for _e in EMB:
    if _e["id"] == "brow_l":
        _e["pts"] = [(66.4, 42.0), (69.2, 40.9), (72.6, 41.2)]
    if _e["id"] == "brow_r":
        _e["pts"] = [(79.0, 40.6), (82.8, 37.2), (88.8, 38.2)]
        _e["w"] = 1.5
    if _e["id"] == "mouth":
        _e["pts"] = [(71.6, 59.0), (75.2, 60.3), (79.6, 60.0), (83.2, 58.2), (84.6, 56.6)]
        _e["w"] = 0.8
    if _e["id"] == "mustache":
        _e["type"] = "fill"
        _e["closed"] = True
        _e["pts"] = [(75.4, 54.6, "c"), (78.2, 54.5), (81.0, 55.2, "c"), (78.2, 56.3), (75.4, 56.0),
                     (73.0, 56.7), (71.2, 57.3, "c"), (72.8, 55.4)]
EMB.append(dict(id="lowlid_r", ru="Нижнее веко ближнее (прищур)", type="run", thread="skin_dark",
                pts=[(80.4, 47.2), (83.4, 47.6), (86.4, 46.2)], closed=False, w=1.0, d=None, after="head", note=""))
EMB.append(dict(id="laugh_r", ru="Складка улыбки", type="run", thread="skin_dark",
                pts=[(84.6, 51.6), (86.6, 54.0), (86.4, 57.0)], closed=False, w=1.0, d=None, after="head", note=""))
EMB[:] = [e for e in EMB if e["id"] != "dimple"]
_set("hair", [(64, 30), (80, 26), (98, 28), (102.5, 37), (101.5, 49), (98.5, 54), (96, 47), (93, 37),
              (80, 34), (67.5, 36), (64.2, 45.5, "c"), (62.8, 37)])
# cap sits a little higher on the head so the raised brow stays visible
_set("tiubeteika", _xf(PIECE_BY_ID["tiubeteika"]["pts"], 0.0, -2.6))
for _e in EMB:
    if _e["after"] == "tiubeteika":
        _e["pts"] = _xf(_e["pts"], 0.0, -2.6)
TASSEL["anchor"] = (TASSEL["anchor"][0], TASSEL["anchor"][1] - 2.6)
EMB_BY_ID = {e["id"]: e for e in EMB}

# ---------------------------------------------------------------- head tilt
# The head, hair, ear, cap, its embroidery and tassel are tilted as one unit
# around the neck: the cheeky, rakish angle of the character.
import math as _m
HEAD_TILT_DEG = -9.0
HEAD_PIVOT = (80.0, 63.0)
_HEAD_PIECES = {"hair", "ear", "head", "tiubeteika"}


def _rot(pt, deg=HEAD_TILT_DEG, c=HEAD_PIVOT):
    a = _m.radians(deg)
    x, y = pt[0] - c[0], pt[1] - c[1]
    r = (c[0] + x * _m.cos(a) - y * _m.sin(a), c[1] + x * _m.sin(a) + y * _m.cos(a))
    return r + tuple(pt[2:])


for _p in PIECES:
    if _p["id"] in _HEAD_PIECES:
        _p["pts"] = [_rot(q) for q in _p["pts"]]
for _e in EMB:
    if _e["after"] in _HEAD_PIECES and _e["pts"]:
        _e["pts"] = [_rot(q) for q in _e["pts"]]
TASSEL["anchor"] = _rot(TASSEL["anchor"])
# the cap sits a little further back and tilted on top of that
_CAP_EXTRA = -6.0
_cap_c = _rot((81.0, 30.0))
PIECE_BY_ID["tiubeteika"]["pts"] = [_rot(q, _CAP_EXTRA, _cap_c) for q in PIECE_BY_ID["tiubeteika"]["pts"]]
for _e in EMB:
    if _e["after"] == "tiubeteika":
        _e["pts"] = [_rot(q, _CAP_EXTRA, _cap_c) for q in _e["pts"]]
TASSEL["anchor"] = _rot(TASSEL["anchor"], _CAP_EXTRA, _cap_c)

# ---------------------------------------------------------------- final scale
# The character was drawn on a 160 x 232 grid; the production artwork is 1.52x
# larger so the figure (about 315 mm tall) has the presence of a classic
# patchwork-sweater character on the chest. Everything below is in real millimetres.
ART_SCALE = 1.52


def _sc(pt):
    return (pt[0] * ART_SCALE, pt[1] * ART_SCALE) + tuple(pt[2:])


ART_W, ART_H = 160.0 * ART_SCALE, 232.0 * ART_SCALE
for _p in PIECES:
    _p["pts"] = [_sc(q) for q in _p["pts"]]
for _e in EMB:
    if _e["pts"]:
        _e["pts"] = [_sc(q) for q in _e["pts"]]
    _e["w"] = _e["w"] * (1 + (ART_SCALE - 1) * 0.5)  # stitch widths grow less than the art
KNOT["pts"] = [_sc(q) for q in KNOT["pts"]]
for _end in SASH_ENDS:
    _end["centre"] = [_sc(q) for q in _end["centre"]]
    _end["fringe"] = 20.0
SASH_TAPE_W = 18.0
KNEE_Y = KNEE_Y * ART_SCALE
SASH_BAND_CENTRE = [_sc(q) for q in SASH_BAND_CENTRE]
BUTTONS = [_sc(b) for b in BUTTONS]
BUTTON_D = 9.0
TASSEL["anchor"] = _sc(TASSEL["anchor"])
TASSEL["length"] = 19.0
