# -*- coding: utf-8 -*-
"""Havalimanı, yolcu uçağı, savaş uçağı, uçak içi ve havadan görünüş modelleri."""
import math, random
from motor3d import *
from motor3d import normal, shade, sign, bench
from motor3d import MAT, BRICK, TILE, GLASS_LIT, GLASS, LAMP, PAINT, LEAF, WOOD, METAL, WATER, TAU, Mesh

W1 = (255, 255, 255)


def loftx(m, rings, seg, col, mat=PAINT, band=None):
    """rings: (x, h, z, rh, rz) - x boyunca gövde. band: (açı0, açı1, renk, malzeme)"""
    cs = [(math.sin(i * TAU / seg), math.cos(i * TAU / seg)) for i in range(seg + 1)]
    rows = []
    for j, (x, h, z, rh, rz) in enumerate(rings):
        a, b = rings[max(0, j - 1)], rings[min(len(rings) - 1, j + 1)]
        sl = max(-3, min(3, -((b[3] + b[4]) - (a[3] + a[4])) / 2 / ((b[0] - a[0]) or 1e-6)))
        k = math.sqrt(1 + sl * sl)
        rows.append([((x, h + s * rh, z + c * rz), (sl / k, s / k, c / k)) for s, c in cs])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(seg):
            cc, mm = col, mat
            for q in band or ():
                if q[0] <= i < q[1]:
                    cc, mm = q[2], q[3]
            for p in (r0[i], r0[i + 1], r1[i + 1], r0[i], r1[i + 1], r1[i]):
                m.v(p[0], p[1], cc, mm)
    for row, r, n in ((rows[0], rings[0], -1), (rows[-1], rings[-1], 1)):
        if r[3] > .05:
            for i in range(seg):
                m.tri((r[0], r[1], r[2]), row[i][0], row[i + 1][0], (n, 0, 0), col, mat)


def slab(m, pts, th, col, mat=PAINT):
    """Kanat: üstten 4 nokta (x, h, z), kalınlık th."""
    up = normal(pts[0], pts[1], pts[3])
    if up[1] < 0:
        up = tuple(-k for k in up)
    lo = [tuple(p[i] - up[i] * th for i in range(3)) for p in pts]
    m.quad(*pts, up, col, mat)
    m.quad(*lo, tuple(-k for k in up), shade(col, .8), mat)
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        n = normal(a, b, lo[i])
        c = [sum(p[k] for p in pts) / 4 for k in range(3)]
        if sum(n[k] * ((a[k] + b[k]) / 2 - c[k]) for k in range(3)) < 0:
            n = tuple(-k for k in n)
        m.quad(a, b, lo[(i + 1) % 4], lo[i], n, col, mat)


