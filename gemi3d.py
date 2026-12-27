# -*- coding: utf-8 -*-
"""Feribot, liman, deniz manzarası ve karayolu modelleri."""
import math, random
from motor3d import *
from motor3d import normal, shade, sign, bench, house, tree
from motor3d import MAT, BRICK, GLASS_LIT, GLASS, LAMP, LEAF, WOOD, METAL, WATER, TAU, Mesh

BOW, STERN, HALF, SEA = 450, -430, 92, -62                    # güverte h=0, su h=SEA
SX0, SX1, SZ = -150, 170, 58                                  # salon
COAST = 9000                                                  # kıyı parçasının uzunluğu
PIER = 118                                                    # rıhtımın kenarı (z)
ROAD = 4200


def half(x):
    """Güvertenin x noktasındaki yarı genişliği."""
    return HALF if x < 230 else max(2., HALF * math.sqrt(max(0., 1 - ((x - 230) / (BOW - 230)) ** 2)))


def ship_mesh():
    """Arabalı vapur; +x burun."""
    m = Mesh()
    W, NAVY, RED = (246, 247, 250), (28, 52, 98), (170, 44, 40)
    xs = [STERN, -300, -150, 0, 150, 230, 270, 310, 350, 385, 415, 435, 447, BOW]
    for a, b in zip(xs, xs[1:]):
        p, q = half(a), half(b)
        for lo in range(4):                                   # tahta güverte şeritleri
            u, v = -1 + lo * .5, -.5 + lo * .5
            m.quad((a, 0, p * u), (b, 0, q * u), (b, 0, q * v), (a, 0, p * v), (0, 1, 0), (112, 128, 126) if a < SX0 else (176, 142, 102), MAT if a < SX0 else WOOD)
        for s in (-1, 1):
            fl = lambda x, h: half(x) * (1 + h / 700) * s
            for h0, h1, c in ((-16, 0, W), (-20, -16, (240, 190, 60)), (-52, -20, NAVY), (-80, -52, RED)):
                pts = (a, h0, fl(a, h0)), (b, h0, fl(b, h0)), (b, h1, fl(b, h1)), (a, h1, fl(a, h1))
                n = normal(pts[0], pts[1], pts[3])
                if n[2] * s < 0:
                    n = tuple(-k for k in n)
                m.quad(*pts, n, c)
            for h in (6, 10.5, 15):                           # korkuluk
                m.quad((a, h, (p - 2) * s), (b, h, (q - 2) * s), (b, h + 1, (q - 2) * s), (a, h + 1, (p - 2) * s), (0, 0, -s), W)
                m.quad((a, h + 1, (p - 2.7) * s), (b, h + 1, (q - 2.7) * s), (b, h + 1, (q - 1.6) * s), (a, h + 1, (p - 1.6) * s), (0, 1, 0), W)
            k = max(1, int((b - a) / 22))
            for i in range(k):
                x = a + (b - a) * i / k
                m.box(x - .5, 0, (half(x) - 2.5) * s - .5, x + .5, 15.5, (half(x) - 2.5) * s + .5, W)
    m.quad((STERN, -80, -HALF * .9), (STERN, -80, HALF * .9), (STERN, 0, HALF), (STERN, 0, -HALF), (-1, 0, 0), NAVY)
    m.box(STERN - 3, 0, -HALF + 3, STERN, 15, HALF - 3, (226, 178, 60), bottom=True)      # kapalı rampa
    for z in (-64, -21, 21, 64):                              # araba şeritleri
        for q in (-21, 21):
            m.box(-418, .1, z + q * .96 - .6, -176, .35, z + q * .96 + .6, (240, 236, 220))
    # salon: önü arkası açık kapı, yanları açık pencere
    for z in (-SZ, SZ):
        m.box(SX0, 0, z - 1.5, SX1, 11, z + 1.5, W)
        m.box(SX0, 29, z - 1.5, SX1, 38, z + 1.5, W, bottom=True)
        m.box(SX0, 31, z + (1.6 if z > 0 else -2), SX1, 34, z + (2 if z > 0 else -1.6), NAVY)
        for i in range(9):
            x = SX0 + i * (SX1 - SX0) / 8
            m.box(x - 2, 11, z - 1.4, x + 2, 29, z + 1.4, W)
    for x in (SX0, SX1):
        for s in (-1, 1):
            z0, z1 = sorted((12 * s, SZ * s))
            m.box(x - 1.5, 0, z0, x + 1.5, 11, z1, W)
            m.box(x - 1.5, 29, z0, x + 1.5, 38, z1, W, bottom=True)
            m.box(x - 1.4, 11, 12 * s - 1.5, x + 1.4, 29, 12 * s + 1.5, W)
            m.box(x - 1.4, 11, 35 * s - 1.5, x + 1.4, 29, 35 * s + 1.5, W)
        m.box(x - 1.5, 31, -12, x + 1.5, 38, 12, W, bottom=True)
    m.box(SX0 - 6, 38, -SZ - 6, SX1 + 6, 40.5, SZ + 6, W, bottom=True, top=(196, 202, 208))
    m.box(SX0 + 1, .1, -SZ + 2, SX1 - 1, .5, SZ - 2, (150, 116, 84), WOOD)
    m.box(SX0 + 20, .5, -9, SX1 - 6, .7, 9, (44, 74, 132))
    for x in range(-110, 160, 44):
        for z in (-30, 30):
            m.box(x - 7, 37.2, z - 7, x + 7, 38, z + 7, (255, 248, 226), LAMP, True)
    for x in ROWS:                                            # salon koltukları
        for s in (-1, 1):
            m.box(x - 4.4, 0, 18 * s - (30 if s < 0 else 0), x - 3.4, 5, 18 * s + (30 if s > 0 else 0), (90, 96, 108), METAL)
            m.box(x - 5, 5, 18 * s - (30 if s < 0 else 0), x + 4, 6.4, 18 * s + (30 if s > 0 else 0), (40, 92, 150), bottom=True)
            m.box(x - 6.4, 6, 18 * s - (30 if s < 0 else 0), x - 4.8, 17, 18 * s + (30 if s > 0 else 0), (52, 108, 168), bottom=True)
    m.box(-137, 0, 24, -126, 13, 54, (120, 78, 52), WOOD, top=(222, 214, 200))            # büfe
    m.box(-149, 0, 26, -147, 27, 52, (90, 60, 44), WOOD)
    rnd = random.Random(4)
    for i in range(9):
        m.cyl(-146.5, 28.5 + i * 2.8, .8, 14 + i % 2 * 6, 18 + i % 2 * 6, rnd.choice([(220, 90, 60), (90, 170, 110), (240, 200, 90), (110, 150, 220)]), seg=7)
    m.box(-136, 13, 45, -129, 20, 52, (180, 184, 192), METAL)
    for z in (-68, 68):                                       # dışarıdaki banklar
        for x in OUT:
            bench(m, x, z, 0 if z > 0 else math.pi)
    for z in (-34, 0, 34):
        bench(m, 240, z, -math.pi / 2)
    # kaptan köşkü, direk, baca, filikalar
    m.box(84, 40, -50, 160, 45, 50, W)
    m.box(86, 45, -48, 158, 56, 48, (90, 124, 146), GLASS_LIT)
    m.box(80, 56, -54, 166, 60, 54, W, bottom=True, top=(200, 206, 212))
    for z in (-1, 1):
        m.box(110, 40, z * 72 - 22, 140, 52, z * 72 + 22, W, bottom=True)
    m.cyl(104, 0, 1.6, 60, 112, W, seg=8)
    m.box(103, 88, -18, 105, 90, 18, W, bottom=True)
    m.box(98, 98, -9, 101, 101, 9, (210, 214, 220), METAL, True)
    m.ball(104, 114, 0, 2, 2, 2, (255, 90, 70), LAMP, 8, 5)
    for z, c in ((-54, (255, 70, 60)), (54, (90, 240, 120))):
        m.ball(150, 61, z, 2, 2, 2, c, LAMP, 8, 5)
    for h0, h1, c in ((40, 66, (240, 178, 50)), (66, 74, W), (74, 86, (36, 40, 48))):
        m.loft([(h0, -70, 0, 24, 13), (h1, -70, 0, 23.4, 12.6)], 16, c)
    for x in (-20, 40):
        for z in (-1, 1):
            m.ball(x, 47, z * 50, 24, 7, 8, (240, 110, 44), seg=12, rows=6)
            m.box(x - 24, 47, z * 50 - 8.4, x + 24, 48.4, z * 50 + 8.4, W)
            for q in (-16, 16):
                m.box(x + q - 1, 40, z * 50 - 1, x + q + 1, 60, z * 50 + 1, W)
    for x in (-60, 60):                                       # can simidi
        for z in (-1, 1):
            for i in range(12):
                a = i * TAU / 12
                m.ball(x + math.cos(a) * 5, 20 + math.sin(a) * 5, z * 61, 1.6, 1.6, 1.2, (240, 80, 40) if i % 3 else W, seg=6, rows=4)
    m.cyl(-424, 0, .8, 0, 44, W, seg=6)
    for x in (300, 340):
        m.cyl(x, 0, 4, 0, 9, (60, 66, 76), METAL, 10)
        m.cyl(x, 0, 5.4, 9, 11, (60, 66, 76), METAL, 10)
    return m.upload()


