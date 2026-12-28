# -*- coding: utf-8 -*-
"""Velanya 3D motoru (Android, OpenGL ES 2), insan / araba / bina / tren modelleri. main.py bunu kendisi kullanır.
Ölçek: 14 birim = 1 metre.  Eksenler: x doğu, h yukarı, z güney."""
import ctypes, math, random, struct

from gles import *
import pygame

M = 14.0
TAU = 2 * math.pi
# malzeme kodları (renk alfasında taşınır)
MAT, BRICK, TILE, GLASS_LIT, GLASS, LAMP, PAINT, LEAF, WOOD, METAL = 255, 254, 253, 252, 251, 250, 249, 248, 247, 246
TL = 235                      # trafik lambaları 235..240
SIREN_R, SIREN_B = 233, 234
WATER = 232
SUN = (-.435, .725, .533)     # güneşe doğru yön (gölgeler buna göre)

# ------------------------------------------------------------------ gölgelendiriciler
_LIGHT = """
uniform vec3 u_sund, u_sun, u_amb, u_fogc, u_cam, u_lampc;
uniform vec2 u_fog;
uniform vec4 u_hl; uniform vec2 u_hld;
uniform float u_night;
uniform sampler2D u_noise;
vec3 lighting(vec3 n, vec3 p, float sh){
    vec3 l = u_amb * mix(.62, 1.12, .5 + .5*n.y) + u_sun * max(dot(n, u_sund), 0.) * sh;
    if (u_lampc.r > .01){
        vec2 q = p.xz - 110.;
        vec2 e = mod(8. - q + 205., 410.) - 205.;
        vec3 v = vec3(e.x, 66. - p.y, e.y);
        float d2 = dot(v, v);
        l += u_lampc * (.35 + .65*max(dot(n, v)/sqrt(d2), 0.)) / (1. + d2/3600. + d2*d2/6.0e7);
        e = mod(292. - q + 205., 410.) - 205.;
        v = vec3(e.x, 66. - p.y, e.y);
        d2 = dot(v, v);
        l += u_lampc * (.35 + .65*max(dot(n, v)/sqrt(d2), 0.)) / (1. + d2/3600. + d2*d2/6.0e7);
    }
    if (u_hl.w > 0.){
        vec2 h = p.xz - u_hl.xz; float d = length(h) + .01;
        float c = dot(h/d, u_hld);
        l += vec3(1.,.93,.75) * u_hl.w * smoothstep(.82, .97, c) * smoothstep(420., 60., d) * smoothstep(60., 5., p.y);
    }
    return l;
}
vec3 fogged(vec3 c, vec3 p){
    float f = clamp((distance(p, u_cam) - u_fog.x) / (u_fog.y - u_fog.x), 0., 1.);
    return mix(c, u_fogc, f*f);
}
"""
VS = """varying vec3 wp, nn; varying vec4 col; varying vec2 uv;
void main(){
    vec4 w = u_model * vec4(a_pos, 1.);
    wp = w.xyz; nn = (u_model * vec4(a_nrm, 0.)).xyz; col = a_col; uv = a_uv.xy;
    gl_Position = u_mvp * w;
}"""
FS = """varying vec3 wp, nn; varying vec4 col; varying vec2 uv;
uniform vec3 u_paint, u_skyc; uniform vec3 u_tl0, u_tl1; uniform float u_blink, u_time, u_off;
""" + _LIGHT + """
void main(){
    vec3 n = normalize(nn), c = col.rgb;
    float m = floor(col.a*255. + .5);
    float nz = texture2D(u_noise, (wp.xz + wp.yy*.7) * .021).r;
    vec3 V = normalize(u_cam - wp);
    if (m > 254.5) c *= .96 + .08*nz;
    else if (m > 253.5){                                     // tuğla
        float row = floor(wp.y/2.6);
        float a = (abs(n.x) > .5 ? wp.z : wp.x) / 7. + mod(row, 2.)*.5;
        float g = max(step(fract(wp.y/2.6), .16), step(fract(a), .07));
        float fade = clamp(1.4 - distance(wp, u_cam)/500., 0., 1.);
        c *= 1. - .10*fract(sin(dot(vec2(floor(a), row), vec2(12.9, 78.2)))*437.5)*fade;
        c = mix(c, c*.72 + .10, g*fade*.8);
    } else if (m > 252.5){                                   // kiremit
        float fade = clamp(1.5 - distance(wp, u_cam)/700., 0., 1.);
        c *= 1. - .28*fade*fract(wp.y/2.4) - .10*fade*step(.5, fract((abs(n.x) > abs(n.z) ? wp.z : wp.x)/5.));
    } else if (m > 250.5){                                   // cam
        vec3 r = reflect(-V, n);
        float f = .25 + .6*pow(1. - max(dot(V, n), 0.), 3.);
        vec3 g = mix(c*(.35 + .5*(1. - u_night)), u_skyc*(.65 + .5*clamp(r.y, 0., 1.)), f);
        g += u_sun*pow(max(dot(r, u_sund), 0.), 40.)*.7;
        if (m > 251.5) g = mix(g, vec3(1., .80, .45)*(.85 + .25*nz), u_night*.9);
        gl_FragColor = vec4(fogged(g, wp), 1.); return;
    } else if (m > 249.5){                                   // lamba
        gl_FragColor = vec4(fogged(c*mix(.95, 1.35, u_night), wp), 1.); return;
    } else if (m > 248.5){                                   // araba boyası
        vec3 r = reflect(-V, n);
        c *= u_paint;
        vec3 o = c*lighting(n, wp, 1.) + u_skyc*(.06 + .32*pow(1. - max(dot(V, n), 0.), 3.))*step(0., r.y+.2)
               + u_sun*pow(max(dot(r, u_sund), 0.), 50.)*.6;
        gl_FragColor = vec4(fogged(o, wp), 1.); return;
    } else if (m > 247.5) c *= .72 + .6*texture2D(u_noise, (wp.xz + wp.yx)*.06).r;
    else if (m > 246.5) c *= .82 + .3*texture2D(u_noise, vec2(wp.x + wp.z, wp.y*6.)*.03).r;
    else if (m > 245.5) c += u_sun*pow(max(dot(reflect(-V, n), u_sund), 0.), 20.)*.4;
    else if (m > 234.5){
        int i = int(m - 234.5);
        vec3 s = i < 3 ? u_tl0 : u_tl1; if (i > 2) i -= 3;
        float on = i == 0 ? s.x : (i == 1 ? s.y : s.z);
        gl_FragColor = vec4(fogged(c*(.16 + 1.1*on), wp), 1.); return;
    } else if (m > 232.5){
        float on = m > 233.5 ? u_blink : 1. - u_blink;
        gl_FragColor = vec4(c*(.3 + on*1.2), 1.); return;
    } else if (m > 231.5){                                   // su
        float w = texture2D(u_noise, (wp.xz + vec2(u_off, 0.))*.004 + u_time*vec2(.012, .007)).r + texture2D(u_noise, (wp.xz + vec2(u_off, 0.))*.011 - u_time*vec2(.01, .015)).r - 1.;
        vec3 wn = normalize(vec3(w*.35, 1., w*.25));
        vec3 r = reflect(-V, wn);
        float f = .12 + .7*pow(1. - max(dot(V, wn), 0.), 4.);
        vec3 o = mix(c*(u_amb + u_sun*.6), u_skyc, f) + u_sun*pow(max(dot(r, u_sund), 0.), 90.)*.9;
        gl_FragColor = vec4(fogged(o, wp), 1.); return;
    }
    gl_FragColor = vec4(fogged(c*lighting(n, wp, 1.), wp), 1.);
}"""
# insan: uv.x = uzuv no, uv.y = renk yuvası
VSP = """varying vec3 wp, nn; varying vec3 pc;
uniform vec3 u_pal[7]; uniform float u_ph, u_amp, u_sit, u_hold;
void rot(inout vec3 p, inout vec3 n, float a, float h){
    float c = cos(a), s = sin(a); p.y -= h;
    p.xy = vec2(p.x*c - p.y*s, p.x*s + p.y*c); n.xy = vec2(n.x*c - n.y*s, n.x*s + n.y*c); p.y += h;
}
void main(){
    vec3 p = a_pos, n = a_nrm; float id = a_uv.x;
    float sd = mod(id, 2.) > .5 ? 1. : -1.;
    float s = sin(u_ph)*sd, c = cos(u_ph)*sd;
    if (id > .5 && id < 4.5){
        if (id > 2.5) rot(p, n, mix(-max(0., c)*1.15*u_amp - .06, -1.5, u_sit), 6.9);
        rot(p, n, mix(s*.62*u_amp + max(0., c)*.18*u_amp, 1.5, u_sit), 12.6);
    } else if (id > 4.5){
        float hold = (sd < 0.) ? u_hold : 0.;
        if (id > 6.5) rot(p, n, mix(.12 + u_amp*.75, .9, max(u_sit, hold)), 15.9);
        rot(p, n, mix(mix(-s*.6*u_amp, .45, u_sit), .75, hold), 19.6);
    }
    if (id < .5 || id > 4.5) rot(p, n, -.13*u_amp*u_amp, 12.6);
    p.y += abs(cos(u_ph))*.5*u_amp - u_sit*5.6;
    float idl = a_uv.y;
    pc = u_pal[int(idl + .5)] * a_col.rgb;
    vec4 w = u_model * vec4(p, 1.);
    wp = w.xyz; nn = (u_model * vec4(n, 0.)).xyz;
    gl_Position = u_mvp * w;
}"""
FSP = """varying vec3 wp, nn; varying vec3 pc;
""" + _LIGHT + """
void main(){
    vec3 n = normalize(nn), V = normalize(u_cam - wp);
    float rim = pow(1. - max(dot(n, V), 0.), 3.)*.18;
    float nz = texture2D(u_noise, (wp.xz + wp.yx)*.35).r;
    gl_FragColor = vec4(fogged(pc*(.94 + .12*nz)*lighting(n, wp, 1.) + u_amb*rim, wp), 1.);
}"""
FST = """varying vec3 wp, nn; varying vec4 col; varying vec2 uv;
uniform sampler2D u_tex; uniform float u_mode;
""" + _LIGHT + """
void main(){
    vec4 t = texture2D(u_tex, uv);
    if (u_mode > 1.5){ gl_FragColor = t*col; return; }        // arayüz, gölge
    if (u_mode > .5){                                          // zemin: alfa = gölge
        float d = distance(wp, u_cam);
        float k = texture2D(u_noise, wp.xz*.012).r*.6 + texture2D(u_noise, wp.xz*.09).r*.4*clamp(1.6 - d/400., 0., 1.);
        float k2 = texture2D(u_noise, wp.xz*.3).r*clamp(1.3 - d/160., 0., 1.);
        vec3 c = t.rgb*(.92 + .15*k + .16*(k2 - .4));
        gl_FragColor = vec4(fogged(c*lighting(vec3(0., 1., 0.), wp, t.a), wp), 1.); return;
    }
    vec3 l = lighting(normalize(nn), wp, 1.);
    gl_FragColor = vec4(fogged(t.rgb*max(l, vec3(u_night*.95)), wp), 1.);
}"""
VSS = """varying vec3 dir; uniform vec3 u_cam;
void main(){ dir = a_pos; gl_Position = u_mvp * vec4(a_pos + u_cam, 1.); }"""
FSS = """varying vec3 dir; uniform vec3 u_top, u_hor, u_sund, u_sun; uniform float u_night, u_time; uniform sampler2D u_noise;
void main(){
    vec3 d = normalize(dir); float h = max(d.y, 0.);
    vec3 c = mix(u_hor, u_top, pow(h, .55));
    float s = max(dot(d, u_sund), 0.);
    c += u_sun*(pow(s, 700.)*1.6 + pow(s, 12.)*.12)*(1. - u_night);
    float mo = max(dot(d, normalize(vec3(.5, .55, -.6))), 0.);
    c += vec3(.95, .95, .85)*smoothstep(.9992, .9995, mo)*u_night + vec3(.12, .14, .2)*pow(mo, 60.)*u_night;
    vec2 q = d.xz/(h + .12);          // desen 'if' dışında okunur: eski sürücüler içeride (ve sıfıra bölmede) donuyor
    float k = texture2D(u_noise, q*.05 + u_time*.0006).r*.55 + texture2D(u_noise, q*.13 + u_time*.001).r*.3 + texture2D(u_noise, q*.37).r*.15;
    float sg = texture2D(u_noise, q*.9).g;
    if (d.y > .02){
        float cl = smoothstep(.50, .72, k)*smoothstep(.02, .22, d.y);
        float st = step(.992, sg)*u_night*(1. - cl);
        c = mix(c, mix(vec3(1.), u_hor, .25)*(1. - .82*u_night), cl*.8) + st*.8;
    }
    gl_FragColor = vec4(c, 1.);
}"""


HEAD_V = """precision highp float;
attribute vec3 a_pos; attribute vec3 a_nrm; attribute vec4 a_col; attribute vec2 a_uv;
uniform mat4 u_mvp, u_model;
"""
HEAD_F = """precision highp float;
precision highp int;
precision mediump sampler2D;
"""


def _program(vs, fs):
    vs, fs = HEAD_V + vs, HEAD_F + fs
    p = glCreateProgram()
    for i, n in enumerate((b"a_pos", b"a_nrm", b"a_col", b"a_uv")):
        glBindAttribLocation(p, i, n)
    for kind, src in ((GL_VERTEX_SHADER, vs), (GL_FRAGMENT_SHADER, fs)):
        s = glCreateShader(kind)
        glShaderSource(s, src)
        glCompileShader(s)
        if not glGetShaderiv(s, GL_COMPILE_STATUS):
            raise RuntimeError("Shader: " + str(glGetShaderInfoLog(s)))
        glAttachShader(p, s)
    glLinkProgram(p)
    if not glGetProgramiv(p, GL_LINK_STATUS):
        raise RuntimeError("Program: " + str(glGetProgramInfoLog(p)))
    return Prog(p)


class Prog:
    def __init__(self, p):
        self.p, self.loc = p, {}

    def __getitem__(self, n):
        if n not in self.loc:
            self.loc[n] = glGetUniformLocation(self.p, n)
        return self.loc[n]


# ------------------------------------------------------------------ geometri
_S = struct.Struct("<3f4b4B2f")
STRIDE = _S.size


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


