# -*- coding: utf-8 -*-
"""Evin içi (iki kat, mobilya), apartman ve şehir çıkış yolu modelleri. 14 birim = 1 metre."""
import math, random
from motor3d import *
from motor3d import shade, window, door, facade
from motor3d import MAT, GLASS_LIT, GLASS, LAMP, LEAF, WOOD, METAL, Mesh, TAU

X, Z, FH = 260, 180, 50                                       # evin eni, boyu, kat yüksekliği
ST = (118, 208, 8, 34)                                        # merdiven: x0 (üst), x1 (alt), z0, z1
TVX, TVZ = 5, 92                                              # televizyonun yeri (sol duvar)
SLOTS = [(62, 9), (76, 9), (104, 9), (118, 9), (62, 3), (118, 3)]
COL = {"PS1": (168, 168, 172), "PS2": (40, 42, 52), "PS3": (26, 26, 30), "PS4": (34, 36, 44), "PS5": (240, 242, 248), "PS6": (90, 110, 230),
       "Xbox": (44, 60, 44), "Xbox 360": (226, 228, 226), "Xbox One": (30, 30, 32), "Xbox Series X": (22, 26, 24)}
# yürünmeyen yerler: (x0, z0, x1, z1)
DOWN = [(0, 54, 17, 130), (58, 66, 80, 118), (32, 80, 46, 104), (14, 0, 74, 12), (240, 44, X, 126), (150, 104, 196, 136), (0, 0, 14, 14), (0, 150, 16, 180)]
UP = [(0, 74, 64, 126), (0, 58, 14, 74), (0, 126, 14, 142), (20, 164, 92, 180), (236, 70, X, 130), (212, 88, 230, 108), (240, 160, X, 180), (30, 0, 90, 12)]


def screen_size(big):
    return (54, 30) if big else (42, 24)


def tv_quad(big):
    """Ekranın kendisi; resmi oyun çizer."""
    w, h = screen_size(big)
    t = Mesh()
    h0 = 17
    t.quad((TVX, h0, TVZ + w / 2), (TVX, h0, TVZ - w / 2), (TVX, h0 + h, TVZ - w / 2), (TVX, h0 + h, TVZ + w / 2), (1, 0, 0), (255, 255, 255), MAT, ((0, 1), (1, 1), (1, 0), (0, 0)))
    return t.upload()


def chair(m, x, z, a, c=(176, 122, 74)):
    m.at(x, z, a)
    for q in (-4, 3):
        for k in (-4, 3):
            m.box(q, 0, k, q + 1, 6.5, k + 1, c, WOOD)
    m.box(-4.6, 6.5, -4.6, 4.6, 7.6, 4.6, shade(c, 1.1), WOOD, True)
    m.box(-4.6, 7.6, -4.6, -3.6, 17, 4.6, c, WOOD)
    m.at()


def lamp(m, x, z, h):
    m.box(x - 9, h - 1, z - 9, x + 9, h, z + 9, (255, 246, 222), LAMP, True)
    m.box(x - 10, h - .6, z - 10, x + 10, h, z + 10, (230, 226, 216), bottom=True)


def plant(m, x, z, h, rnd):
    m.loft([(h, x, z, 3.4, 3.4), (h + 7, x, z, 4.6, 4.6)], 10, (206, 120, 78))
    for i in range(11):
        a, r = rnd.uniform(0, TAU), rnd.uniform(1, 5)
        m.ball(x + math.cos(a) * r, h + 10 + rnd.uniform(0, 11), z + math.sin(a) * r, 2.6, 4, 2.6, shade((74, 146, 74), rnd.uniform(.8, 1.2)), LEAF, 6, 4)


def frame(m, x, z, a, w, h, h0, rnd):
    """Duvar resmi: kendi çizdiğimiz manzara."""
    m.at(x, z, a)
    m.box(-w / 2 - 1, h0 - 1, 0, w / 2 + 1, h0 + h + 1, .8, (70, 50, 38), WOOD)
    m.box(-w / 2, h0, .8, w / 2, h0 + h, 1., rnd.choice([(150, 200, 230), (240, 196, 140), (190, 170, 220)]))
    m.box(-w / 2, h0, 1., w / 2, h0 + h * .35, 1.1, (90, 150, 110))
    m.ball(w * .2, h0 + h * .68, 1., 2, 2, .3, (255, 226, 120), seg=9, rows=5)
    m.at()


