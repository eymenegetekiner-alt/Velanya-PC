# -*- coding: utf-8 -*-
"""Yolcu uçağının kokpiti (yardımcı pilotla) ve geminin kaptan köşkü. Kamera (0, 0, 0)."""
import math
from motor3d import *
from motor3d import shade
from motor3d import LAMP, METAL, WOOD, Mesh, TAU

NAVY, SHIRT, SKIN, GOLDC = (28, 38, 74), (240, 242, 248), (225, 180, 140), (232, 190, 80)


def crew(m, x, z, h, hair=(60, 42, 34), look=0.):
    """Oturan mürettebat: üniforma, apolet, şapka ve kulaklık."""
    m.at(x, z, 0., h)
    m.ball(0, 9, 0, 3.4, 6.6, 4.6, SHIRT, seg=12, rows=8)
    m.box(-2.6, 0, -4, 7, 3.6, -.8, NAVY)
    m.box(-2.6, 0, .8, 7, 3.6, 4, NAVY)
    m.box(3.1, 5.4, -.7, 3.6, 13, .7, NAVY)                   # kravat
    for q in (-1, 1):
        m.box(-1.4, 13.6, q * 3.2 - 1.2, 1.4, 14.4, q * 3.2 + 1.2, NAVY)
        for k in (-.7, .1, .9):
            m.box(k - .2, 14.4, q * 3.2 - 1.2, k + .1, 14.6, q * 3.2 + 1.2, GOLDC, METAL)
        for i in range(6):                                    # kollar öne uzanır
            t = i / 5
            m.ball(1 + 7 * t, 11.6 - 5 * t + 2 * t * t, q * (4.6 - 1.4 * t), 1.5, 1.5, 1.5, SHIRT if i < 5 else SKIN, seg=7, rows=5)
    m.cyl(0, 0, 1.5, 14, 17, SKIN, seg=9)
    m.at()
    c, n = math.cos(look), math.sin(look)
    p = lambda a, b: (x + a * c - b * n, z + a * n + b * c)
    m.ball(x, h + 19.4, z, 2.9, 3.5, 2.7, SKIN, seg=12, rows=9)
    a, b = p(-.7, 0)
    m.ball(a, h + 20.2, b, 2.9, 3.3, 2.9, hair, seg=12, rows=9)
    for q in (-1, 1):
        a, b = p(2.6, q * 1.05)
        m.ball(a, h + 19.8, b, .34, .42, .34, (30, 30, 36), seg=6, rows=4)
        a, b = p(0, q * 2.9)
        m.ball(a, h + 19.4, b, 1., 1.3, .6, (30, 32, 38), seg=8, rows=5)
    m.loft([(h + 21.8, x, z, 3.2, 3.1), (h + 23, x, z, 3.9, 3.8), (h + 24, x, z, 3.7, 3.6)], 14, SHIRT)
    m.loft([(h + 21.5, x, z, 3.25, 3.15), (h + 22.2, x, z, 3.25, 3.15)], 14, NAVY)
    a, b = p(3, 0)
    m.ball(a, h + 22.8, b, .5, .7, .7, GOLDC, METAL, 7, 5)
    a, b = p(3.2, 0)
    m.ball(a, h + 21.6, b, 1.5, .3, 2.2, (24, 26, 34), seg=9, rows=4)


def seat(m, x, z, h, c=(52, 58, 72)):
    m.box(x - 5, h - 3, z - 5, x + 5, h, z + 5, c)
    m.box(x - 6.4, h, z - 5, x - 4, h + 17, z + 5, c)
    m.box(x - 6.2, h + 17, z - 2.6, x - 4.2, h + 21, z + 2.6, shade(c, 1.2))
    m.box(x - 3, h + 5, z + 5, x + 4, h + 6.4, z + 6.4, shade(c, .8), bottom=True)