def airliner_mesh():
    """Yolcu uçağı; +x öne bakar, uzunluk 530, gövde merkezi h=50. Boya: gövde rengi."""
    m = Mesh()
    H = 50
    st = (40, 90, 190)
    loftx(m, [(-265, H + 16, 0, 3, 3), (-225, H + 13, 0, 11, 10), (-160, H + 6, 0, 21, 20), (-100, H, 0, 28, 28), (180, H, 0, 28, 28), (215, H - 1, 0, 26, 26),
              (240, H - 4, 0, 20, 20), (257, H - 8, 0, 11, 11), (265, H - 10, 0, 2, 2)], 24, W1)
    for z in (-1, 1):
        m.box(-150, H - 8, z * 27.6 - .5, 205, H - 5, z * 27.6 + .5, st)
        for i in range(24):
            x = -130 + i * 13
            m.box(x, H + 3, z * 27.9 - .6, x + 6, H + 11, z * 27.9 + .6, (50, 66, 84), GLASS_LIT)
        for x in (195, -146):
            m.box(x, H - 14, z * 26.6 - 1.4, x + 13, H + 13, z * 26.6 + 1.4, (226, 230, 236))
        slab(m, [(60, H - 14, z * 24), (-40, H - 14, z * 24), (-105, H + 2, z * 238), (-75, H + 2, z * 238)], 5, (214, 220, 228))
        slab(m, [(-75, H + 2, z * 238), (-105, H + 2, z * 238), (-118, H + 18, z * 246), (-100, H + 18, z * 246)], 2, st, MAT)
        slab(m, [(-190, H + 20, z * 8), (-235, H + 20, z * 8), (-262, H + 26, z * 88), (-240, H + 26, z * 88)], 3, (214, 220, 228))
        loftx(m, [(44, H - 30, z * 84, 12, 12), (40, H - 30, z * 84, 14, 14), (-6, H - 29, z * 84, 12, 12), (-22, H - 28, z * 84, 6, 6)], 16, st, MAT)
        loftx(m, [(43, H - 30, z * 84, 10, 10), (46, H - 30, z * 84, 2, 2)], 14, (30, 32, 38), MAT)
        for x in (-30, -44):
            m.wheel(x, 8, z * 34, 8, 6)
        m.box(-39, 8, z * 34 - 1.5, -35, H - 16, z * 34 + 1.5, (150, 154, 162), METAL)
        m.ball(-90, H + 3, z * 240, 2, 2, 2, (240, 60, 50) if z < 0 else (60, 230, 90), LAMP, 6, 4)
    for z in (-4, 4):
        m.wheel(196, 6, z, 6, 3)
    m.box(194, 6, -1.5, 198, H - 20, 1.5, (150, 154, 162), METAL)
    # kokpit camı, kuyruk
    for z0, z1 in ((-15, -1), (1, 15)):
        m.quad((238, H + 6, z0), (238, H + 6, z1), (224, H + 17, z1 * .8), (224, H + 17, z0 * .8), (.6, .8, 0), (30, 38, 50), GLASS)
    for z in (-1, 1):
        m.quad((-180, H + 22, z * 1.6), (-245, H + 22, z * 1.6), (-268, H + 92, z * 1.2), (-238, H + 92, z * 1.2), (0, 0, z), st, MAT)
        m.ball(-240, H + 62, z * 1.6, 11, 11, .8, W1, MAT, 14, 4)
    m.quad((-180, H + 22, -1.6), (-180, H + 22, 1.6), (-238, H + 92, 1.2), (-238, H + 92, -1.2), (.77, .64, 0), st, MAT)
    return m.upload()


def jet_mesh():
    """Savaş uçağı; +x öne bakar, uzunluk 210, merkez h=0. Silahsız."""
    m = Mesh()
    g, d = (126, 136, 148), (96, 104, 116)
    loftx(m, [(-88, 0, 0, 8, 15), (-60, 0, 0, 10, 17), (-10, 0, 0, 11, 17), (30, 1, 0, 10, 11), (62, 0, 0, 8, 8), (90, -2, 0, 4.5, 4.5), (106, -3, 0, .4, .4)], 18, g, METAL)
    loftx(m, [(58, 8, 0, 1, 1), (50, 9, 0, 5, 5), (36, 10, 0, 7.4, 6), (18, 9, 0, 6, 5), (2, 8, 0, 1, 1)], 14, (70, 96, 120), GLASS)
    for z in (-1, 1):
        slab(m, [(34, 1, z * 12), (-66, 1, z * 12), (-68, 0, z * 74), (-42, 0, z * 74)], 2.2, g, METAL)
        slab(m, [(-70, 0, z * 12), (-100, 0, z * 12), (-112, 0, z * 42), (-94, 0, z * 42)], 1.8, d, METAL)
        slab(m, [(60, 4, z * 7), (40, 4, z * 7), (34, 4, z * 26), (42, 4, z * 26)], 1.4, d, METAL)
        for s in (-1, 1):
            m.quad((-48, 8, z * 11 + s), (-88, 8, z * 11 + s), (-104, 38, z * 18 + s * .6), (-84, 38, z * 18 + s * .6), (0, -.2 * z * s, s), d, METAL)
        m.quad((-48, 8, z * 11 - 1), (-48, 8, z * 11 + 1), (-84, 38, z * 18 + .6), (-84, 38, z * 18 - .6), (.7, .7, 0), d, METAL)
        m.box(12, -8, z * 14 - 5, 36, 5, z * 14 + 5, d, METAL, True)
        m.box(35, -6.6, z * 14 - 4, 36.4, 3.6, z * 14 + 4, (20, 22, 26))
        loftx(m, [(-98, 0, z * 7.5, 5.5, 5.5), (-84, 0, z * 7.5, 7, 7)], 14, (60, 62, 70), METAL)
        loftx(m, [(-98.6, 0, z * 7.5, 4.4, 4.4), (-98.2, 0, z * 7.5, 4.6, 4.6)], 12, (255, 170, 70), LAMP)
        m.ball(-56, 0, z * 74, 1.4, 1.4, 1.4, (240, 60, 50) if z < 0 else (60, 230, 90), LAMP, 6, 4)
    m.box(64, 6.6, -1.4, 84, 8, 1.4, (200, 60, 50))
    return m.upload()