def house_mesh(own, snow):
    """own: sahip olunan eşyaların adları."""
    m = Mesh()
    rnd = random.Random(8)
    wall, wall2 = (236, 226, 208), (206, 218, 230)
    U = FH
    # zemin ve ara kat (merdiven boşluğu açık)
    for i in range(18):
        m.box(0, -2, i * 10, X, 0, i * 10 + 9.8, shade((186, 140, 94), .94 + .04 * (i % 4)), WOOD)
    m.box(0, -2.2, 0, X, -.2, Z, (120, 86, 58))
    for x0, z0, x1, z1 in ((0, 0, ST[0], ST[3]), (ST[1], 0, X, ST[3]), (0, ST[3], X, Z), (ST[0], 0, ST[1], ST[2])):
        m.box(x0, U - 3, z0, x1, U, z1, (240, 238, 232), WOOD, True, top=(202, 170, 128))
    # duvarlar: dış yüz görünmez, sadece içi
    sky = (206, 228, 246)
    for f, c in ((0, wall), (1, wall2)):
        a, b = f * U, f * U + U - 3
        m.quad((0, a, 0), (X, a, 0), (X, b, 0), (0, b, 0), (0, 0, 1), c)
        m.quad((0, a, Z), (X, a, Z), (X, b, Z), (0, b, Z), (0, 0, -1), c)
        m.quad((0, a, 0), (0, a, Z), (0, b, Z), (0, b, 0), (1, 0, 0), shade(c, .97))
        m.quad((X, a, 0), (X, a, Z), (X, b, Z), (X, b, 0), (-1, 0, 0), shade(c, .97))
        for q in ((0, 0, X, .6), (0, Z - .6, X, Z), (0, 0, .6, Z), (X - .6, 0, X, Z)):
            m.box(q[0], a, q[1], q[2], a + 3, q[3], (248, 248, 246))
    m.quad((0, 2 * U - 3, 0), (X, 2 * U - 3, 0), (X, 2 * U - 3, Z), (0, 2 * U - 3, Z), (0, -1, 0), (246, 246, 244))

    def win(x, z, a, w, h0, h):                               # pencere, dışarısı aydınlık
        m.at(x, z, a)
        m.box(-w / 2 - 1.4, h0 - 1.4, 0, w / 2 + 1.4, h0 + h + 1.4, .8, (250, 250, 250))
        m.quad((-w / 2, h0, .9), (w / 2, h0, .9), (w / 2, h0 + h, .9), (-w / 2, h0 + h, .9), (0, 0, 1), sky, GLASS_LIT)
        m.box(-.4, h0, .9, .4, h0 + h, 1.5, (250, 250, 250))
        for s in (-1, 1):                                     # perde
            for i in range(4):
                q = s * (w / 2 + 3 - i * 2.4)
                m.box(q - 1.2, h0 - 7, 1.4 + i % 2 * .7, q + 1.2, h0 + h + 3, 2.6 + i % 2 * .7, (214, 120, 84) if h0 < U else (92, 124, 176))
        m.cyl(0, 0, .1, 0, .1, (90, 70, 50), seg=4)
        m.box(-w / 2 - 6, h0 + h + 3, 1.4, w / 2 + 6, h0 + h + 4, 2.4, (110, 78, 52), WOOD)
        m.at()
    win(60, Z, math.pi, 40, 16, 20)
    win(190, Z, math.pi, 34, 16, 20)
    win(X, 150, math.pi / 2, 26, 16, 20)
    win(60, 0, 0, 34, U + 16, 20)
    win(150, Z, math.pi, 40, U + 16, 20)
    win(0, 150, -math.pi / 2, 24, U + 16, 20)
    # sokak kapısı
    m.at(120, Z, math.pi)
    door(m, 0, 0, 16, 32, (150, 70, 50))
    m.at()
    m.box(104, 0, Z - 26, 136, .4, Z - 6, (120, 74, 60))
    # merdiven
    n = 12
    for i in range(n):
        xa, xb = ST[1] - (i + 1) * (ST[1] - ST[0]) / n, ST[1] - i * (ST[1] - ST[0]) / n
        h = (i + 1) * U / n
        m.box(xa, 0 if i < 5 else h - 9, ST[2], xb, h, ST[3], (232, 226, 214), bottom=True, top=(170, 118, 76))
        m.box(xb - 1, h - 1.2, ST[2], xb + .8, h, ST[3], (150, 100, 64), WOOD)
        m.box((xa + xb) / 2 - .5, h, ST[3] - 1, (xa + xb) / 2 + .5, h + 14, ST[3], (246, 246, 246))
        m.box(xa, h + 12.6, ST[3] - 1.4, xb, h + 16, ST[3] + .4, (150, 100, 64), WOOD, True)
    for x in range(ST[0], ST[1] + 1, 9):                      # üst katta boşluğun korkuluğu
        m.box(x - .5, U, ST[3] + 1, x + .5, U + 14, ST[3] + 2, (246, 246, 246))
    m.box(ST[0], U + 14, ST[3] + .4, ST[1] + 1, U + 15.6, ST[3] + 2.6, (150, 100, 64), WOOD, True)
    for z in range(ST[2], ST[3] + 1, 7):
        m.box(ST[1] + 1, U, z - .5, ST[1] + 2, U + 14, z + .5, (246, 246, 246))
    m.box(ST[1] + .4, U + 14, ST[2] - 4, ST[1] + 2.6, U + 15.6, ST[3] + 2.6, (150, 100, 64), WOOD, True)
    # ---- salon
    m.box(22, 0, 56, 96, .5, 128, (176, 62, 58))
    m.box(25, .5, 59, 93, .7, 125, (226, 200, 160))
    m.box(1, 0, 54, 16, 12, 130, (92, 66, 50), WOOD, top=(112, 82, 62))       # TV ünitesi
    for z in (56, 80, 105):
        m.box(16, 2, z, 16.4, 10, z + 22, (70, 50, 38), WOOD)
    w, h = screen_size("LED televizyon" in own)
    m.box(1, 15.6, TVZ - w / 2 - 1.2, TVX - .3, 17 + h + 1.2, TVZ + w / 2 + 1.2, (18, 18, 22), METAL, True)
    m.box(3, 12, TVZ - 8, 11, 12.8, TVZ + 8, (28, 28, 32), METAL)
    m.box(4, 12, TVZ - 1.5, 6, 16, TVZ + 1.5, (28, 28, 32), METAL)
    i = 0
    for g in own:                                             # konsollar televizyonun altında
        if g in COL and i < len(SLOTS):
            z, x = SLOTS[i]
            tall = g in ("PS5", "Xbox Series X")
            c = COL[g]
            if tall:
                m.box(x - 3, 12, z - 2.4, x + 3, 21, z + 2.4, c, top=shade(c, .8))
                m.box(x + 3, 13, z - .4, x + 3.2, 20, z + .4, (110, 190, 255), LAMP)
            else:
                m.box(x - 3.6, 12, z - 5, x + 3.6, 14.8, z + 5, c, top=shade(c, 1.12))
                m.box(x + 3.6, 13, z - 4, x + 3.8, 13.5, z + 1, shade(c, .5))
                m.box(x + 3.6, 13, z + 3, x + 3.9, 13.8, z + 4, (90, 255, 130), LAMP)
                if g == "PS1":                                # yuvarlak kapaklı eski konsol
                    m.cyl(x, z, 2.6, 14.8, 15.2, shade(c, .86), seg=14)
            m.box(x + 5, 12, z - 2.4, x + 7, 13, z + 2.4, shade(c, .7))       # kol
            i += 1
    sofa = (70, 104, 150)
    m.box(62, 0, 66, 80, 7, 118, shade(sofa, .85))
    for z in (69, 85.5, 102):
        m.box(60, 7, z, 74, 10.4, z + 15.4, sofa)
        m.box(73, 9, z, 79, 21, z + 15.4, shade(sofa, 1.08))
    for z in (64, 116):
        m.box(60, 0, z, 80, 14, z + 4, shade(sofa, .95))
    for z, c in ((72, (240, 180, 70)), (110, (226, 100, 80))):
        m.ball(70, 13.5, z, 2.2, 4.4, 4.4, c, seg=8, rows=6)
    m.box(33, 7, 81, 45, 8.2, 103, (186, 132, 84), WOOD, True)
    for x in (34, 43):
        for z in (82, 101):
            m.box(x, 0, z, x + 1.2, 7, z + 1.2, (110, 76, 50), WOOD)
    m.box(37, 8.2, 86, 41, 8.8, 90, (40, 40, 46))             # kumanda ve kupa
    m.cyl(40, 97, 1.3, 8.2, 11, (240, 240, 244), seg=9)
    m.box(16, 0, 1, 72, 42, 10, (120, 82, 54), WOOD)          # kitaplık
    for k in range(4):
        m.box(18, 2 + k * 10, 9.6, 70, 10.6 + k * 10, 10.2, (70, 48, 34))
        x = 19.
        while x < 67:
            b = rnd.uniform(1.4, 2.8)
            m.box(x, 2 + k * 10, 8, x + b, 2 + k * 10 + rnd.uniform(5.6, 8), 11, rnd.choice([(190, 60, 54), (60, 110, 170), (230, 180, 80), (80, 140, 96), (236, 232, 220), (120, 80, 140)]))
            x += b + rnd.choice([.1, .1, 1.6])
    plant(m, 8, 164, 0, rnd)
    plant(m, 7, 8, 0, rnd)
    frame(m, 96, 0, 0, 22, 15, 20, rnd)
    lamp(m, 48, 92, U - 3)
    lamp(m, 180, 100, U - 3)
    # ---- mutfak
    c = (238, 240, 242)
    m.box(242, 0, 46, X, 14, 126, c, top=(70, 74, 82))
    for z in range(47, 104, 16):
        m.box(241.4, 1.5, z, 242, 12.6, z + 14.4, (214, 220, 226))
        m.box(240.6, 10.6, z + 4, 241.4, 11.4, z + 10, (150, 154, 160), METAL)
        m.box(248, 27, z, X, 42, z + 15, (214, 220, 226))
    m.box(246, 14, 48, 256, 14.4, 60, (40, 44, 50), METAL)    # evye ve musluk
    m.cyl(257, 54, .6, 14, 20, (200, 204, 210), METAL, 6)
    m.box(252, 19.4, 53.5, 257, 20.4, 54.5, (200, 204, 210), METAL)
    m.box(243, 14, 78, 258, 14.6, 94, (24, 24, 28), GLASS)    # ocak
    for x, z in ((247, 82), (254, 82), (247, 90), (254, 90)):
        m.cyl(x, z, 2.4, 14.6, 15, (60, 60, 66), METAL, 10)
    m.loft([(15, 247, 82, 3, 3), (19, 247, 82, 3.2, 3.2)], 10, (200, 70, 60), METAL)
    m.box(238, 0, 104, X, 38, 126, (206, 210, 216), METAL)    # buzdolabı
    m.box(237.4, 14, 106, 238, 14.6, 124, (120, 124, 130))
    for h0 in (6, 17):
        m.box(236.8, h0, 108, 237.6, h0 + 7, 109, (110, 114, 120), METAL)
    m.box(152, 11, 106, 194, 12.4, 134, (190, 140, 92), WOOD, True)           # yemek masası
    for x in (154, 190):
        for z in (108, 131):
            m.box(x, 0, z, x + 1.8, 11, z + 1.8, (130, 90, 60), WOOD)
    for x in (163, 183):
        chair(m, x, 101, math.pi / 2)
        chair(m, x, 139, -math.pi / 2)
    m.loft([(12.4, 173, 120, 2, 2), (15.4, 173, 120, 5, 5)], 12, (236, 236, 232))
    for i, q in enumerate(((224, 60, 54), (240, 190, 60), (120, 180, 70))):
        m.ball(171 + i * 2, 16, 119 + i % 2 * 2, 1.7, 1.7, 1.7, q, seg=7, rows=5)
    if "Bisiklet" in own:
        for x in (206, 226):
            m.at(x, 170, 0, 7)
            for i in range(14):
                a = i * TAU / 14
                m.ball(math.cos(a) * 6.4, math.sin(a) * 6.4, 0, 1.6, 1.6, .6, (30, 30, 34), seg=5, rows=3)
            m.at()
        for a, b in (((206, 7), (214, 16)), ((214, 16), (224, 17)), ((224, 17), (226, 7)), ((206, 7), (217, 7)), ((217, 7), (224, 17)), ((217, 7), (213, 18))):
            for i in range(9):
                k = i / 8
                m.ball(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, 170, .9, .9, .7, (210, 60, 50), METAL, 5, 3)
        m.box(210, 18, 168.6, 216, 19.2, 171.4, (30, 30, 34))
        m.box(223, 19, 165, 224.4, 20, 175, (60, 62, 68), METAL)
    # ---- üst kat: yatak odası
    m.box(20, U, 66, 110, U + .5, 140, (74, 96, 146))
    m.box(23, U + .5, 69, 107, U + .7, 137, (206, 214, 232))
    m.box(0, U, 74, 64, U + 6, 126, (130, 90, 60), WOOD)
    m.box(0, U, 72, 3, U + 22, 128, (112, 76, 50), WOOD)
    m.box(3, U + 6, 76, 63, U + 11, 124, (246, 246, 246))
    m.box(24, U + 6.4, 75, 64.4, U + 12.4, 125, (92, 124, 186))
    m.box(20, U + 11, 75, 27, U + 13, 125, (240, 240, 246))
    for z in (88, 112):
        m.ball(12, U + 12.4, z, 7, 2.6, 9, (252, 252, 252), seg=10, rows=6)
    for z in (60, 128):
        m.box(1, U, z, 13, U + 9, z + 12, (130, 90, 60), WOOD, top=(170, 124, 84))
        m.cyl(7, z + 6, 1, U + 9, U + 14, (200, 170, 100), METAL, 6)
        m.loft([(U + 13, 7, z + 6, 4, 4), (U + 19, 7, z + 6, 2.6, 2.6)], 10, (255, 236, 186), LAMP)
    m.box(22, U, 166, 90, U + 40, Z, (150, 106, 70), WOOD)     # gardırop
    for x in (24, 46.5, 69):
        m.box(x, U + 2, 165.2, x + 20.5, U + 38, 166, (176, 128, 86), WOOD)
        m.box(x + 17, U + 18, 164.6, x + 18, U + 24, 165.2, (210, 212, 218), METAL)
    m.box(238, U + 11, 72, X, U + 12.4, 128, (224, 226, 230), bottom=True)    # çalışma masası
    for z in (73, 125):
        m.box(239, U, z, X - 2, U + 11, z + 2, (120, 124, 132), METAL)
    m.box(254, U + 13, 84, 256, U + 29, 114, (22, 22, 26), METAL, True)       # bilgisayar ekranı
    m.box(253.8, U + 14, 85, 254, U + 28, 113, (110, 180, 240), LAMP)
    m.box(243, U + 12.4, 90, 248, U + 13, 106, (50, 52, 58))
    if "Dizüstü bilgisayar" in own:
        m.box(242, U + 12.4, 74, 250, U + 13, 83, (180, 184, 190), METAL)
        m.box(249, U + 13, 74, 250, U + 20, 83, (180, 184, 190), METAL)
        m.box(248.8, U + 13.6, 74.8, 249, U + 19.4, 82.2, (150, 220, 190), LAMP)
    m.at(221, 98, 0, U)                                # oyuncu koltuğu
    m.cyl(0, 0, 1, 2, 7, (60, 62, 68), METAL, 7)
    m.cyl(0, 0, 6, .8, 2, (36, 38, 44), seg=12)
    m.box(-5.4, 7, -5.6, 5.4, 9.4, 5.6, (34, 36, 44), bottom=True)
    m.box(-6.4, 9, -5.4, -4, 25, 5.4, (34, 36, 44))
    m.box(-4, 10, -1.6, -3.8, 24, 1.6, (220, 60, 60))
    m.at()
    m.box(32, U, 1, 88, U + 12, 11, (240, 240, 240), top=(214, 206, 190))     # komodin
    if "Tüplü televizyon" in own:
        m.box(66, U + 12, 1, 84, U + 26, 11, (92, 74, 60), WOOD)
        m.box(68, U + 14, 11, 79, U + 24, 11.6, (120, 150, 140), GLASS_LIT)
    if "Gitar" in own:
        m.at(104, 8, 0, U)
        m.ball(0, 6, 0, 5, 6, 1.6, (196, 120, 60), WOOD, 12, 7)
        m.ball(0, 13, 0, 3.8, 4.4, 1.5, (196, 120, 60), WOOD, 12, 7)
        m.ball(0, 9, 1.4, 1.6, 1.6, .4, (30, 24, 20), seg=9, rows=4)
        m.box(-.8, 14, -.4, .8, 32, 1.6, (90, 60, 42), WOOD)
        m.box(-1.4, 32, -.4, 1.4, 36, 1.4, (60, 40, 30), WOOD)
        m.at()
    plant(m, 250, 170, U, rnd)
    frame(m, X, 40, math.pi / 2, 26, 17, U + 18, rnd)
    frame(m, 0, 100, -math.pi / 2, 24, 15, U + 26, rnd)
    lamp(m, 90, 100, 2 * U - 3)
    lamp(m, 200, 110, 2 * U - 3)
    return m.upload()