ROWS = (-90, -50, -10, 30, 70, 110)
OUT = (-120, -80, 90, 130)


def flag_mesh():
    m = Mesh()
    for i in range(6):
        m.quad((-i * 6, 0, math.sin(i) * 1.5), (-(i + 1) * 6, 0, math.sin(i + 1) * 1.5), (-(i + 1) * 6, 20, math.sin(i + 1) * 1.5), (-i * 6, 20, math.sin(i) * 1.5), (0, 0, 1),
               (240, 190, 60) if i < 2 else (40, 80, 160))
    return m.upload()


def water_mesh():
    m = Mesh()
    S = 13500
    m.quad((-S, 0, -S), (S, 0, -S), (S, 0, S), (-S, 0, S), (0, 1, 0), (38, 104, 146), WATER)
    return m.upload()


def wake_mesh():
    """Köpük izi: geminin arkasında ve burnunda."""
    m = Mesh()
    rnd = random.Random(5)
    for i in range(230):
        t = rnd.random()
        x = STERN - 1500 * t
        z = rnd.choice([rnd.uniform(-70, 70), rnd.choice([-1, 1]) * (90 + t * 330 + rnd.uniform(-14, 14))])
        r = rnd.uniform(5, 15) * (1.15 - t)
        m.quad((x - r * 3, 0, z - r), (x + r * 3, 0, z - r * .7), (x + r * 2.6, 0, z + r), (x - r * 2.5, 0, z + r * .8), (0, 1, 0), (226, 240, 246))
    for i in range(70):
        t = rnd.random()
        x, s, r = BOW - 560 * t, rnd.choice([-1, 1]), rnd.uniform(3, 9)
        z = s * (half(min(BOW - 1, x)) * .92 + 8 + t * 46 + rnd.uniform(0, 12))
        m.quad((x - r * 3, 0, z - r), (x + r * 3, 0, z - r * .7), (x + r * 2.6, 0, z + r), (x - r * 2.5, 0, z + r * .8), (0, 1, 0), (232, 243, 248))
    return m.upload()