def gear_mesh():
    m = Mesh()
    for x, z in ((46, 0), (-34, -14), (-34, 14)):
        m.box(x - 1, -22, z - 1, x + 1, -6, z + 1, (170, 174, 182), METAL)
        m.wheel(x, -19, z, 4.6, 3)
    return m.upload()


def flame_mesh():
    m = Mesh()
    for z in (-7.5, 7.5):
        loftx(m, [(-150, 0, z, .3, .3), (-128, 0, z, 2.6, 2.6), (-98, 0, z, 4.6, 4.6)], 10, (255, 150, 60), LAMP)
        loftx(m, [(-126, 0, z, .3, .3), (-97, 0, z, 3, 3)], 8, (190, 220, 255), LAMP)
    return m.upload()


HX, STAND, JHOME, JOUT = -480, 800, 1960, 1500     # yolcu hangarı, park yeri, jet hangarı, jet çıkış
PZ, JZ = -230, -300


def airport_mesh(atlas):
    """Pist z=-700 boyunca; apron; terminal güneyde (z>50). Döner: (ağ, tabela ağı)"""
    m, t = Mesh(), Mesh()
    rnd = random.Random(3)
    G = (118, 158, 92)
    m.quad((-9000, -1.5, -9000), (11000, -1.5, -9000), (11000, -1.5, 9000), (-9000, -1.5, 9000), (0, 1, 0), G)
    m.box(-1000, -1, -560, 2400, 0, 420, (150, 152, 156), top=(168, 170, 174))
    for x in range(-900, 2400, 150):
        m.box(x, 0, -560, x + 1.5, .15, 60, (134, 136, 142))
    for z in range(-500, 60, 140):
        m.box(-1000, 0, z, 2400, .15, z + 1.5, (134, 136, 142))
    # pist
    m.box(-4200, -1, -850, 5600, .1, -550, (62, 64, 70))
    for x in range(-3900, 5400, 200):
        m.box(x, .1, -703, x + 110, .3, -697, (240, 240, 240))
    for z in (-838, -566):
        m.box(-4200, .1, z, 5600, .3, z + 4, (240, 240, 240))
        for x in range(-4200, 5600, 160):
            m.box(x - 1.5, 0, z, x + 1.5, 4, z + 3, (255, 240, 180), LAMP)
    for q in range(8):
        for x in (-4100, 5300):
            m.box(x, .1, -832 + q * 34, x + 160, .3, -818 + q * 34, (240, 240, 240))
    m.box(1330, .1, -560, 1336, .32, -230, (250, 200, 50))
    m.box(HX, .1, PZ - 1.5, 1336, .32, PZ + 1.5, (250, 200, 50))
    m.box(1336, .1, JZ - 1.5, JHOME, .32, JZ + 1.5, (250, 200, 50))
    # terminal
    m.box(200, 0, 62, 1700, 132, 300, (226, 230, 236), top=(150, 156, 166))
    m.box(180, 128, 10, 1720, 138, 310, (70, 120, 170), bottom=True)
    for x in range(210, 1690, 40):
        if abs(x + 18 - 950) > 40:
            m.box(x, 8, 60.6, x + 36, 58, 62, (96, 130, 150), GLASS_LIT)
        m.box(x, 66, 60.6, x + 36, 118, 62, (96, 130, 150), GLASS_LIT)
    for x in range(200, 1720, 150):
        if abs(x - 950) > 30:
            m.loft([(0, x, 24, 4, 4), (128, x, 24, 3, 3)], 10, (240, 242, 246), METAL)
    m.box(912, 0, 59, 988, 46, 62, (60, 66, 78))
    for x in (916, 952):
        m.box(x, 2, 58.4, x + 32, 42, 60, (170, 214, 230), LAMP)
    t.at(950, 60, math.pi)
    sign(t, -200, 200, 78, 122, 3.5, atlas.add("HAVALİMANI", "", (40, 90, 170), w=1024, h=112))
    m.box(746, 76, 57.4, 1154, 124, 60.4, (30, 70, 140))
    # bilet gişesi
    m.box(1240, 0, 14, 1380, 15, 34, (96, 104, 120))
    m.box(1236, 15, 10, 1384, 17, 38, (236, 238, 242), bottom=True)
    for x in (1238, 1380):
        m.box(x, 17, 34, x + 2, 50, 36, (90, 96, 108), METAL)
    t.at(1310, 10, math.pi)
    sign(t, -72, 72, 50, 66, .5, atlas.add("UÇAK BİLETİ", "", (40, 90, 170), w=1024, h=112))
    m.box(1236, 49, 10.6, 1384, 67, 38, (40, 90, 170), bottom=True)
    for q in range(6):
        m.at(300 + q * 100, 40, math.pi)
        for i in range(4):
            m.box(-26 + i * 13, 6, -5, -15 + i * 13, 7.5, 5, (60, 90, 150), bottom=True)
            m.box(-26 + i * 13, 7, -6, -15 + i * 13, 17, -5, (60, 90, 150))
        m.box(-27, 0, -2, 27, 6, 0, (70, 74, 82), METAL)
        m.at()
    # kule
    m.loft([(0, 1900, 190, 26, 26), (190, 1900, 190, 18, 18), (196, 1900, 190, 34, 34)], 14, (232, 234, 238))
    m.loft([(196, 1900, 190, 34, 34), (228, 1900, 190, 42, 42)], 14, (90, 124, 146), GLASS_LIT)
    m.loft([(228, 1900, 190, 45, 45), (238, 1900, 190, 40, 40), (242, 1900, 190, 5, 5), (280, 1900, 190, 1, 1)], 14, (70, 120, 170))
    m.ball(1900, 282, 190, 3, 3, 3, (240, 50, 40), LAMP, 8, 5)

    # hangarlar (kemerli)
    def hangar(x0, x1, z0, z1, h, col, op):
        n, zc, R = 14, (z0 + z1) / 2, (z1 - z0) / 2
        p = [(zc - math.cos(math.pi * i / n) * R, 30 + math.sin(math.pi * i / n) * (h - 30)) for i in range(n + 1)]
        for z in (z0, z1):
            m.box(x0, 0, z - 3, x1, 32, z + 3, shade(col, .9))
        for i in range(n):
            a = math.pi * (i + .5) / n
            nn = (0, math.sin(a), -math.cos(a))
            (za, ha), (zb, hb) = p[i], p[i + 1]
            m.quad((x0, ha, za), (x1, ha, za), (x1, hb, zb), (x0, hb, zb), nn, col, TILE)
            m.quad((x0, ha - 3, za), (x1, ha - 3, za), (x1, hb - 3, zb), (x0, hb - 3, zb), tuple(-k for k in nn), (190, 194, 200))
            for x in range(int(x0) + 20, int(x1), 90):
                m.quad((x, ha - 6, za), (x + 6, ha - 6, za), (x + 6, hb - 6, zb), (x, hb - 6, zb), tuple(-k for k in nn), (90, 98, 112), METAL)
            xb = x0 if op > 0 else x1
            m.tri((xb, 0, zc), (xb, ha, za), (xb, hb, zb), (op, 0, 0), shade(col, .85))
        xb = x0 if op > 0 else x1
        m.quad((xb, 0, z0), (xb, 0, z1), (xb, 32, z1), (xb, 32, z0), (op, 0, 0), shade(col, .85))
        for i in range(3):
            m.box((x0 + x1) / 2 - 40, h - 12, zc - 60 + i * 60, (x0 + x1) / 2 + 40, h - 10, zc - 50 + i * 60, (255, 250, 230), LAMP, True)
    hangar(-800, -150, -520, 60, 230, (120, 140, 170), 1)
    hangar(1800, 2120, -420, -180, 120, (120, 132, 112), -1)
    for q in range(5):                                             # apron ışıkları
        x = -60 + q * 520
        m.loft([(0, x, 52, 3, 3), (150, x, 52, 1.8, 1.8)], 7, (110, 116, 126), METAL)
        m.box(x - 12, 148, 44, x + 12, 154, 50, (255, 248, 220), LAMP, True)
    for q in range(26):
        x, z = rnd.uniform(-1500, 3000), rnd.uniform(460, 900)
        tree(m, x, z, rnd, False, rnd.random() < .4, 1.4)
    for q in range(14):
        a = q * TAU / 14
        R = rnd.uniform(6000, 7500)
        hh = rnd.uniform(400, 1000)
        m.loft([(-20, 900 + math.cos(a) * R, math.sin(a) * R, 1500, 1500), (hh, 900 + math.cos(a) * R, math.sin(a) * R, 100, 100)], 9, (112, 142, 110), LEAF)
    # bagaj arabaları
    for q in range(3):
        x = 1100 + q * 26
        m.box(x, 4, -60, x + 22, 7, -46, (230, 170, 50), bottom=True)
        for i in range(3):
            m.box(x + 2 + i * 6, 7, -58, x + 7 + i * 6, 12 + rnd.random() * 4, -49, rnd.choice([(190, 60, 60), (60, 90, 150), (90, 130, 90)]))
        for a in (3, 18):
            m.wheel(x + a, 3, -47, 3, 1.4)
            m.wheel(x + a, 3, -59, 3, 1.4)
    return m.upload(), t.upload()