class Mesh:
    def __init__(self, scale=1.):
        self.b = bytearray()
        self.n = 0
        self.vbo = None
        self.s = scale
        self.uv = (0., 0.)
        self.at()

    def at(self, x=0., z=0., ang=0., h=0.):
        self.ox, self.oz, self.oh = x, z, h
        self.c, self.sn = math.cos(ang), math.sin(ang)
        return self

    def v(self, p, n, col, mat, uv=None):
        s = self.s
        x, z = p[0] * s, p[2] * s
        c, k = self.c, self.sn
        u = uv or self.uv
        self.b += _S.pack(self.ox + c * x - k * z, self.oh + p[1] * s, self.oz + k * x + c * z,
                          int((c * n[0] - k * n[2]) * 127), int(n[1] * 127), int((k * n[0] + c * n[2]) * 127), 0,
                          col[0], col[1], col[2], mat, u[0], u[1])
        self.n += 1

    def tri(self, a, b, c, n, col, mat=MAT):
        self.v(a, n, col, mat)
        self.v(b, n, col, mat)
        self.v(c, n, col, mat)

    def quad(self, a, b, c, d, n, col, mat=MAT, uv=None):
        if n is None:
            n = normal(a, b, d)
        if uv:
            pts = (a, uv[0]), (b, uv[1]), (c, uv[2]), (a, uv[0]), (c, uv[2]), (d, uv[3])
            for p, u in pts:
                self.v(p, n, col, mat, u)
        else:
            for p in (a, b, c, a, c, d):
                self.v(p, n, col, mat)

    def box(self, x0, h0, z0, x1, h1, z1, col, mat=MAT, bottom=False, top=None):
        q = self.quad
        q((x0, h1, z0), (x1, h1, z0), (x1, h1, z1), (x0, h1, z1), (0, 1, 0), top or col, mat)
        q((x0, h0, z1), (x1, h0, z1), (x1, h1, z1), (x0, h1, z1), (0, 0, 1), col, mat)
        q((x0, h0, z0), (x1, h0, z0), (x1, h1, z0), (x0, h1, z0), (0, 0, -1), col, mat)
        q((x1, h0, z0), (x1, h0, z1), (x1, h1, z1), (x1, h1, z0), (1, 0, 0), col, mat)
        q((x0, h0, z0), (x0, h0, z1), (x0, h1, z1), (x0, h1, z0), (-1, 0, 0), col, mat)
        if bottom:
            q((x0, h0, z0), (x1, h0, z0), (x1, h0, z1), (x0, h0, z1), (0, -1, 0), col, mat)

    def loft(self, rings, seg, col, mat=MAT, cap=True):
        """rings: (h, cx, cz, rx, rz) alttan üste."""
        cs = [(math.cos(i * TAU / seg), math.sin(i * TAU / seg)) for i in range(seg + 1)]
        rows = []
        for j, (h, cx, cz, rx, rz) in enumerate(rings):
            a, b = rings[max(0, j - 1)], rings[min(len(rings) - 1, j + 1)]
            dh = (b[0] - a[0]) or 1e-6
            sl = -((b[3] + b[4]) - (a[3] + a[4])) / 2 / dh
            sl = max(-4, min(4, sl))
            row = []
            for c, s in cs:
                nx, nz = c * rz, s * rx
                l = math.hypot(nx, nz) or 1
                k = math.sqrt(1 + sl * sl)
                row.append(((cx + c * rx, h, cz + s * rz), (nx / l / k, sl / k, nz / l / k)))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(seg):
                for p in (r0[i], r0[i + 1], r1[i + 1], r0[i], r1[i + 1], r1[i]):
                    self.v(p[0], p[1], col, mat)
        if cap:
            for row, ny, r in ((rows[-1], 1, rings[-1]), (rows[0], -1, rings[0])):
                if r[3] > .001:
                    for i in range(seg):
                        self.tri((r[1], r[0], r[2]), row[i][0], row[i + 1][0], (0, ny, 0), col, mat)

    def ball(self, cx, h, cz, rx, rh, rz, col, mat=MAT, seg=8, rows=5, lo=0., hi=1., jit=0., rnd=None):
        def pt(i, j):
            a, b = i * TAU / seg, -math.pi / 2 + math.pi * (lo + (hi - lo) * j / rows)
            n = (math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a))
            k = 1.
            if jit:
                k += jit * math.sin(i % seg * 12.9 + j * 78.2 + cx)
            return (cx + n[0] * rx * k, h + n[1] * rh * k, cz + n[2] * rz * k), n
        g = [[pt(i, j) for i in range(seg + 1)] for j in range(rows + 1)]
        for j in range(rows):
            for i in range(seg):
                a, b, c, d = g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]
                for p in (a, b, c, a, c, d):
                    self.v(p[0], p[1], col, mat)

    def cyl(self, x, z, r, h0, h1, col, mat=MAT, seg=8, r2=None):
        self.loft([(h0, x, z, r, r), (h1, x, z, r if r2 is None else r2, r if r2 is None else r2)], seg, col, mat)

    def wheel(self, x, h, z, r, w, seg=14):
        for zz, k in ((z + w / 2, 1), (z - w / 2, -1)):
            for i in range(seg):
                a, b = i * TAU / seg, (i + 1) * TAU / seg
                p, q = (x + math.cos(a) * r, h + math.sin(a) * r, zz), (x + math.cos(b) * r, h + math.sin(b) * r, zz)
                self.tri((x, h, zz), p, q, (0, 0, k), (28, 28, 30))
                p2, q2 = [(x + math.cos(t) * r * .62, h + math.sin(t) * r * .62, zz + k * .012) for t in (a, b)]
                self.tri((x, h, zz + k * .03), p2, q2, (0, 0, k), (190, 192, 198) if i % 2 else (95, 97, 104), METAL)
                if k > 0:
                    self.quad(p, q, (q[0], q[1], z - w / 2), (p[0], p[1], z - w / 2), (math.cos(a), math.sin(a), 0), (24, 24, 26))

    def upload(self):
        self.vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, len(self.b), bytes(self.b), GL_STATIC_DRAW)
        self.b = None
        return self

    def free(self):
        if self.vbo:
            glDeleteBuffers(1, [self.vbo])
            self.vbo = None