def coast_mesh(snow, evs):
    """Uzaktaki kıyılar, adalar, yelkenliler, deniz feneri: uzunluğu COAST, tekrar eder (h=0 su)."""
    m = Mesh()
    rnd = random.Random(21 + snow)
    L = COAST
    g = (226, 233, 241) if snow else (98, 148, 86)

    def isle(x, z, r, h):
        m.loft([(-6, x, z, r * 1.06, r * .76), (6, x, z, r, r * .7)], 16, (214, 196, 150))
        m.loft([(5, x, z, r * .95, r * .66), (h * .55, x, z, r * .6, r * .42), (h, x + r * .1, z, r * .15, r * .1)], 16, g, LEAF)
        for _ in range(9):
            a, k = rnd.uniform(0, TAU), rnd.uniform(.35, .75)
            m.oh = h * (.62 - k * .55)
            tree(m, x + math.cos(a) * r * k, z + math.sin(a) * r * .66 * k, rnd, snow, rnd.random() < .5, 1.5)
            m.oh = 0
    for sd in (-1, 1):                                        # karşı kıyı
        z0 = sd * (5200 if sd < 0 else 4300)
        n = 30
        f = lambda i, k: (60 + 330 * k) * (1 + .5 * math.sin(i * TAU / n * 4 + sd) + .3 * math.sin(i * TAU / n * 9))
        w = lambda i: z0 + sd * 260 * math.sin(i * TAU / n * 3)
        for i in range(n):
            x0, x1 = L * i / n, L * (i + 1) / n
            for (a, ha), (b, hb) in (((0, 0), (160, .12)), ((160, .12), (900, .62)), ((900, .62), (2300, 1.5))):
                p = [(x0, f(i, ha) if ha else -4, w(i) + sd * a), (x1, f(i + 1, ha) if ha else -4, w(i + 1) + sd * a),
                     (x1, f(i + 1, hb), w(i + 1) + sd * b), (x0, f(i, hb), w(i) + sd * b)]
                nn = normal(p[0], p[1], p[3])
                if nn[1] < 0:
                    nn = tuple(-q for q in nn)
                m.quad(*p, nn, (214, 198, 156) if a == 0 and not snow else shade(g, .94 + .03 * (i % 5)))
        for i in range(46):                                   # kıyıdaki evler
            q = rnd.uniform(0, n - 1)
            x, zz = L * q / n, w(q) + sd * rnd.uniform(170, 420)
            h = f(q, .12 + .5 * (abs(zz - w(q)) - 160) / 740) - 6
            s, c = rnd.uniform(26, 44), rnd.choice(evs)
            k = rnd.uniform(50, 120)
            m.box(x - s, h - 30, zz - s, x + s, h + k, zz + s, c)
            m.loft([(h + k, x, zz, s * 1.5, s * 1.5), (h + k + 30, x, zz, 3, 3)], 4, (176, 82, 60))
    for x, z, r, h in ((1500, -2300, 420, 150), (4300, 2100, 300, 120), (6900, -1700, 240, 90), (8000, 2900, 460, 190)):
        isle(x, z, r, h)
    m.at(4300, 2100)                                          # deniz feneri
    for i in range(5):
        m.loft([(100 + i * 26, 60, 0, 17 - i * 1.6, 17 - i * 1.6), (126 + i * 26, 60, 0, 15.4 - i * 1.6, 15.4 - i * 1.6)], 14, (240, 240, 240) if i % 2 else (206, 52, 46))
    m.loft([(230, 60, 0, 13, 13), (233, 60, 0, 13, 13)], 12, (60, 64, 72))
    m.loft([(233, 60, 0, 7, 7), (247, 60, 0, 7, 7)], 10, (255, 236, 160), LAMP)
    m.loft([(247, 60, 0, 10, 10), (258, 60, 0, 1, 1)], 10, (206, 52, 46))
    m.at()
    for x, z, k in ((700, 900, 1.2), (2600, -900, 1.), (3500, 620, .8), (5600, -760, 1.1), (6300, 1300, 1.4), (7700, 700, .9), (8700, -1200, 1.3)):
        c = rnd.choice([(250, 250, 250), (250, 250, 250), (240, 120, 70), (90, 150, 220)])
        m.loft([(-4, x, z, 34 * k, 9 * k), (9 * k, x, z, 44 * k, 13 * k)], 12, (240, 240, 244))
        m.cyl(x, z, 1.2, 9 * k, 130 * k, (200, 190, 170), seg=6)
        m.tri((x - 2, 16 * k, z), (x - 42 * k, 16 * k, z), (x - 2, 126 * k, z), (0, 0, 1), c)
        m.tri((x + 3, 14 * k, z), (x + 40 * k, 12 * k, z), (x + 3, 104 * k, z), (0, 0, 1), shade(c, .94))
    for i in range(6):                                        # şamandıralar
        x, z = 400 + i * 1500, 330 if i % 2 else -330
        c = (220, 50, 44) if i % 2 else (50, 170, 80)
        m.loft([(-6, x, z, 13, 13), (7, x, z, 13, 13), (34, x, z, 3, 3)], 10, c)
        m.ball(x, 38, z, 3, 3, 3, c, LAMP, 8, 5)
    return m.upload()