def stairs_mesh():
    """Uçak merdiveni: (0,0) altta, -z yönünde yukarı çıkar, yükseklik 36."""
    m = Mesh()
    for i in range(14):
        m.box(-9, 0 if i % 3 == 0 else i * 2.6 - 2, -i * 5.2 - 5, 9, i * 2.6 + 2.4, -i * 5.2, (206, 210, 218), METAL)
    for x in (-9.6, 9):
        m.quad((x, 12, 0), (x, 12, -2), (x, 50, -72), (x, 50, -70), (1, 0, 0), (40, 90, 190))
        for i in range(0, 14, 3):
            m.box(x, i * 2.6, -i * 5.2 - 2, x + .6, i * 2.6 + 14, -i * 5.2 - 1, (40, 90, 190), METAL)
    return m.upload()


def ramp_mesh():
    """Uçak garajı: gövdede açık kapak ve yere inen rampa (+z)."""
    m = Mesh()
    m.box(-22, 24, -2, 22, 50, .8, (24, 26, 32))
    m.box(-20, 46, .8, 20, 47, 1.4, (255, 240, 200), LAMP)
    m.quad((-20, 25, 0), (20, 25, 0), (20, .6, 74), (-20, .6, 74), (0, .95, .3), (120, 126, 136), METAL)
    m.quad((-20, 23, 0), (20, 23, 0), (20, .1, 74), (-20, .1, 74), (0, -1, 0), (70, 74, 82))
    for x in (-20, 18):
        m.quad((x, 26, 0), (x + 2, 26, 0), (x + 2, 1.4, 74), (x, 1.4, 74), (0, 1, 0), (250, 200, 50))
    m.box(-22, 50, 0, 22, 51.5, 26, (232, 236, 242), bottom=True)
    return m.upload()