# ------------------------------------------------------------------ şehir
def apartment(m, r, wall, fl, rnd):
    """Balkonlu apartman."""
    x0, z0, x1, z1 = r
    H = 4 + fl * 40
    m.at()
    m.box(x0 - 2, 0, z0 - 2, x1 + 2, 5, z1 + 2, (140, 138, 134))
    m.box(x0, 2, z0, x1, H, z1, wall, top=(120, 122, 128))
    for q in ((x0, z0, x1, z0 + 2), (x0, z1 - 2, x1, z1), (x0, z0, x0 + 2, z1), (x1 - 2, z0, x1, z1)):
        m.box(q[0], H, q[1], q[2], H + 6, q[3], shade(wall, .9))
    m.box((x0 + x1) / 2 - 12, H, z0 + 14, (x0 + x1) / 2 + 12, H + 18, z0 + 40, shade(wall, .8))
    trim = rnd.choice([(200, 90, 60), (70, 110, 150), (90, 130, 100), (120, 100, 90)])
    for side in "SNEW":
        ox, oz, a, ln = facade(r, side)
        m.at(ox, oz, a)
        for f in range(fl):
            h = 6 + f * 40
            m.box(0, h + 33, 0, ln, h + 34.6, .7, shade(wall, .86))
            if side in "SN":
                for x in (ln * .22, ln * .78):
                    window(m, x, h + 11, 20, 17, rnd)
                    if f and side == "S":
                        m.box(x - 17, h + 1, 0, x + 17, h + 2.6, 11, (222, 220, 214), bottom=True)
                        m.box(x - 17, h + 2.6, 10, x + 17, h + 13, 11, trim)
                        for q in (-17, 16):
                            m.box(x + q, h + 2.6, 0, x + q + 1, h + 13, 11, trim)
                if f or side == "N":
                    window(m, ln / 2, h + 11, 14, 17, rnd)
            else:
                window(m, ln / 2, h + 11, 16, 17, rnd)
        if side == "S":
            door(m, ln / 2, 3, 18, 30, (90, 110, 130), True)
            m.box(ln / 2 - 16, 36, 0, ln / 2 + 16, 38, 14, trim, bottom=True)
    m.at()