def harbor_mesh(snow, evs):
    """Rıhtım: gemi x=0'da yanaşık, kara z > PIER tarafında; h=0 güverte hizası."""
    m = Mesh()
    rnd = random.Random(9)
    con = (176, 174, 168)
    m.box(-900, SEA - 30, PIER, 1000, 0, 520, (128, 124, 118), top=con)
    m.box(-900, 0, PIER, 1000, 1.4, PIER + 8, (244, 200, 60))
    for i in range(16):
        m.cyl(-860 + i * 120, PIER + 14, 4, 0, 9, (50, 54, 62), METAL, 9)
        m.box(-890 + i * 120, SEA + 6, PIER - 5, -878 + i * 120, -6, PIER, (34, 34, 38))
    g = (228, 234, 242) if snow else (112, 158, 92)
    m.quad((-7000, -8, 520), (7000, -8, 520), (7000, -8, 9000), (-7000, -8, 9000), (0, 1, 0), g)
    for sd in (-1, 1):                                        # limanın iki yanında kumsal
        a, b = (-7000, -900) if sd < 0 else (1000, 7000)
        m.quad((a, SEA - 4, 330), (b, SEA - 4, 330), (b, -8, 560), (a, -8, 560), (0, .9, -.4), (222, 206, 160))
    m.box(-900, SEA - 30, 500, 1000, -8, 560, (128, 124, 118))
    # yolcu salonu
    m.box(-130, 0, 300, 330, 74, 430, (238, 240, 244))
    m.box(-126, 8, 298, 326, 50, 300, (70, 100, 122), GLASS_LIT)
    m.box(-140, 74, 280, 340, 81, 440, (50, 110, 170), bottom=True)
    for x in range(-110, 330, 70):
        m.cyl(x, 286, 2.4, 0, 74, (220, 222, 228), seg=8)
    for x in (-620, 640):                                     # vinçler
        for z in (190, 290):
            for q in (-50, 50):
                m.box(x + q - 5, 0, z - 5, x + q + 5, 250, z + 5, (236, 130, 40))
        m.box(x - 60, 240, 180, x + 60, 256, 300, (236, 130, 40), bottom=True)
        m.box(x - 8, 256, -40, x + 8, 272, 400, (236, 130, 40), bottom=True)
        m.box(x - 24, 214, 226, x + 24, 240, 262, (90, 124, 146), GLASS_LIT)
        m.box(x - 1, 90, 60, x + 1, 256, 62, (50, 50, 56))
    for i in range(34):                                       # konteynerler
        x = rnd.choice([rnd.uniform(-870, -300), rnd.uniform(420, 900)])
        z, h = 330 + rnd.randrange(4) * 40, rnd.randrange(3) * 34
        c = rnd.choice([(190, 60, 50), (50, 100, 170), (230, 160, 50), (60, 140, 90), (150, 156, 164)])
        for q in range(0, h + 1, 34):
            m.box(x - 62, q, z - 16, x + 62, q + 33, z + 16, c, METAL)
    for i in range(12):
        x = -560 + i * 100
        m.cyl(x, 262, 1.6, 0, 86, (70, 76, 88), METAL, 7)
        m.box(x - 9, 84, 250, x + 9, 87, 262, (255, 238, 180), LAMP, True)
    for i in range(130):                                      # arkadaki şehir
        x, z = rnd.uniform(-2600, 2700), rnd.uniform(640, 2300)
        w, h = rnd.uniform(40, 80), rnd.choice([90, 130, 130, 170, 250, 330])
        c = rnd.choice(evs + [(224, 226, 230)])
        m.box(x - w, -8, z - 50, x + w, h, z + 50, c, top=(150, 90, 74))
        for q in range(26, int(h) - 20, 42):
            m.box(x - w + 8, q, z - 51, x + w - 8, q + 18, z - 50, (100, 134, 156), GLASS_LIT)
    for i in range(70):
        m.oh = -8
        tree(m, rnd.uniform(-3000, 3000), rnd.uniform(570, 1700), rnd, snow, rnd.random() < .3, 1.4)
    m.oh = 0
    for i in range(12):
        a = -6500 + i * 1180
        m.loft([(-60, a, 5200, 1100, 700), (rnd.uniform(420, 900), a + 80, 5400, 60, 60)], 10, (218, 226, 238) if snow else (108, 142, 112), LEAF)
    # mendirek ve fener
    for i in range(34):
        x = 1050 + i * 34
        m.ball(x, SEA + 4, -560 + rnd.uniform(-16, 16) + i * 3, 34, 26, 30, (132, 130, 128), seg=7, rows=5, jit=.2)
    m.loft([(SEA, 2230, -450, 22, 22), (90, 2230, -450, 15, 15)], 12, (230, 60, 50))
    m.loft([(90, 2230, -450, 10, 10), (106, 2230, -450, 10, 10)], 10, (255, 236, 160), LAMP)
    return m.upload()