P_LEN, P_HW, P_H = 600, 26, 34


def cabin_mesh():
    """Yolcu uçağı içi."""
    m = Mesh()
    L, w = P_LEN, P_HW
    wall, seat = (236, 238, 242), (44, 78, 150)
    m.quad((0, 0, -w), (L, 0, -w), (L, 0, w), (0, 0, w), (0, 1, 0), (70, 78, 100))
    m.quad((0, .1, -3.8), (L, .1, -3.8), (L, .1, 3.8), (0, .1, 3.8), (0, 1, 0), (46, 54, 84))
    for z in (-1, 1):
        a, b = sorted((z * w, z * (w + 2)))
        m.box(0, 0, a, L, 12.5, b, wall)
        m.box(0, 21.5, a, L, 26, b, wall, bottom=True)
        x = 1.5
        while x < L:
            m.box(x - 2.9, 12.5, a, x + 2.9, 21.5, b, wall)
            for q in (-1, 1):                                      # pencere köşeleri
                for h, k in ((12.5, 1), (21.5, -1)):
                    p = x + q * 2.9
                    m.tri((p, h, z * w), (p + q * 2.2, h, z * w), (p, h + k * 2.2, z * w), (0, 0, -z), wall)
            x += 15
        m.quad((0, 26, z * w), (L, 26, z * w), (L, 31, z * 17), (0, 31, z * 17), (0, -.8, -z * .6), wall)
        m.quad((0, 31, z * 17), (L, 31, z * 17), (L, 27, z * 11), (0, 27, z * 11), (0, -.8, -z * .6), (214, 220, 228))
        m.quad((0, 27, z * 11), (L, 27, z * 11), (L, P_H, z * 8), (0, P_H, z * 8), (0, 0, -z), (226, 230, 236))
        m.box(0, 26.6, z * 11 - .5, L, 27.2, z * 11 + .5, (190, 220, 255), LAMP, True)
    m.quad((0, P_H, -8), (L, P_H, -8), (L, P_H, 8), (0, P_H, 8), (0, -1, 0), (246, 247, 250))
    m.box(0, P_H - .5, -2, L, P_H, 2, (250, 252, 255), LAMP, True)
    for i in range(15):
        x = 80 + i * 30
        for z in (-21.6, -15, -8.4, 8.4, 15, 21.6):
            m.box(x - 4, 5, z - 3, x + 5, 7.2, z + 3, seat, bottom=True)
            m.box(x - 6, 5, z - 3, x - 3.8, 17.5, z + 3, seat)
            m.box(x - 6.2, 14.6, z - 2.3, x - 3.4, 19, z + 2.3, (226, 230, 238))
            m.box(x - 6.6, 10, z - 1.9, x - 6, 13.4, z + 1.9, (30, 60, 90), LAMP)
        for z in (-15, 15):
            m.box(x - 3, 0, z - 8, x + 3, 5, z + 8, (60, 64, 74))
    for z0, z1 in ((-w, -6), (6, w)):
        for x in (44, L - 40):
            m.box(x - 1, 0, z0, x + 1, P_H, z1, (206, 212, 222))
    m.box(2, 0, -w, 30, 15, -8, (190, 196, 206), METAL)             # mutfak
    m.box(2, 15, -w, 30, 16, -7, (226, 230, 236), bottom=True)
    for i in range(5):
        m.cyl(6 + i * 5, -12, 1, 16, 18.6, W1, seg=8, r2=1.4)
    m.box(L - 1, 0, -w, L, P_H, w, (206, 212, 222))
    m.box(L - 2, 0, -5, L - 1, 28, 5, (150, 158, 172))
    m.box(0, 0, -w, 1, P_H, w, (206, 212, 222))
    return m.upload()