def exit_road(m, t, uv, ww, ez, coast, snow):
    """Şehir çıkışı: doğuya uzanan yol ve yeşil tabela."""
    x0, x1 = ww - 2, ww + 1500
    g = (72, 75, 82)
    m.quad((x0, .12, ez - 55), (x1, .12, ez - 55), (x1, .12, ez + 55), (x0, .12, ez + 55), (0, 1, 0), g)
    if coast:
        m.box(ww, -40, ez - 62, x1, 0, ez + 62, (170, 168, 162))
        for x in range(int(ww) + 160, int(x1), 260):
            m.box(x, -60, ez - 70, x + 26, -2, ez + 70, (150, 148, 142))
    for z in (-52, 52):
        m.box(ww + 16, .12, ez + z - .8, x1, .3, ez + z + .8, (240, 240, 236))
    for x in range(int(ww), int(x1), 40):
        m.box(x, .12, ez - 1, x + 22, .3, ez + 1, (232, 210, 110))
    for z in (-58, 58):
        m.box(ww + 14, 5, ez + z - .8, x1, 10, ez + z + .8, (196, 200, 208), METAL, True)
        for x in range(int(ww) + 16, int(x1), 50):
            m.box(x, 0, ez + z - 1, x + 2, 10, ez + z + 1, (150, 154, 162), METAL)
    for x in range(int(ww) + 90, int(x1), 300):
        m.cyl(x, ez + 64, 1.6, 0, 96, (112, 118, 128), METAL, 7)
        m.box(x - 1, 95, ez + 30, x + 1, 97, ez + 64, (112, 118, 128), METAL, True)
        m.box(x - 5, 93.6, ez + 28, x + 5, 95.4, ez + 42, (255, 238, 190), LAMP, True)
    gx = ww + 150
    for z in (-62, 62):
        m.cyl(gx, ez + z, 2.6, 0, 108, (150, 154, 162), METAL, 8)
    m.box(gx - 2, 100, ez - 62, gx + 2, 104, ez + 62, (150, 154, 162), METAL, True)
    m.box(gx - 1.6, 62, ez - 50, gx + 1.6, 98, ez + 50, (20, 96, 62), bottom=True)
    t.quad((gx - 1.9, 63, ez - 49), (gx - 1.9, 63, ez + 49), (gx - 1.9, 97, ez + 49), (gx - 1.9, 97, ez - 49), (-1, 0, 0), (255, 255, 255), MAT, uv)