def normal(a, b, d):
    u, v = [b[i] - a[i] for i in range(3)], [d[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    l = math.sqrt(sum(k * k for k in n)) or 1
    return tuple(k / l for k in n)


# ------------------------------------------------------------------ insan ve kedi
def person_mesh(kind):
    """kind: 0 kısa saç, 1 uzun saç, 2 şapka, 3 sakal+gözlük, 4 atkuyruğu+çanta. Birim: metre. Yüz +x yönünde."""
    m = Mesh(M)
    W1 = (255, 255, 255)

    def part(limb, slot):
        m.uv = (float(limb), float(slot))
    # 0 üst, 1 ten, 2 saç, 3 alt, 4 ayakkabı, 5 beyaz, 6 koyu
    part(0, 0)
    fem = kind in (1, 4)
    w = .165 if fem else .195
    m.loft([(.90, 0, 0, .105, .155), (1.0, 0, 0, .10, .145 if fem else .16), (1.14, 0, 0, .10, .135 if fem else .165),
            (1.30, .008, 0, .118, w), (1.41, 0, 0, .10, w + .01), (1.465, 0, 0, .06, .09)], 12, W1)
    part(0, 3)
    m.loft([(.84, 0, 0, .10, .15), (.93, 0, 0, .108, .158)], 12, W1)
    part(0, 6)
    m.loft([(.915, 0, 0, .112, .162), (.945, 0, 0, .112, .162)], 12, (150, 150, 150))
    part(0, 5)                                                   # yaka
    m.box(.055, 1.40, -.035, .095, 1.455, .035, (225, 225, 225))
    part(0, 1)
    m.loft([(1.43, 0, 0, .055, .055), (1.55, .01, 0, .05, .05)], 10, (235, 235, 235))
    m.ball(.012, 1.645, 0, .098, .125, .08, W1, seg=14, rows=9)
    m.ball(.045, 1.575, 0, .055, .045, .05, W1, seg=8, rows=5)   # çene
    m.box(.095, 1.605, -.012, .128, 1.65, .012, (245, 235, 235)) # burun
    for z in (-1, 1):
        m.ball(.0, 1.64, z * .082, .022, .032, .012, (240, 225, 225), seg=6, rows=4)
        part(0, 5)
        m.ball(.092, 1.66, z * .034, .014, .013, .019, W1, seg=8, rows=5)
        part(0, 6)
        m.ball(.103, 1.66, z * .034, .007, .009, .009, W1, seg=6, rows=4)
        part(0, 2)
        m.box(.088, 1.686, z * .034 - .02, .108, 1.696, z * .034 + .02, (200, 200, 200))
        part(0, 1)
    m.box(.09, 1.572, -.024, .107, 1.582, .024, (200, 110, 110)) # ağız
    part(0, 2)
    if kind != 2:
        m.ball(-.012, 1.68, 0, .105, .115, .092, W1, seg=14, rows=6, lo=.46, hi=1.)
        m.ball(-.055, 1.655, 0, .07, .10, .086, (235, 235, 235), seg=10, rows=6)
    if kind == 1:
        m.loft([(1.33, -.10, 0, .025, .07), (1.45, -.095, 0, .045, .10), (1.62, -.06, 0, .065, .095), (1.70, -.04, 0, .07, .092)], 10, (225, 225, 225))
    if kind == 4:
        m.ball(-.135, 1.70, 0, .04, .04, .035, W1, seg=8, rows=5)
        m.loft([(1.40, -.17, 0, .012, .014), (1.52, -.165, 0, .032, .034), (1.70, -.14, 0, .026, .028)], 8, (225, 225, 225))
        part(0, 6)
        m.box(-.24, 1.02, -.13, -.09, 1.42, .13, (225, 90, 70))
        m.box(-.27, 1.06, -.09, -.24, 1.22, .09, (190, 70, 60))
        for z in (-.12, .10):
            m.box(-.10, 1.10, z, .122, 1.45, z + .025, (150, 60, 50))
    if kind == 2:
        part(0, 2)
        m.ball(-.05, 1.65, 0, .068, .08, .085, W1, seg=10, rows=5)
        part(0, 0)
        m.ball(0, 1.69, 0, .11, .10, .096, (215, 215, 215), seg=14, rows=5, lo=.5)
        m.box(.05, 1.69, -.07, .20, 1.703, .07, (170, 170, 170), bottom=True)
    if kind == 3:
        part(0, 2)
        m.ball(.03, 1.578, 0, .076, .055, .066, (220, 220, 220), seg=10, rows=4, hi=.62)
        part(0, 6)
        for z in (-.036, .036):
            for h in (1.64, 1.682):
                m.box(.108, h, z - .026, .114, h + .005, z + .026, W1)
            for q in (-.026, .022):
                m.box(.108, 1.64, z + q, .114, 1.687, z + q + .005, W1)
        for z in (-.088, .084):
            m.box(0, 1.665, z, .112, 1.671, z + .004, W1)
    for sd, limb in ((-1, 0), (1, 1)):
        z = sd * .082
        part(1 + limb, 3)
        m.loft([(.47, 0, z, .058, .058), (.70, 0, z, .072, .072), (.90, 0, z * .92, .088, .082)], 9, W1)
        part(3 + limb, 3)
        m.loft([(.075, -.005, z, .048, .046), (.30, -.008, z, .056, .054), (.50, 0, z, .058, .058)], 9, (240, 240, 240))
        part(3 + limb, 4)
        m.loft([(.0, .045, z, .135, .05), (.045, .045, z, .135, .052), (.085, .02, z, .10, .047), (.115, -.005, z, .055, .046)], 10, W1)
        part(3 + limb, 5)
        m.loft([(-.002, .045, z, .14, .054), (.022, .045, z, .14, .054)], 10, (225, 225, 225))
        z = sd * (.205 if fem else .238)
        part(5 + limb, 0)
        m.loft([(1.12, 0, z, .043, .043), (1.28, 0, z, .05, .05), (1.40, 0, z * .96, .056, .056), (1.45, 0, z * .88, .035, .04)], 9, W1)
        part(7 + limb, 0)
        m.loft([(.98, 0, z, .036, .036), (1.15, 0, z, .043, .043)], 9, (235, 235, 235))
        part(7 + limb, 1)
        m.loft([(.88, 0, z, .025, .024), (1.0, 0, z, .031, .03)], 8, W1)
        m.ball(.004, .84, z, .036, .058, .022, W1, seg=8, rows=5)
        m.box(.02, .82, z - .012, .045, .88, z + .012, (240, 235, 235))
    return m.upload()


def cat_mesh():
    m = Mesh(M * 1.15)
    c = (255, 255, 255)

    def part(l, s):
        m.uv = (float(l), float(s))
    part(0, 2)
    for i in range(5):
        x = -.17 + i * .085
        m.ball(x, .24, 0, .075, .075 + (.01 if i in (1, 2) else 0), .065, c if i % 2 else (215, 215, 215), seg=8, rows=5)
    m.ball(.25, .33, 0, .068, .06, .06, c, seg=10, rows=6)
    part(0, 5)
    m.ball(.305, .315, 0, .028, .022, .03, c, seg=6, rows=4)
    part(0, 6)
    m.box(.328, .322, -.007, .337, .332, .007, (230, 120, 130))
    for z in (-.028, .028):
        m.ball(.303, .348, z, .012, .012, .01, (120, 200, 90), seg=6, rows=4)
        part(0, 2)
        m.loft([(.375, .235, z * 1.4, .022, .02), (.43, .235, z * 1.5, .002, .002)], 5, (235, 235, 235))
        part(0, 6)
    part(0, 2)
    for i in range(6):
        m.ball(-.23 - i * .035, .27 + i * i * .009, 0, .03, .03, .022, c if i % 2 else (210, 210, 210), seg=6, rows=4)
    for x in (.13, -.15):
        for z in (-.04, .04):
            m.loft([(0, x, z, .022, .02), (.20, x, z, .026, .024)], 6, (230, 230, 230))
    return m.upload()


# ------------------------------------------------------------------ araba
CAR_T = {  # uzunluk, genişlik, bel, tavan, ön cam altı, tavan ön, tavan arka, arka cam altı, kaput yüksekliği, taban, teker r
    "mini": (3.7, 1.75, .92, 1.50, .95, .35, -1.15, -1.62, .82, .20, .30),
    "sedan": (4.5, 1.82, .92, 1.44, 1.05, .35, -.95, -1.65, .84, .20, .32),
    "4x4": (4.6, 1.95, 1.18, 1.88, 1.15, .65, -1.75, -2.12, 1.08, .36, .40),
    "spor": (4.5, 1.95, .80, 1.17, .95, .10, -.75, -1.65, .70, .14, .34),
}


def car_mesh(kind, extra=""):
    L, W, belt, roof, fw, rf, rr, bw, hood, base, wr = CAR_T[kind]
    m = Mesh(M)
    w, hl = W / 2, L / 2
    P1, DK, GL_ = (255, 255, 255), (30, 32, 36), (60, 80, 95)
    # gövde: x boyunca kesitler (x, alt, üst, yarı genişlik)
    st = [(hl, base + .16, hood - .20, w * .80), (hl - .10, base + .02, hood - .09, w * .92), (hl - .45, base, hood - .02, w * .985),
          (fw, base, belt, w), (0, base, belt + .01, w), (bw, base, belt, w), (-hl + .35, base, belt - .01, w * .98),
          (-hl + .08, base + .03, belt - .06, w * .92), (-hl, base + .18, belt - .16, w * .82)]

    def ring(x, lo, hi, hw):
        t = hi - lo
        return [(x, lo, -hw * .9), (x, lo + t * .2, -hw), (x, lo + t * .62, -hw), (x, lo + t * .86, -hw * .965), (x, hi, -hw * .84),
                (x, hi + .012, 0), (x, hi, hw * .84), (x, lo + t * .86, hw * .965), (x, lo + t * .62, hw), (x, lo + t * .2, hw), (x, lo, hw * .9)]
    rs = [ring(*q) for q in st]
    for a, b in zip(rs, rs[1:]):
        for i in range(10):
            n = normal(b[i], a[i], b[i + 1])
            if n[1] * (a[i][1] - .5) + n[2] * a[i][2] < 0:
                n = tuple(-k for k in n)
            m.quad(a[i], a[i + 1], b[i + 1], b[i], n, shade(DK, 1.3) if i in (0, 9) else P1, MAT if i in (0, 9) else PAINT)
    for r, n in ((rs[0], (1, 0, 0)), (rs[-1], (-1, 0, 0))):
        for i in range(1, 10):
            m.tri(r[0], r[i], r[i + 1] if i < 10 else r[0], n, P1, PAINT)
    # kabin
    cw, tw = w * .87, w * .70
    A, B, C, D = (fw, belt), (rf, roof), (rr, roof), (bw, belt)

    def pt(q, z):
        return q[0], q[1], z
    for z in (-1, 1):
        nn = (0, .35, z * .93)
        m.quad(pt(A, z * cw), pt(B, z * tw), pt(C, z * tw), pt(D, z * cw), nn, DK)

        def g(x, f):      # yan cam noktası
            return x, belt + (roof - belt) * f, z * (cw + (tw - cw) * f + .008)
        mid = (rf + rr) / 2 + .05
        sl = fw - rf
        sr = rr - bw
        m.quad(g(fw - sl * .15 - .10, .08), g(rf - .02, .88), g(mid + .04, .88), g(mid + .04, .08), nn, GL_, GLASS)
        m.quad(g(mid - .04, .08), g(mid - .04, .88), g(rr + .02, .88), g(bw + sr * .12 + .12, .08), nn, GL_, GLASS)
        for x in (fw - .12, mid, bw + .28):                       # kapı çizgileri
            m.box(x - .008, base + .16, z * w - .004, x + .008, belt - .05, z * w + .004, shade(DK, .7))
        for x in (mid + .16, bw + .42):
            m.box(x, belt - .17, z * w - .015, x + .16, belt - .13, z * w + .015, (190, 192, 198), METAL)
        m.box(fw - .22, belt + .02, z * (w + .09) - .07, fw - .06, belt + .16, z * (w + .09) + .07, P1, PAINT, True)
        for x in (hl - .80, -hl + .80):
            m.wheel(x, wr, z * (w - .10), wr, .22)
            for i in range(7):                                    # çamurluk
                a, b = math.pi * i / 7, math.pi * (i + 1) / 7
                R = wr * 1.2
                p = [(x + math.cos(t) * k, wr + math.sin(t) * k, z * (w + .006)) for t in (a, b) for k in (wr * .9, R)]
                m.quad(p[0], p[1], p[3], p[2], (0, 0, z), (20, 20, 22))
        fz = z * w * .66
        m.box(hl - .10, hood - .27, fz - .17, hl + .006, hood - .13, fz + .17, (255, 250, 225), LAMP)
        m.box(-hl - .008, belt - .34, fz - .17, -hl + .10, belt - .18, fz + .17, (225, 40, 35), LAMP)
        m.box(hl - .08, base + .08, fz - .08, hl + .015, base + .16, fz + .08, (255, 190, 90), LAMP)
    m.quad(pt(A, -cw), pt(A, cw), pt(B, tw), pt(B, -tw), normal(pt(A, -cw), pt(B, -tw), pt(A, cw)), GL_, GLASS)
    m.quad(pt(D, -cw), pt(D, cw), pt(C, tw), pt(C, -tw), normal(pt(D, -cw), pt(D, cw), pt(C, -tw)), GL_, GLASS)
    m.quad((rf, roof, -tw), (rf, roof, tw), (0, roof + .03, tw * .96), (0, roof + .03, -tw * .96), (0, 1, 0), P1, PAINT)
    m.quad((rr, roof, -tw), (rr, roof, tw), (0, roof + .03, tw * .96), (0, roof + .03, -tw * .96), (0, 1, 0), P1, PAINT)
    m.box(hl - .06, base + .05, -w * .42, hl + .012, base + .30, w * .42, (22, 23, 26))       # ızgara
    for i in range(4):
        m.box(hl, base + .08 + i * .055, -w * .4, hl + .02, base + .095 + i * .055, w * .4, (150, 152, 158), METAL)
    for x in (hl + .022, -hl - .012):
        m.box(x - .012, base + .16 if x > 0 else base + .28, -.26, x + .008, base + .27 if x > 0 else base + .39, .26, (245, 245, 245))
    m.box(-hl - .03, base + .02, -w * .8, -hl + .1, base + .14, w * .8, (35, 36, 40))
    m.cyl(-hl - .02, w * .5, .03, base, base + .06, (120, 120, 125), METAL, 6)
    if kind == "spor":
        m.box(-hl + .04, belt + .16, -w * .85, -hl + .32, belt + .19, w * .85, (25, 25, 28), MAT, True)
        for z in (-w * .6, w * .6):
            m.box(-hl + .14, belt - .06, z - .02, -hl + .22, belt + .17, z + .02, (25, 25, 28))
        for z in (-.22, .22):
            m.box(-1.2, roof + .032 - .4, z - .06, fw + .9, roof - .4 + .02, z + .06, (250, 250, 250))
    if kind == "4x4":
        for z in (-tw, tw):
            m.box(rr, roof + .05, z - .02, rf - .1, roof + .09, z + .02, (60, 62, 68), METAL)
        m.at(-hl * M - .12 * M, 0, math.pi / 2, .92 * M).wheel(0, 0, 0, .33, .18)
        m.at()
    if extra == "polis":
        m.box(-.35, roof + .03, -tw * .9, -.10, roof + .08, tw * .9, (40, 42, 48))
        m.box(-.34, roof + .08, -tw * .9, -.11, roof + .20, -.06, (225, 40, 40), SIREN_R)
        m.box(-.34, roof + .08, .06, -.11, roof + .20, tw * .9, (50, 100, 245), SIREN_B)
        for z in (-1, 1):
            m.box(-1.3, base + .34, z * w - .012, 1.0, base + .52, z * w + .012, (35, 70, 160))
    if extra == "taksi":
        m.box(-.42, roof + .03, -.34, -.16, roof + .24, .34, (255, 250, 230), LAMP)
        m.box(-.44, roof + .03, -.36, -.14, roof + .08, .36, (30, 30, 34))
        for z in (-1, 1):
            for q in range(10):
                m.box(-1.3 + q * .24, base + .36 + q % 2 * .1, z * w - .014, -1.18 + q * .24, base + .46 + q % 2 * .1, z * w + .014, (24, 24, 28))
    return m.upload()


# ------------------------------------------------------------------ bina parçaları
def facade(r, side):
    """Duvarın yerel ekseni: +x duvar boyunca, +z dışarı."""
    x0, z0, x1, z1 = r
    return {"S": (x0, z1, 0., x1 - x0), "E": (x1, z1, -math.pi / 2, z1 - z0),
            "N": (x1, z0, math.pi, x1 - x0), "W": (x0, z0, math.pi / 2, z1 - z0)}[side]


def window(m, x, h, w, hh, rnd, frame=(240, 240, 238), lit=.45):
    m.box(x - w / 2 - 1.3, h - 1.3, 0, x + w / 2 + 1.3, h + hh + 1.3, 1.1, frame)
    m.quad((x - w / 2, h, 1.25), (x + w / 2, h, 1.25), (x + w / 2, h + hh, 1.25), (x - w / 2, h + hh, 1.25), (0, 0, 1), (70, 92, 110),
           GLASS_LIT if rnd.random() < lit else GLASS)
    m.box(x - .4, h, 1.2, x + .4, h + hh, 1.7, frame)
    m.box(x - w / 2 - 2.2, h - 2.6, 0, x + w / 2 + 2.2, h - 1.2, 2.6, shade(frame, .9))


def door(m, x, h, w, hh, col, glass=False):
    m.box(x - w / 2 - 1.6, h, 0, x + w / 2 + 1.6, h + hh + 1.6, 1.2, (235, 232, 225))
    if glass:
        m.quad((x - w / 2, h, 1.4), (x + w / 2, h, 1.4), (x + w / 2, h + hh, 1.4), (x - w / 2, h + hh, 1.4), (0, 0, 1), (90, 120, 135), GLASS_LIT)
        m.box(x - .5, h, 1.3, x + .5, h + hh, 2., (60, 62, 68))
        for q in (-2.4, 1.6):
            m.box(x + q, h + 12, 1.4, x + q + .8, h + 19, 2.4, (210, 212, 218), METAL)
    else:
        m.box(x - w / 2, h, 1.0, x + w / 2, h + hh, 1.8, col, WOOD)
        for q in (3, 16):
            m.box(x - w / 2 + 2, h + q, 1.7, x + w / 2 - 2, h + q + 9, 2.2, shade(col, .85), WOOD)
        m.ball(x + w / 2 - 2, h + 13.5, 2.6, .7, .7, .7, (225, 190, 90), METAL, 6, 4)


def house(m, r, wall, roof, rnd, base=2., big=False):
    x0, z0, x1, z1 = r
    fl = 2 if big else rnd.choice([1, 1, 2])
    H = base + 40 * fl + 2
    brick = rnd.random() < .5
    m.at()
    m.box(x0 - 1, 0, z0 - 1, x1 + 1, base + 4, z1 + 1, (130, 126, 120))
    m.box(x0, base, z0, x1, H, z1, wall, BRICK if brick else MAT)
    rise, ov = (z1 - z0) * .36, 6
    zc = (z0 + z1) / 2
    ra, rb = x0 - ov, x1 + ov
    k = rise / (zc - z0)
    eh = H - ov * k
    for sg, ze in ((-1, z0 - ov), (1, z1 + ov)):
        n = normal((0, 0, 0), (0, rise, -sg * (zc - z0)), (1, 0, 0))
        if n[1] < 0:
            n = tuple(-q for q in n)
        m.quad((ra, eh + 2, ze), (rb, eh + 2, ze), (rb, H + rise + 2, zc), (ra, H + rise + 2, zc), n, roof, TILE)
        m.quad((ra, eh, ze), (rb, eh, ze), (rb, eh + 2, ze), (ra, eh + 2, ze), (0, 0, sg), (240, 238, 232))
        m.quad((ra, eh, ze), (rb, eh, ze), (rb, H + rise, zc), (ra, H + rise, zc), (0, -1, 0), (200, 195, 185))
        for x, nx in ((ra, -1), (rb, 1)):
            m.quad((x, eh, ze), (x, eh + 2, ze), (x, H + rise + 2, zc), (x, H + rise, zc), (nx, 0, 0), (240, 238, 232))
    for x, nx in ((x0, -1), (x1, 1)):
        m.tri((x, H, z0), (x, H, z1), (x, H + rise, zc), (nx, 0, 0), wall, BRICK if brick else MAT)
    cx = x0 + (x1 - x0) * .75
    m.box(cx - 5, H, zc - 14, cx + 5, H + rise + 12, zc - 4, (150, 90, 75), BRICK)
    m.box(cx - 6, H + rise + 12, zc - 15, cx + 6, H + rise + 14, zc - 3, (90, 88, 86))
    trim = rnd.choice([(245, 245, 240), (90, 70, 55), (70, 90, 110)])
    for side in "SNEW":
        ox, oz, a, ln = facade(r, side)
        m.at(ox, oz, a)
        cols = [ln * .2, ln * .8] if ln > 90 else [ln * .5]
        for f in range(fl):
            for x in cols + ([ln * .5] if f and side == "S" else []):
                window(m, x, base + 13 + f * 40, 15, 17, rnd, trim)
                if side == "S":
                    for q in (-1, 1):                                    # panjur
                        m.box(x + q * 12.5 - 3, base + 12 + f * 40, .2, x + q * 12.5 + 3, base + 31 + f * 40, 1.6, shade(roof, .8), WOOD)
                    if f == 0:                                           # saksı
                        m.box(x - 9, base + 6.5, 0, x + 9, base + 10.5, 4, (150, 95, 60), WOOD)
                        for q in range(5):
                            m.ball(x - 7 + q * 3.5, base + 11.8, 2, 1.8, 1.8, 1.8, rnd.choice([(230, 70, 80), (250, 200, 70), (240, 130, 190), (80, 150, 70)]), LEAF, 5, 3)
        if side == "S":
            c = ln / 2
            m.box(c - 11, 0, 0, c + 11, base + 1, 10, (165, 160, 152))
            door(m, c, base + 1, 13, 29, rnd.choice([(150, 60, 50), (60, 90, 120), (110, 75, 45), (55, 100, 75)]))
            m.box(c - 13, base + 35, 0, c + 13, base + 37, 11, roof, TILE, True)
            for q in (-11.5, 11.5):
                m.cyl(c + q, 9.6, .8, base, base + 35, (240, 238, 232), seg=6)
            m.box(c + 9, base + 24, 1, c + 11, base + 28, 3, (255, 225, 150), LAMP)
    m.at()


def tree(m, x, z, rnd, snow=False, pine=False, k=1.):
    base = rnd.choice([(70, 135, 62), (86, 150, 66), (58, 120, 70), (104, 150, 60)])
    if snow:
        base = rnd.choice([(60, 100, 82), (70, 108, 90)])
    h = rnd.uniform(52, 74) * k
    if pine or snow:
        m.cyl(x, z, 2.4, 0, h * .3, (92, 68, 50), WOOD, 6, 2)
        for i in range(4):
            y = h * (.2 + i * .19)
            r = (17 - i * 3.6) * k
            m.loft([(y, x, z, r, r), (y + h * .3, x, z, .5, .5)], 9, shade(base, .85 + i * .08), LEAF)
            if snow:
                m.loft([(y + h * .10, x, z, r * .72, r * .72), (y + h * .31, x, z, .4, .4)], 9, (236, 242, 248))
        return
    m.loft([(0, x, z, 3.4, 3.4), (5, x, z, 2.3, 2.3), (h * .55, x + 1, z, 1.7, 1.7)], 7, (104, 78, 56), WOOD)
    for i in range(3):
        a = i * 2.1 + rnd.random()
        m.loft([(h * .36, x, z, 1, 1), (h * .60, x + math.cos(a) * 8, z + math.sin(a) * 8, .6, .6)], 5, (104, 78, 56), WOOD)
    for i in range(4):
        a = i * 1.7 + rnd.random()
        r = rnd.uniform(10, 14) * k
        o = 0 if i == 3 else 8 * k
        m.ball(x + math.cos(a) * o, h * (.66 if i < 3 else .84), z + math.sin(a) * o, r, r * .85, r, shade(base, rnd.uniform(.85, 1.15)), LEAF, 8, 6, jit=.10)


def bench(m, x, z, a):
    m.at(x, z, a)
    for i in range(3):
        m.box(-12, 5.6, -3 + i * 2.6, 12, 6.4, -1 + i * 2.6, (150, 100, 62), WOOD, True)
        m.box(-12, 8.2 + i * 2.2, -4.4, 12, 9.8 + i * 2.2, -3.8, (150, 100, 62), WOOD)
    for q in (-10, 9):
        m.box(q, 0, -4, q + 1, 5.6, 4.4, (50, 54, 60), METAL)
        m.box(q, 5, -4.8, q + 1, 14.4, -4, (50, 54, 60), METAL)
    m.at()


def lamp_post(m, x, z):
    c = (46, 50, 58)
    m.loft([(0, x, z, 2.6, 2.6), (4, x, z, 1.8, 1.8), (6, x, z, .9, .9), (62, x, z, .7, .7)], 7, c, METAL)
    m.box(x - 3, 62, z - 3, x + 3, 63, z + 3, c, METAL)
    m.box(x - 2.3, 63, z - 2.3, x + 2.3, 70, z + 2.3, (255, 222, 140), LAMP)
    for a in (-1, 1):
        for b in (-1, 1):
            m.box(x + a * 2.6 - .3, 63, z + b * 2.6 - .3, x + a * 2.6 + .3, 70, z + b * 2.6 + .3, c, METAL)
    m.loft([(70, x, z, 4.4, 4.4), (74, x, z, .6, .6)], 4, c, METAL)


def traffic_light(m, x, z, ang, axis):
    """ang: ışığın baktığı yön."""
    m.at(x, z, ang)
    c = (52, 56, 62)
    m.cyl(0, 0, .9, 0, 50, c, METAL, 6)
    m.box(-1.5, 36, -2.4, 2, 53, 2.4, (32, 34, 38))
    for i, col in enumerate(((240, 50, 45), (250, 190, 50), (60, 220, 100))):
        m.ball(2, 50 - i * 5.4, 0, .9, 1.9, 1.9, col, TL + axis * 3 + i, 8, 4)
        m.box(2, 51.9 - i * 5.4, -2, 4.2, 52.3 - i * 5.4, 2, (32, 34, 38), MAT, True)
    m.at()


class Atlas:
    """Tabela yazıları için tek doku."""

    def __init__(self, text, size=1024):
        self.s = pygame.Surface((size, size), pygame.SRCALPHA)
        self.size, self.text, self.y, self.x = size, text, 0, 0

    def add(self, s1, s2, bg, fg=(255, 255, 255), w=512, h=96):
        if self.x + w > self.size:
            self.x, self.y = 0, self.y + h
        r = pygame.Rect(self.x, self.y, w, h)
        self.x += w
        pygame.draw.rect(self.s, bg, r)
        pygame.draw.rect(self.s, fg, r.inflate(-8, -8), 3, border_radius=8)
        if s2:
            self.text(self.s, s1, (r.centerx, r.y + h * .38), int(h * .44), fg, True, center=True)
            self.text(self.s, s2, (r.centerx, r.y + h * .75), int(h * .21), fg, center=True)
        else:
            self.text(self.s, s1, r.center, int(h * .55), fg, True, center=True)
        e = .5
        u0, v0, u1, v1 = [(a + b) / self.size for a, b in ((r.x, e), (r.y, e), (r.right, -e), (r.bottom, -e))]
        return (u0, v1), (u1, v1), (u1, v0), (u0, v0)


def sign(t, x0, x1, h0, h1, z, uv):
    t.quad((x0, h0, z), (x1, h0, z), (x1, h1, z), (x0, h1, z), (0, 0, 1), (255, 255, 255), MAT, uv)


FLOORS = dict(kahve=2, hastane=4, pastane=2, market=1, banka=2, polis=2, galeri=1, otel=6, benzin=1, istasyon=2, ev=2)
FLOORS["is"] = 3
FLOORS["havaalani"] = FLOORS["liman"] = 2
TR = [False]


def bld_height(kd):
    return 2 + FLOORS.get(kd, 1) * 42 + 8


def shop(m, t, atlas, kd, r, name, color, rnd, inner):
    x0, z0, x1, z1 = r
    fl, H = FLOORS[kd], bld_height(kd)
    c = (x0 + x1) / 2
    wall = dict(kahve=(196, 160, 125), hastane=(238, 240, 244), pastane=(250, 214, 224), market=(228, 232, 224), banka=(222, 212, 188),
                polis=(206, 214, 228), galeri=(214, 216, 222), otel=(212, 190, 172), benzin=(240, 240, 240), istasyon=(196, 128, 100)).get(kd, (205, 210, 208))
    m.at()
    m.box(x0 - 1.5, 0, z0 - 1.5, x1 + 1.5, 5, z1 + 1.5, (120, 118, 116))
    m.box(x0, 2, z0, x1, H - 6, z1, wall, BRICK if kd in ("kahve", "istasyon", "otel") else MAT, top=(120, 122, 126))
    for a in ((x0 - 2, z0 - 2, x1 + 2, z0 + 3), (x0 - 2, z1 - 3, x1 + 2, z1 + 2), (x0 - 2, z0 - 2, x0 + 3, z1 + 2), (x1 - 3, z0 - 2, x1 + 2, z1 + 2)):
        m.box(a[0], H - 9, a[1], a[2], H, a[3], shade(color, .9) if kd != "hastane" else (200, 205, 212), bottom=True)
    if kd != "istasyon":                                           # çatı ünitesi
        for q in range(2):
            ux, uz = x0 + 30 + q * 60, z0 + 26
            m.box(ux, H - 6, uz, ux + 24, H + 9, uz + 18, (176, 180, 186), METAL)
            m.cyl(ux + 12, uz + 9, 7, H + 9, H + 10, (70, 74, 80), seg=10)
    for side in "SNEW":
        ox, oz, a, ln = facade(r, side)
        m.at(ox, oz, a)
        n = max(2, int(ln // 30))
        for f in range(fl):
            if side == "S" and f == 0:
                continue
            for i in range(n):
                x = ln * (i + .5) / n
                if side == "S" and f == 1 and abs(x - ln / 2) < 78 and kd != "otel":
                    continue
                window(m, x, 16 + f * 42, 16, 20, rnd, lit=.55 if kd in ("otel", "hastane") else .3)
        for f in range(1, fl):
            m.box(-1, 2 + f * 42 - 1.5, 0, ln + 1, 2 + f * 42 + 1, 1.6, shade(wall, .85))
    # ön cephe: vitrin, kapı, tabela
    ox, oz, a, ln = facade(r, "S")
    m.at(ox, oz, a)
    t.at(ox, oz, a)
    mid = ln / 2
    seg = 2 if ln < 170 else 3
    for sd in (-1, 1):
        for i in range(seg):
            w = (ln / 2 - 18) / seg
            a0 = mid + sd * (14 + i * w) if sd > 0 else mid - 14 - (i + 1) * w
            m.box(a0 + 1, 8, 0, a0 + w - 1, 36, 1, (52, 55, 62))
            m.quad((a0 + 2.4, 9.5, 1.15), (a0 + w - 2.4, 9.5, 1.15), (a0 + w - 2.4, 34.5, 1.15), (a0 + 2.4, 34.5, 1.15), (0, 0, 1), (110, 140, 150), GLASS_LIT)
            for q in range(2):                                     # vitrindeki ürünler
                m.box(a0 + 4 + q * w * .42, 9.5, 1.1, a0 + 4 + q * w * .42 + w * .3, 14 + rnd.random() * 5, 2.2, rnd.choice([color, (240, 200, 110), (150, 190, 160)]))
    m.box(mid - 13, 0, 0, mid + 13, 3, 11, (176, 172, 165))
    door(m, mid, 3, 19, 31, color, True)
    sh = 44 if fl > 1 else 38
    fg = (30, 34, 48) if sum(color) > 480 else (255, 255, 255)
    m.box(mid - 74, sh, 0, mid + 74, sh + 27, 3.4, shade(color, .7), bottom=True)
    sign(t, mid - 72, mid + 72, sh + .5, sh + 26.5, 3.6, atlas.add(name[0], name[1], color, fg))
    if kd in ("kahve", "pastane", "market"):                       # çizgili tente
        n = 16
        for i in range(n):
            q0, q1 = 6 + (ln - 12) * i / n, 6 + (ln - 12) * (i + 1) / n
            cc = color if i % 2 else (248, 246, 240)
            m.quad((q0, 43, 1), (q1, 43, 1), (q1, 35.5, 17), (q0, 35.5, 17), (0, .9, .43), cc)
            m.quad((q0, 35.5, 17), (q1, 35.5, 17), (q1, 32.5, 17), (q0, 32.5, 17), (0, 0, 1), cc)
    m.at()
    t.at()
    if kd in ("kahve", "pastane"):                                 # masalar ve şemsiyeler
        for q in (-92, -60, 60, 92):
            tx, tz = c + q, z1 + 25
            m.cyl(tx, tz, .7, 2, 13, (70, 72, 78), METAL, 6)
            m.cyl(tx, tz, 6.5, 12.6, 13.4, (236, 232, 224), seg=12)
            m.cyl(tx, tz, .4, 13, 36, (220, 220, 220), METAL, 5)
            for i in range(8):
                a, b = i * TAU / 8, (i + 1) * TAU / 8
                p, s = (tx + math.cos(a) * 15, 31, tz + math.sin(a) * 15), (tx + math.cos(b) * 15, 31, tz + math.sin(b) * 15)
                m.tri((tx, 38, tz), p, s, (math.cos(a) * .4, .9, math.sin(a) * .4), color if i % 2 else (248, 246, 240))
            for sd in (-1, 1):
                sx = tx + sd * 11
                m.box(sx - 3, 7.5, tz - 3, sx + 3, 8.4, tz + 3, (120, 84, 58), WOOD, True)
                m.box(sx + sd * 3 - .5, 8, tz - 3, sx + sd * 3 + .5, 15, tz + 3, (120, 84, 58), WOOD)
                for e in (-2.5, 2.2):
                    m.box(sx - 2.6, 2, tz + e, sx - 2.2, 7.5, tz + e + .4, (60, 62, 68))
                    m.box(sx + 2.2, 2, tz + e, sx + 2.6, 7.5, tz + e + .4, (60, 62, 68))
            m.cyl(tx + 2, tz, 1.1, 13.4, 15.6, (250, 250, 250), seg=7, r2=1.4)
    if kd == "kahve":                                              # dev fincan
        m.loft([(H, c, z1 - 22, 9, 9), (H + 4, c, z1 - 22, 13, 13), (H + 22, c, z1 - 22, 17, 17)], 16, (250, 248, 244))
        m.cyl(c, z1 - 22, 15.5, H + 21, H + 22.6, (92, 56, 36), seg=16)
        for i in range(9):
            a = -math.pi / 2 + math.pi * i / 8
            m.ball(c + 16 + math.cos(a) * 7, H + 13 + math.sin(a) * 7, z1 - 22, 2.2, 2.2, 2.2, (250, 248, 244), seg=6, rows=4)
        for i in range(8):
            m.ball(c + math.sin(i * .9) * 3, H + 26 + i * 3.2, z1 - 22, 3 - i * .25, 2.4, 3 - i * .25, (246, 246, 250), seg=6, rows=4)
    elif kd == "pastane":                                          # dev pasta
        for i, (rr, cc) in enumerate(((20, (250, 190, 205)), (14, (255, 246, 230)), (8, (190, 110, 80)))):
            m.cyl(c, z1 - 24, rr, H + i * 10, H + 10 + i * 10, cc, seg=18)
            for q in range(12):
                a = q * TAU / 12
                m.ball(c + math.cos(a) * rr, H + 10 + i * 10, z1 - 24 + math.sin(a) * rr, 2, 2, 2, (255, 252, 248), seg=5, rows=3)
        m.ball(c, H + 33, z1 - 24, 3.4, 3.4, 3.4, (215, 40, 50), seg=8, rows=6)
    elif kd == "market":
        for q in range(6):                                         # meyve kasaları
            bx = c + (-1 if q < 3 else 1) * (30 + (q % 3) * 24)
            m.box(bx - 10, 2, z1 + 20, bx + 10, 9, z1 + 32, (166, 122, 76), WOOD)
            cc = [(220, 60, 50), (250, 160, 50), (120, 180, 70), (250, 215, 80), (150, 80, 150), (230, 110, 60)][q]
            for i in range(10):
                m.ball(bx - 7.5 + (i % 5) * 3.8, 10, z1 + 23.5 + (i // 5) * 5, 1.9, 1.9, 1.9, cc, seg=6, rows=4)
        for q in range(4):                                         # alışveriş arabaları
            m.box(x1 - 12, 7, z1 + 52 + q * 5, x1 - 2, 14, z1 + 53 + q * 5, (170, 174, 182), METAL)
            m.box(x1 - 12, 6, z1 + 52 + q * 5, x1 - 2, 7, z1 + 60 + q * 5, (170, 174, 182), METAL)
    elif kd == "hastane":
        for a, b in ((4, 13), (13, 4)):
            m.box(c - a, H + 12 - b, z1 - 8, c + a, H + 12 + b, z1 - 3, (222, 48, 48), LAMP, True)
        m.box(c - 40, 40, z1, c + 40, 43, z1 + 32, (222, 60, 58), bottom=True)
        for q in (-37, 37):
            m.cyl(c + q, z1 + 29, 1.4, 2, 40, (235, 235, 238), seg=8)
        m.cyl(x0 + 150, z0 + 60, 30, H - 6, H - 4, (90, 94, 102), seg=20)
        for q in (-9, 5):
            m.box(x0 + 150 + q, H - 4, z0 + 46, x0 + 154 + q, H - 3.4, z0 + 74, (250, 250, 250))
        m.box(x0 + 145, H - 4, z0 + 58, x0 + 155, H - 3.4, z0 + 62, (250, 250, 250))
    elif kd == "banka":
        for q in range(6):                                         # sütunlar
            px = c - 85 + q * 34
            m.box(px - 5, 2, z1 + 13, px + 5, 6, z1 + 23, (236, 230, 214))
            m.loft([(6, px, z1 + 18, 3.8, 3.8), (74, px, z1 + 18, 3.2, 3.2)], 12, (240, 235, 220))
            m.box(px - 5, 74, z1 + 13, px + 5, 78, z1 + 23, (236, 230, 214))
        m.box(c - 96, 78, z1, c + 96, 85, z1 + 27, (232, 225, 206), bottom=True)
        m.tri((c - 98, 85, z1 + 27), (c + 98, 85, z1 + 27), (c, 113, z1 + 27), (0, 0, 1), (240, 234, 218))
        for sg in (-1, 1):
            m.quad((c + sg * 98, 85, z1 + 27), (c, 113, z1 + 27), (c, 113, z1 - 10), (c + sg * 98, 85, z1 - 10), (sg * .27, .96, 0), (150, 130, 90))
        m.at(c, z1 + 27.3, 0)
        m.ball(0, 95, 0, 8, 8, 1.4, (250, 205, 90), LAMP, 12, 6)
        m.at()
        for i in range(2):
            m.box(c - 96, 0, z1 + 24 + i * 5, c + 96, 3.4 - i * 1.4, z1 + 30 + i * 5, (205, 198, 182))
    elif kd == "polis":
        m.box(x0 - .6, 44, z0 - .6, x1 + .6, 50, z1 + .6, (40, 70, 150))
        for q in (-1, 1):
            m.box(c + q * 17 - 2, 26, z1 + 1, c + q * 17 + 2, 34, z1 + 5, (70, 120, 250), LAMP)
        m.cyl(x1 - 12, z1 + 30, 1, 2, 96, (220, 222, 228), METAL, 6)
        m.box(x1 - 12, 70, z1 + 29.6, x1 + 26, 94, z1 + 30.4, (208, 28, 38) if TR[0] else (28, 38, 92), bottom=True)
        if TR[0]:                                                  # ay yıldızlı bayrak
            m.ball(x1 + 3, 82, z1 + 30, 6.4, 6.4, .8, (255, 255, 255), MAT, 20, 5)
            m.ball(x1 + 5, 82, z1 + 30, 5.2, 5.2, 1.1, (208, 28, 38), MAT, 20, 5)
            for q in range(5):
                a = q * TAU / 5 + math.pi
                p = [(x1 + 12.5 + math.cos(a + o) * k, 82 + math.sin(a + o) * k) for o, k in ((-.63, 1.3), (0, 3.2), (.63, 1.3))]
                for zz, nz in ((z1 + 30.9, 1), (z1 + 29.1, -1)):
                    m.tri((x1 + 12.5, 82, zz), (*p[0], zz), (*p[1], zz), (0, 0, nz), (255, 255, 255))
                    m.tri((x1 + 12.5, 82, zz), (*p[1], zz), (*p[2], zz), (0, 0, nz), (255, 255, 255))
        else:
            m.ball(x1 + 7, 82, z1 + 30, 6, 7, 1, (255, 205, 80), LAMP, 8, 5)
    elif kd == "galeri":
        m.box(x0 + 10, 2, z1 + 30, x0 + 74, 5, z1 + 64, (60, 64, 74), top=(200, 60, 60))
    elif kd == "otel":
        m.box(c - 24, 40, z1, c + 24, 43.5, z1 + 30, (120, 50, 120), bottom=True)
        for q in (-22, 22):
            m.cyl(c + q, z1 + 28, 1.1, 2, 40, (225, 190, 95), METAL, 7)
            m.ball(c + q, 8, z1 + 40, 6, 6, 6, (70, 130, 66), LEAF, 8, 6)
        m.box(c - 7, 2, z1 + 10, c + 7, 2.5, z1 + 46, (170, 40, 50))
        for q in range(5):
            m.box(c - 40 + q * 18, H, z1 - 6, c - 32 + q * 18, H + 16, z1 - 3, (255, 120, 200), LAMP)
    elif kd == "liman":                                            # fener kulesi ve çıpa
        tx, tz = x1 - 24, z0 + 28
        for q in range(4):
            m.loft([(H - 6 + q * 22, tx, tz, 15 - q * 1.6, 15 - q * 1.6), (H + 16 + q * 22, tx, tz, 13.4 - q * 1.6, 13.4 - q * 1.6)], 14, (214, 58, 50) if q % 2 else (244, 244, 246))
        m.loft([(H + 82, tx, tz, 13, 13), (H + 85, tx, tz, 13, 13)], 12, (60, 64, 72))
        m.loft([(H + 85, tx, tz, 7, 7), (H + 98, tx, tz, 7, 7)], 10, (255, 236, 160), LAMP)
        m.loft([(H + 98, tx, tz, 10, 10), (H + 108, tx, tz, .6, .6)], 10, (214, 58, 50))
        zz = z1 - 12
        m.box(c - 2, H + 2, zz - 2, c + 2, H + 44, zz + 2, (52, 60, 76), METAL)
        m.box(c - 12, H + 34, zz - 1.6, c + 12, H + 37, zz + 1.6, (52, 60, 76), METAL)
        for q in range(10):
            a, b = math.pi * (1 + q / 10), math.pi * (1 + (q + 1) / 10)
            m.quad((c + math.cos(a) * 19, H + 23 + math.sin(a) * 19, zz + 2), (c + math.cos(b) * 19, H + 23 + math.sin(b) * 19, zz + 2),
                   (c + math.cos(b) * 14, H + 23 + math.sin(b) * 14, zz + 2), (c + math.cos(a) * 14, H + 23 + math.sin(a) * 14, zz + 2), (0, 0, 1), (52, 60, 76), METAL)
        for q in range(12):
            a = q * TAU / 12
            m.ball(c + math.cos(a) * 5, H + 48 + math.sin(a) * 5, zz, 1.7, 1.7, 1.7, (52, 60, 76), METAL, 6, 4)
    elif kd == "havaalani":                                        # kule ve çatıda uçak
        tx, tz = x1 - 24, z0 + 26
        m.loft([(H - 8, tx, tz, 12, 12), (H + 50, tx, tz, 9, 9), (H + 54, tx, tz, 17, 17)], 10, (236, 238, 242))
        m.loft([(H + 54, tx, tz, 17, 17), (H + 70, tx, tz, 21, 21)], 10, (90, 124, 146), GLASS_LIT)
        m.loft([(H + 70, tx, tz, 23, 23), (H + 76, tx, tz, 4, 4), (H + 94, tx, tz, .6, .6)], 10, color)
        for q in range(9):
            rr = (3, 6, 7, 7, 7, 7, 6, 4, 2)[q]
            m.ball(c - 52 + q * 11, H + 24, z1 - 24, 9, rr, rr, (250, 250, 252), seg=9, rows=6)
        for zz in (-1, 1):
            m.quad((c + 4, H + 23, z1 - 24), (c - 16, H + 23, z1 - 24), (c - 32, H + 26, z1 - 24 + zz * 40), (c - 22, H + 26, z1 - 24 + zz * 40), (0, 1, 0), color)
        m.quad((c - 42, H + 26, z1 - 24), (c - 56, H + 26, z1 - 24), (c - 64, H + 46, z1 - 24), (c - 54, H + 46, z1 - 24), (0, 0, 1), color)
        m.cyl(c - 6, z1 - 24, 2, H - 8, H + 18, (120, 124, 132), METAL, 7)
    elif kd == "is":
        for q in range(4):
            m.box(c - 60 + q * 36, H, z1 - 5, c - 46 + q * 36, H + 8 + q * 5, z1 - 2, (120, 200, 200), LAMP)
    elif kd == "istasyon":                                         # kemerli çatı ve saat kulesi
        n = 12
        for i in range(n):
            a, b = math.pi * i / n, math.pi * (i + 1) / n
            zc, R = (z0 + z1) / 2, (z1 - z0) / 2 + 3
            p = [(zc - math.cos(k) * R, H - 4 + math.sin(k) * R * .62) for k in (a, b)]
            nn = (0, math.sin((a + b) / 2), -math.cos((a + b) / 2))
            m.quad((x0 - 4, p[0][1], p[0][0]), (x1 + 4, p[0][1], p[0][0]), (x1 + 4, p[1][1], p[1][0]), (x0 - 4, p[1][1], p[1][0]), nn,
                   (74, 96, 150), GLASS_LIT if i in (3, 4, 7, 8) else TILE)
            for x, nx in ((x0 - 3, -1), (x1 + 3, 1)):
                m.tri((x, H - 4, zc), (x, p[0][1], p[0][0]), (x, p[1][1], p[1][0]), (nx, 0, 0), wall, BRICK)
        tx, tz = x0 + 20, z1 - 14
        m.box(tx - 15, 2, tz - 15, tx + 15, 172, tz + 15.5, shade(wall, 1.05), BRICK)
        m.box(tx - 18, 172, tz - 18, tx + 18, 177, tz + 18, (240, 232, 215), bottom=True)
        m.loft([(177, tx, tz, 22, 22), (214, tx, tz, 1, 1)], 4, (74, 96, 150), TILE)
        for sd, (ax, az) in {"S": (0, 1), "N": (0, -1), "E": (1, 0), "W": (-1, 0)}.items():
            ox, oz, a, _ = facade((tx - 15, tz - 15, tx + 15, tz + 15.5), sd)
            m.at(ox, oz, a)
            m.ball(15, 152, 0, 11, 11, 1.4, (255, 250, 230), LAMP, 16, 6)
            m.box(14.4, 152, 1.4, 15.6, 160, 1.9, (30, 32, 40))
            m.box(15, 151.4, 1.4, 21, 152.6, 1.9, (30, 32, 40))
        m.at()
        for z in (inner[1] + 214, inner[1] + 231):
            m.box(inner[0], 2, z - .7, inner[2], 4.4, z + .7, (190, 194, 202), METAL)
        for q in range(int(inner[2] - inner[0]) // 12):
            m.box(inner[0] + q * 12, 2, inner[1] + 207, inner[0] + q * 12 + 6, 3.2, inner[1] + 238, (112, 84, 62), WOOD)
    elif kd == "benzin":
        ax0, ax1, az0, az1 = inner[0] + 14, inner[2] - 14, inner[1] + 142, inner[1] + 222
        m.box(ax0, 66, az0, ax1, 77, az1, (244, 244, 244), bottom=True)
        for q in ((ax0 - .5, az0 - .5, ax1 + .5, az0), (ax0 - .5, az1, ax1 + .5, az1 + .5), (ax0 - .5, az0, ax0, az1), (ax1, az0, ax1 + .5, az1)):
            m.box(q[0], 68.5, q[1], q[2], 74.5, q[3], color, LAMP)
        for q in range(3):
            lx = ax0 + 36 + q * 72
            m.box(lx - 9, 65, (az0 + az1) / 2 - 9, lx + 9, 65.8, (az0 + az1) / 2 + 9, (255, 252, 235), LAMP, True)
            m.box(lx - 7, 2, az0 + 26, lx + 7, 4, az0 + 54, (200, 200, 196))
            m.box(lx - 4.5, 4, az0 + 34, lx + 4.5, 27, az0 + 46, color)
            m.box(lx - 3.6, 17, az0 + 46, lx + 3.6, 24, az0 + 46.6, (150, 220, 190), LAMP)
            m.box(lx - 4.8, 27, az0 + 33.6, lx + 4.8, 31, az0 + 46.4, (245, 245, 245))
            m.box(lx + 4.5, 11, az0 + 38, lx + 6.5, 19, az0 + 41, (35, 36, 40))
        for q in (ax0 + 72, ax1 - 72):
            m.cyl(q, (az0 + az1) / 2, 2.4, 2, 66, (232, 232, 234), seg=8)
        m.box(ax1 + 2, 2, az1 + 6, ax1 + 6, 62, az1 + 10, (90, 94, 100), METAL)
        m.box(ax1 - 14, 62, az1 + 5, ax1 + 8, 92, az1 + 11, color, bottom=True)
        t.at()
        sign(t, ax1 - 13, ax1 + 7, 64, 90, az1 + 11.3, atlas.add("3 L", "litre", (30, 32, 40), (255, 205, 80), 128, 96))


def city_meshes(lay, atlas):
    """Döner: (blok parçaları listesi, sabit renkli ağ, tabela ağı)."""
    import ev3d
    m, t = Mesh(), Mesh()
    TR[0] = lay["tr"]
    ez = lay["exit"]
    parts = []
    rnd = random.Random(lay["name"] + "3d")
    snow = lay["snow"]
    BL = 300
    for bk in lay["blocks"]:
        st = m.n
        x0, z0 = bk["x"], bk["z"]
        i0 = (x0 + 28, z0 + 28, x0 + 272, z0 + 272)
        c = (168, 166, 160)
        for q in ((x0, z0, x0 + BL, z0 + 3), (x0, z0 + BL - 3, x0 + BL, z0 + BL), (x0, z0, x0 + 3, z0 + BL), (x0 + BL - 3, z0, x0 + BL, z0 + BL)):
            m.box(q[0], 0, q[1], q[2], 2.05, q[3], c)
        for b in bk["b"]:
            r = b["rect"]
            q = (r.x, r.y, r.right, r.bottom)
            if "kat" in b:
                ev3d.apartment(m, q, b["wall"], b["kat"], rnd)
            elif b["type"] == "konut":
                house(m, q, b["wall"], b["roof"], rnd)
            elif b["type"] == "ev":
                house(m, (r.x + 30, r.y, r.right - 30, r.bottom), (246, 232, 210), (214, 96, 52), rnd, big=True)
                t.at(r.x, r.bottom, 0)
                sign(t, 62, 98, 37, 45, 1.4, atlas.add("Evin", "", (230, 120, 60), (255, 255, 255), 256, 64))
                m.at(r.x, r.bottom, 0).box(61, 36, 0, 99, 46, 1.2, (120, 60, 30))
                m.at()
            else:
                shop(m, t, atlas, b["type"], q, b["name"], b["color"], rnd, i0)
        if bk["kind"] == "evler":                                 # çit ve çalılar
            for q in range(18):
                x = i0[0] + 6 + q * 13.6
                for z in (i0[1] + 1, i0[3] - 3):
                    if abs((x - i0[0]) % 122 - 60) > 16 or z < z0 + 40:
                        m.box(x - 1.3, 2, z, x + 1.3, 12, z + .9, (246, 246, 242))
            for z in (i0[1] + 1, i0[3] - 3):
                for h in (5, 9):
                    if z < z0 + 40:
                        m.box(i0[0], h, z + .3, i0[2], h + 1, z + .7, (246, 246, 242))
            for q in range(9):
                x, z = x0 + 150 + rnd.uniform(-5, 5), i0[1] + 14 + q * 27
                m.ball(x, 5, z, 6, 6, 7, shade((84, 140, 70), rnd.uniform(.85, 1.1)), LEAF, 7, 5, jit=.1)
            m.box(i0[0] + 82, 2, i0[3] + 4, i0[0] + 84, 13, i0[3] + 6, (90, 70, 52), WOOD)     # posta kutusu
            m.box(i0[0] + 79, 13, i0[3] + 2, i0[0] + 87, 18, i0[3] + 8, (200, 50, 50), METAL)
        if bk["kind"] == "park":
            for a in range(4):
                an = a * TAU / 4 + .4
                bench(m, x0 + 150 + math.cos(an) * 86, z0 + 150 + math.sin(an) * 70, an + math.pi / 2)
            for q in range(26):
                an, rr = rnd.uniform(0, TAU), rnd.uniform(104, 118)
                fx, fz = x0 + 150 + math.cos(an) * rr, z0 + 150 + math.sin(an) * rr
                m.cyl(fx, fz, .3, 2, 6, (70, 130, 60), LEAF, 4)
                m.ball(fx, 6.6, fz, 1.5, 1.2, 1.5, rnd.choice([(235, 70, 80), (250, 205, 70), (240, 240, 245), (190, 110, 220)]), MAT, 6, 3)
            for q in range(14):                                    # gölet kenarı taşları
                an = q * TAU / 14
                m.ball(x0 + 150 + math.cos(an) * 64, 2.6, z0 + 150 + math.sin(an) * 49, 5, 3.4, 4.4, (150, 150, 150), MAT, 6, 4, jit=.12)
            n = 24
            for q in range(n):
                a, b = q * TAU / n, (q + 1) * TAU / n
                m.tri((x0 + 150, 2.6, z0 + 150), (x0 + 150 + math.cos(a) * 62, 2.6, z0 + 150 + math.sin(a) * 47),
                      (x0 + 150 + math.cos(b) * 62, 2.6, z0 + 150 + math.sin(b) * 47), (0, 1, 0), (70, 140, 185), WATER)
            m.loft([(2, x0 + 150, z0 + 150, 11, 11), (7, x0 + 150, z0 + 150, 10, 10), (8, x0 + 150, z0 + 150, 3, 3), (20, x0 + 150, z0 + 150, 2, 2), (22, x0 + 150, z0 + 150, 7, 7)], 12, (205, 203, 196))
            for q in range(7):
                m.ball(x0 + 150, 24 + q * 2.4, z0 + 150, 2.6 - q * .3, 2.4, 2.6 - q * .3, (190, 225, 245), MAT, 6, 4)
        for x, z in bk["trees"]:
            tree(m, x, z, rnd, snow, rnd.random() < .2, .85 if bk["kind"] == "park" else .7)
        lamp_post(m, x0 + 8, z0 + 8)
        lamp_post(m, x0 + BL - 8, z0 + BL - 8)
        # çöp kutusu, bank, yangın musluğu
        m.cyl(x0 + 200, z0 + BL - 26.5, 3.2, 2, 13, (60, 100, 76), METAL, 9)
        m.cyl(x0 + 200, z0 + BL - 26.5, 3.5, 13, 14.5, (40, 60, 50), METAL, 9)
        m.loft([(2, x0 + 34, z0 + BL - 4.5, 1.8, 1.8), (9, x0 + 34, z0 + BL - 4.5, 1.6, 1.6), (11, x0 + 34, z0 + BL - 4.5, .5, .5)], 8, (215, 50, 45), METAL)
        bench(m, x0 + 24, z0 + 100, -math.pi / 2 + math.pi)
        parts.append((x0 + 150, z0 + 150, st, m.n - st))
    for i in range(1, lay["nx"]):                                  # trafik ışıkları
        for j in range(1, lay["ny"]):
            cx, cz = 55 + i * 410, 55 + j * 410
            st = m.n
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                traffic_light(m, cx - a * 60 - b * 60, cz - b * 60 + a * 60, math.atan2(-b, -a), 0 if a else 1)
            parts.append((cx, cz, st, m.n - st))
    # rıhtım duvarı, deniz, ufuktaki adalar
    st = m.n
    ww, wh = lay["w"], lay["h"]
    for q in ((-14, -14, ww + 14, 0), (-14, wh, ww + 14, wh + 14), (-14, 0, 0, wh), (ww, 0, ww + 14, ez - 56), (ww, ez + 56, ww + 14, wh)):
        m.box(q[0], -40, q[1], q[2], 3, q[3], (176, 172, 164))
    for q in range(0, int(ww), 60):
        for z in (-7, wh + 7):
            m.cyl(q, z, .8, 3, 16, (235, 235, 238), METAL, 5)
    for q in range(0, int(wh), 60):
        for x in (-7, ww + 7):
            if x > 0 and abs(q - ez) < 62:
                continue
            m.cyl(x, q, .8, 3, 16, (235, 235, 238), METAL, 5)
    for h in (9, 15):
        for z in (-7, wh + 7):
            m.box(-7, h, z - .4, ww + 7, h + .9, z + .4, (235, 235, 238), METAL)
        for x, z0, z1 in ((-7, -7, wh + 7), (ww + 7, -7, ez - 58), (ww + 7, ez + 58, wh + 7)):
            m.box(x - .4, h, z0, x + .4, h + .9, z1, (235, 235, 238), METAL)
    ev3d.exit_road(m, t, atlas.add("ŞEHİR ÇIKIŞI", "Otoyol", (20, 110, 70)), ww, ez, lay["coast"], snow)
    S = 9000
    if lay["coast"]:
        m.quad((-S, -14, -S), (ww + S, -14, -S), (ww + S, -14, wh + S), (-S, -14, wh + S), (0, 1, 0), (44, 112, 150), WATER)
    else:                                                          # denizi olmayan şehir: kırlar ve ağaçlar
        m.quad((-S, -2, -S), (ww + S, -2, -S), (ww + S, -2, wh + S), (-S, -2, wh + S), (0, 1, 0), lay["grass"])
        for q in range(120):
            a, k = rnd.uniform(0, TAU), rnd.uniform(1.04, 1.75)
            x, z = ww / 2 + math.cos(a) * ww * .74 * k, wh / 2 + math.sin(a) * wh * .74 * k
            if not (-60 < x < ww + 60 and -60 < z < wh + 60) and not (x > ww and abs(z - ez) < 130):
                tree(m, x, z, rnd, snow, rnd.random() < .3, rnd.uniform(1., 1.7))
    for q in range(26):
        a = q * TAU / 26
        R = rnd.uniform(5000, 6000)
        x, z = ww / 2 + math.cos(a) * R, wh / 2 + math.sin(a) * R
        hh, rr = rnd.uniform(200, 620), rnd.uniform(500, 900)
        cc = (225, 232, 240) if snow else rnd.choice([(96, 138, 96), (110, 144, 100), (120, 134, 120)])
        m.loft([(-20, x, z, rr, rr), (hh * .45, x, z, rr * .62, rr * .62), (hh * .85, x + 40, z, rr * .25, rr * .25), (hh, x + 50, z, 20, 20)], 11, cc, LEAF)
    parts.append((None, None, st, m.n - st))
    return parts, m.upload(), t.upload()


def ground_mesh(lay):
    g = Mesh()
    w, h = lay["w"], lay["h"]

    def q(x0, z0, x1, z1, y):
        g.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), (0, 1, 0), (255, 255, 255), MAT,
               ((x0 / w, z0 / h), (x1 / w, z0 / h), (x1 / w, z1 / h), (x0 / w, z1 / h)))
    q(0, 0, w, h, 0)
    for b in lay["blocks"]:
        q(b["x"], b["z"], b["x"] + 300, b["z"] + 300, 2.1)
    return g.upload()


# ------------------------------------------------------------------ istasyon ve tren
def wagon_mesh(front, fast):
    """Uzunluk 338, genişlik 44; +x öne bakar."""
    m = Mesh()
    P1, L = (255, 255, 255), 338
    strip = (70, 120, 220) if fast else (245, 205, 120)
    end = L - (74 if front and fast else 30 if front else 0)
    w = 22
    prof = [(-w, 8), (-w, 46), (-w * .9, 54), (-w * .55, 59), (0, 60.5), (w * .55, 59), (w * .9, 54), (w, 46), (w, 8)]
    for (za, ha), (zb, hb) in zip(prof, prof[1:]):
        n = normal((0, ha, za), (1, ha, za), (0, hb, zb))
        if n[1] * 1 + n[2] * (za + zb) < 0:
            n = tuple(-k for k in n)
        m.quad((0, ha, za), (end, ha, za), (end, hb, zb), (0, hb, zb), n, P1, PAINT)
    for x, nx in ((0, -1), (end, 1)):
        for a, b in zip(prof, prof[1:]):
            m.tri((x, 8, 0), (x, a[1], a[0]), (x, b[1], b[0]), (nx, 0, 0), P1, PAINT)
    if front:                                                      # burun
        k = 6
        rows = []
        for i in range(k + 1):
            t = i / k
            x = end + (L - end) * t
            f = math.sqrt(max(0, 1 - t ** 2.2)) if fast else 1 - .22 * t * t
            rows.append([(x, 8 + (h - 8) * (f * .85 + .15 if fast else f), z * (f * .8 + .2)) for z, h in prof])
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            for j in range(len(prof) - 1):
                n = normal(a[j], b[j], a[j + 1])
                if n[1] + n[2] * a[j][2] * .1 + n[0] * .5 < 0:
                    n = tuple(-q for q in n)
                glass = 1 <= i <= 3 and 1 <= j <= 6 if fast else False
                m.quad(a[j], b[j], b[j + 1], a[j + 1], n, (40, 50, 64) if glass else P1, GLASS if glass else PAINT)
        r = rows[-1]
        for a, b in zip(r, r[1:]):
            m.tri((r[0][0] + .5, 8, 0), a, b, (1, 0, 0), P1, PAINT)
        if not fast:
            m.box(L - 1, 34, -17, L + .8, 48, 17, (40, 50, 64), GLASS)
        for z in (-12, 12):
            m.ball(L - (6 if fast else 0), 17, z * (.6 if fast else 1), 3, 2.6, 3, (255, 250, 220), LAMP, 8, 5)
    for z in (-1, 1):
        zz = z * (w + .15)
        m.box(0, 20, min(zz, z * w), end, 23, max(zz, z * w), strip)
        for i in range(int((end - 20) // 26)):
            x = 10 + i * 26
            if abs(x + 10 - 78) < 20 or abs(x + 10 - 260) < 20:
                continue
            m.box(x, 28, z * w - .2, x + 20, 43, z * w + .2, (50, 64, 78), GLASS_LIT)
        for dx in (78, 260):
            if dx + 10 < end:
                m.box(dx - 11, 9, z * w - .5, dx + 11, 46, z * w + .5, shade(strip, .95))
                m.box(dx - .4, 9, z * w - .8, dx + .4, 46, z * w + .8, (40, 42, 48))
                for q in (-8, 2):
                    m.box(dx + q, 26, z * w - .8, dx + q + 6, 42, z * w + .8, (50, 64, 78), GLASS_LIT)
    m.box(-7, 12, -14, 0, 50, 14, (36, 38, 44))
    m.box(4, 1, -16, end - 4, 8, 16, (44, 46, 52))
    for x in (34, 62, end - 62, end - 34):
        for z in (-15, 15):
            m.wheel(x, 0, z, 7, 3)
    for x in range(60, int(end) - 60, 90):
        m.box(x, 59, -8, x + 34, 64, 8, (176, 180, 188), METAL)
    return m.upload()


def station_mesh(atlas):
    m, t = Mesh(), Mesh()
    rnd = random.Random(5)
    W, H = 1100, 640
    m.box(0, -14, 214, W, 0, H, (150, 146, 140), top=(196, 190, 180))
    for x in range(0, W, 55):                                      # zemin karoları
        for z in range(245, H, 55):
            if (x + z) // 5 % 2 == 0:
                m.quad((x + .6, .1, z + .6), (x + 54, .1, z + .6), (x + 54, .1, z + 54), (x + .6, .1, z + 54), (0, 1, 0), (176, 168, 156))
    m.box(0, 0, 214, W, .3, 218, (240, 240, 236))
    m.box(0, 0, 226, W, .35, 233, (250, 204, 60))
    m.quad((-1500, -14, -60), (W + 1500, -14, -60), (W + 1500, -14, 214), (-1500, -14, 214), (0, 1, 0), (122, 116, 110))
    for zc in (183, 90):
        for x in range(-1500, W + 1500, 14):
            m.box(x, -14, zc - 20, x + 7, -11.6, zc + 20, (104, 80, 62), WOOD)
        for z in (zc - 11, zc + 11):
            m.box(-1500, -11.6, z - .9, W + 1500, -8.4, z + .9, (196, 200, 208), METAL)
    # duvarlar
    wall = (222, 210, 192)
    for x, a in ((0, 0), (W, math.pi)):
        m.at(x, 0)
        m.box(-6, 0, 236, 6, 120, H, wall)
        m.box(-6.4, 0, 236, 6.4, 22, H, (134, 74, 60), BRICK)
        for z in range(270, H - 40, 74):
            m.box(-7, 40, z, 7, 92, z + 44, (90, 110, 128), GLASS_LIT)
            m.box(-7.4, 40, z + 21, 7.4, 92, z + 23, (60, 64, 72))
    m.at()
    m.box(0, 0, H - 4, 470, 120, H + 8, wall)
    m.box(630, 0, H - 4, W, 120, H + 8, wall)
    m.box(470, 48, H - 4, 630, 120, H + 8, wall, bottom=True)
    for a, b in ((0, 470), (630, W)):
        m.box(a, 0, H - 4.4, b, 22, H, (134, 74, 60), BRICK)
        for x in range(a + 26, b - 50, 74):
            m.box(x, 40, H - 5, x + 46, 92, H, (90, 110, 128), GLASS_LIT)
            m.box(x + 22, 40, H - 5.5, x + 24, 92, H, (60, 64, 72))
    m.quad((470, 0, H + 6), (630, 0, H + 6), (630, 48, H + 6), (470, 48, H + 6), (0, 0, -1), (220, 235, 245), LAMP)
    for x in (470, 550, 628):
        m.box(x, 0, H - 4, x + 2, 48, H - 1, (60, 64, 72), METAL)
    m.box(0, -14, -64, W, 130, -58, (168, 110, 88), BRICK)
    for x in range(30, W, 90):
        m.box(x, 30, -59, x + 50, 90, -57, (90, 110, 128), GLASS_LIT)
    # çelik makaslı kemer çatı
    zc, R = 288, 356
    n = 14
    arc = [(zc - math.cos(math.pi * i / n) * R, 118 + math.sin(math.pi * i / n) * 86) for i in range(n + 1)]
    for i in range(n):
        (za, ha), (zb, hb) = arc[i], arc[i + 1]
        nn = (0, -math.sin(math.pi * (i + .5) / n), math.cos(math.pi * (i + .5) / n))
        g = i % 3 == 1
        m.quad((0, ha, za), (W, ha, za), (W, hb, zb), (0, hb, zb), nn, (196, 222, 240) if g else (118, 124, 136), LAMP if g else MAT)
        for x in range(20, W, 176):
            m.quad((x, ha - 6, za), (x + 5, ha - 6, za), (x + 5, hb - 6, zb), (x, hb - 6, zb), nn, (62, 74, 98), METAL)
            for xx, nx in ((x, -1), (x + 5, 1)):
                m.quad((xx, ha - 6, za), (xx, ha, za), (xx, hb, zb), (xx, hb - 6, zb), (nx, 0, 0), (62, 74, 98), METAL)
    for x in range(22, W, 176):
        for z in (246, 600):
            if not (z == 600 and 440 < x < 660):
                m.loft([(0, x, z, 5, 5), (6, x, z, 4, 4), (8, x, z, 2.6, 2.6), (150, x, z, 2.2, 2.2)], 10, (62, 74, 98), METAL)
    for x in range(110, W, 220):                                   # sarkan lambalar
        for z in (330, 470):
            m.cyl(x, z, .3, 104, 190, (50, 52, 58), seg=4)
            m.loft([(98, x, z, 9, 9), (104, x, z, 2, 2)], 10, (62, 74, 98), METAL)
            m.ball(x, 98, z, 5, 3, 5, (255, 236, 180), LAMP, 8, 5)
    # gişe
    m.box(60, 0, 380, 270, 15, 442, (116, 76, 50), WOOD)
    m.box(56, 15, 376, 274, 17, 446, (226, 216, 200), bottom=True)
    for x in (58, 128, 200, 270):
        m.box(x, 17, 436, x + 2, 48, 438, (90, 70, 52), WOOD)
    m.box(56, 48, 376, 274, 66, 446, (46, 76, 150), bottom=True)
    t.at(56, 446, 0)
    sign(t, 4, 214, 49, 65, .4, atlas.add("BİLET GİŞESİ", "", (46, 76, 150), w=1024, h=80))
    m.box(140, 17, 420, 160, 27, 424, (40, 42, 48))                # ekran
    m.box(141, 18, 419.4, 159, 26, 420, (120, 200, 240), LAMP)
    m.box(180, 17, 424, 188, 18.6, 432, (245, 240, 220))
    for x in (420, 760, 940):
        for z in (412, 512):
            m.at(x + 45, z, 0)
            for i in range(3):
                m.box(-45, 6, -7 + i * 5, 45, 7.2, -3 + i * 5, (156, 104, 64), WOOD, True)
                m.box(-45, 9 + i * 3, -9, 45, 11.4 + i * 3, -8, (156, 104, 64), WOOD)
            for q in (-40, 0, 38):
                m.box(q, 0, -8, q + 2, 6, 7, (58, 60, 68), METAL)
                m.box(q, 6, -10, q + 2, 18, -9, (58, 60, 68), METAL)
            m.at()
    for x in (350, 1040):                                          # saksılar
        m.loft([(0, x, 300, 8, 8), (13, x, 300, 10, 10)], 10, (190, 110, 78))
        m.ball(x, 24, 300, 11, 13, 11, (72, 132, 66), LEAF, 9, 7, jit=.12)
    m.box(1064, 0, 380, 1092, 34, 402, (190, 50, 50), METAL)       # otomat
    m.box(1063.4, 9, 382, 1064, 31, 400, (200, 235, 245), LAMP)
    for i in range(12):
        m.box(1062.8, 11 + i // 4 * 7, 384 + i % 4 * 4, 1063.6, 15 + i // 4 * 7, 386.5 + i % 4 * 4, rnd.choice([(230, 80, 60), (70, 150, 90), (250, 190, 60)]))
    m.box(546, 88, 240, 554, 130, 244, (62, 74, 98), METAL)        # saat
    m.ball(550, 82, 242, 14, 14, 3, (255, 252, 235), LAMP, 18, 7)
    for z in (238.8, 244.6):
        m.box(549, 82, z, 551, 92, z + .6, (30, 32, 40))
        m.box(550, 81, z, 558, 83, z + .6, (30, 32, 40))
    return m.upload(), t.upload()


T_LEN, T_HW, T_H = 1260, 26, 36


def interior_mesh(fast):
    """Tren içi: 3 vagon x 420. Zemin h=0."""
    m = Mesh()
    wall, trim = ((232, 236, 242), (70, 120, 220)) if fast else ((226, 204, 168), (138, 74, 48))
    fl = (88, 94, 110) if fast else (122, 82, 60)
    seat = (54, 92, 172) if fast else (158, 54, 50)
    L, w = T_LEN, T_HW
    m.quad((0, 0, -w), (L, 0, -w), (L, 0, w), (0, 0, w), (0, 1, 0), fl)
    m.quad((0, .1, -4.4), (L, .1, -4.4), (L, .1, 4.4), (0, .1, 4.4), (0, 1, 0), shade(trim, .75))
    m.quad((0, T_H, -w), (L, T_H, -w), (L, T_H, w), (0, T_H, w), (0, -1, 0), (240, 240, 238))
    for z in (-7, 5):
        m.box(0, T_H - .5, z, L, T_H, z + 2, (255, 250, 232), LAMP, True)
    for z in (-1, 1):
        a, b = sorted((z * w, z * (w + 2)))
        m.box(0, 0, a, L, 12, b, wall)
        m.box(0, 26, a, L, T_H, b, wall, bottom=True)
        a2, b2 = sorted((z * w, z * (w - .4)))
        m.box(0, 11, a2, L, 12.4, b2, trim, WOOD if not fast else MAT)
        a3, b3 = sorted((z * w, z * (w - 7)))
        for k in range(3):                                         # bagaj rafları
            if k != 1:
                m.box(k * 420 + 20, 28, a3, k * 420 + 400, 28.6, b3, (176, 180, 188), METAL, True)
        x = 0
        while x < L:
            m.box(x - 2.5, 12, a, x + 2.5, 26, b, wall)
            x += 34
    rnd = random.Random(8)
    for k in (0, 2):
        for i in range(11):
            x = k * 420 + 40 + i * 34
            for z in (-21, -13, 13, 21):
                m.box(x - 4, 5, z - 3.6, x + 5, 7.4, z + 3.6, seat, bottom=True)
                m.box(x - 6, 5, z - 3.6, x - 3.6, 18, z + 3.6, seat)
                m.box(x - 6.2, 15, z - 2.6, x - 3.2, 19.4, z + 2.6, (240, 238, 232))
                m.box(x - 3.4, 8, z - 3.2, x - 3, 14, z + 3.2, shade(seat, 1.2))
                m.box(x - 6.6, 9, z - 2.6, x - 6, 9.6, z + 2.6, (190, 190, 190), METAL)
            for z in (-17, 17):
                m.box(x - 3, 0, z - 6, x + 3, 5, z + 6, (60, 62, 72))
            if rnd.random() < .6:                                  # bavul
                z, cc = rnd.choice([-22, 22]), rnd.choice([(190, 60, 60), (60, 90, 150), (80, 130, 90), (210, 160, 60)])
                m.box(x - 6, 28.6, z - 3, x + 6, 34, z + 3, cc)
    for x in (0, 420, 840, 1260):                                  # vagon kapıları
        for z0, z1 in ((-w, -7), (7, w)):
            m.box(x - 2, 0, z0, x + 2, T_H, z1, wall)
            m.box(x - 2.2, 12, z0 + 4, x + 2.2, 28, z1 - 4, (70, 90, 105), GLASS)
        m.box(x - 2, 29, -7, x + 2, T_H, 7, wall, bottom=True)
        m.box(x - 2.3, 30, -5, x + 2.3, 33.5, 5, (60, 200, 110), LAMP)
        for z in (-7.4, 6.6):
            m.box(x - 2.4, 0, z, x + 2.4, 29, z + .8, trim)
    for x, nx in ((2, 1), (L - 2, -1)):
        m.quad((x, 0, -7), (x, 0, 7), (x, 29, 7), (x, 29, -7), (nx, 0, 0), (80, 84, 96))
    # kafe
    m.box(560, 0, -15, 700, 14, -9, (96, 62, 44), WOOD)
    m.box(558, 14, -16, 702, 15, -8, (222, 206, 184), bottom=True)
    m.box(560, 0, -25.5, 700, 11, -23, (96, 62, 44), WOOD)
    for i in range(9):
        m.cyl(570 + i * 7, -24, 1, 26.6, 30.5, rnd.choice([(230, 80, 70), (250, 200, 90), (90, 150, 200), (250, 250, 250)]), seg=7)
    m.box(562, 26, -25.6, 698, 26.6, -21.5, (150, 100, 66), WOOD, True)
    m.box(664, 15, -15, 682, 25, -9, (190, 194, 202), METAL)
    m.box(668, 18, -9, 678, 20, -7.6, (40, 42, 48))
    for i in range(6):
        m.cyl(576 + i * 5, -12, 1, 15, 17.4, (250, 250, 250), seg=8, r2=1.4)
    for i in range(3):
        m.ball(620 + i * 6, 16, -12, 2.4, 1.6, 1.8, (206, 150, 84), seg=7, rows=4)
    for i in range(5):
        x = 470 + i * 78
        m.cyl(x, 17, .7, 0, 11, (70, 72, 80), METAL, 6)
        m.box(x - 8, 11, 10, x + 8, 12, 25.6, (222, 206, 184), bottom=True)
        for q in (-13, 13):
            m.box(x + q - 4, 5, 13.4, x + q + 4, 7.4, 21, (190, 90, 60), bottom=True)
            m.box(x + q - 3, 0, 15, x + q + 3, 5, 19, (60, 62, 70))
            s = 1 if q > 0 else -1
            m.box(min(x + q + s * 4, x + q + s * 6), 5, 13.4, max(x + q + s * 4, x + q + s * 6), 17, 21, (190, 90, 60))
        m.cyl(x, 21, 1.2, 12, 15, (240, 200, 90), LAMP, 7)
    return m.upload()


SC_LEN = 4200


def scenery_mesh(snow, lake, evs):
    """Trenin dışındaki tekrar eden arazi parçası (uzunluk SC_LEN)."""
    m = Mesh()
    rnd = random.Random(11 + snow + 2 * lake)
    L = SC_LEN
    g = (232, 238, 246) if snow else (112, 160, 82)
    B = -18
    m.box(0, B - 4, -40, L, B, 90, (128, 122, 116))
    for zc in (0, 58):
        for z in (zc - 11, zc + 11):
            m.box(0, B, z - .9, L, B + 3, z + .9, (196, 200, 208), METAL)
    for x in range(0, L, 24):
        for z in (-20, 38):
            m.box(x, B, z, x + 8, B + 1.6, z + 40, (104, 80, 62), WOOD)
    n = 28

    def hh(x, z):
        k = max(0, abs(z - 25) - 160) / 900
        return B - 3 + k * 90 * (1 + .7 * math.sin(x * TAU / L * 3 + z * .004) + .5 * math.sin(x * TAU / L * 7 + 1.3))
    zs = [90, 180, 330, 560, 900, 1400, 2100]
    for sd in (-1, 1):
        zz = [25 + sd * (z - 25) for z in zs]
        if lake and sd > 0:
            m.quad((0, B - 5, 90), (L, B - 5, 90), (L, B - 5, 3200), (0, B - 5, 3200), (0, 1, 0), (44, 112, 150), WATER)
            zz = [90, 150]
        for a, b in zip(zz, zz[1:]):
            for i in range(n):
                x0, x1 = L * i / n, L * (i + 1) / n
                p = (x0, hh(x0, a), a), (x1, hh(x1, a), a), (x1, hh(x1, b), b), (x0, hh(x0, b), b)
                k = normal(p[0], p[1], p[3])
                if k[1] < 0:
                    k = tuple(-q for q in k)
                m.quad(*p, k, shade(g, .96 + .06 * ((i * 7 + int(a)) % 5) / 5), MAT)
        for i in range(74 if not (lake and sd > 0) else 0):
            x, z = rnd.uniform(0, L), 25 + sd * rnd.uniform(110, 900)
            m.oh = hh(x, z) - 1
            tree(m, x, z, rnd, snow, rnd.random() < .4, rnd.uniform(.9, 1.6))
        for i in range(8 if not (lake and sd > 0) else 0):
            x, z = 200 + i * 520 + rnd.uniform(-90, 90), 25 + sd * rnd.uniform(230, 520)
            y = hh(x, z)
            r = (x - 52, z - 38, x + 52, z + 38)
            k0 = m.at
            m.at = lambda ax=0., az=0., an=0., h=0., y=y: k0(ax, az, an, y + h)
            house(m, r, rnd.choice(evs), rnd.choice([(170, 74, 56), (110, 84, 74), (84, 98, 124)]), rnd)
            del m.at
            m.at()
        for i in range(60):                                        # çit
            x = i * L / 60
            m.box(x, B - 3, 25 + sd * 72, x + 2, B + 9, 25 + sd * 72 + 2, (130, 96, 66), WOOD)
        for h in (0, 5):
            m.box(0, B + h, 25 + sd * 72, L, B + h + 1.4, 25 + sd * 72 + 1, (130, 96, 66), WOOD)
    m.oh = 0
    for i in range(7):                                             # elektrik direkleri
        x = i * L / 7
        m.cyl(x, -34, 1.6, B, 74, (120, 124, 132), METAL, 7)
        m.box(x - .8, 66, -34, x + .8, 68, 4, (120, 124, 132), METAL, True)
        m.box(x - .6, 58, 0, x + .6, 66, 1.4, (60, 62, 68))
    m.box(0, 57.6, .4, L, 58, .8, (40, 42, 48))
    for i in range(18):
        a = i / 18 * L
        m.loft([(-60, a, -2700, 460, 460), (rnd.uniform(260, 560), a + 60, -2700, 30, 30)], 9, (214, 224, 236) if snow else (120, 146, 130), LEAF)
        if not lake:
            m.loft([(-60, a, 2700, 460, 460), (rnd.uniform(260, 560), a + 60, 2700, 30, 30)], 9, (214, 224, 236) if snow else (120, 146, 130), LEAF)
    return m.upload()


def switch_mesh(back=False):
    """Makas: soldaki raydan (z=0) sağdaki raya (z=58) geçen kavisli ray, 1200 birim."""
    m = Mesh()
    n = 40
    f = lambda t: 58 * ((1 - t * t * (3 - 2 * t)) if back else t * t * (3 - 2 * t))
    for i in range(n):
        a, b = i / n, (i + 1) / n
        x0, x1, z0, z1 = a * 1200, b * 1200, f(a), f(b)
        for q in (-11, 11):
            m.quad((x0, -14.6, z0 + q - .9), (x1, -14.6, z1 + q - .9), (x1, -14.6, z1 + q + .9), (x0, -14.6, z0 + q + .9), (0, 1, 0), (214, 218, 226), METAL)
            m.quad((x0, -18, z0 + q - .9), (x1, -18, z1 + q - .9), (x1, -14.6, z1 + q - .9), (x0, -14.6, z0 + q - .9), (0, 0, -1), (150, 154, 162), METAL)
        m.box(x0 + 4, -18, z0 - 18, x0 + 12, -16.2, z0 + 18, (116, 90, 68), WOOD)
    q = 124 if back else 0                                         # makas işareti
    m.box(-8, -18, -34 + q, -4, 26, -30 + q, (60, 64, 72), METAL)
    m.box(-9, 16, -38 + q, -3, 30, -26 + q, (40, 190, 90), LAMP, True)
    return m.upload()


def platform_mesh(mirror=False):
    """Durak: x=0 durma çizgisi, peron arkaya (−x) uzanır; tren z=0'dan geçer."""
    m = Mesh()
    if mirror:                                                     # peron trenin sağında
        put = m.v
        m.v = lambda p, n, col, mat, uv=None: put((p[0], p[1], -p[2]), (n[0], n[1], -n[2]), col, mat, uv)
    a, b = -1900, 70
    m.box(a, -22, -74, b, 0, -23, (150, 146, 140), top=(200, 194, 184))
    m.box(a, 0, -30, b, .3, -27, (250, 204, 60))
    m.box(-2, .3, -74, 2, .7, -23, (225, 40, 40), LAMP)            # durma çizgisi
    m.box(-1, 0, -30, 1, 44, -28, (60, 64, 72), METAL)
    m.box(-1.5, 30, -38, 1.5, 46, -20, (225, 40, 40), LAMP, True)
    m.box(-1.8, 36, -35, 1.8, 40, -23, (255, 255, 255), LAMP, True)
    m.box(-3, -15, -9, 3, -14.4, 9, (225, 40, 40), LAMP)
    for x in range(a + 60, -80, 200):
        m.loft([(0, x, -62, 3.4, 3.4), (4, x, -62, 2, 2), (50, x, -62, 1.6, 1.6)], 9, (62, 74, 98), METAL)
        bench(m, x + 80, -64, 0)
        m.box(x + 40, 47, -50, x + 70, 48, -44, (255, 236, 180), LAMP, True)
    m.box(a + 30, 50, -76, -60, 52.5, -30, (74, 96, 150), bottom=True)
    m.box(a + 30, 48, -31, -60, 52.8, -29.6, (240, 238, 230))
    m.box(a, 0, -78, b, 34, -74, (178, 112, 90), BRICK)
    for x in range(a + 40, b - 60, 110):
        m.box(x, 12, -74.2, x + 56, 28, -73.4, (90, 110, 128), GLASS_LIT)
    return m.upload()


def cab_mesh():
    """Makinist kabini; kamera (0, 21.5, 4)."""
    m = Mesh()
    dk, gr = (40, 44, 54), (92, 98, 112)
    m.box(-24, 0, -20, 14, .6, 20, (60, 62, 70))
    m.box(8, 0, -20, 17, 12.5, 20, gr)
    m.quad((8, 12.5, -20), (8, 12.5, 20), (17, 15, 20), (17, 15, -20), (-.25, .97, 0), dk)
    for z0, z1 in ((-20, -18.6), (18.6, 20), (-.35, .35)):
        m.box(15.6, 14, z0, 17, 34, z1, dk, bottom=True)
    m.box(15.6, 31, -20, 17, 36, 20, dk, bottom=True)
    m.box(-24, 35, -20, 17, 36, 20, (226, 228, 232), bottom=True)
    for z in (-20.4, 20):
        m.box(-24, 0, z, 17, 13, z + .4, gr)
        m.box(-24, 30, z, 17, 36, z + .4, gr)
        for x in (-24, -4, 14):
            m.box(x, 13, z, x + 2, 30, z + .4, dk)
    m.box(-25, 0, -20, -24, 36, 20, gr)
    m.box(-23.9, 0, -5, -23.5, 28, 5, (150, 156, 168))
    rnd = random.Random(3)
    for i in range(9):                                             # düğmeler
        for j in range(2):
            z, x = -13 + i * 1.7, 10.4 + j * 1.8
            m.cyl(x, z, .45, 13.1 + j * .5, 13.9 + j * .5, rnd.choice([(230, 60, 50), (70, 200, 100), (250, 200, 60), (90, 160, 240)]), LAMP, 8)
    for z, c in ((8, (120, 230, 170)), (13, (250, 190, 90))):       # ekranlar
        m.quad((12.4, 13.8, z - 2), (12.4, 13.8, z + 2), (14, 17, z + 2), (14, 17, z - 2), (-.9, .4, 0), dk)
        m.quad((12.3, 14.1, z - 1.7), (12.3, 14.1, z + 1.7), (13.8, 16.8, z + 1.7), (13.8, 16.8, z - 1.7), (-.9, .4, 0), c, LAMP)
    m.cyl(10.5, 4, .4, 13, 17, (200, 204, 210), METAL, 7)
    m.ball(10.5, 17.6, 4, 1, 1, 1, (215, 50, 45), seg=9, rows=6)
    return m.upload()


# ------------------------------------------------------------------ çizici
def _f(a):
    return (ctypes.c_float * len(a))(*a)


def _mul(a, b):
    """Sütun öncelikli 4x4 çarpım a*b."""
    return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]


_ext = [None]


def ext():
    if _ext[0] is None:
        _ext[0] = glGetString(GL_EXTENSIONS)
    return _ext[0]


def yazilim():
    """Ekran kartı yok, işlemci çiziyor: eski Mesa'da yönlü süzme sonsuz döngüye giriyor."""
    if not _yaz:
        r = glGetString(GL_RENDERER) or b""
        _yaz.append(b"llvmpipe" in r or b"softpipe" in r)
    return _yaz[0]


_yaz = []


def texture(surf, mip=True, repeat=False, alpha=True):
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    w = GL_REPEAT if repeat else GL_CLAMP_TO_EDGE
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, w)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, w)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR if mip else GL_LINEAR)
    if mip and "anisotropic" in ext() and not yazilim():
        glTexParameterf(GL_TEXTURE_2D, 0x84FE, 2.0)
    f, k = ("RGBA", GL_RGBA) if alpha else ("RGB", GL_RGB)
    glTexImage2D(GL_TEXTURE_2D, 0, k, surf.get_width(), surf.get_height(), 0, k, GL_UNSIGNED_BYTE, pygame.image.tostring(surf, f))
    if mip:
        glGenerateMipmap(GL_TEXTURE_2D)
    return tid


class Env:
    """Saat (dakika) -> ışık ve gökyüzü."""

    def __init__(self, minutes, snow=False, indoor=False):
        h = minutes / 60
        d = 1. if 7 <= h <= 18 else (h - 5) / 2 if 5 < h < 7 else 1 - (h - 18) / 3 if 18 < h < 21 else 0.
        self.d = d
        self.night = max(0., min(1., 1 - d * 1.25))
        gold = max(0., 1 - abs(d - .5) * 2)
        self.top = mix(mix((.02, .035, .10), (.22, .47, .84), d), (.26, .28, .55), gold * .5)
        self.hor = mix(mix((.07, .09, .19), (.74, .86, .95), d), (.98, .60, .36), gold * .75)
        self.sun = mix((.10, .13, .24), mix((.80, .74, .62), (.95, .50, .28), gold), min(1, d * 1.3))
        self.amb = mix((.20, .23, .38), (.52, .57, .66), d)
        if snow:
            self.amb = mix(self.amb, (.62, .68, .8), .3 * d)
        k = self.night
        self.lamp = (1.05 * k, .78 * k, .42 * k)
        self.sky = mix(self.top, self.hor, .5)
        if indoor:
            self.amb = mix((.74, .70, .62), (.78, .79, .80), d)
            self.sun = mix((.10, .09, .07), (.34, .32, .28), d)
            self.lamp = (0., 0., 0.)


class Renderer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.res = 720                                             # 3D çizim yüksekliği (piksel)
        self.world, self.pers = _program(VS, FS), _program(VSP, FSP)
        self.tex, self.sky = _program(VS, FST), _program(VSS, FSS)
        self.progs = (self.world, self.pers, self.tex, self.sky)
        rnd = random.Random(2)
        n = pygame.Surface((256, 256))
        acc = [[0.] * 256 for _ in range(256)]
        for size, amp in ((8, .5), (16, .25), (32, .14), (64, .11)):
            g = [[rnd.random() for _ in range(size)] for _ in range(size)]
            st = 256 // size
            for y in range(256):
                gy, fy = y // st, (y % st) / st
                fy = fy * fy * (3 - 2 * fy)
                r0, r1, row = g[gy], g[(gy + 1) % size], acc[y]
                for x in range(256):
                    gx, fx = x // st, (x % st) / st
                    fx = fx * fx * (3 - 2 * fx)
                    gx1 = (gx + 1) % size
                    a = r0[gx] + (r0[gx1] - r0[gx]) * fx
                    b = r1[gx] + (r1[gx1] - r1[gx]) * fx
                    row[x] += (a + (b - a) * fy) * amp
        raw = bytearray()
        for y in range(256):
            for x in range(256):
                v = int(max(0, min(1, (acc[y][x] - .5) * 1.7 + .5)) * 255)
                raw += bytes((v, 255 if rnd.random() < .004 else 0, v))
        self.noise = texture(pygame.image.frombuffer(bytes(raw), (256, 256), "RGB"), True, True, False)
        b = pygame.Surface((64, 64), pygame.SRCALPHA)
        for r in range(32, 0, -1):
            pygame.draw.circle(b, (0, 0, 0, int(150 * (1 - r / 32) ** .8)), (32, 32), r)
        self.blob = texture(b, False)
        self.over = None
        for p in self.progs:
            glUseProgram(p.p)
            glUniform1i(p["u_noise"], 1)
            if p is self.tex:
                glUniform1i(p["u_tex"], 0)
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, self.noise)
        glActiveTexture(GL_TEXTURE0)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        for i in range(4):
            glEnableVertexAttribArray(i)
        self.fbo = None
        self.mm = (ctypes.c_float * 16)(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)
        self.in3d = False
        q = Mesh()
        q.quad((-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1), (0, 1, 0), (255, 255, 255), 255, ((0, 0), (1, 0), (1, 1), (0, 1)))
        self.unit = q.upload()
        q = Mesh()
        q.quad((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (0, 0, 1), (255, 255, 255), 255, ((0, 1), (1, 1), (1, 0), (0, 0)))
        self.full = q.upload()
        q = Mesh()
        q.ball(0, 0, 0, 7000, 7000, 7000, (255, 255, 255), seg=20, rows=10, lo=.3)
        self.dome = q.upload()
        q = Mesh()
        for i in range(24):                                        # hedef ışığı
            a, b = i * TAU / 24, (i + 1) * TAU / 24
            for h0, h1, k0, k1 in ((0, 30, 150, 60), (30, 260, 60, 0)):
                p = [(math.cos(t) * 16, h, math.sin(t) * 16) for t in (a, b) for h in (h0, h1)]
                for v, al in ((p[0], k0), (p[2], k0), (p[3], k1), (p[0], k0), (p[3], k1), (p[1], k1)):
                    q.v(v, (0, 1, 0), (255, 205, 80), al, (.5, .5))
        self.beacon = q.upload()
        q = Mesh()
        for i in range(700):
            x, y, z = rnd.uniform(-300, 300), rnd.uniform(0, 260), rnd.uniform(-300, 300)
            q.box(x, y, z, x + .8, y + .8, z + .8, (255, 255, 255))
        self.snow = q.upload()
        wt = pygame.Surface((4, 4), pygame.SRCALPHA)
        wt.fill((255, 255, 255, 255))
        self.white = texture(wt, False)
        self.people = [person_mesh(i) for i in range(5)]
        self.cat = cat_mesh()
        self.cars = {}
        self.cur = self.bound = None
        self.vp = (0, 0, w, h)
        self.mvp = None
        self.time = self.sea = 0.                                   # sea: gidilen yol, su dokusu kayar

    def car(self, kind, extra=""):
        k = kind + extra
        if k not in self.cars:
            self.cars[k] = car_mesh(kind, extra)
            self.bound = None
        return self.cars[k]

    def resize(self, w, h):
        self.w, self.h = w, h
        if self.over is not None:
            glDeleteTextures([self.over])
            self.over = None
        self.drop()

    def drop(self):
        if self.fbo:
            glDeleteFramebuffers([self.fbo[0]])
            glDeleteTextures([self.fbo[1]])
            glDeleteRenderbuffers([self.fbo[2]])
            self.fbo = None

    def target(self):
        """3D sahne daha küçük bir resme çizilip ekrana büyütülür: yüksek çözünürlüklü telefonlarda akıcı olsun."""
        k = self.vp[3] and min(1., self.res / self.vp[3])
        size = (max(16, int(self.vp[2] * k)), max(16, int(self.vp[3] * k)))
        if self.fbo and self.fbo[3] != size:
            self.drop()
        if self.fbo is None:
            t = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, t)
            for a, b in ((GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE), (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE), (GL_TEXTURE_MAG_FILTER, GL_LINEAR), (GL_TEXTURE_MIN_FILTER, GL_LINEAR)):
                glTexParameteri(GL_TEXTURE_2D, a, b)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, size[0], size[1], 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
            f, d = glGenFramebuffers(1), glGenRenderbuffers(1)
            glBindFramebuffer(GL_FRAMEBUFFER, f)
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0)
            glBindRenderbuffer(GL_RENDERBUFFER, d)
            for q in (GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT16):
                if q == GL_DEPTH_COMPONENT24 and "depth24" not in ext():
                    continue
                glRenderbufferStorage(GL_RENDERBUFFER, q, *size)
                glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, d)
                if glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE:
                    break
            self.fbo = (f, t, d, size)
        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo[0])
        glViewport(0, 0, *self.fbo[3])
        self.in3d = True

    # --- kare
    def begin(self, cam, look, fov, env, fog, t, roll=0.):
        self.time = t
        self.cam = cam
        self.cur = self.bound = None
        self.target()
        glClearColor(0, 0, 0, 1)                                   # tam ekranda kenar şeritleri siyah
        glDepthMask(1)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        f = [look[i] - cam[i] for i in range(3)]
        l = math.sqrt(sum(k * k for k in f)) or 1
        f = [k / l for k in f]
        sx, sz = -f[2], f[0]                                       # f x yukarı
        l = math.hypot(sx, sz) or 1
        s = (sx / l, 0., sz / l)
        u = (s[1] * f[2] - s[2] * f[1], s[2] * f[0] - s[0] * f[2], s[0] * f[1] - s[1] * f[0])
        if roll:                                                   # kamera yatışı
            c, k = math.cos(roll), math.sin(roll)
            s, u = tuple(a * c - b * k for a, b in zip(s, u)), tuple(b * c + a * k for a, b in zip(s, u))
        self.fwd = f
        V = [s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0,
             -sum(a * b for a, b in zip(s, cam)), -sum(a * b for a, b in zip(u, cam)), sum(a * b for a, b in zip(f, cam)), 1]
        near, far = (12. if cam[1] > 120 else 2.), 14000.
        c = 1 / math.tan(math.radians(fov) / 2)
        P = [c * self.h / self.w, 0, 0, 0, 0, c, 0, 0, 0, 0, (far + near) / (near - far), -1, 0, 0, 2 * far * near / (near - far), 0]
        self.mvp = _mul(P, V)
        mv = _f(self.mvp)
        for p in self.progs:
            glUseProgram(p.p)
            glUniformMatrix4fv(p["u_mvp"], 1, 0, mv)
        self.env(env, fog)
        self.sea = 0.

    def env(self, e, fog, hl=None, tl=((1, 0, 0), (0, 0, 1))):
        for p in self.progs:
            glUseProgram(p.p)
            glUniform3f(p["u_cam"], *self.cam)
            glUniform3f(p["u_sund"], *SUN)
            glUniform3f(p["u_sun"], *e.sun)
            glUniform1f(p["u_night"], e.night)
            glUniform1f(p["u_time"], self.time)
            if p is self.sky:
                glUniform3f(p["u_top"], *e.top)
                glUniform3f(p["u_hor"], *e.hor)
                continue
            glUniform3f(p["u_amb"], *e.amb)
            glUniform3f(p["u_fogc"], *e.hor)
            glUniform2f(p["u_fog"], *fog)
            glUniform3f(p["u_lampc"], *e.lamp)
            if hl:
                glUniform4f(p["u_hl"], hl[0], 0, hl[1], e.night * 1.1)
                glUniform2f(p["u_hld"], math.cos(hl[2]), math.sin(hl[2]))
            else:
                glUniform4f(p["u_hl"], 0, 0, 0, 0)
        p = self.world
        glUseProgram(p.p)
        glUniform3f(p["u_skyc"], *e.sky)
        glUniform3f(p["u_tl0"], *tl[0])
        glUniform3f(p["u_tl1"], *tl[1])
        glUniform1f(p["u_blink"], float(int(self.time * 5) % 2))
        glUniform1f(p["u_off"], self.sea)
        self.cur = p

    def use(self, p):
        if self.cur is not p:
            glUseProgram(p.p)
            self.cur = p

    def bind(self, m):
        if self.bound is not m:
            glBindBuffer(GL_ARRAY_BUFFER, m.vbo)
            glVertexAttribPointer(0, 3, GL_FLOAT, 0, STRIDE, 0)
            glVertexAttribPointer(1, 3, GL_BYTE, 1, STRIDE, 12)
            glVertexAttribPointer(2, 4, GL_UNSIGNED_BYTE, 1, STRIDE, 16)
            glVertexAttribPointer(3, 2, GL_FLOAT, 0, STRIDE, 20)
            self.bound = m

    def place(self, x=0., h=0., z=0., ang=0., s=1., sx=None, sz=None):
        """Model matrisi: konum, dönüş, ölçek -> geçerli programa."""
        c, k = math.cos(ang), math.sin(ang)
        a, b = s if sx is None else sx, s if sz is None else sz
        m = self.mm
        m[0], m[2], m[5], m[8], m[10] = c * a, k * a, s, -k * b, c * b
        m[12], m[13], m[14] = x, h, z
        glUniformMatrix4fv(self.cur["u_model"], 1, 0, m)

    def draw_sky(self):
        glDepthMask(0)
        glDisable(GL_DEPTH_TEST)
        self.use(self.sky)
        self.bind(self.dome)
        glDrawArrays(GL_TRIANGLES, 0, self.dome.n)
        glEnable(GL_DEPTH_TEST)
        glDepthMask(1)

    def mesh(self, m, x=0., h=0., z=0., ang=0., paint=(1, 1, 1), first=0, n=None):
        self.use(self.world)
        glUniform3f(self.world["u_paint"], *paint)
        self.bind(m)
        self.place(x, h, z, ang)
        glDrawArrays(GL_TRIANGLES, first, m.n if n is None else n)

    def mesh6(self, m, x, h, z, yaw, pitch=0., roll=0., paint=(1, 1, 1)):
        """Burun kaldırma ve yatış da olan çizim (uçaklar)."""
        self.use(self.world)
        glUniform3f(self.world["u_paint"], *paint)
        self.bind(m)
        cy, ky, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
        out = []
        for a, b, c in ((cp, sp, 0.), (-sp * cr, cp * cr, sr), (sp * sr, -cp * sr, cr)):
            out += [cy * a - ky * c, b, ky * a + cy * c, 0.]
        out += [x, h, z, 1.]
        glUniformMatrix4fv(self.world["u_model"], 1, 0, _f(out))
        glDrawArrays(GL_TRIANGLES, 0, m.n)

    def textured(self, m, tid, ground=False, x=0.):
        self.use(self.tex)
        glUniform1f(self.tex["u_mode"], 1. if ground else 0.)
        glBindTexture(GL_TEXTURE_2D, tid)
        self.bind(m)
        self.place(x)
        glDrawArrays(GL_TRIANGLES, 0, m.n)

    def person(self, kind, pal, x, h, z, ang, ph=0., amp=0., sit=0., hold=0., s=1.):
        self.use(self.pers)
        p = self.pers
        glUniform3fv(p["u_pal"], 7, pal)
        glUniform1f(p["u_ph"], ph)
        glUniform1f(p["u_amp"], amp)
        glUniform1f(p["u_sit"], sit)
        glUniform1f(p["u_hold"], hold)
        m = self.cat if kind == "kedi" else self.people[kind]
        self.bind(m)
        self.place(x, h, z, ang, s)
        glDrawArrays(GL_TRIANGLES, 0, m.n)

    def shadows(self, items):
        """items: (x, h, z, rx, rz, ang)"""
        self.use(self.tex)
        glUniform1f(self.tex["u_mode"], 2.)
        glBindTexture(GL_TEXTURE_2D, self.blob)
        glEnable(GL_BLEND)
        glDepthMask(0)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-2., -4.)
        self.bind(self.unit)
        for x, h, z, a, b, ang in items:
            self.place(x, h + .25, z, ang, 1., a, b)
            glDrawArrays(GL_TRIANGLES, 0, 6)
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDepthMask(1)
        glDisable(GL_BLEND)

    def beacons(self, pts):
        if not pts:
            return
        self.use(self.tex)
        glUniform1f(self.tex["u_mode"], 2.)
        glBindTexture(GL_TEXTURE_2D, self.white)
        glEnable(GL_BLEND)
        glDepthMask(0)
        self.bind(self.beacon)
        for x, z in pts:
            self.place(x, 1, z, self.time)
            glDrawArrays(GL_TRIANGLES, 0, self.beacon.n)
        glDepthMask(1)
        glDisable(GL_BLEND)

    def snowfall(self):
        for k in (0, 1):
            self.mesh(self.snow, round(self.cam[0] / 60) * 60, self.cam[1] - 130 + k * 260 - (self.time * 38) % 260, round(self.cam[2] / 60) * 60)

    def overlay(self, surf, dirty):
        if self.over is None:
            self.over = texture(surf, False)
        elif dirty:
            glBindTexture(GL_TEXTURE_2D, self.over)
            raw = surf.get_buffer().raw if surf.get_masks()[0] == 255 and surf.get_pitch() == self.w * 4 else pygame.image.tostring(surf, "RGBA")
            glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, self.w, self.h, GL_RGBA, GL_UNSIGNED_BYTE, raw)
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        glViewport(*self.vp)
        self.use(self.tex)
        glUniform1f(self.tex["u_mode"], 2.)
        glUniformMatrix4fv(self.tex["u_mvp"], 1, 0, _f([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]))
        self.place()
        glDisable(GL_DEPTH_TEST)
        self.bind(self.full)
        if self.in3d:                                              # 3D resmi ekrana büyüt (dikey ters)
            glUniformMatrix4fv(self.tex["u_mvp"], 1, 0, _f([1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]))
            glBindTexture(GL_TEXTURE_2D, self.fbo[1])
            glDrawArrays(GL_TRIANGLES, 0, 6)
            glUniformMatrix4fv(self.tex["u_mvp"], 1, 0, _f([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]))
        self.in3d = False
        glEnable(GL_BLEND)
        glBindTexture(GL_TEXTURE_2D, self.over)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    def project(self, x, h, z):
        """Dünya noktası -> arayüz pikseli (arkadaysa None)."""
        m = self.mvp or [0.] * 16
        w = m[3] * x + m[7] * h + m[11] * z + m[15]
        if w <= 1:
            return None
        return ((m[0] * x + m[4] * h + m[8] * z + m[12]) / w * .5 + .5) * self.w, (.5 - (m[1] * x + m[5] * h + m[9] * z + m[13]) / w * .5) * self.h

    def capture(self):
        """Ekran görüntüsü (test için)."""
        x, y, w, h = self.vp
        glPixelStorei(GL_PACK_ALIGNMENT, 1)
        return pygame.transform.flip(pygame.image.fromstring(read_rgba(x, y, w, h), (w, h), "RGBA"), False, True)


def palette(*cols):
    out = []
    for c in cols:
        out += [v / 255 for v in c]
    return _f(out)