AIR = 14000


def aerial_mesh(snow):
    """Havadan görünen, her yöne tekrar eden arazi (AIR x AIR)."""
    m = Mesh()
    rnd = random.Random(21 + snow)
    n, c = 20, AIR / 20
    cols = [(226, 232, 240), (212, 222, 232), (236, 240, 246), (200, 214, 220)] if snow else \
        [(120, 160, 82), (150, 172, 90), (196, 184, 110), (96, 142, 76), (172, 150, 100), (134, 176, 98)]
    for i in range(n):
        for j in range(n):
            water = 8 <= i <= 9 or (i in (7, 10) and j % 5 == 2)
            q = ((i * c, 0, j * c), ((i + 1) * c, 0, j * c), ((i + 1) * c, 0, (j + 1) * c), (i * c, 0, (j + 1) * c))
            if water:
                m.quad(*q, (0, 1, 0), (44, 112, 150), WATER)
                continue
            if rnd.random() < .4:
                h = (i + .5) * c
                a, b = rnd.choice(cols), rnd.choice(cols)
                m.quad(q[0], (h, 0, j * c), (h, 0, (j + 1) * c), q[3], (0, 1, 0), a)
                m.quad((h, 0, j * c), q[1], q[2], (h, 0, (j + 1) * c), (0, 1, 0), b)
            else:
                m.quad(*q, (0, 1, 0), rnd.choice(cols))
            if rnd.random() < .16:                                 # kasaba
                for k in range(22):
                    x, z = (i + rnd.random() * .9) * c, (j + rnd.random() * .9) * c
                    s, hh = rnd.uniform(26, 54), rnd.uniform(24, 110)
                    m.box(x, 0, z, x + s, hh, z + s, rnd.choice([(222, 212, 196), (206, 150, 120), (236, 234, 228)]), top=rnd.choice([(178, 84, 62), (150, 154, 160)]))
            elif rnd.random() < .22:                               # orman
                for k in range(26):
                    x, z = (i + rnd.random()) * c, (j + rnd.random()) * c
                    m.loft([(0, x, z, 26, 26), (74, x, z, 1, 1)], 5, (52, 104, 62) if not snow else (120, 150, 146), LEAF, False)
            elif rnd.random() < .16:                               # dağ
                x, z, R = (i + .5) * c, (j + .5) * c, rnd.uniform(420, 640)
                hh = rnd.uniform(300, 760)
                m.loft([(-5, x, z, R, R), (hh * .5, x + 20, z, R * .52, R * .52), (hh * .8, x + 30, z, R * .2, R * .2)], 9, (132, 128, 110) if not snow else (190, 200, 212), LEAF, False)
                m.loft([(hh * .8, x + 30, z, R * .2, R * .2), (hh, x + 34, z, 8, 8)], 9, (240, 244, 250))
        m.box(i * c - 5, .5, 0, i * c + 5, 2, AIR, (96, 98, 104))
    return m.upload()