def gangway_mesh():
    """Gemi ile rıhtım arasındaki köprü."""
    m = Mesh()
    m.box(-12, -1, HALF - 6, 12, 1.2, PIER + 14, (150, 154, 162), METAL, True)
    for x in (-12, 11):
        for h in (7, 14):
            m.box(x, h, HALF - 6, x + 1, h + 1, PIER + 14, (246, 246, 250))
        for z in range(HALF - 6, PIER + 14, 10):
            m.box(x, 0, z, x + 1, 15, z + 1, (246, 246, 250))
    return m.upload()


def gull_mesh():
    """Martı: bir kanat (diğeri aynalanır) ve gövde ayrı."""
    b = Mesh()
    b.ball(0, 0, 0, 7, 2.2, 2.2, (250, 250, 252), seg=8, rows=5)
    b.ball(6.4, 1.4, 0, 2.2, 1.8, 1.6, (252, 252, 254), seg=7, rows=5)
    b.box(8.2, .8, -.4, 10.8, 1.5, .4, (244, 180, 50))
    b.quad((-6, 0, -1.4), (-6, 0, 1.4), (-10.5, 0, 2.6), (-10.5, 0, -2.6), (0, 1, 0), (236, 238, 242))
    w = Mesh()
    w.quad((3, 0, 0), (-2.6, 0, 0), (-3.4, 0, 9), (1.6, 0, 9), (0, 1, 0), (206, 212, 222))
    w.quad((1.6, 0, 9), (-3.4, 0, 9), (-5.6, -1.4, 17), (-3, -1.2, 17.4), (0, 1, 0), (150, 158, 172))
    return b.upload(), w.upload()