def screens(m, x, h, zs, w, hh):
    for i, z in enumerate(zs):
        c = ((60, 150, 210), (40, 60, 80), (90, 200, 130), (50, 70, 90))[i % 4]
        m.box(x - .4, h - .4, z - w / 2 - .4, x + .4, h + hh + .4, z + w / 2 + .4, (18, 20, 24))
        m.quad((x - .5, h, z - w / 2), (x - .5, h, z + w / 2), (x - .5, h + hh, z + w / 2), (x - .5, h + hh, z - w / 2), (-1, 0, 0), c, LAMP)
        m.quad((x - .55, h + hh * .45, z - w * .4), (x - .55, h + hh * .45, z + w * .4), (x - .55, h + hh * .52, z + w * .4), (x - .55, h + hh * .52, z - w * .4), (-1, 0, 0), (250, 250, 250), LAMP)


def cockpit2_mesh():
    """Kaptan solda (kamera), yardımcı pilot sağda (z = 17)."""
    m = Mesh()
    d, g = (58, 64, 76), (38, 42, 50)
    C = 8.5                                                   # orta çizgi
    m.box(13, -20, C - 19, 22, -5.4, C + 19, d)               # gösterge paneli
    m.quad((10.5, -5, C - 19), (10.5, -5, C + 19), (22, -4.2, C + 17), (22, -4.2, C - 17), (-.1, 1, 0), g)
    screens(m, 12.9, -12, (-4.6, 2.8, 8.5, 14.2, 21.6), 5.2, 5.4)
    m.box(-4, -20, C - 3.6, 13, -13, C + 3.6, d, top=g)       # orta konsol ve gaz kolları
    for i in range(4):
        z = C - 2.1 + i * 1.4
        m.box(4.6, -13, z - .3, 5.4, -8.6, z + .3, (190, 194, 202), METAL)
        m.box(4.1, -8.8, z - .6, 5.9, -7.7, z + .6, (240, 240, 244))
    for i in range(12):
        m.ball(9 + i % 2 * 1.6, -12.7, C - 2.8 + i // 2 * 1.1, .3, .3, .3, ((255, 120, 80), (110, 240, 140), (110, 190, 255))[i % 3], LAMP, 5, 4)
    for z in (0, 17):                                         # kumanda kolları
        m.cyl(8.6, z, .5, -19, -11.4, (30, 32, 38), seg=7)
        for s in (-1, 1):
            m.box(8, -11.6, min(0, s * 3.2) + z, 9.2, -10.6, max(0, s * 3.2) + z, (30, 32, 38), bottom=True)
            m.box(8, -11.6, z + s * 3.2 - .5, 9.2, -7.8, z + s * 3.2 + .5, (30, 32, 38))
    m.box(-22, -23, C - 24, 14, -21, C + 24, (54, 58, 66))
    seat(m, 0, 17, -17)
    crew(m, 0, 17, -17.5, look=-.5)
    # tavan paneli ve pencere çerçeveleri
    m.box(-14, 8.4, C - 8, 6, 11, C + 8, d, bottom=True)
    for i in range(24):
        m.box(-11 + i % 6 * 2.6, 8, C - 6 + i // 6 * 4, -10 + i % 6 * 2.6, 8.5, C - 5.2 + i // 6 * 4, ((230, 230, 230), (255, 190, 90), (120, 230, 150))[i % 3], LAMP, True)

    def bar(a, b, r=.8):
        for k in ((r, 0), (0, r)):
            m.quad((a[0], a[1] - k[0], a[2] - k[1]), (b[0], b[1] - k[0], b[2] - k[1]), (b[0], b[1] + k[0], b[2] + k[1]), (a[0], a[1] + k[0], a[2] + k[1]), (-1, 0, 0), d)
    for z0, z1 in ((C, C), (C - 11, C - 9), (C + 11, C + 9)):
        bar((22, -5, z0), (15, 8.6, z1))
    for s in (-1, 1):
        bar((20, -5, C + s * 17), (13, 8.6, C + s * 14), 1.)
        bar((2, -6, C + s * 22), (0, 8.6, C + s * 17), 1.2)
        bar((20, -5, C + s * 17), (2, -6, C + s * 22), 1.)
        bar((13, 8.6, C + s * 14), (0, 8.6, C + s * 17), 1.)
        a, b = sorted((C + s * 21, C + s * 25))
        m.box(-22, -22, a, 20, -6, b, d)
        m.quad((-22, -6, C + s * 22), (0, -6, C + s * 22), (0, 9, C + s * 17), (-22, 9, C + s * 17), (0, 0, -s), shade(d, 1.1))
    bar((15, 8.8, C - 14), (15, 8.8, C + 14), 1.)
    m.box(-22, 8.8, C - 18, 13, 10, C + 18, shade(d, 1.1), bottom=True)
    return m.upload()


def bridge_mesh():
    """Kaptan köşkü: dümen, radar, geniş camlar. Zemin h=-22."""
    m = Mesh()
    d, w = (88, 62, 44), (238, 240, 244)
    m.box(-34, -24, -44, 22, -22, 44, (150, 112, 78), WOOD)
    m.box(12, -22, -40, 22, -9, 40, d, WOOD, top=(44, 48, 56))
    screens(m, 13, -8, (-30, -20, 20, 31), 8, 6)
    m.cyl(16.5, -10, 3.6, -9, -8, (24, 40, 34), seg=16)       # radar
    m.cyl(16.5, -10, 3.2, -8, -7.9, (70, 220, 120), LAMP, 16)
    m.box(10, -22, 8, 14, -6, 12, (200, 170, 90), METAL)      # makine telgrafı
    m.ball(12, -4, 10, 1.4, 3, 3, (226, 190, 90), METAL, 12, 7)
    m.box(11.6, -4, 9.8, 12.4, 1, 10.2, (170, 40, 40))
    m.box(9.6, -22, -1.6, 12, -9, 1.6, d, WOOD)                   # dümen ayağı
    for z in range(-40, 41, 16):                              # cam direkleri
        m.box(21, -9, z - .7, 22.4, 12, z + .7, w)
    m.box(20, 11, -44, 23, 16, 44, w, bottom=True)
    m.box(-34, 14, -44, 22, 16, 44, (232, 232, 230), bottom=True)
    for s in (-1, 1):
        a, b = sorted((s * 42, s * 44))
        m.box(-34, -22, a, 22, -9, b, w)
        m.box(-34, 11, a, 22, 16, b, w, bottom=True)
        for x in (-34, -16, 2, 20):
            m.box(x, -9, a, x + 1.6, 12, b, w)
    m.box(-36, -22, -44, -34, 16, 44, w)
    m.box(-33.8, -14, -18, -33.2, 6, 18, (196, 222, 236))     # deniz haritası
    m.box(-33.4, -8, -10, -33, 0, 6, (170, 190, 130))
    m.box(-33.4, -4, 6, -33, 3, 14, (170, 190, 130))
    m.box(-4, 13.4, -6, 6, 14, 6, (255, 244, 214), LAMP, True)
    return m.upload()


def wheel_mesh():
    """Ahşap dümen; x ekseni etrafında döner."""
    m = Mesh()
    n, k, R, r = 32, 8, 3.7, .36

    def ring(R, r, c, mat):
        def p(i, j):
            a, b = i * TAU / n, j * TAU / k
            q = R + math.cos(b) * r
            return (math.sin(b) * r, math.sin(a) * q, math.cos(a) * q), (math.sin(b), math.sin(a) * math.cos(b), math.cos(a) * math.cos(b))
        for i in range(n):
            for j in range(k):
                l = [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)]
                m.quad(*[q[0] for q in l], p(i + .5, j + .5)[1], c, mat)
    ring(R, r, (150, 92, 50), WOOD)
    ring(R, .16, (226, 190, 90), METAL)
    ring(1.1, .3, (150, 92, 50), WOOD)
    for i in range(8):                                        # parmaklar ve tutamaklar
        a = i * TAU / 8
        sy, cz = math.sin(a), math.cos(a)
        for q0, q1, t in ((.9, 3.6, .2), (3.6, 4.2, .26), (4.2, 5.3, .34)):
            for h, z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nn = (h * 1., -cz * z, sy * z)
                u = (h * t, -cz * z * t, sy * z * t)
                w = (z * t, cz * h * t, -sy * h * t)
                pt = lambda q, e: (u[0] + e * w[0], sy * q + u[1] + e * w[1], cz * q + u[2] + e * w[2])
                m.quad(pt(q0, -1), pt(q1, -1), pt(q1, 1), pt(q0, 1), nn, (176, 112, 62), WOOD)
    m.ball(-.3, 0, 0, .7, .9, .9, (226, 190, 90), METAL, 12, 8)
    return m.upload()