def cloud_mesh():
    m = Mesh()
    put = m.v
    m.v = lambda p, n, col, mat, uv=None: put(p, (0, 1, 0), (255, 255, 255) if n[1] > -.2 else (222, 228, 238), mat)   # alttan da aydınlık
    rnd = random.Random(5)
    for i in range(46):
        x, z, h = rnd.uniform(0, AIR), rnd.uniform(0, AIR), rnd.uniform(-200, 200)
        for k in range(5):
            r = rnd.uniform(120, 260)
            m.ball(x + rnd.uniform(-300, 300), h + rnd.uniform(-20, 40), z + rnd.uniform(-180, 180), r, r * .36, r * .8, (250, 251, 253), MAT, 8, 5)
    return m.upload()


def cockpit_mesh():
    """Savaş uçağı kokpiti; kamera (0, 0, 0)."""
    m = Mesh()
    d = (40, 44, 52)
    m.box(7, -9, -9, 13, -3.4, 9, d)
    m.quad((7, -3.4, -9), (7, -3.4, 9), (13, -2.4, 7), (13, -2.4, -7), (-.2, .98, 0), (56, 60, 70))
    for z, c in ((-5, (110, 230, 150)), (0, (110, 200, 240)), (5, (250, 190, 90))):
        m.quad((6.9, -7.4, z - 1.9), (6.9, -7.4, z + 1.9), (6.9, -4.2, z + 1.9), (6.9, -4.2, z - 1.9), (-1, 0, 0), c, LAMP)
    for z in (-1, 1):
        m.box(-12, -9, z * 9 - .6, 13, -3.6, z * 9 + .6, d)
    for i in range(9):                                             # kanopi çerçevesi
        a, b = math.pi * i / 9, math.pi * (i + 1) / 9
        p = [(10 - math.sin(t) * 3, -3 + math.sin(t) * 9.4, math.cos(t) * 8.6) for t in (a, b)]
        q = [(x + .7, h + .2, z * 1.05) for x, h, z in p]
        m.quad(p[0], p[1], q[1], q[0], (-1, 0, 0), d)
    m.box(12, -2.4, -1.6, 13, 2.4, -1.4, d)
    m.box(12, -2.4, 1.4, 13, 2.4, 1.6, d)
    return m.upload()