def road_mesh(snow, sea, evs):
    """Bölünmüş yolun tekrar eden parçası (uzunluk ROAD). Gidiş şeritleri z=30 ve z=78."""
    m = Mesh()
    rnd = random.Random(31 + snow + 2 * sea)
    L = ROAD
    g = (230, 236, 244) if snow else (116, 162, 86)
    for s in (-1, 1):
        z0, z1 = sorted((6 * s, 104 * s))
        m.quad((0, 0, z0), (L, 0, z0), (L, 0, z1), (0, 0, z1), (0, 1, 0), (70, 73, 80))
        a, b = sorted((104 * s, 124 * s))
        m.quad((0, -.4, a), (L, -.4, a), (L, -.4, b), (0, -.4, b), (0, 1, 0), (142, 136, 126))
        for z in (8.5 * s, 101 * s):
            m.quad((0, .25, z - .9), (L, .25, z - .9), (L, .25, z + .9), (0, .25, z + .9), (0, 1, 0), (240, 240, 236))
        for x in range(0, L, 70):
            m.quad((x, .25, 54 * s - .9), (x + 34, .25, 54 * s - .9), (x + 34, .25, 54 * s + .9), (x, .25, 54 * s + .9), (0, 1, 0), (240, 240, 236))
        m.box(0, 5, 116 * s - .8, L, 10, 116 * s + .8, (186, 190, 198), METAL, True)
        for x in range(0, L, 60):
            m.box(x, -2, 116 * s - 1, x + 2, 10, 116 * s + 1, (150, 154, 162), METAL)
    m.box(0, 0, -6, L, 1, 6, (150, 150, 146), top=g)
    m.box(0, 1, -2.4, L, 11, 2.4, (196, 194, 188))
    for x in range(0, L, 350):                                # orta refüj lambaları
        m.cyl(x + 40, 0, 1.6, 0, 118, (112, 118, 128), METAL, 7)
        for s in (-1, 1):
            m.quad((x + 39, 117, 0), (x + 41, 117, 0), (x + 41, 121, 34 * s), (x + 39, 121, 34 * s), (0, 1, 0), (112, 118, 128))
            m.box(x + 35, 118.6, 34 * s - 7, x + 45, 121, 34 * s + 7, (255, 238, 190), LAMP, True)

    def hh(x, z):
        k = max(0, abs(z) - 230) / 900
        return -3 + k * 120 * (1 + .7 * math.sin(x * TAU / L * 3 + z * .004) + .5 * math.sin(x * TAU / L * 7 + 1.3))
    zs, n = [124, 230, 400, 640, 1000, 1500, 2300], 26
    for s in (-1, 1):
        wet = sea and s > 0
        zz = [s * z for z in (zs if not wet else [124, 220])]
        if wet:
            m.quad((0, -14, 200), (L, -14, 200), (L, -14, 5200), (0, -14, 5200), (0, 1, 0), (44, 112, 150), WATER)
            m.quad((0, -3, 210), (L, -3, 210), (L, -16, 300), (0, -16, 300), (0, .95, .2), (224, 208, 162))
        for a, b in zip(zz, zz[1:]):
            for i in range(n):
                x0, x1 = L * i / n, L * (i + 1) / n
                p = (x0, hh(x0, a), a), (x1, hh(x1, a), a), (x1, hh(x1, b), b), (x0, hh(x0, b), b)
                k = normal(p[0], p[1], p[3])
                if k[1] < 0:
                    k = tuple(-q for q in k)
                m.quad(*p, k, shade(g, .95 + .07 * ((i * 7 + int(abs(a))) % 5) / 5))
        if wet:
            for i in range(16):
                m.oh = -3
                tree(m, rnd.uniform(0, L), rnd.uniform(140, 200), rnd, snow, rnd.random() < .3, 1.)
            continue
        for i in range(80):
            x, z = rnd.uniform(0, L), s * rnd.uniform(160, 1100)
            m.oh = hh(x, z) - 1
            tree(m, x, z, rnd, snow, rnd.random() < .4, rnd.uniform(1., 1.7))
        for i in range(9):
            x, z = 200 + i * 460 + rnd.uniform(-90, 90), s * rnd.uniform(270, 620)
            y, k0 = hh(x, z), m.at
            m.at = lambda ax=0., az=0., an=0., h=0., y=y: k0(ax, az, an, y + h)
            house(m, (x - 52, z - 38, x + 52, z + 38), rnd.choice(evs), rnd.choice([(170, 74, 56), (110, 84, 74), (84, 98, 124)]), rnd)
            del m.at
            m.at()
    m.oh = 0
    for i in range(16):
        a = i / 16 * L
        for z in (-3000, 3000):
            if z > 0 and sea:
                continue
            m.loft([(-60, a, z, 520, 520), (rnd.uniform(320, 700), a + 60, z, 30, 30)], 9, (214, 224, 236) if snow else (116, 144, 124), LEAF)
    return m.upload()


def gantry_mesh(atlas, name, sub):
    """Yol üstü yeşil tabela."""
    m, t = Mesh(), Mesh()
    for z in (4, 112):
        m.cyl(0, z, 2.6, 0, 132, (150, 154, 162), METAL, 8)
    m.box(-2, 124, 4, 2, 128, 112, (150, 154, 162), METAL, True)
    m.box(-1.6, 86, 16, 1.6, 122, 100, (20, 96, 62), bottom=True)
    uv = atlas.add(name, sub, (20, 110, 70))
    t.quad((-1.9, 87, 17), (-1.9, 87, 99), (-1.9, 121, 99), (-1.9, 121, 17), (-1, 0, 0), (255, 255, 255), MAT, uv)
    return m.upload(), t.upload()
