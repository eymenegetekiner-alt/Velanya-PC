# -*- coding: utf-8 -*-
"""VELANYACRAFT - Android sürümü (dokunmatik düğmeli). GitHub Actions bunu APK yapar."""
import os, sys, math, random, json, time
from array import array

ANDROID = "ANDROID_ARGUMENT" in os.environ
TAM = ANDROID or getattr(sys, "frozen", False)         # telefonda ve akıllı tahtada tam ekran
import pygame

W, H = 1100, 640
BL, RD = 300, 110            # ada (blok) ve yol genişliği
P = BL + RD
NX, NY = 9, 8
WW, WH = NX * P + RD, NY * P + RD

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
def open_window():
    ga = pygame.display.gl_set_attribute
    ga(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_ES)
    ga(pygame.GL_CONTEXT_MAJOR_VERSION, 2)
    ga(pygame.GL_CONTEXT_MINOR_VERSION, 0)
    for n in ("GL_RED_SIZE", "GL_GREEN_SIZE", "GL_BLUE_SIZE"):
        if hasattr(pygame, n):
            ga(getattr(pygame, n), 8)
    size = (0, 0) if TAM else (W, H)
    return pygame.display.set_mode(size, pygame.OPENGL | pygame.DOUBLEBUF | (pygame.FULLSCREEN if TAM else pygame.RESIZABLE))


open_window()
pygame.display.set_caption("VelanyaCraft")
import motor3d as E3                                  # OpenGL penceresi açıldıktan sonra
from motor3d import palette
import ucus3d as U3
import gemi3d as G3
import ev3d as E3D
import kaptan3d as K3
import ses as SES
import ag
import guncel
from surum import SURUM
from sehirler import TURKIYE, SEHIR, KARLI, KIYI, ISIMLER, SOZLER, ILCE, deniz, km, saat, seferler


def ui_surface():
    """RGBA bayt sıralı arayüz resmi: ekran kartına çevirmeden gönderilir."""
    return pygame.Surface((W, H), pygame.SRCALPHA, 32, (0xff, 0xff00, 0xff0000, 0xff000000))


screen = ui_surface()                                 # 3D'nin üstüne binen arayüz
R = E3.Renderer(W, H)
clock = pygame.time.Clock()

BASE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(os.environ.get("ANDROID_PRIVATE") or guncel.veri(os.path.dirname(sys.executable) if TAM else BASE), "velanya_kayit.json")

# ------------------------------------------------------------------ yardımcılar
_fonts, _texts = {}, {}
WHITE, INK, GOLD = (245, 245, 240), (24, 28, 44), (255, 205, 80)
RED, GREEN, BLUE, GREY = (225, 75, 70), (90, 190, 110), (80, 150, 230), (150, 155, 170)


def font(size, bold=False):
    if (size, bold) not in _fonts:
        _fonts[size, bold] = pygame.font.Font(os.path.join(BASE, "fonts", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), max(8, int(size * .88)))
    return _fonts[size, bold]


def render(s, size=18, color=WHITE, bold=False):
    k = (s, size, color, bold)
    if k not in _texts:
        if len(_texts) > 500:
            _texts.clear()
        _texts[k] = font(size, bold).render(s, True, color)
    return _texts[k]


def text(surf, s, pos, size=18, color=WHITE, bold=False, center=False, right=False):
    im = render(str(s), size, tuple(color), bold)
    r = im.get_rect(topleft=pos)
    if center:
        r.center = pos
    if right:
        r.topright = pos
    surf.blit(im, r)
    return r


def wrap(s, size, width, bold=False):
    out = []
    for para in s.split("\n"):
        line = ""
        for w in para.split(" "):
            t = (line + " " + w).strip()
            if font(size, bold).size(t)[0] > width and line:
                out.append(line)
                line = w
            else:
                line = t
        out.append(line)
    return out


def panel(surf, rect, color=(24, 28, 44), alpha=225, radius=12, border=None):
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, alpha), s.get_rect(), border_radius=radius)
    if border:
        pygame.draw.rect(s, border, s.get_rect(), 2, border_radius=radius)
    surf.blit(s, rect)


def mouse_pos(p=None):
    """Pencere pikselini 1100x640 arayüz pikseline çevirir."""
    x, y = p or pygame.mouse.get_pos()
    vx, vy, vw, vh = R.vp
    return int((x - vx) * W / max(1, vw)), int((y - vy) * H / max(1, vh))


def loading(msg="Yükleniyor..."):
    screen.fill((18, 24, 50))
    text(screen, "VELANYACRAFT", (W // 2, H // 2 - 40), 60, GOLD, True, center=True)
    text(screen, msg, (W // 2, H // 2 + 30), 20, center=True)
    R.cur = R.bound = None
    R.overlay(screen, True)
    pygame.display.flip()


def clamp(v, a, b):
    return max(a, min(b, v))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def tone(notes, vol=0.18):
    try:
        buf = array("h")
        for f, d in notes:
            n = int(22050 * d)
            for i in range(n):
                e = min(1, i / 200, (n - i) / 400)
                buf.append(int(32767 * vol * e * math.sin(2 * math.pi * f * i / 22050)))
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None


SND = {
    "ok": tone([(660, .06), (880, .09)]),
    "para": tone([(988, .06), (1319, .14)]),
    "hata": tone([(220, .12), (160, .16)]),
    "bilet": tone([(784, .08), (988, .08), (1175, .14)]),
    "korna": tone([(392, .3)]),
    "siren": tone([(700, .25), (520, .25)], .10),
    "tren": tone([(311, .35), (370, .5)], .16),
}


SESAD = {"korna": "korna", "tren": "tdudu"}


def play(n):
    if not SES.ON[0] or SES.play(SESAD.get(n, ""), .6):
        return
    if SND.get(n):
        SND[n].play()


# ------------------------------------------------------------------ veriler
CITIES = {
    "Lumadoma": dict(anlam="Işık Evi", cim=(118, 172, 104), ev=[(222, 170, 120), (205, 120, 100), (235, 205, 150)]),
    "Sunagari": dict(anlam="Büyük Su", cim=(104, 170, 140), ev=[(150, 190, 215), (225, 225, 215), (120, 160, 190)]),
    "Tekadoma": dict(anlam="Bilgi Evi", cim=(130, 176, 96), ev=[(190, 110, 90), (170, 140, 110), (210, 180, 140)]),
    "Doragari": dict(anlam="Büyük İş", cim=(142, 152, 112), ev=[(150, 150, 155), (170, 125, 100), (125, 135, 150)]),
    "Vadavadi": dict(anlam="Uzak Yol", cim=(226, 234, 242), ev=[(140, 95, 75), (165, 120, 90), (120, 90, 85)]),
}
VELANYA = list(CITIES)
CITIES.update(SEHIR)
# tür: (Türkçe ad, Velani ad, çatı rengi, harita simgesi)
PLACES = {
    "istasyon": ("Tren İstasyonu", "Doma de Vada", (70, 90, 150), "T"),
    "benzin": ("Benzinlik", "Suna de Vada", (200, 60, 50), "B"),
    "kahve": ("Kahve Evi", "Doma de Kava", (120, 78, 50), "K"),
    "hastane": ("Hastane", "Doma Boni", (240, 240, 245), "H"),
    "pastane": ("Pastane", "Nama Miri", (240, 150, 180), "P"),
    "market": ("Market", "Doma de Nama", (70, 160, 90), "M"),
    "banka": ("Banka", "Doma de Luma", (205, 170, 70), "$"),
    "is": ("İş Bulma Kurumu", "Doma de Dora", (90, 130, 140), "İ"),
    "polis": ("Polis Merkezi", "Doma de Pola", (50, 70, 130), "!"),
    "galeri": ("Oto Galeri", "Vada Gari", (100, 100, 115), "G"),
    "ev": ("Evin", "Doma de Mi", (230, 120, 60), "E"),
    "otel": ("Otel", "Doma Domi", (150, 90, 160), "O"),
    "liman": ("Liman", "Doma de Gari", (30, 90, 150), "L"),
    "havaalani": ("Havalimanı", "Doma de Avi", (50, 120, 175), "U"),
}
NAMES = ("Aren Luma Sova Miro Talia Runi Kato Vela Oren Deniz Elif Mert Asya Kaan Defne Bora Lina Teko "
         "Nara Doran Selin Emir Zeyno Pavi Suna Arda Mira Koral Yaman Ada").split()
NAMES_VE = list(NAMES)
TALK = [
    ("Salo, runa! Ti komo?", "Merhaba arkadaş! Nasılsın?"),
    ("Mi boni, tavi.", "İyiyim, teşekkürler."),
    ("Mi vadu a doma.", "Eve gidiyorum."),
    ("Nama de pastane nami!", "Pastanenin yemekleri lezzetli!"),
    ("Mi miru kitan.", "Kedileri seviyorum."),
    ("Ka ti velu Velani?", "Velani konuşuyor musun?"),
    ("Min vo vadu a Sunagari.", "Sunagari'ye gideceğiz."),
    ("Mi ne teku ova banka.", "Banka nerede bilmiyorum."),
    ("Dora gari, luma pini!", "İş büyük, para küçük!"),
    ("Mi pe sunu kava.", "Kahve içtim."),
    ("Vada vadi, vada boni.", "Yol uzak, yol güzel."),
]
FOOD = {  # ad: (fiyat, tokluk, enerji, can)
    "Kahve": (25, 0, 35, 0), "Sütlü kahve": (35, 8, 35, 0), "Sıcak çikolata": (30, 12, 18, 0), "Çay": (12, 0, 14, 2),
    "Pasta dilimi": (45, 32, 12, 0), "Kurabiye": (18, 14, 5, 0), "Kruvasan": (28, 22, 6, 0), "Börek": (32, 34, 6, 0),
    "Yaş pasta": (160, 100, 25, 5), "Su": (8, 3, 6, 2), "Elma": (10, 12, 4, 3), "Ekmek": (14, 24, 2, 0),
    "Sandviç": (38, 42, 8, 0), "Çikolata": (20, 14, 14, 0), "Balık çorbası": (55, 55, 10, 5), "Enerji içeceği": (40, 0, 55, -3),
}
GOODS = {  # 2. el eşyalar: normal değer
    "PS1": 450, "PS2": 600, "PS3": 1000, "PS4": 2600, "PS5": 6500, "PS6": 14000,
    "Xbox": 500, "Xbox 360": 900, "Xbox One": 1900, "Xbox Series X": 6000,
    "Eski telefon": 350, "Akıllı telefon": 3200, "Dizüstü bilgisayar": 4200, "Tüplü televizyon": 250,
    "LED televizyon": 2800, "Bisiklet": 1200, "Gitar": 900, "Fotoğraf makinesi": 1600, "Kulaklık": 400, "Kol saati": 750,
}
CONSOLES = [g for g in GOODS if g.startswith(("PS", "Xbox"))]
JOBS = {  # ad: (tür, çalışma yeri, ücret, görev adımları)
    "Kurye": ("teslim", None, 130, None),
    "Taksici": ("taksi", None, 190, None),
    "Barista": ("mesai", "kahve", 260, ["Çekirdek", "Süt", "Şeker", "Bardak"]),
    "Pastacı": ("mesai", "pastane", 270, ["Un", "Yumurta", "Krema", "Fırın"]),
    "Kasiyer": ("mesai", "market", 230, ["Okut", "Tart", "Poşet", "Para al"]),
    "Doktor": ("mesai", "hastane", 480, ["Dinle", "Ölç", "Yaz", "Sar"]),
    "Bankacı": ("mesai", "banka", 400, ["İmza", "Say", "Mühür", "Kasa"]),
    "Makinist": ("mesai", "istasyon", 440, ["Fren", "Gaz", "Korna", "Kapı"]),
    "Pilot": ("mesai", "havaalani", 900, ["Gaz", "Flap", "Teker", "Kol"]),
    "Gemi Kaptanı": ("mesai", "liman", 700, ["Dümen", "Yol ver", "Düdük", "Demir"]),
    "Pompacı": ("mesai", "benzin", 220, ["Kapak", "Pompa", "Cam sil", "Fiş"]),
}
CARS = {  # ad: (fiyat, azami hız, ivme, renk)
    "Kita Mini": (3500, 300, 230, (240, 190, 60), "mini"), "Vada Sedan": (9000, 380, 290, (80, 130, 200), "sedan"),
    "Gari 4x4": (15000, 400, 330, (70, 110, 80), "4x4"), "Luma Spor": (32000, 540, 470, (220, 50, 60), "spor"),
}


# ------------------------------------------------------------------ oyun durumu
class State:
    def __init__(s):
        s.city = s.home = "Lumadoma"
        s.tel, s.teller = "Vela 1", ["Vela 1"]
        s.hile = False         # gizli düğme bulundu mu
        s.harita, s.kiyafet, s.hediye, s.cikis = 2, 0, False, None
        s.money = 1500
        s.hp = s.food = s.energy = 100.0
        s.time = 9 * 60.0
        s.day = 1
        s.items = []           # {ad, tur, cond, calinti}
        s.job = None
        s.task = None
        s.stars = 0
        s.cool = 0.0
        s.dirty = 0
        s.car = dict(ad="Kita Mini", fuel=60.0, city="Lumadoma", x=None, y=None, ang=0.0)
        s.ticket = None
        s.listings = []
        s.selling = []         # {item, price, t, offer}
        s.cargo = []           # {item, t}
        s.gps = None
        s.best = 0
        s.robt = 0.0           # banka alarm bekleme süresi


G = State()
scene = None
ui = None
toasts = []
running = True


def toast(msg, color=WHITE):
    msg = hello(msg)
    toasts.append([msg, 4.5, color])
    del toasts[:-4]


def set_ui(u):
    global ui
    ui = u


NEEDS = [False]                      # False: açlık ve enerji yok (Ayarlar'dan açılır)
POLIS, CAN = [True], [True]          # Ayarlar'dan kapatılabilir
BENZIN, KAZA, TRAFIK, INSAN, ISIK, GECE, MINI = [True], [True], [True], [True], [True], [True], [True]
MONEY = [False]                      # False: her şey ücretsiz (ESC menüsünden açılır)


def money_text():
    return "%d luma" % G.money if MONEY[0] else "Ücretsiz"


def pay(n):
    if not MONEY[0]:
        play("para")
        return True
    if G.money < n:
        toast("Paran yetmiyor! (%d luma gerekli)" % n, RED)
        play("hata")
        return False
    G.money -= n
    play("para")
    return True


def earn(n):
    G.money += n
    play("para")


def consume(name):
    _, f, e, h = FOOD[name]
    G.food = clamp(G.food + f, 0, 100)
    G.energy = clamp(G.energy + e, 0, 100)
    G.hp = clamp(G.hp + h, 1, 100)
    toast(name + " afiyet olsun!", GREEN)


def wanted(n, why=""):
    if not POLIS[0]:
        return
    G.stars = clamp(max(G.stars, n), 0, 5)
    G.cool = 0
    toast("Polis seni arıyor! " + why, RED)
    play("siren")


def new_listings():
    G.listings = []
    for name in random.sample(CONSOLES, 6) + random.sample([g for g in GOODS if g not in CONSOLES], 4):
        c = random.randint(35, 98)
        price = int(GOODS[name] * (0.45 + c / 180) * random.uniform(.75, 1.2) / 10) * 10
        G.listings.append(dict(ad=name, cond=c, price=price, seller=random.choice(NAMES), tried=False))


def item_value(it):
    if it["tur"] == "esya":
        return int(GOODS[it["ad"]] * (0.45 + it["cond"] / 180))
    return FOOD[it["ad"]][0] if it["ad"] in FOOD else 60


def save_game(silent=False):
    if isinstance(scene, City):
        scene.store_car()
        G.px, G.py = scene.x, scene.y
    G.ayar = dict({q[1]: q[2][0] for l in ayarlar() for q in l}, grafik=QUALITY[0])
    G.trip = scene.t if isinstance(scene, Train) else None
    d = {k: v for k, v in G.__dict__.items() if k not in ("stars", "cool", "dirty", "task")}
    try:
        with open(SAVE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        if not silent:
            toast("Oyun kaydedildi.", GREEN)
    except OSError:
        toast("Kaydedilemedi!", RED)


def load_game():
    global G
    try:
        with open(SAVE, encoding="utf-8") as f:
            d = json.load(f)
        G = State()
        G.__dict__.update(d)
        if d.get("harita") != 2:                             # şehirler büyüdü: eski yerler geçersiz
            G.harita = 2
            G.car.update(x=None, y=None)
            G.gps = G.task = None
            for q in ("px", "py"):
                G.__dict__.pop(q, None)
        dress()
        for k, q in [("grafik", QUALITY)] + [q[1:3] for l in ayarlar() for q in l]:
            q[0] = d.get("ayar", {}).get(k, q[0])
        return True
    except (OSError, ValueError):
        return False


def tick(dt):
    """Her sahnede akan zaman: açlık, kargo, ilanlar."""
    check_ticket()
    G.time += dt * 2 * SAAT[0]
    if G.time >= 1440:
        G.time -= 1440
        G.day += 1
        new_listings()
        toast("Yeni gün: %d. gün. 2. El'de yeni ilanlar var." % G.day, GOLD)
    if not NEEDS[0]:
        G.food = G.energy = 100.
    G.food = max(0, G.food - dt * .14)
    G.energy = max(0, G.energy - dt * .07)
    if isinstance(scene, (Train, Cab, Jet, Road)):                 # uzun yolculukta açlıktan bayılma
        G.food, G.energy = max(G.food, 20), max(G.energy, 20)
    if not POLIS[0]:
        G.stars = G.dirty = 0
    if not CAN[0]:
        G.hp = 100.
    if G.food <= 0:
        G.hp -= dt * .8
    elif G.food > 50 and G.hp < 100:
        G.hp = min(100, G.hp + dt * .25)
    G.robt = max(0, G.robt - dt)
    for c in G.cargo[:]:
        c["t"] -= dt
        if c["t"] <= 0:
            G.cargo.remove(c)
            if c["item"]["tur"] != "telefon":
                G.items.append(c["item"])
                toast("Kargo geldi: %s" % c["item"]["ad"], GREEN)
            if c["item"]["ad"] in TEL:
                tel_got(c["item"]["ad"])
            play("ok")
    for s in G.selling:
        if s["offer"] is None:
            s["t"] -= dt
            if s["t"] <= 0:
                s["offer"] = int(s["price"] * random.uniform(.7, 1.05))
                s["buyer"] = random.choice(NAMES)
                toast("2. El: %s, %s için %d luma teklif etti." % (s["buyer"], s["item"]["ad"], s["offer"]), GOLD)
                play("ok")


# ------------------------------------------------------------------ arayüz
class Menu:
    """Tıklanabilir, kaydırılabilir liste. phone=True olursa telefon ekranında görünür."""

    def __init__(self, title, opts, info="", phone=False, back=None, who=None):
        info = hello(info)
        self.title, self.opts, self.info, self.phone, self.back, self.who = title, opts, info, phone, back, who
        self.sel, self.off = 0, 0
        w = tel()["w"] if phone else 560
        self.lines = wrap(info, 16, w - 50) if info else []
        head = 62 + len(self.lines) * 22 + (0 if not self.lines else 10)
        self.rowh = 40
        if phone:
            self.rect = tel_rect(45, True)
            self.vis = (self.rect.h - head - 52) // self.rowh
        else:
            self.vis = min(len(opts), 9, (560 - head) // self.rowh)
            h = head + self.vis * self.rowh + 20
            self.rect = pygame.Rect((W - w) // 2, (H - h) // 2, w, h)
        self.head = head

    def rows(self):
        for n in range(self.vis):
            i = n + self.off
            if i < len(self.opts):
                yield i, pygame.Rect(self.rect.x + 16, self.rect.y + self.head + n * self.rowh, self.rect.w - 32, self.rowh - 5)

    def close(self):
        set_ui(self.back() if self.back else None)

    def choose(self, i):
        if 0 <= i < len(self.opts):
            fn = self.opts[i][1]
            set_ui(None)
            if fn:
                fn()

    def event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.close()
            elif e.key in (pygame.K_DOWN, pygame.K_s) and self.opts:
                self.sel = (self.sel + 1) % len(self.opts)
            elif e.key in (pygame.K_UP, pygame.K_w) and self.opts:
                self.sel = (self.sel - 1) % len(self.opts)
            elif e.key in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self.choose(self.sel)
            elif pygame.K_1 <= e.key <= pygame.K_9:
                self.choose(e.key - pygame.K_1)
            self.off = clamp(self.off, self.sel - self.vis + 1, self.sel)
        elif e.type == pygame.MOUSEWHEEL:
            self.off = clamp(self.off - e.y, 0, max(0, len(self.opts) - self.vis))
            self.sel = clamp(self.sel, self.off, self.off + self.vis - 1)
        elif e.type == pygame.MOUSEMOTION:
            for i, r in self.rows():
                if r.collidepoint(e.pos):
                    self.sel = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in self.rows():
                if r.collidepoint(e.pos):
                    return self.choose(i)
            if not self.rect.inflate(30, 60).collidepoint(e.pos) or (
                    self.phone and e.pos[1] > self.rect.bottom - 40):
                self.close()

    def update(self, dt):
        pass

    def draw(self, s):
        r = self.rect
        if self.phone:
            phone_frame(s, r)
        else:
            panel(s, r, border=GOLD, alpha=242)
            if self.who:
                draw_face(s, r.right - 44, r.y + 36, self.who)
        th = tel() if self.phone else dict(title=GOLD, sub=(205, 210, 225), sel=(74, 88, 135), row=(44, 51, 78), fg=WHITE)
        text(s, self.title, (r.x + 22, r.y + (30 if self.phone else 16)), 20 if self.phone else 24, th["title"], True)
        for n, l in enumerate(self.lines):
            text(s, l, (r.x + 24, r.y + 58 + n * 22), 16, th["sub"])
        for i, b in self.rows():
            on = i == self.sel
            pygame.draw.rect(s, th["sel"] if on else th["row"], b, border_radius=8 if not self.phone else 2 if th["icon"] == "tus" else 10)
            o = self.opts[i]
            text(s, o[0], (b.x + 12, b.y + 7), 15 if self.phone else 17, th["fg"])
            if len(o) > 2 and (MONEY[0] or not o[2].lstrip("+").isdigit()):      # para kapalıysa fiyat gösterme
                text(s, o[2], (b.right - 12, b.y + 7), 15 if self.phone else 17, th["title"], right=True)
        if len(self.opts) > self.vis:
            hh = self.vis * self.rowh
            y = r.y + self.head + hh * self.off / len(self.opts)
            pygame.draw.rect(s, GREY, (r.right - 11, y, 4, hh * self.vis / len(self.opts)), border_radius=2)


def tel_rect(y, mid):
    w = tel()["w"]
    return pygame.Rect(W // 2 - w // 2 if mid else W - 42 - w, y, w, 550)


_telbg = {}


def phone_frame(s, r):
    th = tel()
    pygame.draw.rect(s, th["body"], r.inflate(20, 24), border_radius=th["r"])
    pygame.draw.rect(s, th["edge"], r.inflate(20, 24), 2, border_radius=th["r"])
    k = (th["bg"], r.size, th["r"])
    if k not in _telbg:                                       # duvar kâğıdı bir kez çizilir
        im = pygame.Surface(r.size, pygame.SRCALPHA)
        g = pygame.Surface((1, r.h // 2), pygame.SRCALPHA)
        for y in range(r.h // 2):
            q = y / (r.h // 2)
            g.set_at((0, y), tuple(int(a + (b - a) * q) for a, b in zip(*th["bg"])) + (255,))
        pygame.draw.rect(im, (255, 255, 255, 255), im.get_rect(), border_radius=max(4, th["r"] - 10))
        im.blit(pygame.transform.scale(g, r.size), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        _telbg.clear()
        _telbg[k] = im
    s.blit(_telbg[k], r)
    text(s, "%02d:%02d" % (G.time // 60, G.time % 60), (r.x + 18, r.y + 6), 13, th["fg"])
    text(s, money_text(), (r.right - 18, r.y + 6), 13, th["title"], right=True)
    if th["icon"] == "cam":                                   # üstte kamera adası
        pygame.draw.rect(s, (8, 8, 12), (r.centerx - 38, r.y + 6, 76, 18), border_radius=9)
        pygame.draw.circle(s, (40, 60, 110), (r.centerx + 26, r.y + 15), 4)
    if th["w"] > 400:                                         # katlanma çizgisi
        pygame.draw.line(s, tuple(max(0, v - 8) for v in th["bg"][0]), (r.centerx, r.y + 2), (r.centerx, r.bottom - 3), 2)
    if th["icon"] == "tus":
        for q in (-1, 0, 1):
            pygame.draw.rect(s, (54, 60, 70), (r.centerx - 22 + q * 62, r.bottom - 20, 44, 12), border_radius=6)
    else:
        pygame.draw.rect(s, th["sub"], (r.centerx - 45, r.bottom - 16, 90, 5), border_radius=3)


def draw_face(s, x, y, seed):
    rnd = random.Random(seed)
    pygame.draw.circle(s, rnd.choice([(245, 205, 170), (210, 160, 120), (150, 105, 75)]), (x, y), 20)
    pygame.draw.rect(s, rnd.choice([(60, 40, 30), (30, 30, 35), (170, 110, 50)]), (x - 20, y - 22, 40, 14),
                     border_top_left_radius=14, border_top_right_radius=14)
    pygame.draw.circle(s, INK, (x - 7, y), 2)
    pygame.draw.circle(s, INK, (x + 7, y), 2)
    pygame.draw.arc(s, INK, (x - 8, y - 1, 16, 12), math.pi, 2 * math.pi, 2)


def phone_peek(s):
    """Altta duran telefon ucu; tıklayınca (veya T) yukarı çıkar."""
    if isinstance(ui, Phone) or getattr(ui, "phone", False):
        return
    r = tel_rect(H - 40, True)
    phone_frame(s, r)
    if any(x["offer"] for x in G.selling):
        pygame.draw.circle(s, RED, (r.right + 2, r.y - 6), 9)
    text(s, "TELEFON", (r.centerx - 28, r.y + 8), 12, tel()["sub"])


class Phone:
    APPS = [("Harita", BLUE), ("2. El", (240, 140, 60)), ("Çanta", (150, 110, 80)), ("İşim", (90, 150, 150)),
            ("Taksi", (235, 195, 50)), ("Sözlük", (140, 110, 200)), ("oBilet", (40, 150, 170)),
            ("Durum", GREEN), ("Kaydet", (120, 130, 150)), ("Şehirden çık", (200, 80, 70)), ("Gemi", (30, 100, 170)), ("Telefon", (120, 90, 190))]

    def __init__(self):
        self.r = tel_rect(45, True)
        self.t = 0

    def cells(self):
        for i, a in enumerate(self.APPS):
            n = tel()["n"]
            g = (self.r.w - 32) / n
            yield a, pygame.Rect(int(self.r.x + 16 + (i % n) * g + g / 2 - 34), self.r.y + 126 + (i // n) * 99, 68, 68)

    def event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE, pygame.K_t, pygame.K_TAB):
                set_ui(None)
            elif pygame.K_1 <= e.key <= pygame.K_9:
                self.open(self.APPS[e.key - pygame.K_1][0])
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for (n, _), c in self.cells():
                if c.inflate(16, 26).collidepoint(e.pos):
                    return self.open(n)
            if not self.r.inflate(20, 24).collidepoint(e.pos) or e.pos[1] > self.r.bottom - 40:
                set_ui(None)

    def open(self, n):
        play("ok")
        {"Harita": open_map, "2. El": app_market, "Çanta": app_bag, "İşim": app_job, "Taksi": app_taxi,
         "Sözlük": app_dict, "oBilet": app_obilet, "Durum": app_status, "Kaydet": save_game, "Şehirden çık": app_road, "Gemi": app_ship, "Telefon": app_tel}[n]()

    def update(self, dt):
        self.t = min(1, self.t + dt * 5)

    def draw(self, s):
        off = int((1 - self.t) ** 2 * (H - 85))
        self.r.y = 45 + off
        th = tel()
        phone_frame(s, self.r)
        text(s, "%02d:%02d" % (G.time // 60, G.time % 60), (self.r.centerx, self.r.y + 62), 42, th["fg"], th["icon"] == "tus", center=True)
        text(s, "%d. gün, %s" % (G.day, G.city), (self.r.centerx, self.r.y + 100), 15, th["sub"], center=True)
        for (n, c), r in self.cells():
            tel_icon(s, r, n, c, th)
            text(s, n, (r.centerx, r.bottom + 13), 14 if len(n) < 11 else 13, th["fg"], center=True)
            if n == "2. El" and any(x["offer"] for x in G.selling):
                pygame.draw.circle(s, RED, (r.right - 4, r.y + 4), 9)
        if th["w"] > 400:                                     # geniş ekranda alttaki bilgi kartı
            q = pygame.Rect(self.r.x + 24, self.r.y + 430, self.r.w - 48, 74)
            pygame.draw.rect(s, th["row"], q, border_radius=16)
            text(s, "Araban: %s, %s, benzin %d" % (G.car["ad"], G.car["city"], G.car["fuel"]), (q.x + 18, q.y + 12), 16, th["fg"])
            text(s, G.task["text"] if G.task else "Görevin yok, keyfine bak.", (q.x + 18, q.y + 40), 15, th["sub"])


def phone_menu(title, opts, info="", back=Phone):
    set_ui(Menu(title, opts, info, phone=True, back=back))


def app_market():
    def buy_menu(l):
        def cargo():
            if pay(l["price"] + 40):
                G.listings.remove(l)
                G.cargo.append(dict(item=dict(ad=l["ad"], tur="esya", cond=l["cond"], calinti=False), t=20))
                toast("Kargo yolda, 20 saniyeye gelir.", GREEN)

        def meet():
            if not isinstance(scene, City):
                return toast("Elden almak için sokakta olmalısın.", RED)
            if G.task:
                return toast("Önce elindeki işi bitir.", RED)
            G.listings.remove(l)
            G.task = dict(kind="elden", pos=scene.random_door(), l=l, pay=0, t=None,
                          text="%s ile buluş: %s (%d luma)" % (l["seller"], l["ad"], l["price"]))
            toast("Buluşma yeri haritada işaretli.", GOLD)

        def haggle():
            if l["tried"]:
                toast("%s: Son fiyat bu!" % l["seller"], RED)
            elif random.random() < .55:
                l["price"] = int(l["price"] * random.uniform(.75, .92) / 10) * 10
                toast("%s: Tamam, %d luma olsun." % (l["seller"], l["price"]), GREEN)
            else:
                toast("%s: Olmaz, fiyat net!" % l["seller"], RED)
            l["tried"] = True
            buy_menu(l)

        phone_menu(l["ad"], [("Kargoyla al (+40)", cargo), ("Elden al", meet), ("Pazarlık yap", haggle)],
                   "Satıcı: %s\nDurumu: %%%d\nFiyat: %d luma" % (l["seller"], l["cond"], l["price"]),
                   back=lambda: (app_market(), ui)[1])

    if not G.listings:
        new_listings()
    opts = [("Eşya sat", app_sell, ">"), ("İlanlarım / teklifler", app_offers, str(len(G.selling)))]
    opts += [("%s (%%%d)" % (l["ad"], l["cond"]), (lambda l=l: buy_menu(l)), str(l["price"])) for l in G.listings]
    phone_menu("2. El Eşya", opts)


def app_sell():
    goods = [it for it in G.items if it["tur"] == "esya"]

    def price_menu(it):
        def put(m):
            G.items.remove(it)
            G.selling.append(dict(item=it, price=int(v * m), t=random.uniform(6, 12) * m * m, offer=None, buyer=""))
            toast("İlan verildi: " + it["ad"], GREEN)
            app_offers()

        v = item_value(it)
        phone_menu("Fiyat seç", [("Ucuz, hızlı satılır", lambda: put(.8), str(int(v * .8))),
                                 ("Normal", lambda: put(1), str(v)),
                                 ("Pahalı, yavaş satılır", lambda: put(1.5), str(int(v * 1.5)))],
                   it["ad"] + " satıyorsun.", back=lambda: (app_sell(), ui)[1])

    phone_menu("Eşya sat", [("%s (%%%d)" % (i["ad"], i["cond"]), (lambda i=i: price_menu(i)), str(item_value(i))) for i in goods],
               "" if goods else "Satacak eşyan yok.", back=lambda: (app_market(), ui)[1])


def app_offers():
    def offer(s):
        def yes():
            G.selling.remove(s)
            earn(s["offer"])
            toast("Satıldı! +%d luma" % s["offer"], GREEN)

        def no():
            s["offer"], s["t"] = None, random.uniform(10, 20)
            app_offers()

        def cancel():
            G.selling.remove(s)
            G.items.append(s["item"])
            app_offers()

        o = [("İlanı kaldır", cancel)]
        if s["offer"]:
            o = [("Kabul et", yes, str(s["offer"])), ("Reddet", no)] + o
        phone_menu(s["item"]["ad"], o, "%s, %d luma teklif ediyor." % (s["buyer"], s["offer"]) if s["offer"] else "Alıcı bekleniyor...",
                   back=lambda: (app_offers(), ui)[1])

    phone_menu("İlanlarım", [(s["item"]["ad"], (lambda s=s: offer(s)), "TEKLİF" if s["offer"] else "bekliyor") for s in G.selling],
               "" if G.selling else "İlanın yok.", back=lambda: (app_market(), ui)[1])


def app_bag():
    def use(it):
        if it["ad"] in FOOD:
            G.items.remove(it)
            consume(it["ad"])
            app_bag()
        elif it["ad"] == "Benzin bidonu":
            if isinstance(scene, City) and scene.mycar and dist((scene.x, scene.y), (scene.mycar.x, scene.mycar.y)) < 90:
                G.items.remove(it)
                scene.mycar.fuel = min(100, scene.mycar.fuel + 30)
                toast("Arabaya 30 birim benzin koydun.", GREEN)
            else:
                toast("Bidonu kullanmak için arabanın yanına git.", RED)
        elif it["ad"] in CONSOLES:
            toast("Konsolu evde ya da otelde oynayabilirsin. Satmak için 2. El.", GOLD)
        else:
            toast("Bunu 2. El uygulamasından satabilirsin.", GOLD)

    phone_menu("Çanta", [(i["ad"] + (" (çalıntı)" if i.get("calinti") else ""), (lambda i=i: use(i)),
                          "ye/iç" if i["ad"] in FOOD else "%%%d" % i["cond"] if i["tur"] == "esya" else "kullan") for i in G.items],
               "" if G.items else "Çantan boş.")


def app_job():
    if not G.job:
        return phone_menu("İşim", [], "Mesleğin yok. İş Bulma Kurumu'na git (haritada İ).")
    kind, place, wage, _ = JOBS[G.job]
    if G.job in KAPJOB:
        f = be_pilot if G.job == "Pilot" else be_captain
        return phone_menu("İşim: " + G.job, [("Göreve başla", f)], "Kaptan sensin. Yardımcın yanında, istersen kumandayı ona verirsin.")
    if G.job == "Makinist":
        return phone_menu("İşim: Makinist", [("Treni sür", drive_train)], "Tren kaptanısın. İstediğin yerden trene geçebilirsin.")
    if G.task:
        def quit_task():
            G.task = None
            toast("Görev bırakıldı.")
        return phone_menu("İşim: " + G.job, [("Görevi bırak", quit_task)], G.task["text"])
    if kind == "mesai":
        return phone_menu("İşim: " + G.job, [], "Mesaiye başlamak için %s kapısına git. Ücret: en çok %d luma." % (PLACES[place][0], wage))
    phone_menu("İşim: " + G.job, [("Yeni görev al", start_task)],
               "Paketleri adreslere götür." if kind == "teslim" else "Yolcuyu arabanla al, gideceği yere bırak.")


def start_task():
    if not isinstance(scene, City):
        return toast("Göreve sokakta başlayabilirsin.", RED)
    kind, _, wage, _ = JOBS[G.job]
    pos = scene.random_door()
    d = dist(pos, (scene.x, scene.y))
    if kind == "teslim":
        G.task = dict(kind="teslim", pos=pos, pay=int(wage + d * .1), t=45 + d / 26, text="Paketi teslim et")
    else:
        G.task = dict(kind="taksi1", pos=pos, pay=wage, t=None, text="Yolcuyu arabayla al")
    toast("Görev başladı! Sarı işareti takip et.", GOLD)


def app_dict():
    words = """salo merhaba|tavi teşekkürler|ya / ne evet / hayır|mi / ti / lo ben / sen / o|min / tin / lon biz / siz / onlar
vela dil|mira sevgi|miru sevmek|nama yemek|namu yemek yemek|nami lezzetli|suna su|sunu içmek|kava kahve|teka bilgi|teku bilmek
vada yol|vadu gitmek|vadi uzak|doma ev|domu yaşamak|dora iş|runa arkadaş|kita kedi|luma ışık, para|boni iyi|gadi kötü
gari büyük|pini küçük|ova nerede|komo nasıl|ke / ki ne / kim|pe geçmiş zaman|vo gelecek zaman|ka soru|de sahiplik""".replace("\n", "|").split("|")
    out = []
    for w in words:
        n = 5 if w.startswith(("mi /", "min /")) else 3 if "/" in w.split(" ")[1] else 1
        p = w.split(" ")
        out.append((" ".join(p[:n]), app_dict, " ".join(p[n:])))
    phone_menu("Velani Sözlük", out)


def app_status():
    phone_menu("Durum", [], "Can: %d\n%s\nMeslek: %s\nAraba: %s (%s)\nBenzin: %d\nPara: %d luma\nOyun rekoru: %d" % (
        G.hp, "Tokluk: %d\nEnerji: %d\n" % (G.food, G.energy) if NEEDS[0] else "", G.job or "yok", G.car["ad"], G.car["city"], G.car["fuel"], G.money, G.best))


def open_map():
    if isinstance(scene, City):
        set_ui(MapUI())
    else:
        toast("Harita sokakta açılır.", RED)


class MapUI:
    def __init__(self):
        self.sc = 540 / WH
        self.r = pygame.Rect(40, 58, int(WW * self.sc), 540)
        self.img = pygame.transform.smoothscale(scene.img, self.r.size)

    def pt(self, p):
        return self.r.x + p[0] * self.sc, self.r.y + p[1] * self.sc

    def update(self, dt):
        pass

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_m, pygame.K_t, pygame.K_TAB):
            set_ui(None)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 3:
                for b in self.places():
                    if dist(e.pos, self.pt(b["rect"].center)) < 18:
                        G.gps = list(b["door"])
                        toast("Hedef işaretlendi: " + PLACES[b["type"]][0], GOLD)
                        return set_ui(None)
                G.gps = None
                return
            for i, b in enumerate(self.places()):
                if dist(e.pos, self.pt(b["rect"].center)) < 18 or pygame.Rect(720, 100 + i * 32, 350, 30).collidepoint(e.pos):
                    return place_menu(PLACES[b["type"]][0], b["door"], b)
            set_ui(None)
            if self.r.collidepoint(e.pos):
                place_menu("Haritadaki yer", ((e.pos[0] - self.r.x) / self.sc, (e.pos[1] - self.r.y) / self.sc))

    def places(self):
        return [b for b in scene.b if b["type"] in PLACES]

    def draw(self, s):
        panel(s, (20, 12, W - 40, H - 24), alpha=248, border=GOLD)
        text(s, "%s haritası (%s)" % (G.city, CITIES[G.city]["anlam"]), (40, 20), 22, GOLD, True)
        s.blit(self.img, self.r)
        for i, b in enumerate(self.places()):
            c, n = PLACES[b["type"]][2], PLACES[b["type"]]
            for q in (self.pt(b["rect"].center), (738, 115 + i * 32)):
                pygame.draw.circle(s, INK, q, 14)
                pygame.draw.circle(s, c, q, 12)
                text(s, n[3], q, 14, INK if sum(c) > 420 else WHITE, True, center=True)
            text(s, n[0], (760, 103 + i * 32), 16)
        text(s, "Bir yere dokun: taksi, yol tarifi", (720, 64), 16, GREY)
        text(s, "Kapatmak için X", (720, 580), 14, GREY)
        if scene.mycar:
            q = self.pt((scene.mycar.x, scene.mycar.y))
            pygame.draw.rect(s, (255, 255, 255), (q[0] - 7, q[1] - 5, 14, 10))
            pygame.draw.rect(s, RED, (q[0] - 5, q[1] - 3, 10, 6))
        draw_route(s, lambda p: self.pt((min(p[0], WW + 60), p[1])))
        q = self.pt((WW, EY))
        pygame.draw.polygon(s, (30, 150, 90), [(q[0] - 4, q[1] - 9), (q[0] + 14, q[1]), (q[0] - 4, q[1] + 9)])
        text(s, "ÇIKIŞ", (q[0] + 2, q[1] + 10), 12, GREEN, True)
        for p, c in ((G.gps, GOLD), (G.task and G.task["pos"], (255, 120, 255))):
            if p:
                pygame.draw.circle(s, c, self.pt((min(p[0], WW), p[1])), 8, 3)
        pygame.draw.circle(s, WHITE, self.pt((scene.x, scene.y)), 7)
        pygame.draw.circle(s, BLUE, self.pt((scene.x, scene.y)), 5)


# ------------------------------------------------------------------ mini oyunlar
class LockGame:
    """Kasa/kilit: çubuk yeşil alandayken BOŞLUK."""

    def __init__(self, title, rounds, speed, win, lose):
        self.title, self.n, self.speed, self.win, self.lose = title, rounds, speed, win, lose
        self.i = self.t = 0
        self.new()

    def new(self):
        self.w = max(.09, .2 - self.i * .02)
        self.a = random.uniform(.05, .9 - self.w)

    def pos(self):
        return .5 + .5 * math.sin(self.t * self.speed * (1 + self.i * .15))

    def update(self, dt):
        self.t += dt

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            set_ui(None)
            toast("Vazgeçtin.")
        elif (e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE) or (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1):
            if self.a <= self.pos() <= self.a + self.w:
                self.i += 1
                play("ok")
                if self.i >= self.n:
                    set_ui(None)
                    return self.win()
                self.new()
            else:
                play("hata")
                set_ui(None)
                self.lose()

    def draw(self, s):
        r = pygame.Rect(W // 2 - 300, H // 2 - 110, 600, 220)
        panel(s, r, border=RED, alpha=245)
        text(s, self.title, (W // 2, r.y + 34), 24, GOLD, True, center=True)
        text(s, "Çubuk yeşildeyken ekrana dokun   %d / %d" % (self.i, self.n), (W // 2, r.y + 72), 17, center=True)
        b = pygame.Rect(r.x + 40, r.y + 110, 520, 46)
        pygame.draw.rect(s, (60, 65, 90), b, border_radius=8)
        pygame.draw.rect(s, GREEN, (b.x + self.a * b.w, b.y, self.w * b.w, b.h), border_radius=6)
        pygame.draw.rect(s, WHITE, (b.x + self.pos() * b.w - 3, b.y - 8, 6, b.h + 16), border_radius=3)
        text(s, "Sağ üstteki X: vazgeç", (W // 2, r.bottom - 26), 14, GREY, center=True)


class WorkGame:
    """Mesai: siparişteki adımları 1-4 ile sırayla yap."""

    def __init__(self, job):
        self.job = job
        self.steps, self.wage = JOBS[job][3], JOBS[job][2]
        self.round = self.good = 0
        self.new()

    def new(self):
        self.seq = [random.randrange(4) for _ in range(4 + self.round // 2)]
        self.i = 0
        self.t = self.max = 7 - self.round * .3

    def next(self, ok):
        self.good += ok
        play("ok" if ok else "hata")
        self.round += 1
        if self.round >= 5:
            set_ui(None)
            p = int(self.wage * self.good / 5)
            earn(p)
            G.energy = max(0, G.energy - 18)
            G.time += 120
            toast("Mesai bitti: %d/5 başarılı, +%d luma" % (self.good, p), GREEN)
        else:
            self.new()

    def update(self, dt):
        self.t -= dt
        if self.t <= 0:
            self.next(False)

    def press(self, k):
        if self.seq[self.i] == k:
            self.i += 1
            if self.i == len(self.seq):
                self.next(True)
        else:
            self.next(False)

    def btn(self, k):
        return pygame.Rect(W // 2 - 290 + k * 148, H // 2 + 70, 136, 54)

    def event(self, e):
        if e.type == pygame.KEYDOWN:
            if pygame.K_1 <= e.key <= pygame.K_4:
                self.press(e.key - pygame.K_1)
            elif e.key == pygame.K_ESCAPE:
                set_ui(None)
                toast("Mesaiyi yarım bıraktın, ücret yok.", RED)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for k in range(4):
                if self.btn(k).collidepoint(e.pos):
                    return self.press(k)

    def draw(self, s):
        cols = [BLUE, (215, 130, 60), (160, 100, 200), (60, 160, 110)]
        r = pygame.Rect(W // 2 - 320, H // 2 - 170, 640, 330)
        panel(s, r, border=GOLD, alpha=245)
        text(s, "%s mesaisi   %d / 5" % (self.job, self.round + 1), (W // 2, r.y + 34), 24, GOLD, True, center=True)
        text(s, "Adımları soldan sağa, sırayla dokun", (W // 2, r.y + 68), 16, center=True)
        n = len(self.seq)
        for i, k in enumerate(self.seq):
            b = pygame.Rect(W // 2 - n * 50 + i * 100, r.y + 105, 92, 56)
            pygame.draw.rect(s, cols[k] if i >= self.i else (60, 65, 85), b, border_radius=8)
            text(s, self.steps[k], b.center, 15, WHITE, True, center=True)
        pygame.draw.rect(s, (60, 65, 90), (r.x + 40, r.y + 190, 560, 10), border_radius=5)
        pygame.draw.rect(s, GREEN if self.t > 2 else RED, (r.x + 40, r.y + 190, 560 * max(0, self.t / self.max), 10), border_radius=5)
        for k in range(4):
            pygame.draw.rect(s, cols[k], self.btn(k), border_radius=10)
            text(s, "%d  %s" % (k + 1, self.steps[k]), self.btn(k).center, 16, WHITE, True, center=True)


HOLD = [0, 0]                        # konsol oyunu: ekranın solu / sağı basılı


class ConsoleGame:
    """Konsolda oynanan oyun: Fener Yakala."""

    def __init__(self, name):
        self.name = name
        self.lv = CONSOLES.index(name) % 6
        self.x, self.t, self.score, self.objs, self.sp = 300, 30.0, 0, [], 0
        self.c = [(150, 150, 150), (60, 90, 200), (40, 40, 60), (30, 80, 170), (90, 60, 180), (20, 140, 170)][self.lv]

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.t = 0

    def update(self, dt):
        self.x = clamp(self.x + (HOLD[1] - HOLD[0]) * 480 * dt, 30, 570)
        self.sp -= dt
        if self.sp <= 0:
            self.sp = .38
            self.objs.append([random.uniform(20, 580), -10, random.random() < .3])
        for o in self.objs[:]:
            o[1] += (210 + self.lv * 25) * dt
            if o[1] > 330 and abs(o[0] - self.x) < 45 and o[1] < 365:
                self.score = max(0, self.score + (-5 if o[2] else 3))
                play("hata" if o[2] else "ok")
                self.objs.remove(o)
            elif o[1] > 380:
                self.objs.remove(o)
        self.t -= dt
        if self.t <= 0:
            set_ui(None)
            G.best = max(G.best, self.score)
            G.energy = min(100, G.energy + 8)
            toast("%s: skor %d, rekor %d" % (self.name, self.score, G.best), GOLD)

    def draw(self, s):
        r = pygame.Rect(W // 2 - 330, 60, 660, 500)
        pygame.draw.rect(s, (22, 22, 28), r, border_radius=16)
        v = pygame.Surface((600, 380))
        v.fill(tuple(c // 3 for c in self.c))
        for i in range(30):
            v.set_at((i * 97 % 600, i * 53 % 380), WHITE)
        for x, y, bad in self.objs:
            if bad:
                pygame.draw.circle(v, (120, 110, 105), (x, y), 13)
            else:
                pygame.draw.circle(v, GOLD, (x, y), 11)
                pygame.draw.circle(v, WHITE, (x, y), 5)
        pygame.draw.rect(v, self.c, (self.x - 38, 345, 76, 18), border_radius=9)
        if self.lv == 0:      # en eski konsol iri pikselli görünür
            v = pygame.transform.scale(pygame.transform.scale(v, (150, 95)), (600, 380))
        s.blit(v, (r.x + 30, r.y + 30))
        text(s, "%s: Fener Yakala" % self.name, (r.x + 34, r.y + 424), 20, GOLD, True)
        text(s, "Skor %d   Süre %d" % (self.score, self.t), (r.right - 34, r.y + 424), 20, right=True)
        text(s, "Ekranın soluna / sağına basılı tut. Fenerleri topla, taşlardan kaç.", (r.x + 34, r.y + 456), 15, GREY)


# ------------------------------------------------------------------ çizim: insan ve araba
SHIRTS = [(200, 70, 70), (70, 120, 200), (80, 160, 90), (220, 170, 60), (150, 90, 170), (230, 230, 230), (60, 65, 80), (230, 130, 90)]
SKINS = [(245, 205, 170), (225, 180, 140), (190, 140, 100), (140, 95, 70)]
HAIRS = [(50, 35, 28), (25, 25, 30), (150, 95, 45), (200, 170, 100), (120, 120, 125)]


def new_look():
    return random.choice(SHIRTS), random.choice(SKINS), random.choice(HAIRS)


PANTS = [(52, 62, 96), (40, 42, 50), (92, 80, 66), (70, 74, 84), (112, 96, 74), (36, 52, 70)]
SHOES = [(40, 40, 44), (230, 230, 232), (110, 70, 46), (190, 60, 56)]


def make_pal(look, pants=None, shoes=None):
    return palette(look[0], look[1], look[2], pants or random.choice(PANTS), shoes or random.choice(SHOES), WHITE, (34, 34, 40))


MYLOOK = ((255, 140, 40), SKINS[0], HAIRS[0])
MYPAL = make_pal(MYLOOK, (46, 60, 104), (240, 240, 242))
COPPAL = make_pal(((44, 66, 140), SKINS[0], INK), (26, 32, 56), (24, 24, 28))
CONDPAL = make_pal(((38, 58, 118), SKINS[0], (30, 45, 90)), (30, 36, 60), (24, 24, 28))
KMH = 3.6 / 14                       # 14 birim = 1 metre


def turn(a, b, k):
    """a açısını b'ye yumuşakça yaklaştırır."""
    return a + ((b - a + math.pi) % (2 * math.pi) - math.pi) * clamp(k, 0, 1)


class Touch:
    """Ekran düğmeleri, yürüme çubuğu ve parmakla kamera."""
    SR = 74                                                   # çubuk yarıçapı

    def __init__(self):
        self.f = {}                                          # parmak -> [tür, veri, x, y]
        self.held = set()
        self.stick = None
        self.run = False
        self.tap = None

    def reset(self):
        self.f.clear()
        self.held.clear()
        self.stick = None

    def buttons(self):
        return self.asil() + HILE.dugmeler()

    def asil(self):
        """(ad, x, y, yarıçap, tuş, basılı tutulur mu, renk)"""
        out, S = [], scene
        rx, by = W - 78, H - 78
        n = S.near() if hasattr(S, "near") else None
        if isinstance(S, Cab):
            out += [("GAZ", rx, by - 130, 56, pygame.K_w, True, GREEN), ("FREN", rx, by, 56, pygame.K_s, True, RED),
                    ("KORNA", rx - 128, by, 44, pygame.K_h, False, BLUE), ("BİTİR", W - 126, 100, 34, pygame.K_b, False, (200, 120, 60)), *([] if S.to or S.moving() else [("SOLA DÖN" if S.sag else "SAĞA DÖN", rx - 150, by - 122, 48, pygame.K_a if S.sag else pygame.K_d, False, GOLD)]), ("MENÜ", W - 46, 100, 34, pygame.K_ESCAPE, False, GREY)]
            return out
        if isinstance(S, Road) and S.taxi:
            return [("GERİ DÖN", W - 204, 100, 34, pygame.K_b, False, (200, 120, 60)), ("GÖZ", W - 124, 100, 34, pygame.K_v, False, GREY), ("MENÜ", W - 46, 100, 34, pygame.K_ESCAPE, False, GREY)]
        if isinstance(S, Road):
            return [("GAZ", rx, by - 130, 56, pygame.K_w, True, GREEN), ("FREN", rx, by, 56, pygame.K_s, True, RED), ("KORNA", rx - 128, by, 44, pygame.K_h, False, BLUE),
                    ("OTO", rx - 128, by - 112, 44, pygame.K_c, False, GREEN if S.auto else GREY), ("BIRAK", W - 204, 100, 34, pygame.K_b, False, (200, 120, 60)),
                    ("GÖZ", W - 124, 100, 34, pygame.K_v, False, GREY), ("MENÜ", W - 46, 100, 34, pygame.K_ESCAPE, False, GREY)]
        if isinstance(S, (Pilot, Kaptan)):
            o = [("GAZ" if isinstance(S, Pilot) else "İLERİ", rx, by - 130, 56, pygame.K_w, True, GREEN), ("FREN", rx, by, 56, pygame.K_s, True, RED),
                 ("SEN AL" if S.auto else "YARDIMCI", rx - 128, by - 112, 46, pygame.K_c, False, GREEN if S.auto else BLUE), ("BIRAK", W - 204, 100, 34, pygame.K_b, False, (200, 120, 60)),
                 ("GÖZ", W - 124, 100, 34, pygame.K_v, False, GREY), ("MENÜ", W - 46, 100, 34, pygame.K_ESCAPE, False, GREY)]
            return o + ([("DÜDÜK", rx - 128, by, 44, pygame.K_h, False, BLUE)] if isinstance(S, Kaptan) else [])
        if isinstance(S, Jet):
            return [("GAZ", rx, by - 130, 56, pygame.K_w, True, GREEN), ("FREN", rx, by, 56, pygame.K_s, True, RED),
                    ("TURBO", rx - 128, by - 40, 48, pygame.K_LSHIFT, True, (240, 130, 40)), ("MENÜ", W - 46, 100, 34, pygame.K_ESCAPE, False, GREY),
                    ("KOKPİT", W - 124, 100, 34, pygame.K_v, False, GREY)]
        if isinstance(S, City):
            mx = W - 240
            out += [("MENÜ", mx, 46, 34, pygame.K_ESCAPE, False, GREY), ("HARİTA", mx - 80, 46, 38, pygame.K_m, False, BLUE),
                    ("GÖZ", mx - 158, 46, 34, pygame.K_v, False, GREY)]
            if S.ride:
                return out + [("TAKSİDEN İN", rx, by, 50, pygame.K_f, False, (200, 120, 60)), ("ÇIKIŞ", mx - 232, 46, 34, pygame.K_o, False, (30, 150, 90))]
            out.append(("ŞEHİRDEN ÇIK", mx - 236, 46, 38, pygame.K_o, False, (30, 150, 90)))
            if S.drive:
                out += [("GAZ", rx, by - 130, 58, pygame.K_w, True, GREEN), ("FREN", rx, by, 58, pygame.K_s, True, RED),
                        ("DUR", rx - 126, by, 44, pygame.K_SPACE, True, GOLD), ("İN", rx - 126, by - 104, 40, pygame.K_f, False, (200, 120, 60)),
                        ("KORNA", rx - 226, by, 40, pygame.K_h, False, BLUE)]
                if n:
                    out.append((n[0], rx - 226, by - 104, 46, pygame.K_e, False, GOLD))
                return out
            if S.car_near():
                out.append(("BİN", rx - 126, by - 104, 48, pygame.K_f, False, (200, 120, 60)))
        else:
            out += [("MENÜ", W - 46, 100 if isinstance(S, Train) else 46, 34, pygame.K_ESCAPE, False, GREY),
                    ("GÖZ", W - 124, 100 if isinstance(S, Train) else 46, 34, pygame.K_v, False, GREY)]
            if isinstance(S, Train):
                out.append(("UYU 1 gün", rx - 126, by, 44, pygame.K_u, False, (120, 90, 170)))
        if not (isinstance(S, Train) and S.sit):
            out.append(("KOŞ", rx, by - 134, 48, "run", False, GREEN if self.run else GREY))
        if n:
            out.append((n[0], rx, by, 60, pygame.K_e, False, GOLD))
        return out

    def has_stick(self):
        return not isinstance(scene, (Cab, Title)) and not (isinstance(scene, Train) and scene.sit) and not (isinstance(scene, City) and scene.ride) and not (isinstance(scene, Road) and scene.taxi)

    def base(self):
        return 128, H - 128

    def peek(self, p):
        return abs(p[0] - W // 2) < 175 and p[1] > H - 52

    def down(self, k, p):
        for b in self.buttons():
            if dist(p, b[1:3]) < b[3] * 1.15:
                if b[4] == "run":
                    self.run = not self.run
                elif b[5]:
                    self.f[k] = ["btn", b[4], *p]
                    self.held.add(b[4])
                else:
                    self.f[k] = ["none", None, *p]
                    return b[4]
                self.f.setdefault(k, ["none", None, *p])
                return None
        if self.peek(p):
            self.f[k] = ["none", None, *p]
            return pygame.K_t
        if self.has_stick() and p[0] < W * .36 and p[1] > H * .35 and not any(v[0] == "stick" for v in self.f.values()):
            self.f[k] = ["stick", None, *p]
            self.move(k, p)
        else:
            self.f[k] = ["look", None, *p]
        return None

    def move(self, k, p):
        v = self.f.get(k)
        if not v:
            return
        if v[0] == "stick":
            bx, by = self.base()
            dx, dy = (p[0] - bx) / self.SR, (p[1] - by) / self.SR
            m = math.hypot(dx, dy)
            if m > 1:
                dx, dy = dx / m, dy / m
            self.stick = (dx, dy) if m > .18 else (0., 0.)
        elif v[0] == "look":
            scene.event(pygame.event.Event(pygame.MOUSEMOTION, rel=((p[0] - v[2]) * 1.5, (p[1] - v[3]) * 1.5), pos=(0, 0), buttons=(0, 0, 0)))
        v[2], v[3] = p

    def up(self, k):
        v = self.f.pop(k, None)
        if v and v[0] == "stick":
            self.stick = None
        if v and v[0] == "btn" and not any(q[0] == "btn" and q[1] == v[1] for q in self.f.values()):
            self.held.discard(v[1])

    _spr = {}

    def disc(self, s, x, y, q, c, ring=200):
        """Yarı saydam daire; bir kez çizilip bellekte tutulur."""
        k = (q, c, ring)
        if k not in self._spr:
            im = pygame.Surface((q * 2 + 2, q * 2 + 2), pygame.SRCALPHA, 32, (0xff, 0xff00, 0xff0000, 0xff000000))
            pygame.draw.circle(im, c, (q + 1, q + 1), q)
            pygame.draw.circle(im, (255, 255, 255, ring), (q + 1, q + 1), q, 3)
            self._spr[k] = im
        s.blit(self._spr[k], (x - q - 1, y - q - 1))

    def draw(self, s):
        if self.has_stick():
            x, y = self.base()
            self.disc(s, x, y, self.SR + 26, (20, 24, 40, 110), 120)
            sx, sy = self.stick or (0, 0)
            self.disc(s, int(x + sx * self.SR), int(y + sy * self.SR), 36, (255, 255, 255, 190))
        for n, x, y, q, key, hold, c in self.buttons():
            self.disc(s, x, y, q, (*c, 215 if key in self.held or (key == "run" and self.run) else 150))
            size = 15 if q >= 44 else 12
            ls = wrap(n, size, q * 1.75, True)[:3]
            for i, l in enumerate(ls):
                while size > 9 and font(size, True).size(l)[0] > q * 1.9:
                    size -= 1
                yy = y + int((i - (len(ls) - 1) / 2) * 18)
                text(s, l, (x + 1, yy + 1), size, INK, True, center=True)
                text(s, l, (x, yy), size, WHITE, True, center=True)


TOUCH = Touch()


class Keys:
    """Gerçek klavye + basılı ekran düğmeleri."""

    def __init__(self):
        self.k = pygame.key.get_pressed()

    def __getitem__(self, k):
        return bool(k in TOUCH.held or (k == pygame.K_LSHIFT and TOUCH.run) or self.k[k])


def keys():
    return Keys()


class Camera:
    """Fareyle dönen kamera: arkadan (V ile göz hizası)."""

    def __init__(self):
        self.yaw, self.pitch, self.first, self.idle, self.d = -math.pi / 2, .26, False, 9., 60.

    def mouse(self, rel):
        self.yaw += clamp(rel[0], -160, 160) * .0032
        self.pitch = clamp(self.pitch + clamp(rel[1], -160, 160) * .0026, -.55, 1.25)
        self.idle = 0.

    def keys(self, dt):
        k = keys()
        q = k[pygame.K_RIGHT] - k[pygame.K_LEFT]
        if q:
            self.yaw += q * 2.2 * dt

    def move(self):
        """Çubuk ya da WASD -> dünya yönü (açı) ya da None."""
        if TOUCH.stick:
            x, y = TOUCH.stick
            return self.yaw + math.atan2(x, -y) if x or y else None
        k = keys()
        f = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN])
        r = k[pygame.K_d] - k[pygame.K_a]
        return self.yaw + math.atan2(r, f) if f or r else None

    def place(self, x, h, z, dist_, ok):
        """Kamera noktası ve baktığı nokta; duvara girmeden."""
        h += YUK[0]
        if hayalet_dis():
            ok = lambda x, h, z: h > 3
        c, n = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        if self.first:
            return (x + c * 2, h, z + n * 2), (x + c * cp * 50 + c * 2, h - sp * 50, z + n * cp * 50 + n * 2)
        sx, sz = -n * 5, c * 5                       # hafif omuz üstü
        d = 4.
        while d < dist_:
            q = d + 4
            if not ok(x + sx - c * cp * q, h + 3 + sp * q, z + sz - n * cp * q):
                break
            d = q
        self.d = d if d < self.d else self.d + (d - self.d) * .12
        d = self.d
        return (x + sx - c * cp * d, max(3.5, h + 3 + sp * d), z + sz - n * cp * d), (x + sx + c * cp * 30, h + 3 - sp * 30, z + sz + n * cp * 30)


CAM = Camera()
QUALITY = [False]                    # True: yüksek, False: düşük


class Car:
    def __init__(self, x, y, ang=0., color=(90, 130, 200), top=330, acc=250, fuel=60., mine=False, model="sedan"):
        self.model = model
        self.x, self.y, self.ang, self.color, self.v = x, y, ang, color, 0.
        self.top, self.acc, self.fuel, self.mine, self.kind = top, acc, fuel, mine, ""

    def points(self, x, y, ang):
        c, n = math.cos(ang), math.sin(ang)
        return [(x + c * a - n * b, y + n * a + c * b) for a in (-25, 0, 25) for b in (-12, 12)]

    def draw3d(self):
        R.mesh(R.car(self.model, self.kind), self.x, ground_h(self.x, self.y), self.y, self.ang, [v / 255 for v in self.color])


def ground_h(x, y):
    """Kaldırım yoldan biraz yüksek."""
    return 2.1 if 0 < (x - RD) % P < BL and 0 < (y - RD) % P < BL and RD < x < WW - RD and RD < y < WH - RD else 0.


CARCOL = [(200, 50, 48), (52, 92, 170), (236, 236, 238), (40, 42, 48), (150, 156, 164), (232, 178, 50), (60, 120, 86), (120, 60, 110), (214, 118, 60)]


class Traffic(Car):
    def __init__(self, i, j, police=False):
        super().__init__(0, 0, 0, (240, 240, 245) if police else random.choice(CARCOL),
                         model="sedan" if police else random.choice(["mini", "sedan", "sedan", "4x4", "spor"]))
        self.police = police
        self.kind = "polis" if police else ""
        self.n = (i, j)
        self.d = random.choice(self.exits())
        self.pts = []
        self.plan()
        self.x, self.y = self.pts[0]
        self.wait = 0.
        self.out = None

    def exits(self):
        i, j = self.n
        return [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= i + a <= NX and 0 <= j + b <= NY]

    def plan(self):
        """Sağ şeritten bir sonraki kavşağa giden iki nokta."""
        (i, j), (a, b) = self.n, self.d
        rx, ry = -b * 24, a * 24
        c1 = (RD / 2 + i * P, RD / 2 + j * P)
        self.n = (i + a, j + b)
        c2 = (RD / 2 + self.n[0] * P, RD / 2 + self.n[1] * P)
        self.pts = [(c1[0] + a * 45 + rx, c1[1] + b * 45 + ry), (c2[0] - a * 45 + rx, c2[1] - b * 45 + ry)]

    def update(self, dt, city):
        speed = 250 if self.police and G.stars else 125
        c, n = math.cos(self.ang), math.sin(self.ang)
        block = False
        if len(self.pts) == 1 and not (self.police and G.stars) and 4 < dist((self.x, self.y), self.pts[0]) < 26:
            i, j = self.n                                     # kırmızı ışıkta dur
            if 0 < i < NX and 0 < j < NY and city.light(0 if self.d[0] else 1) != 2:
                self.v = max(0, self.v - 420 * dt)
                m = min(self.v * dt, 20)
                self.x += c * m
                self.y += n * m
                return
        if self.wait < 3:
            for o in city.obstacles(self):
                dx, dy = o[0] - self.x, o[1] - self.y
                f = dx * c + dy * n
                if 0 < f < 72 and abs(-dx * n + dy * c) < 22:
                    block = True
                    break
        self.wait = self.wait + dt if block else max(0, self.wait - dt * 3) if self.wait >= 3 or self.wait > 0 else 0
        self.v += ((0 if block else speed) - self.v) * min(1, dt * 5)
        t = self.pts[0]
        d = dist((self.x, self.y), t)
        if d < 8:
            self.pts.pop(0)
            if not self.pts:
                ex = [e for e in self.exits() if e != (-self.d[0], -self.d[1])] or self.exits()
                if self.police and G.stars:
                    self.d = min(ex, key=lambda e: dist((RD / 2 + (self.n[0] + e[0]) * P, RD / 2 + (self.n[1] + e[1]) * P), (city.x, city.y)))
                else:
                    self.d = random.choice(ex)
                self.plan()
            return
        want = math.atan2(t[1] - self.y, t[0] - self.x)
        diff = (want - self.ang + math.pi) % (2 * math.pi) - math.pi
        self.ang += clamp(diff, -3.6 * dt, 3.6 * dt)
        m = min(d, self.v * dt)
        self.x += math.cos(want) * m
        self.y += math.sin(want) * m


class Npc:
    def __init__(self, city, cat=False):
        self.cat = cat
        self.name = "Kedi" if cat else random.choice(NAMES)
        self.look = new_look()
        self.node = (random.randrange(NX), random.randrange(NY), random.randrange(4))
        self.x, self.y = self.at(self.node)
        self.off = (random.uniform(-6, 6), random.uniform(-6, 6))
        self.sp = random.uniform(17, 27)
        self.kind = "kedi" if cat else random.randrange(5)
        self.pal = make_pal(((250, 250, 250), (240, 180, 170), random.choice([(230, 150, 70), (60, 60, 66), (240, 236, 228), (150, 140, 130)])) if cat else self.look)
        self.size = random.uniform(.93, 1.06)
        self.amp = 0.
        self.ang = self.walk = 0.
        self.pause = 0.
        self.scare = 0.
        self.say = None
        self.robbed = False
        self.pick()
        k = random.random()
        t = self.at(self.node)
        self.x += (t[0] - self.x) * k
        self.y += (t[1] - self.y) * k

    @staticmethod
    def at(n):
        x, y = RD + n[0] * P, RD + n[1] * P
        return x + (14 if n[2] in (0, 3) else BL - 14), y + (14 if n[2] < 2 else BL - 14)

    def pick(self):
        i, j, c = self.node
        o = [(i, j, (c + 1) % 4), (i, j, (c + 3) % 4)]
        if random.random() < .35:      # yaya geçidinden karşıya
            h = [(i - 1, j, 1), (i + 1, j, 0), (i + 1, j, 3), (i - 1, j, 2)][c]
            v = [(i, j - 1, 3), (i, j - 1, 2), (i, j + 1, 1), (i, j + 1, 0)][c]
            o = [q for q in (h, v) if 0 <= q[0] < NX and 0 <= q[1] < NY] or o
        self.node = random.choice(o)

    def update(self, dt, city):
        if self.say:
            self.say[1] -= dt
            if self.say[1] <= 0:
                self.say = None
        dc = city.drive
        if dc and abs(dc.v) > 60 and self.scare <= 0:
            d = dist((dc.x, dc.y), (self.x, self.y))
            if d < 30:
                self.say = ["Ay! Dikkat et!", 3]
                self.scare = 2
                a = math.atan2(self.y - dc.y, self.x - dc.x)
                self.x += math.cos(a) * 26
                self.y += math.sin(a) * 26
                if not self.cat:
                    wanted(1, "Bir yayaya çarptın.")
        self.scare -= dt
        if self.pause > 0:
            self.pause -= dt
            self.amp = max(0., self.amp - dt * 4)
            return
        t = self.at(self.node)
        t = (t[0] + self.off[0], t[1] + self.off[1])
        d = dist((self.x, self.y), t)
        if d < 4:
            self.pick()
            if random.random() < .12:
                self.pause = random.uniform(1, 5)
            return
        a = math.atan2(t[1] - self.y, t[0] - self.x)
        self.ang = turn(self.ang, a, dt * 7)
        v = self.sp * (3 if self.scare > 0 else 1)
        self.x += math.cos(a) * min(d, v * dt)
        self.y += math.sin(a) * min(d, v * dt)
        self.amp += ((1. if self.scare > 0 else .62) - self.amp) * min(1, dt * 6)
        self.walk += dt * v * (.20 if self.scare > 0 else .30)

    def draw3d(self):
        R.person(self.kind, self.pal, self.x, ground_h(self.x, self.y), self.y, self.ang, self.walk, self.amp, s=self.size)


def bubble(s, p, msg):
    """3D noktanın üstünde konuşma balonu."""
    q = R.project(*p)
    if q and -100 < q[0] < W + 100 and 0 < q[1] < H:
        w = render(msg, 15).get_width() + 18
        x = clamp(q[0], w / 2 + 4, W - w / 2 - 4)
        panel(s, (x - w / 2, q[1] - 30, w, 26), alpha=225, radius=9)
        text(s, msg, (x, q[1] - 17), 15, center=True)


# ------------------------------------------------------------------ şehir sahnesi
def build_city(name):
    """Şehri tek seferde büyük bir resme çizer. Aynı şehir her zaman aynı çıkar."""
    rnd = random.Random(name)
    th = CITIES[name]
    canopy = None
    img = pygame.Surface((WW, WH))
    img.fill((74, 77, 86))
    snow = is_snow(name)
    if snow:
        img.fill((112, 118, 130))
    for i in range(NX + 1):                                  # yol çizgileri
        for y in range(0, WH, 40):
            if (y - 8) % P > RD - 14:
                pygame.draw.rect(img, (225, 215, 150), (i * P + RD // 2 - 2, y, 4, 20))
    for j in range(NY + 1):
        for x in range(0, WW, 40):
            if (x - 8) % P > RD - 14:
                pygame.draw.rect(img, (225, 215, 150), (x, j * P + RD // 2 - 2, 20, 4))
    for i in range(NX):                                      # yaya geçitleri
        for j in range(NY):
            bx, by = RD + i * P, RD + j * P
            for k in range(6, RD - 8, 18):
                for o in (4, BL - 26):
                    pygame.draw.rect(img, (215, 215, 215), (bx + o, by - RD + k, 22, 9))
                    pygame.draw.rect(img, (215, 215, 215), (bx - RD + k, by + o, 9, 22))
    kinds = ["istasyon", "benzin", "kahve", "hastane", "pastane", "market", "banka", "is", "polis", "galeri",
             "ev" if name == G.home else "otel", "market", "kahve"] + ["park"] * 8 + ["apt"] * 17
    kinds += ["evler"] * (NX * NY - len(kinds))
    rnd.shuffle(kinds)
    kinds[kinds.index("evler")] = "havaalani"
    if is_coast(name):
        kinds[kinds.index("evler")] = "liman"
    blds, trees, blocks = [], [], []
    houses = []

    def tree(x, y):
        trees.append((x, y))

    def draw_tree(x, y):
        pygame.draw.circle(img, (0, 0, 0), (x + 3, y + 4), 15)
        g = (205, 222, 225) if snow else (62, 135, 68)
        pygame.draw.circle(img, g, (x, y), 15)
        pygame.draw.circle(img, tuple(min(255, c + 22) for c in g), (x - 4, y - 5), 8)

    def house(*a):
        houses.append(a)

    def draw_house(r, roof, flat=False):
        pygame.draw.rect(img, (45, 48, 55), r.move(6, 7), border_radius=4)
        pygame.draw.rect(img, roof, r, border_radius=4)
        d = tuple(int(c * .82) for c in roof)
        if flat:
            pygame.draw.rect(img, d, r, 8, border_radius=4)
        else:
            pygame.draw.polygon(img, d, [r.bottomleft, r.bottomright, (r.right - r.h // 3, r.centery), (r.x + r.h // 3, r.centery)])
            pygame.draw.line(img, tuple(int(c * .65) for c in roof), (r.x + r.h // 3, r.centery), (r.right - r.h // 3, r.centery), 3)
        pygame.draw.rect(img, (95, 65, 45), (r.centerx - 13, r.bottom - 7, 26, 9))
        pygame.draw.rect(img, (190, 180, 160), (r.centerx - 16, r.bottom + 2, 32, 9))

    for j in range(NY):
        for i in range(NX):
            kd = kinds[j * NX + i]
            b = pygame.Rect(RD + i * P, RD + j * P, BL, BL)
            pygame.draw.rect(img, (188, 186, 180), b, border_radius=14)
            pygame.draw.rect(img, (150, 148, 144), b, 3, border_radius=14)
            inner = b.inflate(-56, -56)
            blocks.append(dict(x=b.x, z=b.y, kind=kd, b=[], trees=[]))
            for q in range(0, BL, 25):                         # kaldırım taşları
                pygame.draw.line(img, (174, 172, 166), (b.x + q, b.y + 3), (b.x + q, b.bottom - 4))
                pygame.draw.line(img, (174, 172, 166), (b.x + 3, b.y + q), (b.right - 4, b.y + q))
            nb, nt = len(blds), len(trees)
            if kd == "park":
                pygame.draw.rect(img, th["cim"], inner, border_radius=20)
                pygame.draw.ellipse(img, (206, 190, 156), inner.inflate(-62, -92), 16)
                pygame.draw.ellipse(img, (96, 160, 205), inner.inflate(-120, -150))
                for _ in range(11):
                    a = rnd.uniform(0, 6.28)
                    tree(int(inner.centerx + math.cos(a) * 97), int(inner.centery + math.sin(a) * 96))
            elif kd == "apt":                                  # apartmanlar ve bahçesi
                pygame.draw.rect(img, th["cim"], inner, border_radius=8)
                for q in range(2):
                    r = pygame.Rect(inner.x + 10 + q * 122, inner.y + 12, 104, 92)
                    kat = rnd.choice([4, 5, 5, 6, 7, 8])
                    house(r, (150, 152, 160), True)
                    pygame.draw.rect(img, (190, 186, 178), (r.centerx - 10, r.bottom, 20, inner.bottom - r.bottom + 4))
                    blds.append(dict(type="konut", rect=r, roof=(150, 152, 160), wall=rnd.choice(th["ev"] + [(228, 222, 210), (206, 214, 222), (232, 206, 180)]), door=(r.centerx, r.bottom + 12), id="%d-%d-%d" % (i, j, q), kat=kat, yuk=4 + kat * 40))
                pygame.draw.rect(img, (224, 204, 150), (inner.centerx - 34, inner.y + 150, 68, 60), border_radius=12)
                for q in ((20, 196), (100, 222), (148, 222), (226, 196), (122, 128)):
                    tree(inner.x + q[0], inner.y + q[1])
            elif kd == "evler":
                pygame.draw.rect(img, th["cim"], inner, border_radius=8)
                for q in range(4):
                    r = pygame.Rect(inner.x + 8 + (q % 2) * 122, inner.y + 6 + (q // 2) * 120, 106, 78)
                    roof = rnd.choice([(172, 78, 58), (120, 88, 74), (92, 104, 128), (150, 60, 52), (84, 92, 88)])
                    house(r, roof)
                    pygame.draw.rect(img, (184, 178, 168), (r.centerx - 8, r.bottom, 16, 44 if q > 1 else 20))
                    blds.append(dict(type="konut", rect=r, roof=roof, wall=rnd.choice(th["ev"] + [(240, 232, 214), (214, 222, 226)]), door=(r.centerx, r.bottom + 12), id="%d-%d-%d" % (i, j, q)))
                tree(inner.x + 122, inner.y + 232)
            else:
                n = PLACES[kd]
                if is_tr(name):                                # Türkiye'de tabelada şehir adı yazar
                    n = (n[0], name, *n[2:])
                pygame.draw.rect(img, (172, 172, 170), inner, border_radius=8)
                r = pygame.Rect(inner.x + 12, inner.y + 6, inner.w - 24, 132)
                if kd == "benzin":
                    r = pygame.Rect(inner.x + 50, inner.y + 6, inner.w - 100, 84)
                    c = pygame.Rect(inner.x + 14, inner.y + 142, inner.w - 28, 80)
                    canopy = (c, n[2])
                    pygame.draw.rect(img, (150, 150, 152), c)
                elif kd == "istasyon":
                    for q in range(0, inner.w, 14):
                        pygame.draw.rect(img, (120, 90, 65), (inner.x + q, inner.y + 206, 7, 34))
                    for q in (212, 230):
                        pygame.draw.rect(img, (205, 205, 215), (inner.x, inner.y + q, inner.w, 4))
                house(r, n[2], True, n[0], n[1])
                if kd not in ("benzin", "istasyon"):          # otopark çizgileri ve giriş
                    pygame.draw.rect(img, (112, 114, 122), (inner.x + 36, inner.bottom - 72, inner.w - 72, 74))
                    for q in range(5):
                        pygame.draw.rect(img, (236, 236, 232), (inner.x + 44 + q * 39 - 1, inner.bottom - 68, 2, 60))
                    pygame.draw.rect(img, (140, 141, 146), (b.centerx - 86, inner.bottom + 2, 172, 26))
                blds.append(dict(type=kd, rect=r, door=(r.centerx, r.bottom + 14), block=b, name=n[:2], color=n[2]))
                if kd not in ("benzin", "istasyon"):
                    tree(inner.x + 16, inner.bottom - 22)
                    tree(inner.right - 16, inner.bottom - 22)
            blocks[-1]["b"], blocks[-1]["trees"] = blds[nb:], trees[nt:]
    ground = img.copy()                                        # 3D zemin: binasız resim + gölge
    sh = pygame.Surface((WW, WH), pygame.SRCALPHA)
    sh.fill((255, 255, 255, 255))
    ox, oy = -E3.SUN[0] / E3.SUN[1], -E3.SUN[2] / E3.SUN[1]
    for b in blds:
        r, hh = b["rect"], b["yuk"] if "yuk" in b else 64 if b["type"] == "konut" else 96 if b["type"] == "ev" else E3.bld_height(b["type"])
        dx, dy = ox * hh, oy * hh
        pygame.draw.polygon(sh, (255, 255, 255, 40), [r.bottomleft, r.topleft, (r.x + dx, r.y + dy), (r.right + dx, r.y + dy), (r.right + dx, r.bottom + dy), r.bottomright])
        pygame.draw.rect(sh, (255, 255, 255, 40), r)
    if canopy:
        pygame.draw.rect(sh, (255, 255, 255, 60), canopy[0].move(ox * 66, oy * 66))
    for x, y in trees:
        pygame.draw.line(sh, (255, 255, 255, 60), (x, y), (x + ox * 26, y + oy * 26), 4)
        for q in range(4):
            pygame.draw.circle(sh, (255, 255, 255, 60), (x + ox * 42 + (q - 1.5) * 6, y + oy * 42 + (q % 2) * 7), 11)
    for q in blocks:
        for k in (8, BL - 8):
            pygame.draw.line(sh, (255, 255, 255, 110), (q["x"] + k, q["z"] + k), (q["x"] + k + ox * 66, q["z"] + k + oy * 66), 2)
    small = pygame.transform.smoothscale(sh, (WW // 3, WH // 3))
    sh = pygame.transform.smoothscale(small, (WW, WH))
    rgba = pygame.Surface((WW, WH), pygame.SRCALPHA)
    rgba.blit(ground, (0, 0))
    rgba.blit(sh, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    for a in houses:                                           # harita resmi: üstten binalar
        draw_house(*a[:3])
        if len(a) > 3:
            r, n = a[0], a[3:]
            c = INK if sum(a[1]) > 480 else WHITE
            text(img, n[0], (r.centerx, r.centery - 10), 18, c, True, center=True)
            text(img, n[1], (r.centerx, r.centery + 14), 13, c, center=True)
    if canopy:
        pygame.draw.rect(img, (236, 236, 236), canopy[0])
        pygame.draw.rect(img, canopy[1], canopy[0], 9)
    for q in trees:
        draw_tree(*q)
    lay = dict(name=name, snow=snow, coast=is_coast(name), grass=th["cim"], tr=is_tr(name), blocks=blocks, nx=NX, ny=NY, w=WW, h=WH, exit=EY)
    return img, blds, lay, rgba


_built = {}


def city_assets(name):
    """Son şehrin 3D modelini bellekte tutar."""
    key = (name, name == G.home)
    if key not in _built:
        loading(name + " kuruluyor...")
        for a in _built.values():
            for m in a["mesh"]:
                m.free()
            E3.glDeleteTextures([a["ground"], a["signs"]])
        _built.clear()
        img, b, lay, rgba = build_city(name)
        at = E3.Atlas(text)
        parts, m, t = E3.city_meshes(lay, at)
        g = E3.ground_mesh(lay)
        _built[key] = dict(img=img, b=b, parts=parts, mesh=(m, t, g), ground=E3.texture(pygame.transform.smoothscale(rgba, (2048, 2048))), signs=E3.texture(at.s))
        R.bound = None
    return _built[key]


def go_home():
    global scene
    scene = House()


MS = 20                                                       # köşedeki haritanın küçültmesi


class City:
    def __init__(self, at=None):
        set_names()
        self.a = city_assets(G.city)
        self.img, self.b = self.a["img"], self.a["b"]
        self.t = 0.
        self.onroad = []
        self.solid = [b["rect"] for b in self.b]
        self.npcs = self.people() if INSAN[0] else []
        self.traffic = self.flow() if TRAFIK[0] else []
        self.traffic += [Traffic(random.randint(0, NX), random.randint(0, NY), True) for _ in range(2)]
        self.cops = []
        self.cab = self.ride = None
        self.parked = []
        for b in self.b:
            if b["type"] in ("market", "kahve", "banka", "hastane", "otel", "is"):
                for q in random.sample([0, 1, 2], random.choice([1, 2])):
                    n = random.choice(list(CARS)[1:])
                    self.parked.append(Car(b["block"].x + 91 + q * 39, b["block"].bottom - 58, math.pi / 2, random.choice(CARCOL), CARS[n][1],
                                           CARS[n][2], random.uniform(25, 90), model=CARS[n][4]))
        self.mycar = None
        if G.car["city"] == G.city:
            c = CARS[G.car["ad"]]
            if G.car["x"] is None:
                h = self.find("havaalani") if G.car.pop("hava", None) else self.find(G.car.pop("yer", "")) or self.find("ev") or self.find("galeri")
                G.car["x"], G.car["y"], G.car["ang"] = h["block"].x + 208, h["block"].bottom - 58, math.pi / 2
            self.mycar = Car(G.car["x"], G.car["y"], G.car["ang"], c[3], c[1], c[2], G.car["fuel"], True, c[4])
        self.drive = None
        d = at or self.find("ev" if G.city == G.home else "istasyon")["door"]
        self.x, self.y = d[0], d[1] + (0 if at else 14)
        if not self.free(self.x, self.y):                    # eski kayıt yeni binanın içinde kaldıysa
            self.y = next((q for q in range(int(self.y), WH, 8) if self.free(self.x, q)), self.y)
        self.ang, self.walk = math.pi / 2, 0.
        self.caught = self.siren = 0.
        self.v = self.amp = 0.
        CAM.yaw = math.pi / 2
        self.mini = pygame.transform.smoothscale(self.img, (WW // MS, WH // MS))
        self.robbed = set()

    def find(self, t):
        return next((b for b in self.b if b["type"] == t), None)

    def random_door(self):
        far = [b for b in self.b if b["type"] == "konut" and dist(b["door"], (self.x, self.y)) > 500]
        return list(random.choice(far)["door"])

    def store_car(self):
        if self.mycar:
            G.car.update(x=self.mycar.x, y=self.mycar.y, ang=self.mycar.ang, fuel=self.mycar.fuel, city=G.city)

    def obstacles(self, me):
        yield (self.x, self.y)
        for t in self.traffic:
            if t is not me:
                yield (t.x, t.y)
        if self.cab and self.cab is not me:
            yield (self.cab.x, self.cab.y)
        yield from self.onroad

    def people(self):
        return [Npc(self) for _ in range(60)] + [Npc(self, True) for _ in range(6)]

    def flow(self):
        return [Traffic(random.randint(0, NX), random.randint(0, NY)) for _ in range(20)]

    def light(self, axis):
        """Trafik ışığı: 0 kırmızı, 1 sarı, 2 yeşil."""
        if not ISIK[0]:
            return 2
        t = (self.t + axis * 9) % 18
        return 2 if t < 7 else 1 if t < 9 else 0

    def teleport(self, p, b=None):
        """Haritadan ışınlanma: yayaysan kapıya ya da en yakın boş yere, arabadaysan en yakın yola."""
        x, y = clamp(p[0], 20, WW - 20), clamp(p[1], 20, WH - 20)
        if self.drive:
            c = self.drive
            if b:
                x, y, c.ang = b["block"].centerx, b["block"].bottom + 31, math.pi
            else:
                i, j = round((x - RD / 2) / P), round((y - RD / 2) / P)
                if abs(x - RD / 2 - i * P) < abs(y - RD / 2 - j * P):
                    x, c.ang = RD / 2 + i * P + 24, -math.pi / 2
                else:
                    y, c.ang = RD / 2 + j * P + 24, 0.
            c.x, c.y, c.v = x, y, 0.
            for t in self.traffic:                           # varış noktasındaki araçları uzağa al
                if dist((t.x, t.y), (x, y)) < 70:
                    t.n = (0 if x > WW / 2 else NX, 0 if y > WH / 2 else NY)
                    t.d = random.choice(t.exits())
                    t.plan()
                    t.x, t.y = t.pts[0]
            CAM.yaw = c.ang
        elif b:
            x, y = p[0], p[1] + 12
            CAM.yaw = -math.pi / 2
        else:
            for q in range(0, 400, 6):
                o = [(x + math.cos(a * .785) * q, y + math.sin(a * .785) * q) for a in range(8)]
                o = [k for k in o if self.free(*k)]
                if o:
                    x, y = o[0]
                    break
        self.x, self.y = x, y
        play("bilet")
        toast("Işınlandın: " + (PLACES[b["type"]][0] if b else G.city), GREEN)

    def free(self, x, y, r=7):
        if x >= WW - r and abs(y - EY) < 56 - r and x < WW + 740:      # çıkış yolu
            return True
        if not (r < x < WW - r and r < y < WH - r):
            return False
        if DUVAR[0] or UC[0] and not self.drive:
            return True
        return not any(q.x - r < x < q.right + r and q.y - r < y < q.bottom + r for q in self.solid)

    # --- etkileşim
    def near(self):
        """(yazı, işlev) - E tuşunun yapacağı şey."""
        me = (self.x, self.y)
        t = G.task
        if t and t["kind"] == "elden" and dist(me, t["pos"]) < 60:
            return "Satıcıyla konuş", self.meet_seller
        n = self.taxi_near()
        if n:
            return n
        for b in self.b:
            if b["type"] == "benzin" and dist(me, (b["block"].centerx, b["block"].centery + 70)) < 170:
                return "Benzinlik", lambda: self.gas(b)
        if self.drive:
            return None
        best = None
        for b in self.b:
            d = dist(me, b["door"])
            if d < 42 and (best is None or d < best[0]):
                best = (d, b)
        if best:
            b = best[1]
            if b["type"] == "konut":
                return "Ev kapısı", lambda: self.house(b)
            return PLACES[b["type"]][0], lambda: self.enter(b)
        n = min(self.npcs, key=lambda q: dist(me, (q.x, q.y)), default=None)
        if n and dist(me, (n.x, n.y)) < 30:
            return ("Kediyi sev" if n.cat else "%s ile konuş" % n.name), lambda: self.talk(n)
        return None

    def car_near(self):
        c = [q for q in self.parked + ([self.mycar] if self.mycar else []) if dist((q.x, q.y), (self.x, self.y)) < 62]
        return min(c, key=lambda q: dist((q.x, q.y), (self.x, self.y))) if c else None

    def toggle_car(self):
        if self.ride:
            return self.get_off()
        if self.drive:
            if abs(self.drive.v) > 70:
                return toast("Önce yavaşla!", RED)
            c = self.drive
            for a in (-math.pi / 2, math.pi / 2, math.pi, 0):
                x, y = c.x + math.cos(c.ang + a) * 38, c.y + math.sin(c.ang + a) * 38
                if self.free(x, y):
                    self.x, self.y = x, y
                    break
            c.v = 0
            self.drive = None
            return
        c = self.car_near()
        if not c:
            return
        if c is self.mycar:
            self.drive = c
            return

        def win():
            self.drive = c
            wanted(2, "Araba çaldın.")

        set_ui(Menu("Bu araba senin değil", [("Kilidi aç ve çal", lambda: set_ui(LockGame("Araba kilidi", 2, 2.4, win, lambda: wanted(1, "Alarm çaldı.")))),
                                             ("Vazgeç", None)]))

    def meet_seller(self):
        t, l = G.task, G.task["l"]

        def buy():
            if pay(l["price"]):
                G.items.append(dict(ad=l["ad"], tur="esya", cond=l["cond"], calinti=False))
                G.task = None
                toast("%s artık senin! Çantanda." % l["ad"], GREEN)
                if l["ad"] in TEL:
                    tel_got(l["ad"])

        def no():
            G.task = None

        set_ui(Menu(l["seller"], [("Satın al", buy, str(l["price"])), ("Almaktan vazgeç", no)],
                    "Salo! %s burada, durumu %%%d." % (l["ad"], l["cond"]), who=l["seller"]))

    def talk(self, n):
        n.pause = 3
        n.ang = math.atan2(self.y - n.y, self.x - n.x)
        if n.cat:
            n.say = ["Miyav!", 3]
            G.energy = min(100, G.energy + 2)
            return
        q = say()

        def steal():
            if n.robbed:
                return toast("Cebi zaten boş.")

            def win():
                n.robbed = True
                m = random.randint(20, 160)
                earn(m)
                toast("Cüzdandan %d luma çıktı." % m, GOLD)
                if random.random() < .35:
                    wanted(1, "Biri seni gördü.")

            def lose():
                n.say = ["Hırsız var!", 4]
                n.scare = 4
                wanted(1, "Yakalandın, kaç!")

            set_ui(LockGame("Cüzdan çalma", 1, 3, win, lose))

        def ask():
            p = random.choice([b for b in self.b if b["type"] in PLACES])
            G.gps = list(p["door"])
            n.say = [PLACES[p["type"]][0] + " şu tarafta!", 4]

        set_ui(Menu(n.name, [("Sohbete devam et", lambda: self.talk(n)), ("Gezecek yer sor", ask), ("Cüzdanını çal", steal), ("Hoşça kal", None)],
                    '"%s"%s' % (q[0], "\n(%s)" % q[1] if len(q) > 1 else ""), who=n.name + str(n.look)))

    def house(self, b):
        def rob():
            if b["id"] in self.robbed:
                return toast("Bu evi zaten soydun.")

            def win():
                self.robbed.add(b["id"])
                g = random.choice([k for k in GOODS if GOODS[k] < 5000])
                G.items.append(dict(ad=g, tur="esya", cond=random.randint(40, 95), calinti=True))
                toast("Evden aldın: %s (2. El'de satabilirsin)" % g, GOLD)
                if random.random() < .5:
                    wanted(2, "Komşular seni gördü.")

            set_ui(LockGame("Ev kilidi", 3, 2.6, win, lambda: wanted(2, "Alarm çaldı!")))

        def knock():
            toast("%s: %s" % (random.choice(NAMES), random.choice(["Salo! Kimsiniz?", "Evde yokuz!", "Yanlış kapı, runa.", "Kahve ister misin? Şaka."])))

        set_ui(Menu("Ev", [("Kapıyı çal", knock), ("Gizlice gir (hırsızlık)", rob), ("Uzaklaş", None)]))

    def shift(self, t):
        if G.job and JOBS[G.job][1] == t:
            def go():
                if G.energy < 15:
                    return toast("Çok yorgunsun. Kahve iç ya da uyu.", RED)
                set_ui(WorkGame(G.job))
            return [("Mesaiye başla (%s)" % G.job, go, "+%d" % JOBS[G.job][2])]
        return []

    def shop(self, b, names, title, info, bag):
        def buy(n):
            if pay(FOOD[n][0] if n in FOOD else 60):
                if bag:
                    G.items.append(dict(ad=n, tur="yemek" if n in FOOD else "alet", cond=100, calinti=False))
                    toast(n + " çantana kondu.", GREEN)
                else:
                    consume(n)
            self.enter(b)

        def steal():
            def win():
                n = random.choice(names)
                G.items.append(dict(ad=n, tur="yemek" if n in FOOD else "alet", cond=100, calinti=True))
                toast("Kimse görmedi: " + n, GOLD)
            set_ui(LockGame("Kasiyere yakalanma", 1, 3.2, win, lambda: wanted(1, "Kasiyer seni gördü.")))

        o = self.shift(b["type"]) + [(n, (lambda n=n: buy(n)), str(FOOD[n][0] if n in FOOD else 60)) for n in names]
        set_ui(Menu(title, o + ([("Raftan çal", steal)] if bag else []), info, who=b["type"]))

    def gas(self, b):
        c = self.drive

        def fill(n):
            n = min(n, 100 - c.fuel)
            if n < 1:
                return toast("Depo zaten dolu.")
            if pay(int(n * 3)):
                c.fuel += n
                toast("Depo: %d / 100" % c.fuel, GREEN)

        def can():
            if pay(110):
                G.items.append(dict(ad="Benzin bidonu", tur="alet", cond=100, calinti=False))
                toast("Bidon çantanda. Arabanın yanında kullan.", GREEN)

        o = self.shift("benzin")
        if c:
            c.v = 0
            o += [("Depoyu doldur", lambda: fill(100), str(int((100 - c.fuel) * 3))), ("20 birim al", lambda: fill(20), "60")]
        o += [("Benzin bidonu", can, "110")]
        set_ui(Menu("Benzinlik", o + [("Çık", None)],
                    "Salo! Depon %d / 100." % c.fuel if c else "Depo doldurmak için arabayla gel.", who="benzin"))

    def enter(self, b, inside=False):
        t = b["type"]
        if t == "kahve":
            self.shop(b, ["Kahve", "Sütlü kahve", "Sıcak çikolata", "Çay", "Kurabiye"], "Kahve Evi", "Salo! Ne içersin?", False)
        elif t == "pastane":
            self.shop(b, ["Pasta dilimi", "Kurabiye", "Kruvasan", "Börek", "Yaş pasta", "Çay"], "Pastane", "Salo! Hepsi taze.", False)
        elif t == "market":
            self.shop(b, ["Su", "Elma", "Ekmek", "Sandviç", "Çikolata", "Enerji içeceği", "Benzin bidonu"], "Market", "Aldıkların çantana gider.", True)
        elif t == "istasyon" and G.job == "Makinist" and not inside:
            set_ui(Menu("Tren İstasyonu", [("Treni sür (Makinist)", drive_train), ("İstasyona gir (yolcu)", lambda: self.enter(b, True)), ("Vazgeç", None)], who=t))
        elif t == "istasyon":
            if G.stars > 2:
                return toast("Polis istasyonu kapattı! Önce izini kaybettir.", RED)
            self.store_car()
            go_station()
        elif t == "liman":
            if G.stars > 2:
                return toast("Polis limanı kapattı! Önce izini kaybettir.", RED)
            port_menu()
        elif t == "havaalani":
            if G.stars > 2:
                return toast("Polis havalimanını kapattı! Önce izini kaybettir.", RED)
            self.store_car()
            go_airport()
        elif t == "hastane":
            cost = int((100 - G.hp) * 4)

            def heal():
                if G.hp >= 99:
                    return toast("Sapasağlamsın!")
                if pay(cost):
                    G.hp = 100
                    toast("İyileştin!", GREEN)
            set_ui(Menu("Hastane", self.shift(t) + [("Tedavi ol", heal, str(cost)), ("Çık", None)], "Canın: %d / 100" % G.hp, who=t))
        elif t == "banka":
            def rob():
                if G.robt > 0:
                    return toast("Kasa boş ve güvenlik kapıda. Sonra gel.", RED)

                def win():
                    m = random.randint(3000, 8000)
                    G.robt = 240
                    G.dirty += m
                    earn(m)
                    wanted(4, "Banka alarmı!")
                    toast("Kasadan %d luma aldın. KAÇ!" % m, GOLD)

                def lose():
                    G.robt = 60
                    wanted(3, "Banka alarmı!")
                set_ui(LockGame("Banka kasası", 5, 2.4, win, lose))
            set_ui(Menu("Banka", self.shift(t) + [("Bankayı soy", rob), ("Çık", None)],
                        "Salo! Hesabında %d luma var." % G.money, who=t))
        elif t == "is":
            def take(j):
                G.job, G.task = j, None
                k, pl, w, _ = JOBS[j]
                toast("Yeni mesleğin: %s. %s" % (j, "Telefondan görev al." if k != "mesai" else "Çalışma yeri: " + PLACES[pl][0]), GREEN)
                if pl and self.find(pl):
                    G.gps = list(self.find(pl)["door"])
                if j in KAPJOB:
                    f = be_pilot if j == "Pilot" else be_captain
                    set_ui(Menu("Kaptan oldun!", [("Göreve başla", f), ("Sonra", None)], "Sonra başlamak için telefonda İşim ya da %s." % PLACES[pl][0].lower(), who=t))
                if j == "Makinist":
                    set_ui(Menu("Makinist oldun!", [("Treni şimdi sür", drive_train), ("Sonra", None)],
                                "Sonra sürmek için: istasyon kapısı ya da telefonda İşim.", who=t))
            set_ui(Menu("İş Bulma Kurumu", [("Makinist (tren kaptanı)" if j == "Makinist" else j, (lambda j=j: take(j)), "+%d" % JOBS[j][2]) for j in JOBS],
                        "Seçmek ücretsiz. Şu an: %s" % (G.job or "işsiz"), who=t))
        elif t == "polis":
            def surrender():
                if G.stars:
                    self.arrest(.5)
                else:
                    toast("Polis: Aranmıyorsun, iyi günler.")
            set_ui(Menu("Polis Merkezi", [("Teslim ol (yarı ceza)", surrender), ("Çık", None)], "Aranma: %d yıldız" % G.stars, who=t))
        elif t == "galeri":
            def buy(n):
                if n == G.car["ad"] and G.car["city"] == G.city:
                    return toast("Bu araba zaten sende.")
                if pay(max(0, CARS[n][0] - trade)):
                    c = CARS[n]
                    G.car = dict(ad=n, fuel=80., city=G.city, x=b["block"].x + 208, y=b["block"].bottom - 58, ang=math.pi / 2)
                    self.mycar = Car(G.car["x"], G.car["y"], math.pi / 2, c[3], c[1], c[2], 80., True, c[4])
                    toast("Hayırlı olsun! %s kapıda." % n, GREEN)
            trade = CARS[G.car["ad"]][0] // 2 if G.car["city"] == G.city else 0
            set_ui(Menu("Oto Galeri", [(n, (lambda n=n: buy(n)), str(max(0, CARS[n][0] - trade))) for n in CARS] + [("Çık", None)],
                        "Şu anki araban: %s. Takas indirimi: %d luma." % (G.car["ad"], trade), who=t))
        elif t == "ev":
            self.store_car()
            go_home()
        elif t in ("ev", "otel"):
            def sleep():
                if G.stars:
                    return toast("Polis peşindeyken uyuyamazsın!", RED)
                if t == "otel" and not pay(120):
                    return
                G.energy, G.hp = 100., min(100, G.hp + 40)
                G.food = max(10, G.food - 20)
                G.time += 480
                save_game(True)
                toast("Dinlendin, oyun kaydedildi.", GREEN)

            def console():
                own = sorted({i["ad"] for i in G.items if i["ad"] in CONSOLES})
                if not own:
                    return toast("Konsolun yok. Telefondan 2. El'e bak!", GOLD)
                set_ui(Menu("Hangi konsol?", [(n, (lambda n=n: set_ui(ConsoleGame(n)))) for n in own]))
            set_ui(Menu(PLACES[t][0], [("Uyu ve kaydet", sleep, "120" if t == "otel" else ""), ("Konsol oyna", console), ("Çık", None)],
                        "Bugün %d. gün." % G.day))

    def arrest(self, k=1.):
        fine = min(G.money, int((250 * G.stars + G.dirty) * k)) if MONEY[0] else 0
        G.money -= fine
        G.dirty = 0
        n = len([i for i in G.items if i.get("calinti")])
        G.items = [i for i in G.items if not i.get("calinti")]
        G.stars, G.task = 0, None
        G.time += 360
        self.drive = self.ride = self.cab = None
        self.cops = []
        self.caught = 0
        d = self.find("polis")["door"]
        self.x, self.y = d[0], d[1] + 14
        play("hata")
        set_ui(Menu("Yakalandın!", [("Tamam", None)], "Ceza: %d luma. Alınan çalıntı eşya: %d.\n6 saat nezarette kaldın." % (fine, n), who="polis"))

    def faint(self):
        cost = min(G.money, 250) if MONEY[0] else 0
        G.money -= cost
        G.hp, G.food, G.energy = 60., max(G.food, 40), max(G.energy, 40)
        G.stars, G.dirty, G.task = 0, 0, None
        self.drive, self.cops = None, []
        self.ride = self.cab = None
        d = self.find("hastane")["door"]
        self.x, self.y = d[0], d[1] + 14
        set_ui(Menu("Hastanedesin", [("Tamam", None)], "Bayıldın, ambulans getirdi. Masraf: %d luma." % cost, who="hastane"))

    # --- döngü
    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_e:
                n = self.near()
                if n:
                    n[1]()
            elif e.key == pygame.K_f:
                self.toggle_car()
            elif e.key == pygame.K_o:
                app_road()
            elif e.key == pygame.K_h and self.drive:
                play("korna")
                for n in self.npcs:
                    if dist((n.x, n.y), (self.x, self.y)) < 130:
                        n.scare = 1.5

    def update(self, dt):
        k = keys()
        dx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        dy = (k[pygame.K_s] or k[pygame.K_DOWN]) - (k[pygame.K_w] or k[pygame.K_UP])
        if self.drive and TOUCH.stick:
            dx = TOUCH.stick[0]                              # çubuk = direksiyon
        if self.drive:
            self.update_drive(dt, dx, dy, k[pygame.K_SPACE])
            if scene is not self:
                return
        elif not self.ride:
            a = CAM.move()
            run = (k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT]) and G.energy > 3
            top = HIZ[0] * (WALK if not run else RUN) * (1 if G.energy > 3 else .7) if a is not None else 0
            self.v += (top - self.v) * min(1, dt * 9)
            if a is not None:
                self.ang = turn(self.ang, a, dt * 11)
                if run:
                    G.energy = max(0, G.energy - dt * .7)
            elif self.v < 1:
                self.v = 0
            mx, my = math.cos(self.ang) * self.v * dt, math.sin(self.ang) * self.v * dt
            if self.free(self.x + mx, self.y):
                self.x += mx
            if self.free(self.x, self.y + my):
                self.y += my
            self.amp = clamp(self.v / RUN, 0, 1) ** .7
            self.walk += dt * self.v * (.30 if self.v < 60 else .20)
            for c in self.parked + [self.mycar] + self.traffic:   # arabaların içinden geçme
                if c:
                    ux, uy = self.x - c.x, self.y - c.y
                    if abs(ux) < 45 and abs(uy) < 45:
                        cs, sn = math.cos(c.ang), math.sin(c.ang)
                        f, sd = ux * cs + uy * sn, -ux * sn + uy * cs
                        if abs(f) < 37 and abs(sd) < 18:
                            if 18 - abs(sd) < 37 - abs(f):
                                sd = math.copysign(18.2, sd)
                            else:
                                f = math.copysign(37.2, f)
                            nx, ny = c.x + f * cs - sd * sn, c.y + f * sn + sd * cs
                            if self.free(nx, ny):
                                self.x, self.y = nx, ny
        self.t += dt
        self.taxi_tick(dt)
        if scene is not self:
            return
        CAM.keys(dt if not (self.drive or self.ride) else 0)
        if not INSAN[0]:
            self.npcs = []
        elif not self.npcs:
            self.npcs = self.people()
        civil = any(not t.police for t in self.traffic)
        if not TRAFIK[0] and civil:
            self.traffic = [t for t in self.traffic if t.police]
        elif TRAFIK[0] and not civil:
            self.traffic += self.flow()
        self.onroad = [(n.x, n.y) for n in self.npcs if not ground_h(n.x, n.y)]
        for n in self.npcs:
            n.update(dt, self)
        for t in self.traffic:
            t.update(dt, self)
            if KAZA[0] and not (self.drive or self.ride) and t.v > 60 and YUK[0] < 25 and dist((t.x + math.cos(t.ang) * 20, t.y + math.sin(t.ang) * 20), (self.x, self.y)) < 21:
                G.hp -= 18
                a = math.atan2(self.y - t.y, self.x - t.x)
                nx, ny = self.x + math.cos(a) * 34, self.y + math.sin(a) * 34
                if self.free(nx, ny):
                    self.x, self.y = nx, ny
                t.v = 0
                toast("Araba çarptı! Yola dikkat et.", RED)
        self.police(dt)
        self.tasks(dt)
        if G.gps and dist(G.gps, (self.x, self.y)) < 60:
            G.gps = None
            toast("Hedefe vardın.", GREEN)
        if G.hp <= 0:
            self.faint()

    def update_drive(self, dt, dx, dy, brake):
        c = self.drive
        if not BENZIN[0]:
            c.fuel = max(c.fuel, 50.)
        if c.fuel <= 0 and dy < 0:
            dy = 0
            if abs(c.v) < 5 and not any("Benzin bitti" in t[0] for t in toasts):
                toast("Benzin bitti! Benzinlikten bidon al.", RED)
        if dy < 0:
            c.v += c.acc * ARABA[0] * dt if c.v >= 0 else 600 * dt
        elif dy > 0:
            c.v -= (520 if c.v > 0 else c.acc * .7) * dt
        c.v -= clamp(c.v, -1, 1) * (700 if brake else 70) * dt
        if abs(c.v) < 4 and not dy:
            c.v = 0
        c.v = clamp(c.v, -120, c.top * ARABA[0])
        if BENZIN[0]:
            c.fuel = max(0, c.fuel - abs(c.v) * dt * .0028)
        a = c.ang + dx * clamp(c.v / 110, -1, 1) * 2.7 * dt
        x, y = c.x + math.cos(a) * c.v * dt, c.y + math.sin(a) * c.v * dt
        fits = lambda qx, qy, qa: all(self.free(px, py, 0) for px, py in c.points(qx, qy, qa))
        sx, sy = c.x + math.cos(c.ang) * c.v * dt, c.y + math.sin(c.ang) * c.v * dt
        if fits(x, y, a) or not fits(c.x, c.y, c.ang):       # sıkıştıysa çıkmasına izin ver
            c.x, c.y, c.ang = clamp(x, 34, WW - 34 if abs(y - EY) > 56 else WW + 720), clamp(y, 34, WH - 34), a
        elif fits(sx, sy, c.ang):                            # dönmeden düz gidebiliyor
            c.x, c.y = sx, sy
        else:
            if abs(c.v) > 220:
                G.hp -= abs(c.v) * .03
                play("hata")
            c.v *= -.35
            if abs(c.v) < 25:      # duvara sıkışmayı önle
                c.v = -25 if dy < 0 else 25 if dy > 0 else 0
        for t in [] if DUVAR[0] else self.traffic + [q for q in self.parked + [self.mycar] if q and q is not c]:
            d = dist((t.x, t.y), (c.x, c.y))
            if d < 42:
                an = math.atan2(c.y - t.y, c.x - t.x)
                nx, ny = c.x + math.cos(an) * (43 - d), c.y + math.sin(an) * (43 - d)
                if all(self.free(px, py, 0) for px, py in c.points(nx, ny, c.ang)):
                    c.x, c.y = nx, ny
                toward = math.cos(c.ang) * (t.x - c.x) + math.sin(c.ang) * (t.y - c.y)
                if toward * c.v > 0:             # sadece üstüne giderken yavaşla
                    if abs(c.v) > 200:
                        G.hp -= 4
                        play("hata")
                    c.v *= .5
                t.v = 0
        self.x, self.y = c.x, c.y
        if c.x > WW + 600 and c.v > 0:
            return at_exit(self)
        CAM.idle += dt
        if CAM.idle > 1.2 and abs(c.v) > 25:                 # fare durunca kamera arabanın arkasına döner
            CAM.yaw = turn(CAM.yaw, c.ang, dt * 2.6)
            CAM.pitch += (.24 - CAM.pitch) * min(1, dt * 1.5)

    def police(self, dt):
        if not POLIS[0]:
            self.traffic, self.cops = [t for t in self.traffic if not t.police], []
            return
        cars = [t for t in self.traffic if t.police]
        if not G.stars:
            self.cops = []
            for c in cars[2:]:
                if dist((c.x, c.y), (self.x, self.y)) > 700:
                    self.traffic.remove(c)
            return
        if len(cars) < 1 + G.stars:
            far = [(i, j) for i in range(NX + 1) for j in range(NY + 1) if dist((i * P, j * P), (self.x, self.y)) > 650]
            self.traffic.append(Traffic(*random.choice(far), True))
        self.siren -= dt
        me = (self.x, self.y)
        near = min([dist((c.x, c.y), me) for c in cars] + [dist((c.x, c.y), me) for c in self.cops] + [9999])
        if self.siren <= 0 and near < 500:
            self.siren = 1.4
            play("siren")
        for c in cars:                                       # yakındaki araçtan polis iner
            if not self.drive and dist((c.x, c.y), me) < 230 and len(self.cops) < G.stars and c.out is None:
                c.out = 8.
                self.cops.append(Npc(self))
                self.cops[-1].x, self.cops[-1].y = c.x, c.y
                self.cops[-1].say = ["Dur! Polis!", 3]
            elif c.out is not None:
                c.out -= dt
                if c.out <= 0:
                    c.out = None
        for c in self.cops[:]:
            c.ang = math.atan2(self.y - c.y, self.x - c.x)
            v = 66 + G.stars * 3
            mx, my = math.cos(c.ang) * v * dt, math.sin(c.ang) * v * dt
            if self.free(c.x + mx, c.y):
                c.x += mx
            if self.free(c.x, c.y + my):
                c.y += my
            c.walk += dt * v * .2
            c.amp = 1.
            d = dist((c.x, c.y), me)
            if d < 15 and not self.drive and YUK[0] < 25:
                return self.arrest()
            if d > 750:
                self.cops.remove(c)
        slow = self.drive and abs(self.drive.v) < 45 and any(dist((c.x, c.y), me) < 95 for c in cars + self.cops)
        self.caught = self.caught + dt if slow else 0
        if self.caught > 1.8:
            return self.arrest()
        G.cool = G.cool + dt if near > 380 else 0
        if G.cool > 9:
            G.cool = 0
            G.stars -= 1
            toast("İzini kaybettirdin!" if not G.stars else "Aranma seviyesi düştü.", GREEN)
            if not G.stars:
                G.dirty = 0

    def tasks(self, dt):
        t = G.task
        if not t:
            return
        if t["t"] is not None:
            t["t"] -= dt
            if t["t"] <= 0:
                G.task = None
                play("hata")
                return toast("Süre bitti, görev başarısız.", RED)
        if dist(t["pos"], (self.x, self.y)) > (110 if self.drive else 50):
            return
        if t["kind"] == "teslim":
            earn(t["pay"])
            G.task = None
            toast("Paket teslim edildi! +%d luma" % t["pay"], GREEN)
        elif t["kind"] in ("taksi1", "taksi2") and self.drive and abs(self.drive.v) < 50:
            if t["kind"] == "taksi1":
                pos = self.random_door()
                d = dist(pos, (self.x, self.y))
                G.task = dict(kind="taksi2", pos=pos, pay=int(t["pay"] + d * .12), t=35 + d / 25, text="Yolcuyu bırak")
                toast("%s bindi: Salo! Beni oraya götür." % random.choice(NAMES), GOLD)
                play("ok")
            else:
                earn(t["pay"])
                G.task = None
                toast("Yolcu indi. +%d luma" % t["pay"], GREEN)

    def view(self):
        """Kamerayı kurar, gökyüzü ve sabit şehri çizer."""
        c = self.drive or self.ride

        def ok(x, h, z):
            if h < 4:
                return False
            for b in self.b:
                q = b["rect"]
                if q.x - 3 < x < q.right + 3 and q.y - 3 < z < q.bottom + 3:
                    return h > (b["yuk"] + 24 if "yuk" in b else 92 if b["type"] in ("konut", "ev") else E3.bld_height(b["type"]) + 6)
            return True
        g = ground_h(self.x, self.y)
        if c:
            f = CAM.first
            hh = {"mini": 17, "sedan": 17, "4x4": 22, "spor": 14}[c.model]
            if f:                                            # kaputtan görünüş
                cam, look = CAM.place(c.x + math.cos(c.ang) * 12, g + hh + 1, c.y + math.sin(c.ang) * 12, 0, ok)
            else:
                cam, look = CAM.place(c.x, g + 20, c.y, 104 + abs(c.v) * .05, ok)
            fov = 58 + abs(c.v) * .03
        else:
            cam, look = CAM.place(self.x, g + 22.5 * BOY[0], self.y, 46 * max(.6, BOY[0]), ok)
            fov = 60 + max(0, self.v - WALK) * .12
        self.scene3d(cam, look, fov)

    def scene3d(self, cam, look, fov, minutes=None):
        snow = is_snow(G.city)
        env = E3.Env(sky_time() if minutes is None else minutes, snow)
        far = 3000 if QUALITY[0] else 1300
        self.fog = (far * .30, far * 1.9 if QUALITY[0] else far * 1.15)
        R.begin(cam, look, fov, env, self.fog, pygame.time.get_ticks() / 1000)
        c = self.drive or self.ride
        tl = [tuple(1. if self.light(a) == i else 0. for i in range(3)) for a in (0, 1)]
        R.env(env, self.fog, (c.x + math.cos(c.ang) * 26, c.y + math.sin(c.ang) * 26, c.ang) if c else None, tl)
        R.draw_sky()
        m, t, g = self.a["mesh"]
        fx, fz = R.fwd[0], R.fwd[2]
        for x, z, a, n in self.a["parts"]:
            if x is not None:
                dx, dz = x - cam[0], z - cam[2]
                if dx * dx + dz * dz > far * far or (dx * fx + dz * fz < -240 and cam[1] < 150):
                    continue
            R.mesh(m, first=a, n=n)
        R.textured(g, self.a["ground"], True)
        R.textured(t, self.a["signs"])

        def seen(o, lim):
            dx, dz = o.x - cam[0], o.y - cam[2]
            return dx * dx + dz * dz < lim * lim and dx * fx + dz * fz > -40
        lim = 1300 if QUALITY[0] else 650
        cars = [q for q in self.traffic + self.parked + [k for k in (self.mycar, self.cab) if k] if seen(q, lim * 1.5) and not (q is c and CAM.first)]
        ppl = [q for q in self.npcs + self.cops if seen(q, lim * .75)]
        sh = [(q.x, ground_h(q.x, q.y), q.y, 38, 19, q.ang) for q in cars]
        sh += [(q.x, ground_h(q.x, q.y), q.y, 6 if q.cat else 8, 4 if q.cat else 8, q.ang) for q in ppl if seen(q, 600)]
        me = minutes is None and not c and not CAM.first
        gy = ground_h(self.x, self.y)
        if me:
            sh.append((self.x, gy, self.y, 9, 9, 0))
        R.shadows(sh)
        for q in cars:
            q.draw3d()
        for q in ppl:
            if q in self.cops:
                R.person(2, COPPAL, q.x, ground_h(q.x, q.y), q.y, q.ang, q.walk, 1.)
            else:
                q.draw3d()
        if me:
            R.person(0, MYPAL, self.x, gy, self.y, self.ang, self.walk, self.amp)
        if minutes is None:
            mp_draw3d(ground_h)
        if snow:
            R.snowfall()
        if minutes is None:
            R.beacons([q for q in (G.gps, G.task and G.task["pos"]) if q])

    def draw3d(self):
        self.view()

    def draw(self, s):
        for n in self.npcs + self.cops:
            if n.say and dist((n.x, n.y), (self.x, self.y)) < 260:
                bubble(s, (n.x, 32 if not n.cat else 14, n.y), n.say[0])
        self.hud(s)

    def hud(self, s):
        draw_stats(s, abs((self.drive or self.ride or self).v) * KMH)
        mr = pygame.Rect(W - self.mini.get_width() - 14, 14, *self.mini.get_size())
        if not MINI[0]:                                       # harita kapalı: ekranın dışında kalır
            mr.bottom = 0
        pygame.draw.rect(s, INK, mr.inflate(8, 8), border_radius=6)
        s.blit(self.mini, mr)
        for b in self.b:
            if b["type"] in PLACES:
                pygame.draw.circle(s, PLACES[b["type"]][2], (mr.x + b["rect"].centerx / MS, mr.y + b["rect"].centery / MS), 4)
        if G.stars:
            for c in [t for t in self.traffic if t.police] + self.cops:
                pygame.draw.circle(s, RED if pygame.time.get_ticks() // 200 % 2 else BLUE, (mr.x + c.x / MS, mr.y + c.y / MS), 3)
        draw_route(s, lambda p: (mr.x + min(p[0], WW) / MS, mr.y + p[1] / MS))
        for q in (G.gps, G.task and G.task["pos"]):
            if q:
                pygame.draw.circle(s, GOLD, (mr.x + q[0] / MS, mr.y + q[1] / MS), 5, 2)
                d = dist(q, (self.x, self.y))                  # hedefe yön oku ve metre
                a = math.atan2(q[1] - self.y, q[0] - self.x) - CAM.yaw - math.pi / 2
                x, y = W // 2, 44
                pygame.draw.polygon(s, GOLD, [(x + math.cos(a + o) * l, y + math.sin(a + o) * l) for o, l in ((0, 22), (2.5, 16), (math.pi, 6), (-2.5, 16))])
                text(s, "%d m" % (d / 14), (x, y + 32), 16, GOLD, True, center=True)
        px, py = mr.x + self.x / MS, mr.y + self.y / MS
        pygame.draw.polygon(s, WHITE, [(px + math.cos(CAM.yaw + o) * l, py + math.sin(CAM.yaw + o) * l) for o, l in ((0, 9), (2.5, 7), (-2.5, 7))])
        y = mr.bottom + 12
        if G.stars:
            for i in range(5):
                x = mr.right - 14 - (4 - i) * 28
                pts = [(x + math.sin(a * math.pi / 5) * (12 if a % 2 == 0 else 5), y + 12 - math.cos(a * math.pi / 5) * (12 if a % 2 == 0 else 5)) for a in range(10)]
                pygame.draw.polygon(s, GOLD if i < G.stars else (70, 72, 85), pts)
            y += 34
        if G.task:
            l = G.task["text"] + (", %d sn" % G.task["t"] if G.task["t"] else "")
            w = render(l, 16).get_width() + 24
            panel(s, (mr.right - w, y, w, 30))
            text(s, l, (mr.right - 12, y + 4), 16, GOLD, right=True)
        if self.drive:
            c = self.drive
            panel(s, (262, 12, 210, 72))
            text(s, "%d km/sa" % (abs(c.v) * KMH), (276, 16), 24, WHITE, True)
            if BENZIN[0]:
                text(s, "Benzin", (276, 52), 14, GREY)
                pygame.draw.rect(s, (60, 65, 90), (330, 58, 128, 10), border_radius=5)
                pygame.draw.rect(s, GREEN if c.fuel > 20 else RED, (330, 58, 128 * c.fuel / 100, 10), border_radius=5)
        if self.ride:
            l = "Taksi: %s, %d m kaldı" % (self.ride.to[0] if self.ride.to else "şehir çıkışı", self.ride.left() / 14)
            panel(s, (W // 2 - 170, 86, 340, 32))
            text(s, l, (W // 2, 102), 16, GOLD, True, center=True)
        elif self.cab and self.cab.state in ("gel", "bekle"):
            c = self.cab
            pygame.draw.circle(s, Taxi.COL, (mr.x + c.x / MS, mr.y + c.y / MS), 5)
            text(s, "Taksi bekliyor" if c.state == "bekle" else "Taksi geliyor: %d m" % (c.left() / 14), (mr.right, mr.bottom + 10), 16, GOLD, True, right=True)
        n = self.near()
        hints = []
        if n:
            hints.append("[E] " + n[0])
        if self.drive:
            hints.append("[F] Arabadan in")
        elif self.car_near():
            hints.append("[F] Arabaya bin")
        if hints and not ui:
            prompt(s, "     ".join(hints))
        phone_peek(s)


WALK, RUN = 26, 78                   # yaklaşık 7 ve 20 km/sa


def prompt(s, msg):
    """Android'de ipucu yazısı yerine düğmeler var."""


def draw_stats(s, speed=0):
    rows = ([("Can", G.hp, RED)] if CAN[0] else []) + ([("Tokluk", G.food, (235, 160, 70)), ("Enerji", G.energy, BLUE)] if NEEDS[0] else [])
    end = 52 + len(rows) * 20
    panel(s, (12, 12, 236, end + 14))
    q = money_text()
    text(s, q, (26, 16 if len(q) < 12 else 20), 22 if len(q) < 12 else 16 if len(q) < 17 else 12, GOLD, True)
    text(s, "%02d:%02d" % (G.time // 60, G.time % 60), (234, 20), 18, right=True)
    for i, (n, v, c) in enumerate(rows):
        y = 50 + i * 20
        text(s, n, (26, y), 14)
        pygame.draw.rect(s, (60, 65, 90), (86, y + 6, 148, 9), border_radius=4)
        pygame.draw.rect(s, c, (86, y + 6, 148 * clamp(v, 0, 100) / 100, 9), border_radius=4)
    text(s, "%s, %s" % (G.city, G.job or "işsiz"), (26, end), 14, GREY)
    text(s, "%d km/sa" % speed, (234, end), 14, right=True)


_od = []


def open_door():
    if not _od:
        m = E3.Mesh()
        m.box(-10, .5, -4, 10, 37, 0, (30, 34, 44))
        m.box(-9, 33, 0, 9, 35, .6, (255, 240, 200), E3.LAMP)
        m.box(-9, .5, -3, 9, 1.6, 9, (150, 156, 166), E3.METAL)
        for x in (-19, 10):
            m.box(x, .8, -.2, x + 9, 37, 1.2, (90, 140, 230))
        for x in (-11, 10):
            m.box(x, .5, 0, x + 1, 38, 1, (90, 235, 130), E3.LAMP)
        _od.append(m.upload())
        R.bound = None
    return _od[0]


_tm = []


def ticket_mesh():
    if not _tm:
        m = E3.Mesh()
        m.box(-.2, -2, -3.2, .2, 2, 3.2, (252, 244, 214), bottom=True)
        m.box(-.25, 1, -3.2, .25, 2, 3.2, (190, 70, 60))
        _tm.append(m.upload())
        R.bound = None
    return _tm[0]


def draw_ticket(s, x, y, t, stamp=False):
    r = pygame.Rect(x, y, 250, 96)
    pygame.draw.rect(s, (250, 240, 210), r, border_radius=8)
    pygame.draw.rect(s, (60, 100, 190) if t["hizli"] else (190, 80, 60), (r.x, r.y, r.w, 26), border_top_left_radius=8, border_top_right_radius=8)
    for i in range(7):
        pygame.draw.circle(s, (120, 110, 90), (r.right - 52, r.y + 34 + i * 9), 2)
    text(s, "UÇAK BİLETİ" if t.get("tur") == "ucak" else "GEMİ BİLETİ" if t.get("tur") == "gemi" else "HIZLI TREN BİLETİ" if t["hizli"] else "TREN BİLETİ", (r.x + 10, r.y + 3), 14, WHITE, True)
    text(s, "%s > %s" % (t["from"], t["to"]), (r.x + 10, r.y + 32), 15, INK, True)
    text(s, "Süre: %s" % dur(t["sure"], t["sure"] >= 3600), (r.x + 10, r.y + 54), 14, INK)
    text(s, "Koltuk %s, %s km/sa" % (t["koltuk"][-1] + t["koltuk"][:-1], nokta(t.get("hiz", 140)) if t.get("hiz", 140) < 1e9 else kisa(t["hiz"])), (r.x + 10, r.y + 72), 13, (110, 100, 80))
    if t.get("kalkis"):
        text(s, saat(t["kalkis"]), (r.right - 8, r.y + 3), 15, WHITE, True, right=True)
    if stamp:
        text(s, "ONAY", (r.right - 78, r.y + 60), 20, RED, True)


def split_time(sec):
    sec = int(max(0, sec))
    return sec // 86400, sec // 3600 % 24, sec // 60 % 60, sec % 60


def dur(sec, short=False):
    out = ["%d %s" % (v, n) for v, n in zip(split_time(sec), ("gün", "sa", "dk", "sn") if short else ("gün", "saat", "dakika", "saniye")) if v]
    return " ".join(out) or "0 saniye"


def countdown(sec):
    g, h, m, s = split_time(sec)
    return ("%d gün " % g if g else "") + "%02d:%02d:%02d" % (h, m, s)


class TimePicker:
    """Yolculuğun gerçek süresi (gün, saat, dakika, saniye) ve trenin hızı. only_speed: sadece hız."""

    def __init__(self, title, done, back, speed, only_speed=False, top=10 ** 60 - 1):
        self.title, self.done, self.back, self.only = title, done, back, only_speed
        self.NAMES, self.MAXI, self.v = ["gün", "saat", "dakika", "saniye", "km/sa"], [30, 23, 59, 59, top], [0, 0, 0, 0, speed]
        if only_speed:
            self.NAMES, self.MAXI, self.v = self.NAMES[4:], self.MAXI[4:], self.v[4:]
        self.i, self.typed = 0, ""
        self.n = len(self.v)
        self.layout()

    def col(self, i):
        return pygame.Rect(self.r.centerx - self.n * 69 + i * 138 + 7, self.r.y + 104, 124, 72)

    def btn(self, i, up):
        c = self.col(i)
        return pygame.Rect(c.x, c.y - 34 if up else c.bottom + 4, c.w, 30)

    def ok(self):
        return pygame.Rect(self.r.centerx - 140, self.r.bottom - 58, 280, 46)

    def add(self, i, d):
        self.i, self.typed = i, ""
        d *= 10 if self.MAXI[i] >= 999 else 1
        self.v[i] = (self.v[i] + d) % (self.MAXI[i] + 1)

    def layout(self):
        self.r = pygame.Rect(W // 2 - 510, 130, 740, 370)
        self.pad = [(n, pygame.Rect(self.r.right + 16 + (i % 3) * 90, 130 + (i // 3) * 94, 84, 86))
                    for i, n in enumerate(["1", "2", "3", "4", "5", "6", "7", "8", "9", "SİL", "0", ">"])]

    def press(self, n):
        play("ok")
        if n == ">":
            self.i, self.typed = (self.i + 1) % self.n, ""
        else:
            k = pygame.K_BACKSPACE if n == "SİL" else ord(n)
            self.event(pygame.event.Event(pygame.KEYDOWN, key=k, unicode="" if n == "SİL" else n))

    def total(self):
        if self.only:
            return 0
        return self.v[0] * 86400 + self.v[1] * 3600 + self.v[2] * 60 + self.v[3]

    def finish(self):
        if self.total() < 10 and not self.only:
            return toast("Süre en az 10 saniye olmalı.", RED)
        if self.v[-1] < 20:
            return toast("Hız en az 20 km/sa olmalı.", RED)
        set_ui(None)
        self.done(self.total(), self.v[-1])

    def update(self, dt):
        pass

    def event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                set_ui(None)
                if self.back:
                    self.back()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e):
                self.finish()
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self.i, self.typed = (self.i - 1) % self.n, ""
            elif e.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                self.i, self.typed = (self.i + 1) % self.n, ""
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.add(self.i, 1)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.add(self.i, -1)
            elif e.key == pygame.K_BACKSPACE:
                self.typed, self.v[self.i] = "", 0
            elif e.unicode.isdigit():                          # sayı yazma
                self.typed = (self.typed + e.unicode)[-len(str(self.MAXI[self.i])):]
                self.v[self.i] = min(self.MAXI[self.i], int(self.typed))
                if len(self.typed) == 2 and self.i < self.n - 1:        # iki hane yazınca sonraki kutu
                    self.i, self.typed = self.i + 1, ""
        elif e.type == pygame.MOUSEWHEEL:
            self.add(self.i, e.y)
        elif e.type == pygame.MOUSEMOTION:
            for i in range(self.n):
                if self.col(i).collidepoint(e.pos) and i != self.i:
                    self.i, self.typed = i, ""
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(self.n):
                for up in (True, False):
                    if self.btn(i, up).collidepoint(e.pos):
                        return self.add(i, 1 if up else -1)
                if self.col(i).collidepoint(e.pos):
                    self.i, self.typed = i, ""
                    return
            for n, q in self.pad:
                if q.collidepoint(e.pos):
                    return self.press(n)
            if self.ok().collidepoint(e.pos):
                self.finish()

    def draw(self, s):
        panel(s, self.r, border=GOLD, alpha=245)
        panel(s, (self.r.right + 8, 122, 280, 384), border=GOLD, alpha=245)
        for n, q in self.pad:
            pygame.draw.rect(s, (74, 88, 135) if n.isdigit() else (110, 70, 80) if n == "SİL" else (60, 120, 90), q, border_radius=12)
            text(s, n, q.center, 30 if n != "SİL" else 20, WHITE, True, center=True)
        text(s, self.title, (self.r.centerx, self.r.y + 32), 24, GOLD, True, center=True)
        for i in range(self.n):
            c = self.col(i)
            pygame.draw.rect(s, (74, 88, 135) if i == self.i else (44, 51, 78), c, border_radius=10)
            l, size = "%02d" % self.v[i] if self.MAXI[i] < 999 else str(self.v[i]) if self.v[i] < 10 ** 13 else kisa(self.v[i]), 38
            while size > 9 and font(size, True).size(l)[0] > c.w - 10:
                size -= 1
            text(s, l, (c.centerx, c.y + 28), size, WHITE, True, center=True)
            text(s, self.NAMES[i], (c.centerx, c.bottom - 13), 15, GOLD, center=True)
            for up in (True, False):
                b = self.btn(i, up)
                pygame.draw.rect(s, (60, 70, 108), b, border_radius=8)
                k = -5 if up else 5
                pygame.draw.polygon(s, WHITE, [(b.centerx, b.centery + k), (b.centerx - 9, b.centery - k), (b.centerx + 9, b.centery - k)])
        t = time.localtime(time.time() + self.total())
        if not self.only:
            text(s, "Varış: %02d.%02d.%d  %02d:%02d" % (t.tm_mday, t.tm_mon, t.tm_year, t.tm_hour, t.tm_min), (self.r.centerx, self.r.y + 240), 17, center=True)
        text(s, "Kutuya dokun, sayıyı sağdaki tuşlarla yaz." + ("" if self.only else " Oyunu kapatsan da tren yol alır."), (self.r.centerx, self.r.y + 268), 14, GREY, center=True)
        pygame.draw.rect(s, (60, 140, 90), self.ok(), border_radius=10)
        text(s, "Treni sür" if self.only else "Bileti al", self.ok().center, 20, WHITE, True, center=True)


# ------------------------------------------------------------------ istasyon sahnesi
def go_station(arrived=False):
    global scene
    scene = Station(arrived)


def nokta(n):
    """474758658 -> 474.758.658"""
    if n >= 1e15:
        return kisa(n)
    return "{:,}".format(int(n)).replace(",", ".")


def kisa(n):
    """Göstergeye sığan kısa sayı."""
    if n >= 1e15:                                            # çok büyükse 4,7×10^20 gibi
        a, b = ("%.1e" % n).split("e+")
        return "%s×10^%d" % (a.replace(".", ","), int(b))
    for k, a in ((1e12, " tr"), (1e9, " mr"), (1e6, " mn"), (1e4, " bin")):
        if n >= k:
            return "%.3g%s" % (n / (1e3 if a == " bin" else k), a)
    return "%d" % n


def yol(m):
    """Metreyi okunur yazar."""
    return "%d m" % m if m < 1000 else ("%.1f km" % (m / 1000)).replace(".", ",") if m < 100000 else nokta(m / 1000) + " km"


def drive_train():
    """Makinist mesaisi: sonsuz yol ya da bir şehir, durak aralığı, hız."""
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Zaten yoldasın.", RED)

    def go(to, gap, v):
        global scene
        v = int(v or 0)
        if v < 20:
            toast("Hız en az 20 km/sa olmalı.", RED)
            return speed(to, gap)
        if isinstance(scene, City):
            scene.store_car()
        G.stars = G.dirty = 0
        scene = Cab(v, to, gap)

    def speed(to, gap):
        set_ui(TextInput("Tren en çok kaç km/sa gitsin?", "", lambda v: go(to, gap, v), lambda: stops(to), 60, num=True, hint="Sınır yok, istediğin kadar yaz."))

    def stops(to):
        def done(v):
            g = int(v or 0)
            if 0 < g < 200:
                g = 200
                toast("Peronlar üst üste binmesin diye en az 200 metre oldu.", GOLD)
            speed(to, g)
        far = "" if not to else " Yol %s." % yol(km(G.city, to) * 1000)
        set_ui(TextInput("Kaç metrede bir durak olsun?", "", done, where, 12, num=True, hint="Örnek: 2000. Durak istemiyorsan 0 yaz." + far))

    def where():
        set_ui(Menu("Nereye sürelim?", [("Sonsuz yol", lambda: stops(None), "hiç bitmez"),
                                         ("Bir şehre git", lambda: set_ui(CityGrid("%s > hangi şehre?" % G.city, stops, where, skip=G.city)), "gerçek mesafe"), ("Vazgeç", None)],
                    "Şu an buradasın: %s" % G.city))
    where()


class Station:
    DESK, DOOR = (190, 470), (620, 236)
    GIZLI = (1093.5, 25, 551)                                 # sağ duvarda, son iki pencerenin arası
    SOLID = [pygame.Rect(54, 374, 222, 74)] + [pygame.Rect(x - 2, z - 10, 94, 20) for x in (420, 760, 940) for z in (412, 512)]
    mesh = signs = tex = None

    def __init__(self, arrived=False):
        self.x, self.y = (620, 280) if arrived else (550, 575)
        self.ang, self.walk = -math.pi / 2, 0.
        self.t = 0.
        self.tx = 0. if arrived else -1300.
        self.fly = None        # [kimden, kime, t, sonra]
        self.stamp = 0.
        self.v = self.amp = 0.
        self.leaving = None
        set_names()
        if Station.mesh is None:
            loading("İstasyon hazırlanıyor...")
            at = E3.Atlas(text)
            Station.mesh, Station.signs = E3.station_mesh(at)
            Station.tex = E3.texture(at.s)
            Station.wagons = {(f, q): E3.wagon_mesh(f, q) for f in (False, True) for q in (False, True)}
            R.bound = None
        CAM.yaw, CAM.pitch = (math.pi / 2 if arrived else -math.pi / 2), .2
        self.seated = [(x + q, z + 1, random.randrange(5), make_pal(new_look())) for x in (420, 760, 940) for z in (412, 512) for q in (18, 45, 72) if random.random() < .45]
        self.people = []
        for _ in range(30):
            self.people.append(dict(x=random.uniform(290, 1040), y=random.uniform(250, 600), look=new_look(), ang=random.uniform(0, 6.28),
                                    walk=0., tx=random.uniform(290, 1040), ty=random.uniform(250, 600), wait=random.uniform(0, 8),
                                    name=random.choice(NAMES), say=None, kind=random.randrange(5), amp=0., size=random.uniform(.93, 1.06)))
            p = self.people[-1]
            p["pal"] = make_pal(p["look"])
        if arrived:
            geldin()
        else:
            toast("Bilet almak için soldaki gişeye git.")

    DOORS = (93, 275, 438, 620, 783)

    def board_phone(self):
        """Telefon bileti: kondüktöre uğramadan açık kapıdan bin."""
        global scene
        t = G.ticket
        G.ticket = None
        play("tren")
        scene = Train(t)
        save_game(True)

    def train_x(self, dt):
        """Trenin yeri: telefon biletinde gerçek saate göre gelir ve kalkar."""
        t = G.ticket
        if self.leaving:
            q = time.time() - self.leaving[0]
            self.tx = 45 * q * q
            if self.tx > 3200:
                self.leaving, self.tx, self.t = None, -1300., 0.
        elif t and t.get("kalkis") and ticket_kind(t) == "tren":
            self.tx = -2600. * clamp((t["gelis"] - time.time()) / 8, 0, 1) ** 2
        elif self.tx < 0 and (t or self.t > 1):
            self.tx = min(0, self.tx + max(30, -self.tx * 1.3) * dt)

    def blocked(self, x, y):
        return not DUVAR[0] and any(q.inflate(8, 8).collidepoint(x, y) for q in self.SOLID)

    def near(self):
        me = (self.x, self.y)
        if self.fly:
            return None
        if self.x > 1012 and abs(self.y - self.GIZLI[2]) < 36:
            return "???", self.gizli
        if dist(me, self.DESK) < 85:
            return "Gişe: bilet al", self.where
        t = G.ticket
        if t and t.get("kalkis") and ticket_kind(t) == "tren" and self.tx == 0 and self.y < 268 and min(abs(self.x - q) for q in self.DOORS) < 50:
            return "Trene bin (kapı açık)", self.board_phone
        if dist(me, self.DOOR) < 75:
            return ("Biletini ver ve trene bin" if G.ticket else "Kondüktörle konuş"), self.give
        if self.y > 590 and abs(self.x - 550) < 80:
            return "Şehre çık", self.leave
        p = min(self.people, key=lambda q: dist(me, (q["x"], q["y"])))
        if dist(me, (p["x"], p["y"])) < 40:
            def talk():
                p["say"] = [" / ".join(say()), 4]
                p["wait"] = 4
            return p["name"] + " ile konuş", talk
        return None

    def gizli(self):
        self.bas_t = self.t
        G.hile = True
        HILE.ac(True)
        toast("Hile menüsü açıldı! " + ("Sağ üstteki HİLE düğmesiyle aç kapat." if TOUCHY else "Sol SHIFT'e kısa basarak aç kapat."), GOLD)

    def leave(self):
        global scene
        scene = City()
        d = scene.find("istasyon")["door"]
        scene.x, scene.y = d[0], d[1] + 14

    def where(self):
        if G.ticket:
            return toast("Biletin zaten var. Telefonda oBilet'ten bakabilirsin.", GOLD)

        def pick():
            set_ui(CityGrid("Gişe: nereye yolculuk?", self.kind, None, skip=G.city))
        if G.job == "Makinist":
            return set_ui(Menu("Gişe", [("Bilet al", pick), ("Treni sür (Makinist mesaisi)", drive_train, "+440")], "Salo! Ne istersin?", who="gise"))
        pick()

    def kind(self, c):
        set_ui(Menu("Gişe: " + c, [("Normal tren", lambda: self.howlong(c, False), "80"),
                                   ("Hızlı tren", lambda: self.howlong(c, True), "200")],
                    "Hangi trenle gitmek istersin? Süreyi ve hızı sonra yazacaksın.", who="gise"))

    def howlong(self, c, fast):
        price = 200 if fast else 80

        def buy(sec, speed):
            if pay(price):
                G.ticket = dict(to=c, hiz=speed, hizli=fast, sure=sec, koltuk="%d%s" % (random.randint(1, 18), random.choice("ABCD")), **{"from": G.city})
                play("bilet")
                self.fly = [(170, 420), None, 0., lambda: toast("Bilet elinde! Perondaki kondüktöre ver.", GOLD)]
                self.tx = -1300.

        set_ui(TimePicker("Süreyi ve hızı yaz", buy, lambda: self.kind(c), 320 if fast else 140))

    def give(self):
        if G.ticket and ticket_kind(G.ticket) != "tren":
            return toast("Bu uçak bileti, havalimanına gitmelisin." if ticket_kind(G.ticket) == "ucak" else "Bu gemi bileti, limana gitmelisin.", RED)
        if G.ticket and G.ticket.get("kalkis"):
            return toast("Telefon biletinde bana gerek yok: tren gelince açık kapıdan bin.", GOLD)
        if not G.ticket:
            return set_ui(Menu("Kondüktör", [("Tamam", None)], "Biletin yok! Önce soldaki gişeden bilet al.", who="kond"))
        if self.tx < -5:
            return toast("Tren perona giriyor, bekle.", GOLD)

        def board():
            global scene
            t = G.ticket
            G.ticket = None
            play("tren")
            scene = Train(t)
            save_game(True)

        self.fly = [None, (650, 170), 0., board]
        self.stamp = 1

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_e:
            n = self.near()
            if n:
                n[1]()

    def update(self, dt):
        self.t += dt
        self.train_x(dt)
        if self.fly:
            self.fly[2] += dt / 1.1
            if self.fly[2] >= 1:
                f = self.fly[3]
                self.fly = None
                f()
            return
        k = keys()
        CAM.keys(dt)
        a = CAM.move()
        top = min(HIZ[0], 3) * (RUN if k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT] else WALK * 1.25) if a is not None else 0
        self.v += (top - self.v) * min(1, dt * 9)
        if a is not None:
            self.ang = turn(self.ang, a, dt * 11)
        elif self.v < 1:
            self.v = 0
        x, y = self.x + math.cos(self.ang) * self.v * dt, self.y + math.sin(self.ang) * self.v * dt
        if not self.blocked(x, self.y):
            self.x = clamp(x, *((-60, 1160) if DUVAR[0] else (16, 1056)))
        if not self.blocked(self.x, y):
            self.y = clamp(y, *((-120, 700) if DUVAR[0] else (224, 626)))
        self.amp = clamp(self.v / RUN, 0, 1) ** .7
        self.walk += dt * self.v * (.30 if self.v < 60 else .20)
        for p in self.people:
            if p["say"]:
                p["say"][1] -= dt
                if p["say"][1] <= 0:
                    p["say"] = None
            if p["wait"] > 0:
                p["wait"] -= dt
                p["amp"] = max(0., p["amp"] - dt * 4)
                continue
            d = dist((p["x"], p["y"]), (p["tx"], p["ty"]))
            if d < 5:
                p["wait"], p["tx"], p["ty"] = random.uniform(1, 9), random.uniform(290, 1040), random.uniform(250, 600)
            else:
                a = math.atan2(p["ty"] - p["y"], p["tx"] - p["x"])
                p["ang"] = turn(p["ang"], a, dt * 7)
                x, y = p["x"] + math.cos(a) * 21 * dt, p["y"] + math.sin(a) * 21 * dt
                if self.blocked(x, y) and not self.blocked(p["x"], p["y"]):
                    p["tx"], p["ty"] = random.uniform(290, 1040), random.uniform(250, 600)
                    continue
                p["x"], p["y"] = x, y
                p["amp"] = min(.6, p["amp"] + dt * 4)
                p["walk"] += dt * 6.3

    def draw3d(self):
        env, out = E3.Env(sky_time(), indoor=True), E3.Env(sky_time())
        env.hor, env.top = out.hor, out.top

        def ok(x, h, z):
            return 9 < x < 1091 and -50 < z < 632 and 3 < h < 112
        cam, look = CAM.place(self.x, 22.5, self.y, 46, ok)
        R.begin(cam, look, 62, env, (2500, 6000), self.t)
        R.draw_sky()
        R.mesh(Station.mesh)
        R.textured(Station.signs, Station.tex)
        R.mesh(hile_mesh()[self.t - getattr(self, "bas_t", -9) < .4], *self.GIZLI)
        tk = self.leaving[1] if self.leaving else G.ticket
        fast = bool(tk and tk["hizli"])
        for i in range(4):
            R.mesh(Station.wagons[i == 3, fast], self.tx - 330 + i * 345, -8, 183, 0, (.94, .96, .99) if fast else (.74, .20, .17))
        if self.tx == 0 and G.ticket and G.ticket.get("kalkis"):  # açık kapılar
            for q in self.DOORS:
                R.mesh(open_door(), q, 0, 206)
        R.shadows([(self.x, 0, self.y, 9, 9, 0), (672, 0, 238, 8, 8, 0)] + [(p["x"], 0, p["y"], 8, 8, 0) for p in self.people])
        R.person(1, make_pal(((70, 100, 170), SKINS[1], HAIRS[2]), PANTS[1], SHOES[0]), 165, 0, 398, math.pi / 2)
        R.person(2, CONDPAL, 672, 0, 238, math.atan2(self.y - 238, self.x - 672) if dist((self.x, self.y), (672, 238)) < 160 else math.pi / 2,
                 hold=1. if self.fly and self.stamp else 0.)
        for x, z, k, pal in self.seated:
            R.person(k, pal, x, 0, z, math.pi / 2, sit=1.)
        mp_draw3d()
        for p in self.people:
            R.person(p["kind"], p["pal"], p["x"], 0, p["y"], p["ang"], p["walk"], p["amp"], s=p["size"])
        if not CAM.first:
            R.person(0, MYPAL, self.x, 0, self.y, self.ang, self.walk, self.amp, hold=1. if G.ticket else 0.)
            if G.ticket and not self.stamp:                  # bilet elinde
                c, n = math.cos(self.ang), math.sin(self.ang)
                R.mesh(ticket_mesh(), self.x + c * 7.6 - n * 3.2, 19.2, self.y + n * 7.6 + c * 3.2, self.ang)

    def draw(self, s):
        q = R.project(672, 30, 238)
        if q and dist((self.x, self.y), (672, 238)) < 420:
            bubble(s, (672, 29, 238), "Kondüktör")
        t = G.ticket
        msg = ticket_board(t) if t and t.get("kalkis") else "%s  >  %s" % (G.city, t["to"]) if t else G.city + " İstasyonu"
        w = render(msg, 20, GOLD, True).get_width() + 40
        panel(s, (W // 2 - w // 2, 8, w, 42), (18, 20, 28), 235, 8)
        text(s, msg, (W // 2, 28), 20, GOLD, True, center=True)
        for p in self.people:
            if p["say"]:
                bubble(s, (p["x"], 31, p["y"]), p["say"][0])
        to = self.DOOR if G.ticket else self.DESK
        if t and t.get("kalkis"):
            to = (min(self.DOORS, key=lambda q: abs(q - self.x)), 220)
        q = R.project(to[0], 46 if G.ticket else 72, to[1] if G.ticket else 446)
        if q and not self.fly and dist((self.x, self.y), to) > 85:
            y = q[1] - 14 + 5 * math.sin(self.t * 5)
            pygame.draw.polygon(s, GOLD, [(q[0], y), (q[0] - 13, y - 20), (q[0] + 13, y - 20)])
        draw_stats(s, self.v * KMH)
        if G.ticket:
            hand = (W // 2 - 125, H - 150)
            if self.fly:
                a, b = self.fly[0] or hand, self.fly[1] or hand
                k = self.fly[2] * self.fly[2] * (3 - 2 * self.fly[2])
                draw_ticket(s, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, G.ticket, self.stamp and k > .5)
            else:
                draw_ticket(s, *hand, G.ticket)
        n = self.near()
        if n and not ui:
            prompt(s, "[E] " + n[0])
        phone_peek(s)


# ------------------------------------------------------------------ tren yolculuğu
class Train:
    inner, outer = {}, {}

    def __init__(self, t):
        self.t = t
        self.clock_setup()
        self.x, self.z, self.ang, self.walk, self.amp, self.v2 = 24., 0., 0., 0., 0., 0.
        self.sit = None
        self.d = self.v = self.clk = 0.
        self.seats = [(k * 420 + 40 + i * 34, z) for k in (0, 2) for i in range(11) for z in (-21, -13, 13, 21)]
        self.pas = {q: self.someone() for q in self.seats if random.random() < .55}
        for i in range(5):                                   # kafe masaları
            for o in (-13, 13):
                q = (470 + i * 78 + o, 17.2)
                self.seats.append(q)
                if random.random() < .5:
                    self.pas[q] = self.someone()
        CAM.yaw, CAM.pitch = 0., .1
        f = t["hizli"]
        key = (is_snow(t["to"]), is_coast(t["to"]))
        if f not in Train.inner or key not in Train.outer:
            loading("Tren hazırlanıyor...")
            if f not in Train.inner:
                Train.inner[f] = E3.interior_mesh(f)
            if key not in Train.outer:
                for m in Train.outer.values():
                    m.free()
                Train.outer = {key: E3.scenery_mesh(*key, CITIES[t["to"]]["ev"])}
            R.bound = None
        self.out = Train.outer[key]
        toast("İyi yolculuklar! Vagonlar arasında yürüyebilirsin.", GOLD)

    LEN = E3.T_LEN

    def clock_setup(self):
        """Gerçek saate göre kalkış ve varış anı."""
        t = self.t
        self.total = float(t["sure"])
        t.setdefault("bitis", max(time.time(), t.get("kalkis") or 0) + self.total)
        self.left = clamp(t["bitis"] - time.time(), 0, self.total)

    def waiting(self):
        """Saatli biletle erken bindiysen kalkış saatini bekler."""
        return bool(self.t.get("kalkis")) and time.time() < self.t["kalkis"]

    def at_cafe(self):
        return 550 < self.x < 710 and math.sin(CAM.yaw) < .5

    def label(self):
        return "Hızlı tren" if self.t["hizli"] else "Normal tren"

    def arrive(self):
        go_station(True)

    WID = 21                                                  # koltukların arasından da geçilir

    def seat_names(self):
        """Koltuk adları (A1, B1...) ve biletteki yer; kendi yerin hep boştur."""
        if hasattr(self, "names"):
            return
        main = [q for q in self.seats if (q[0] in G3.ROWS and abs(q[1]) < 60 if isinstance(self, Ferry) else q[1] != 17.2)]
        xs, zs = sorted({q[0] for q in main}), sorted({q[1] for q in main})
        self.names = {q: "ABCDEF"[zs.index(q[1])] + str(xs.index(q[0]) + 1) for q in main}
        for i, q in enumerate(sorted(q for q in self.seats if q not in self.names)):
            self.names[q] = ("Güverte %d" if isinstance(self, Ferry) else "Kafe %d") % (i + 1)
        k = self.t["koltuk"]
        want = "ABCDEF"[zs.index(zs["ABCDEF".index(k[-1]) % len(zs)])] + str((int(k[:-1]) - 1) % len(xs) + 1)
        self.mine = next(q for q, n in self.names.items() if n == want)
        self.pas.pop(self.mine, None)

    def seat_text(self):
        self.seat_names()
        a = "Biletin: " + self.names[self.mine]
        return a + (", şu an: %s%s" % (self.names[self.sit], " (kendi yerin)" if self.sit == self.mine else "") if self.sit else "")

    @staticmethod
    def someone():
        return dict(kind=random.randrange(5), pal=make_pal(new_look()), name=random.choice(NAMES), say=None)

    @staticmethod
    def facing(q):
        if 420 < q[0] < 840:                                 # kafede masaya dönük
            return 0. if (q[0] - 470) % 78 > 39 else math.pi
        return 0.

    def near(self):
        if self.sit:
            return "Kalk", self.stand
        if self.at_cafe():
            return "Kafe: bir şey al", self.cafe
        self.seat_names()
        dolu = [(g["x"], g["y"]) for p, g in mp_here() if p["sit"]]    # arkadaşının oturduğu koltuk
        q = min([q for q in self.seats if (q not in self.pas or not mp_bos(*q)) and all(dist(q, p) > 5 for p in dolu)] or [(9e9, 0)], key=lambda q: dist((self.x + math.cos(CAM.yaw) * 6, self.z + math.sin(CAM.yaw) * 10), q))
        if dist((self.x, self.z), q) < 26:
            def sit():
                self.sit = q
                CAM.yaw = self.facing(q) + (.9 if q[1] > 0 else -.9)
            return "Otur: %s%s" % (self.names[q], " (senin yerin)" if q == self.mine else ""), sit
        return None

    def stand(self):
        self.x, self.z = clamp(self.sit[0], 14, self.LEN - 14), 0.
        self.sit = None

    def cafe(self):
        def buy(n):
            if pay(FOOD[n][0]):
                consume(n)
            self.cafe()
        set_ui(Menu("Kafe Vagonu", [(n, (lambda n=n: buy(n)), str(FOOD[n][0])) for n in ("Kahve", "Çay", "Sandviç", "Balık çorbası", "Kruvasan")] + [("Çık", None)],
                    "Salo! Yol uzun, ne alırsın?", who="kafe"))

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_e:
                n = self.near()
                if n:
                    n[1]()
            elif e.key == pygame.K_u and self.left > 2.5 and not self.waiting():    # uyu: yolculuktan 1 gün geçer
                G.energy = 100.
                G.day += 1
                self.t["bitis"] = max(time.time() + 2.5, self.t["bitis"] - 86400)
                self.left = min(self.left, self.t["bitis"] - time.time())
                toast("1 gün uyudun. Kalan: " + dur(self.left) if self.left > 3 else "Uyandın, neredeyse vardık!", GOLD)

    def update(self, dt):
        self.left = min(self.left, self.t["bitis"] - time.time())
        self.clk += dt
        top = self.t.get("hiz") or (320 if self.t["hizli"] else 140)
        want = top if self.left > 6 and self.total - self.left > 1 else top * clamp(self.left / 6, .03, 1)
        if self.waiting():
            want = 0
        self.v += (want - self.v) * min(1, dt * .9)
        self.d += self.v / KMH * dt
        CAM.keys(dt)
        if self.sit:
            G.energy = min(100, G.energy + dt * .6)
            self.amp = 0.
        else:
            a = CAM.move()
            self.v2 += ((WALK * 1.4 * min(HIZ[0], 4) * (2 if DUVAR[0] else 1) if a is not None else 0) - self.v2) * min(1, dt * 9)
            if a is not None:
                self.ang = turn(self.ang, a, dt * 11)
            elif self.v2 < 1:
                self.v2 = 0
            q = 1500 if DUVAR[0] else -14                    # hayalet trenin dışına da çıkar
            self.x = clamp(self.x + math.cos(self.ang) * self.v2 * dt, -q, self.LEN + q)
            w = 900 if DUVAR[0] else 9 if 424 < self.x < 836 and self.LEN > 900 else self.WID
            self.z = clamp(self.z + math.sin(self.ang) * self.v2 * dt, -w, w)
            self.amp = min(.65, self.v2 / 50)
            self.walk += dt * self.v2 * .3
        for p in self.pas.values():
            if p["say"]:
                p["say"][1] -= dt
                if p["say"][1] <= 0:
                    p["say"] = None
        if self.left <= 0:
            G.city = self.t["to"]
            G.gps = G.task = None
            G.stars = G.dirty = 0
            G.time += 60 if self.t["hizli"] else 150
            play("tren")
            self.arrive()

    def draw3d(self):
        out, inn = E3.Env(sky_time(), is_snow(self.t["to"])), E3.Env(sky_time(), indoor=True)
        out.lamp = (0., 0., 0.)
        jig = .12 * math.sin(self.clk * 23) * min(self.v, 400) / 320
        if self.sit:
            x, z, h = self.sit[0] + 2, self.sit[1], 17.2
        else:
            x, z, h = self.x, self.z, 22.5

        def ok(cx, ch, cz):
            return 4 < cx < E3.T_LEN - 4 and abs(cz) < 23 and 4 < ch < 33.5 and not (abs(cz) > 6 and min(abs(cx - q) for q in (420, 840)) < 4)
        first, CAM.first = CAM.first, CAM.first or bool(self.sit)
        cam, look = CAM.place(x, h + jig, z, 34, ok)
        CAM.first = first
        R.begin(cam, look, 66, out, (1600, 5200), self.clk)
        R.draw_sky()
        o = -(self.d % E3.SC_LEN)
        for k in range(-1, 3):
            a = o + k * E3.SC_LEN
            if a < 6500 and a + E3.SC_LEN > -4200:
                R.mesh(self.out, a)
        R.env(inn, (4000, 9000))
        if hayalet_dis():
            R.env(out, (1600, 5200))
            for i in range(4):
                R.mesh(vagon(i == 3, self.t["hizli"]), i * 345 - 60, -8, 0, 0, (.94, .96, .99) if self.t["hizli"] else (.74, .20, .17))
            if not CAM.first:
                R.person(0, MYPAL, self.x, 0, self.z, self.ang, self.walk, self.amp)
            return
        R.mesh(Train.inner[self.t["hizli"]])
        for q, p in self.pas.items():
            if abs(q[0] - cam[0]) < 330:
                R.person(p["kind"], p["pal"], q[0] - 1.4 * math.cos(self.facing(q)), 0, q[1], self.facing(q), sit=1.)
        if abs(630 - cam[0]) < 400:
            R.person(1, BARISTA, 625, 0, -19, math.pi / 2)
        mp_draw3d()
        if not (self.sit or CAM.first):
            R.shadows([(self.x, .1, self.z, 7, 7, 0)])
            R.person(0, MYPAL, self.x, 0, self.z, self.ang, self.walk, self.amp)

    def draw(self, s):
        for q, p in self.pas.items():
            if p["say"]:
                bubble(s, (q[0], 24, q[1]), p["say"][0])
        panel(s, (0, 0, W, 60), (18, 20, 30), 225, 0)
        text(s, "%s  >  %s" % (self.t["from"], self.t["to"]), (24, 5), 20, GOLD, True)
        text(s, self.label() + ".  " + self.seat_text(), (24, 33), 15, GREY)
        text(s, nokta(self.v) + " km/sa", (W - 24, 5), 22, WHITE, True, right=True)
        text(s, ("Kalkışa " + countdown(self.t["kalkis"] - time.time()) if self.waiting() else "Kalan " + countdown(self.left + .99)), (W - 24, 34), 15, GREY, right=True)
        k = 1 - max(0, self.left) / self.total
        pygame.draw.rect(s, (70, 74, 95), (W // 2 - 160, 26, 400, 8), border_radius=4)
        pygame.draw.rect(s, GOLD, (W // 2 - 160, 26, 400 * k, 8), border_radius=4)
        pygame.draw.circle(s, WHITE, (W // 2 - 160 + 400 * k, 30), 9)
        n = self.near()
        if not ui:
            prompt(s, ("[E] %s     " % n[0] if n else "") + "[U] Uyu (1 gün geçer)")
        phone_peek(s)


class Cab:
    """Makinist: treni kabinden sen sürersin. to=None ise yol sonsuz; gap metre, 0 ise durak yok."""
    platform = cab = right = makas = back = None

    def __init__(self, top, to=None, gap=2000):
        self.top, self.to = float(top), to
        self.f = .8 * max(1., math.log10(self.top) / 9)       # hız çok büyükse gaz ve fren de güçlenir
        self.v = self.d = self.clk = 0.
        self.gap = gap * 14.
        self.end = km(G.city, to) * 14000. if to else None
        self.stop = 0.
        self.n = self.good = 0
        self.score = self.wait = self.quiet = 0.
        self.lever = 0
        self.turn, self.span, self.sag = None, 1200., False   # makasın başı, uzunluğu, sağ rayda mı
        CAM.yaw, CAM.pitch = 0., .08
        c = to or G.city
        key = (is_snow(c), is_coast(c))
        if Cab.cab is None or key not in Train.outer:
            loading("Kabin hazırlanıyor...")
            if Cab.cab is None:
                Cab.cab, Cab.platform = E3.cab_mesh(), E3.platform_mesh()
                Cab.right, Cab.makas, Cab.back = E3.platform_mesh(True), E3.switch_mesh(), E3.switch_mesh(True)
            if key not in Train.outer:
                for m in Train.outer.values():
                    m.free()
                Train.outer = {key: E3.scenery_mesh(*key, CITIES[c]["ev"])}
            R.bound = None
        self.key, self.out = key, Train.outer[key]
        self.plan(0.)
        toast(CABTIP, GOLD)

    def plan(self, d):
        """d'den sonraki ilk durak; şehre gidiyorsa sonuncusu varış istasyonu."""
        if self.sag:                                         # sağ ray: sadece çıkış istasyonları, 3 km'de bir
            first = self.turn + self.span if self.turn is not None else d
            self.stop = max(d, first) + max(3000., self.brake_m() * 1.4 + 400) * 14
        elif self.gap:
            k = math.floor(d / self.gap + 1e-6) + 1
            self.stop = k * self.gap
        else:
            self.stop = None
        if self.end is not None and (self.stop is None or self.stop > self.end - 2800):
            self.stop = self.end
        if self.v < 3000:
            self.plan_people()

    def plan_people(self):
        self.ppl = [(random.uniform(-1500, -60), random.uniform(-52, -32), random.randrange(5), make_pal(new_look()), random.uniform(.8, 2.2)) for _ in range(16)]

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
            CAM.yaw = clamp(CAM.yaw, -1.5, 1.5)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_h:
            play("tren")
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_d, pygame.K_RIGHT) and not self.to:
            self.change(True)
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_a, pygame.K_LEFT) and not self.to:
            self.change(False)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_b:
            set_ui(Menu("Treni bırakalım mı?", [("Sürmeye devam", None), ("Mesaiyi bitir", self.finish)],
                        "%s istasyonuna dönersin." % G.city if self.to else "Gittiğin yol: %s" % yol(self.d / 14)))

    def change(self, sag):
        """Sonsuz yolda ray değiştir; iki ray da hiç bitmez."""
        if sag == self.sag or self.moving() or self.wait > 0:
            return
        self.sag = sag
        self.turn = self.d + 250 + self.v / KMH * .4
        self.span = max(1200., self.v / KMH * 1.6)
        self.plan(self.d)
        play("tren")
        toast("Sağ raya geçiyorsun. İnmek istersen çıkış istasyonunda dur." if sag else "Sol raya geri dönüyorsun.", GREEN)

    def moving(self):
        """Makastan geçiş sürüyor mu."""
        return self.turn is not None and self.d < self.turn + self.span

    def lane(self):
        """0 = sol ray, 1 = sağ ray."""
        if self.turn is None:
            return 0.
        t = clamp((self.d - self.turn) / self.span, 0, 1)
        t = t * t * (3 - 2 * t)
        return t if self.sag else 1 - t

    def go_on(self):
        self.n += 1
        self.plan(self.d + 14 * 70)

    def finish(self, arrived=False):
        global scene
        p = int(JOBS["Makinist"][2] * self.score / 3)
        earn(p)
        G.energy = max(0, G.energy - 18)
        if arrived and self.to:
            G.city = self.to
            G.gps = G.task = G.ticket = None
        scene = Station(True)
        toast("Mesai bitti: %d durakta durdun, +%d luma" % (self.good, p), GREEN)

    def rate(self):
        """Fren gücü (km/sa her saniye); çok yüksek hızda hızla orantılı büyür."""
        return max(12., min(self.top, 1000.) / 5) + max(0., self.v - 1000) * self.f

    def brake_m(self):
        """Durmak için gereken metre."""
        b, v = max(12., min(self.top, 1000.) / 5), min(self.v, 1000.)
        m = v * v / 2 / b / 3.6
        if self.v > 1000:
            x = self.v - 1000
            f = self.f
            m += (x / f + (1000 - b / f) / f * math.log(1 + f * x / b)) / 3.6
        return max(0., m)

    def update(self, dt):
        self.clk += dt
        self.quiet -= dt
        CAM.keys(dt)
        if self.wait > 0:                                    # yolcular iniyor, biniyor
            self.wait -= dt
            if self.wait <= 0:
                if self.sag:                                 # çıkış istasyonu: in ya da devam et
                    return set_ui(Menu("Çıkış istasyonu", [("Yola devam et", self.go_on), ("Trenden in", lambda: self.finish(True))],
                                       "Gittiğin yol: %s. Yol sonsuz, istediğin kadar sürebilirsin." % yol(self.d / 14), back=lambda: self.go_on()))
                self.n += 1
                if self.end is not None and self.stop == self.end:
                    return self.finish(True)
                self.plan(max(self.d, self.stop))
            return
        k = KEYS()
        self.lever = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN] or k[pygame.K_SPACE])
        if self.lever > 0:
            self.v += (min(self.top, 1000.) / 7 * max(.15, 1.15 - self.v / min(self.top, 1000.)) + max(0., self.v - 700) * self.f * (self.top > 1000)) * dt
        elif self.lever < 0:
            self.v -= self.rate() * dt
        else:
            self.v -= self.v / 60 * dt
        self.v = clamp(self.v, 0, self.top)
        self.d += self.v / KMH * dt
        if self.end is not None and self.d > self.end + 630:  # hat bitti: tren kendisi durur
            self.d, self.v, self.stop = self.end, 0., self.end
            self.wait = 4.
            play("bilet")
            return toast("%s son durak, tren kendiliğinden durdu." % self.to, GOLD)
        if self.stop is None:
            return
        left = (self.stop - self.d) / 14                     # metre
        if self.v < .5 and abs(left) < 45 and self.lever <= 0:
            pts = 1. if abs(left) < 6 else .7 if abs(left) < 18 else .4
            self.v = 0.
            self.score += pts
            self.good += 1
            self.wait = 5.
            play("bilet")
            toast("%s Çizgiye %.1f metre." % ({1.: "Mükemmel duruş!", .7: "İyi duruş."}.get(pts, "Biraz uzak kaldı."), abs(left)), GREEN)
        elif left < -60:
            old = self.stop
            self.plan(self.d)
            q = max(1, round((self.stop - old) / self.gap)) if self.gap and not self.sag else 1
            self.n += q
            if self.quiet <= 0:
                self.quiet = 4.
                play("hata")
                toast("Çıkışı geçtin, yol devam ediyor." if self.sag else "Durağı kaçırdın!" if q == 1 else "%s durağı geçtin!" % nokta(q), RED)

    def draw3d(self):
        out = E3.Env(sky_time(), self.key[0])
        out.lamp = (0., 0., 0.)
        jig = .10 * math.sin(self.clk * 21) * min(self.v, 400) / 320
        cam = (0., 21.5 + jig, 4.)
        c, n, cp, sp = math.cos(CAM.yaw), math.sin(CAM.yaw), math.cos(CAM.pitch), math.sin(CAM.pitch)
        R.begin(cam, (cam[0] + c * cp * 50, cam[1] - sp * 50, cam[2] + n * cp * 50), 64 + min(16, self.v / 200), out, (1800, 5600), self.clk)
        R.env(out, (1800, 5600), (12, 0, 0.))
        R.draw_sky()
        side = -58. * self.lane()                            # sağ raya geçince manzara sola kayar
        o = -(self.d % E3.SC_LEN)
        for k in range(-1, 3):
            if o + k * E3.SC_LEN < 6500 and o + (k + 1) * E3.SC_LEN > -3000:
                R.mesh(self.out, o + k * E3.SC_LEN, 0, side)
        if self.turn is not None and self.span < 1300 and -1300 < self.turn - self.d < 5000:
            R.mesh(Cab.makas if self.sag else Cab.back, self.turn - self.d, 0, side)
        if self.stop is not None and self.stop - self.d < 6500:
            x = self.stop - self.d
            m = -1 if self.sag else 1                        # çıkış peronu sağda
            R.mesh(Cab.right if m < 0 else Cab.platform, x, 0, side - 58 * (m - 1) / 2)
            for px, pz, k, pal, a in self.ppl:
                if -200 < x + px < 1300:
                    go = min(1., (5 - self.wait) / 3) if self.wait > 0 else 0.
                    R.person(k, pal, x + px, 0, m * (pz + (-25 - pz) * go) + side - 58 * (m - 1) / 2, m * (a if not go else math.pi / 2), self.clk * 6, .5 if 0 < go < 1 else 0.)
        R.env(E3.Env(sky_time(), indoor=True), (4000, 9000))
        R.mesh(Cab.cab)

    def draw(self, s):
        panel(s, (0, 0, W, 60), (18, 20, 30), 225, 0)
        text(s, "%s > %s" % (G.city, self.to) if self.to else "Sonsuz yol" + (", sağ ray" if self.sag else ""), (24, 5), 20, GOLD, True)
        text(s, ("Kalan %s" % yol(max(0, self.end - self.d) / 14) if self.to else "Gidilen %s" % yol(self.d / 14)) + ("   Durak %s" % nokta(self.n + 1) if self.gap else "") +
             ("" if TOUCHY else "   W gaz, S fren, H korna, " + ("" if self.to else "A/D ray değiştir, ") + "B bitir"), (24, 33), 14, GREY)
        if self.stop is None:
            text(s, "Duraksız yol", (W // 2 + 60, 28), 22, WHITE, True, center=True)
        else:
            left = (self.stop - self.d) / 14
            msg = "Yolcular iniyor..." if self.wait > 0 and self.stop == self.end else "Yolcular biniyor..." if self.wait > 0 else \
                ("%s %s" % ("Çıkışa" if self.sag else "Varışa" if self.stop == self.end else "Durağa", yol(left)) if left > 0 else "Çizgiyi %d m geçtin" % -left)
            hot = self.wait <= 0 and 0 < left < self.brake_m() * 1.15 + 14 and self.v > 3
            text(s, msg, (W // 2 + 60, 22), 24, RED if hot else WHITE, True, center=True)
            if hot:
                text(s, "FREN!", (W // 2 + 60, 47), 16, RED, True, center=True)
        text(s, money_text(), (W - 24, 18), 18, GOLD, right=True)
        cx, cy, rr = 130, H - 118, 92                          # hız göstergesi
        pygame.draw.circle(s, (18, 20, 30), (cx, cy), rr + 6)
        pygame.draw.circle(s, GOLD, (cx, cy), rr + 6, 3)
        for i in range(11):
            a = math.radians(135 + i * 27)
            p = [(cx + math.cos(a) * q, cy + math.sin(a) * q) for q in (rr - 12, rr)]
            pygame.draw.line(s, WHITE, *p, 3)
            if i % 2 == 0:
                text(s, kisa(self.top * i / 10), (cx + math.cos(a) * (rr - 30), cy + math.sin(a) * (rr - 27)), 13 if self.top < 10000 else 10, center=True)
        a = math.radians(135 + 270 * self.v / self.top)
        pygame.draw.line(s, RED, (cx, cy), (cx + math.cos(a) * (rr - 20), cy + math.sin(a) * (rr - 20)), 5)
        pygame.draw.circle(s, WHITE, (cx, cy), 8)
        l = nokta(self.v)
        size = 28
        while size > 10 and font(size, True).size(l)[0] > 104:
            size -= 1
        text(s, l, (cx, cy + 40), size, WHITE, True, center=True)
        text(s, "km/sa", (cx, cy + 64), 13, GREY, center=True)
        b = pygame.Rect(250, H - 150, 26, 124)                 # gaz / fren kolu
        pygame.draw.rect(s, (40, 44, 60), b, border_radius=10)
        y = b.centery - self.lever * 44
        pygame.draw.rect(s, GREEN if self.lever > 0 else RED if self.lever < 0 else GREY, (b.x - 8, y - 10, 42, 20), border_radius=8)
        phone_peek(s)


KEYS = keys
TOUCHY = True
ROADTIP = 'GAZ ile sür, çubukla şerit değiştir. OTO: araba kendisi gider.'
CABTIP = 'Durakta kırmızı çizgide dur! Bırakmak için BİTİR.'
TICKX = lambda: W // 2 - 125


# ------------------------------------------------------------------ ülkeler, şehir seçimi, oBilet
def is_tr(c=None):
    return (c or G.city) in SEHIR


def is_snow(c):
    return KAR[0] or c in KARLI


def is_coast(c):
    return c in KIYI


def country(c=None):
    """Aynı ülkedeki bütün şehirler."""
    return TURKIYE if is_tr(c) else VELANYA


def set_names():
    """Sokaktaki insanların adları ülkeye göre değişir."""
    NAMES[:] = ISIMLER if is_tr() else NAMES_VE


def say():
    """Rastgele söz: Velanya'da (Velani, Türkçe), Türkiye'de yalnız Türkçe."""
    return (random.choice(SOZLER),) if is_tr() else random.choice(TALK)


def hello(s):
    return s.replace("Salo", "Merhaba") if is_tr() else s


class CityGrid:
    """Bir ülkenin bütün şehirleri tek ekranda."""
    REG = {"Marmara": (70, 110, 180), "Ege": (60, 140, 150), "Akdeniz": (200, 120, 60), "İç Anadolu": (160, 130, 60),
           "Karadeniz": (60, 130, 80), "Doğu Anadolu": (120, 90, 150), "Güneydoğu Anadolu": (170, 80, 80)}

    def __init__(self, title, done, back=None, both=False, tr=None, skip=None, ilce=None, uygun=None):
        self.ilce, self.uygun = (not both or bool(uygun)) if ilce is None else ilce, uygun
        self.title, self.done, self.back, self.both, self.skip = title, done, back, both, skip
        self.tr = is_tr() if tr is None else tr
        self.hot = None
        self.can = {c for c in TURKIYE + VELANYA if self.opens(c)} if uygun else ()

    def opens(self, c):
        return any(self.uygun(q) for q in [c] + [k for _, k in ILCE.get(c, ())])

    def cells(self):
        l = TURKIYE if self.tr else VELANYA
        nx = 9 if self.tr else 3
        ny = -(-len(l) // nx)
        w, h = (W - 40) / nx, min(130, (H - 124) / ny)
        for i, c in enumerate(l):
            yield c, pygame.Rect(int(20 + i % nx * w) + 2, int(110 + i // nx * h) + 2, int(w) - 5, int(h) - 5)

    def tabs(self):
        return [(True, "Türkiye (81)", pygame.Rect(W // 2 - 250, 62, 240, 40)), (False, "Velanya (5)", pygame.Rect(W // 2 + 10, 62, 240, 40))] if self.both else []

    def update(self, dt):
        pass

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            set_ui(None)
            if self.back:
                self.back()
        elif e.type == pygame.MOUSEMOTION:
            self.hot = next((c for c, r in self.cells() if r.collidepoint(e.pos)), None)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for tr, _, r in self.tabs():
                if r.collidepoint(e.pos):
                    self.tr = tr
                    return play("ok")
            for c, r in self.cells():
                if r.collidepoint(e.pos):
                    if self.uygun and not self.opens(c):
                        return toast("Oraya gemi yok: liman ya da su yolu yok.", RED)
                    if self.ilce and c in ILCE and not isinstance(self, IlceGrid):
                        play("ok")
                        return set_ui(IlceGrid(c, self))
                    if c == self.skip:
                        return toast("Zaten buradasın.", RED)
                    play("ok")
                    set_ui(None)
                    return self.done(c)

    def draw(self, s):
        panel(s, (8, 8, W - 16, H - 16), alpha=248, border=GOLD)
        text(s, self.title, (W // 2, 36), 24, GOLD, True, center=True)
        for tr, n, r in self.tabs():
            pygame.draw.rect(s, (74, 88, 135) if tr == self.tr else (40, 46, 70), r, border_radius=10)
            text(s, n, r.center, 18, WHITE, True, center=True)
        if not self.both:
            text(s, ("Türkiye: 81 il, 973 ilçe. Şehre dokun, ilçeler açılır." if self.ilce else "Türkiye: 81 il") if self.tr else "Velanya", (W // 2, 80), 16, GREY, center=True)
        for c, r in self.cells():
            q = CITIES[c]
            col = self.REG.get(q["anlam"].replace(" Bölgesi", ""), (70, 90, 150))
            if (c == self.skip and not (self.ilce and self.tr)) or (self.uygun and c not in self.can):
                col = (50, 52, 60)
            pygame.draw.rect(s, tuple(min(255, v + 45) for v in col) if c == self.hot else col, r, border_radius=8)
            size = 15 if self.tr else 24
            while size > 9 and font(size, True).size(c)[0] > r.w - 6:
                size -= 1
            text(s, c, (r.centerx, r.centery - (7 if self.tr else 12)), size, WHITE, True, center=True)
            text(s, "%02d" % q["plaka"] if self.tr else q["anlam"], (r.centerx, r.centery + (12 if self.tr else 18)), 12 if self.tr else 15, (225, 228, 238), center=True)


def ticket_kind(t):
    return t.get("tur") if t.get("tur") in ("ucak", "gemi") else "tren"


def new_ticket(tur, to, sure, hiz, hizli=False, gelis=None, kalkis=None):
    t = dict(tur=tur, to=to, sure=sure, hiz=hiz, hizli=hizli, koltuk="%d%s" % (random.randint(1, 18), random.choice("ABCD")), **{"from": G.city})
    if kalkis:
        t.update(gelis=gelis, kalkis=kalkis)
    G.ticket = t
    play("bilet")


def app_obilet():
    """Telefondan gerçek saatli tren ve uçak bileti."""
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Yolculuk bitince bilet alabilirsin.", RED)
    if G.ticket:
        t = G.ticket

        def cancel():
            G.ticket = None
            toast("Bilet iptal edildi.")
            app_obilet()
        info = "%s bileti\n%s > %s\nSüre: %s\nHız: %s km/sa\nKoltuk: %s" % ("Uçak" if ticket_kind(t) == "ucak" else "Gemi" if ticket_kind(t) == "gemi" else "Hızlı tren" if t["hizli"] else "Tren",
                                                                      t["from"], t["to"], dur(t["sure"], True), nokta(t.get("hiz", 140)), t["koltuk"])
        if t.get("kalkis"):
            info += "\n\nGeliş: %s\nKalkış: %s\nKalkışa: %s\n\nKaçırırsan bilet silinir." % (saat(t["gelis"]), saat(t["kalkis"]), countdown(t["kalkis"] - time.time()))
        return phone_menu("oBilet: Biletim", [("Bileti iptal et", cancel)], info)
    phone_menu("oBilet", [("Tren bileti", lambda: obilet_city("tren"), ">"), ("Uçak bileti", lambda: obilet_city("ucak"), ">")] + ([("Gemi bileti", lambda: obilet_city("gemi"), ">")] if G.city in KIYI else []),
               "%s çıkışlı seferler.\nSaatler gerçek saat. Kaçırırsan bilet silinir!" % G.city)


def obilet_city(tur):
    set_ui(CityGrid("oBilet: nereye " + ("uçuyoruz?" if tur == "ucak" else "gidiyoruz?"), lambda c: obilet_times(tur, c), app_obilet, tur != "tren", skip=G.city, uygun=port_ok if tur == "gemi" else None))


def obilet_times(tur, c):
    def choose(q):
        def buy(sure, hiz):
            if time.time() > q[1] - 5:
                return toast("Bu sefer kalktı, başka saat seç.", RED)
            if pay(400 if tur == "ucak" else 120 if tur == "gemi" else 200 if q[2] else 80):
                new_ticket(tur, c, sure, hiz, tur == "tren" and q[2], q[0], q[1])
                toast("Bilet alındı! Kalkış %s, %s git." % (saat(q[1]), "havalimanına" if tur == "ucak" else "limana" if tur == "gemi" else "istasyona"), GREEN)
        set_ui(TimePicker("Süreyi ve hızı yaz", buy, lambda: obilet_times(tur, c), 850 if tur == "ucak" else 40 if tur == "gemi" else 320 if q[2] else 140))
    phone_menu("%s > %s" % (G.city, c), [("Geliş %s   Kalkış %s" % (saat(q[0]), saat(q[1])), (lambda q=q: choose(q)), "Uçak" if tur == "ucak" else "Gemi" if tur == "gemi" else "Hızlı" if q[2] else "Normal")
                                         for q in seferler(tur, G.city, c)],
               "Şu an saat %s. Kapı geliş saatinde açılır, kalkışta kapanır." % saat(time.time()), back=lambda: (app_obilet(), ui)[1])


def check_ticket():
    """Saatli bilet: vakti gelince haber ver, kaçırınca sil."""
    t = G.ticket
    if not t or not t.get("kalkis"):
        return
    now = time.time()
    n = {"ucak": "Uçağın", "gemi": "Gemin"}.get(ticket_kind(t), "Trenin")
    if now >= t["kalkis"]:
        G.ticket = None
        if hasattr(scene, "leaving"):
            scene.leaving = (now, t)
        play("hata")
        toast("%s %s'de kalktı, kaçırdın! Bilet silindi." % (n, saat(t["kalkis"])), RED)
    elif now >= t["gelis"] and not t.get("haber"):
        t["haber"] = 1
        play("tren")
        toast("%s geldi, kapısı açık! Kalkış %s." % (n, saat(t["kalkis"])), GOLD)


def ticket_board(t):
    """İstasyon ve havalimanı tabelası."""
    now = time.time()
    if now < t["gelis"]:
        return "%s   Geliş %s   Kalkış %s   (%s)" % (t["to"], saat(t["gelis"]), saat(t["kalkis"]), countdown(t["gelis"] - now)[-5:])
    return "%s   KAPI AÇIK   Kalkış %s   (%s)" % (t["to"], saat(t["kalkis"]), countdown(t["kalkis"] - now)[-5:])


# ------------------------------------------------------------------ havalimanı
class Airport:
    """Apron: yolcu uçağı hangardan çıkıp yanaşır; araban garajında gelir; savaş uçağı doğudaki hangarda."""
    a = None
    DESK, BOARD, CAR = (1310, 4), (1001, -116), (720, -70)

    @staticmethod
    def assets():
        if Airport.a is None:
            loading("Havalimanı hazırlanıyor...")
            at = E3.Atlas(text)
            mesh, signs = U3.airport_mesh(at)
            Airport.a = dict(mesh=mesh, signs=signs, tex=E3.texture(at.s), plane=U3.airliner_mesh(), jet=U3.jet_mesh(), gear=U3.gear_mesh(),
                             flame=U3.flame_mesh(), stairs=U3.stairs_mesh(), ramp=U3.ramp_mesh(), clouds=U3.cloud_mesh(), cockpit=U3.cockpit_mesh(), air={})
            R.bound = None
        return Airport.a

    @staticmethod
    def ground(snow):
        a = Airport.assets()["air"]
        if snow not in a:
            loading("Hava haritası hazırlanıyor...")
            for m in a.values():
                m.free()
            a.clear()
            a[snow] = U3.aerial_mesh(snow)
            R.bound = None
        return a[snow]

    def __init__(self, arrived="", car=False):
        self.assets()
        set_names()
        self.t = 0.
        self.x, self.y = (1001, -110) if arrived == "ucak" else (U3.JOUT - 40, U3.JZ + 60) if arrived == "jet" else (950, 26)
        self.ang, self.walk, self.v, self.amp = -math.pi / 2, 0., 0., 0.
        CAM.yaw, CAM.pitch = (math.pi * .82 if arrived == "ucak" else math.pi / 2 if arrived else -math.pi / 2), .16
        self.stay = arrived == "ucak"
        self.px = float(U3.STAND if self.stay else U3.HX)
        self.jx = float(U3.JOUT if arrived == "jet" else U3.JHOME)
        self.launch = None
        self.leaving = None
        self.car = -1.5 if car else None                     # garajdan çıkış süresi
        self.people = []
        for _ in range(18):
            k = new_look()
            self.people.append(dict(x=random.uniform(230, 1660), y=random.uniform(-90, 40), pal=make_pal(k), kind=random.randrange(5), ang=0., walk=0., amp=0.,
                                    tx=random.uniform(230, 1660), ty=random.uniform(-90, 40), wait=random.uniform(0, 8), name=random.choice(NAMES), say=None, size=random.uniform(.93, 1.06)))
        if arrived:
            geldin()
            if car:
                toast("Araban uçağın garajından çıkıyor, bin ve şehre git.", GREEN)
        else:
            toast("Bilet: sağdaki gişe ya da telefonda oBilet. Savaş uçağı sağdaki hangarda.", GOLD)

    def mine(self):
        return G.ticket if G.ticket and ticket_kind(G.ticket) == "ucak" else None

    def ready(self):
        t = self.mine()
        return bool(t) and abs(self.px - U3.STAND) < 2 and (not t.get("gelis") or time.time() >= t["gelis"])

    def blocked(self, x, y):
        if DUVAR[0]:
            return False
        if abs(self.px - U3.STAND) < 300 and self.px - 262 < x < self.px + 262 and U3.PZ - 32 < y < U3.PZ + 34:
            return True
        if 1232 < x < 1388 and y > 4:
            return True
        if abs(x - self.jx) < 100 and abs(y - U3.JZ) < 20:
            return True
        return any(a - 5 < x < b + 5 and c - 5 < y < d + 5 for a, b, c, d in ((1800, 2120, -186, -174), (-800, -150, 54, 66), (1800, 2120, -426, -414)))

    def near(self):
        me = (self.x, self.y)
        if self.launch:
            return None
        if self.car is not None and self.car > 3 and dist(me, self.CAR) < 80:
            return "Arabana bin, şehre çık", lambda: self.leave(True)
        if self.ready() and dist(me, self.BOARD) < 62:
            return "Uçağa bin (kapı açık)", self.board
        if dist(me, self.DESK) < 75:
            return "Bilet al ya da kaptan ol", self.counter
        if dist(me, (self.jx, U3.JZ)) < 130:
            return "Savaş uçağına bin", self.fighter
        if self.y > 30 and abs(self.x - 950) < 60:
            return "Şehre çık", self.leave
        p = min(self.people, key=lambda q: dist(me, (q["x"], q["y"])))
        if dist(me, (p["x"], p["y"])) < 32:
            def talk():
                p["say"] = [" / ".join(say()), 4]
                p["wait"] = 4
            return p["name"] + " ile konuş", talk
        return None

    def leave(self, drive=False):
        global scene
        if self.car is not None:
            G.car.update(x=None, y=None, city=G.city, hava=1)
        scene = City()
        b = scene.find("havaalani")
        if drive and scene.mycar:
            scene.drive = scene.mycar
            scene.teleport(b["door"], b)
        else:
            scene.x, scene.y = b["door"][0], b["door"][1] + 14

    def counter(self):
        set_ui(Menu("Havalimanı", [("Uçak bileti al", self.sell), ("Kaptan pilot ol", be_pilot, "+900"), ("Vazgeç", None)], "Yolcu mu, kaptan mı?", who="ucak"))

    def sell(self):
        if G.ticket:
            return toast("Zaten biletin var. Telefonda oBilet'ten bak.", GOLD)

        def city(c):
            def buy(sure, hiz):
                if pay(400):
                    new_ticket("ucak", c, sure, hiz)
                    toast("Uçak hangardan çıkıyor. Yanaşınca merdivenden bin.", GOLD)
            set_ui(TimePicker("%s uçuşu: süreyi ve hızı yaz" % c, buy, self.sell, 850))
        set_ui(CityGrid("Normal uçak: nereye uçuyoruz?", city, None, True, skip=G.city))

    def board(self):
        global scene
        t = G.ticket
        G.ticket = None
        t["araba"] = G.car["city"] == G.city
        play("bilet")
        scene = Flight(t)
        if t["araba"]:
            toast("Araban da uçağın garajına yüklendi.", GREEN)
        save_game(True)

    def fighter(self):
        def city(c):
            set_ui(TimePicker("Savaş uçağı en çok kaç km/sa uçsun?", lambda _, v: self.go(c, v), None, 1800, True))
        set_ui(CityGrid("Savaş uçağı: hedef neresi?", city, None, True, skip=G.city))

    def go(self, c, v):
        self.launch = [0., c, v]
        play("tren")

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_e:
            n = self.near()
            if n:
                n[1]()

    def update(self, dt):
        global scene
        self.t += dt
        CAM.keys(dt)
        t = self.mine()
        if self.launch:                                      # savaş uçağı hangardan çıkar
            self.launch[0] += dt
            self.jx += clamp(U3.JOUT - self.jx, -170 * dt, 170 * dt)
            if self.launch[0] > 1 and abs(self.jx - U3.JOUT) < 2:
                scene = Jet(*self.launch[1:])
            return
        if self.leaving:                                     # kaçırılan uçak uzaklaşır
            self.px += 40 * dt + (self.px - U3.STAND) * .8 * dt
            self.stay = False
            if self.px > 5000:
                self.leaving, self.px = None, float(U3.HX)
        else:
            out = self.stay or (t and (not t.get("gelis") or time.time() > t["gelis"] - 9))
            self.px += clamp((U3.STAND if out else U3.HX) - self.px, -170 * dt, 170 * dt)
        if self.car is not None:
            self.car += dt
        a = CAM.move()
        k = KEYS()
        top = min(HIZ[0], 3) * (RUN if k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT] else WALK * 1.25) * 1.25 if a is not None else 0
        self.v += (top - self.v) * min(1, dt * 9)
        if a is not None:
            self.ang = turn(self.ang, a, dt * 11)
        elif self.v < 1:
            self.v = 0
        x, y = self.x + math.cos(self.ang) * self.v * dt, self.y + math.sin(self.ang) * self.v * dt
        stuck = self.blocked(self.x, self.y)
        if stuck or not self.blocked(x, self.y):
            self.x = clamp(x, -700, 2300)
        if stuck or not self.blocked(self.x, y):
            self.y = clamp(y, -530, 48)
        self.amp = clamp(self.v / RUN, 0, 1) ** .7
        self.walk += dt * self.v * (.30 if self.v < 60 else .20)
        for p in self.people:
            if p["say"]:
                p["say"][1] -= dt
                if p["say"][1] <= 0:
                    p["say"] = None
            if p["wait"] > 0:
                p["wait"] -= dt
                p["amp"] = max(0., p["amp"] - dt * 4)
                continue
            if dist((p["x"], p["y"]), (p["tx"], p["ty"])) < 5:
                p["wait"], p["tx"], p["ty"] = random.uniform(1, 9), random.uniform(230, 1660), random.uniform(-90, 40)
                continue
            a = math.atan2(p["ty"] - p["y"], p["tx"] - p["x"])
            p["ang"] = turn(p["ang"], a, dt * 7)
            p["x"] += math.cos(a) * 21 * dt
            p["y"] += math.sin(a) * 21 * dt
            p["amp"] = min(.6, p["amp"] + dt * 4)
            p["walk"] += dt * 6.3

    def draw3d(self):
        a = self.a
        env = E3.Env(sky_time(), is_snow(G.city))
        env.lamp = (0., 0., 0.)
        env.amb = tuple(v + .20 * env.night for v in env.amb)    # apron projektörleri

        def ok(x, h, z):
            return 3 < h and z < 57 and not (self.blocked(x, z) and h < 80)
        if self.launch:
            cam, look = (U3.JOUT - 300, 60, U3.JZ + 210), (self.jx, 20, U3.JZ)
        else:
            cam, look = CAM.place(self.x, 22.5, self.y, 50, ok)
        R.begin(cam, look, 62, env, (2600, 9500), pygame.time.get_ticks() / 1000)
        R.draw_sky()
        R.mesh(a["mesh"])
        R.textured(a["signs"], a["tex"])
        R.mesh(a["plane"], self.px, 0, U3.PZ, 0, (.96, .97, .99))
        at = abs(self.px - U3.STAND) < 2
        if at:
            R.mesh(a["stairs"], 1001, 0, -131)
            R.mesh(a["ramp"], 720, 0, U3.PZ + 27.6)
        R.mesh(a["jet"], self.jx, 24, U3.JZ, math.pi)
        R.mesh(a["gear"], self.jx, 24, U3.JZ, math.pi)
        if self.launch:
            R.mesh(a["flame"], self.jx, 24, U3.JZ, math.pi)
        sh = [(p["x"], .4, p["y"], 8, 8, 0) for p in self.people] + [(self.px, .4, U3.PZ, 290, 60, 0), (self.px - 40, .4, U3.PZ, 70, 230, 0), (self.jx, .4, U3.JZ, 105, 40, 0)]
        if not self.launch:
            sh.append((self.x, .4, self.y, 9, 9, 0))
        if self.car is not None:                             # araba rampadan iner
            k = clamp(self.car / 3, 0, 1)
            z = -215 + 145 * k
            h = 25 * clamp((-128 - z) / 74, 0, 1)
            c = CARS[G.car["ad"]]
            if at or k >= 1:
                R.mesh6(R.car(c[4]), 720, h, z, math.pi / 2, -.32 if 0 < h < 25 else 0, 0, [v / 255 for v in c[3]])
        R.shadows(sh)
        mp_draw3d()
        for p in self.people:
            R.person(p["kind"], p["pal"], p["x"], 0, p["y"], p["ang"], p["walk"], p["amp"], s=p["size"])
        R.person(1, CONDPAL, 1310, 0, 40, -math.pi / 2)
        if at and self.mine():
            R.person(1, CONDPAL, 1001, 36, -206, math.pi / 2)
        if not (CAM.first or self.launch):
            R.person(0, MYPAL, self.x, 0, self.y, self.ang, self.walk, self.amp)

    def draw(self, s):
        t = self.mine()
        msg = ticket_board(t) if t and t.get("kalkis") else "%s > %s uçağı" % (G.city, t["to"]) if t else G.city + " Havalimanı"
        w = render(msg, 20, GOLD, True).get_width() + 40
        panel(s, (W // 2 - w // 2, 8, w, 42), (18, 20, 28), 235, 8)
        text(s, msg, (W // 2, 28), 20, GOLD, True, center=True)
        for p in self.people:
            if p["say"]:
                bubble(s, (p["x"], 31, p["y"]), p["say"][0])
        marks = [] if self.launch else [((self.jx, 62, U3.JZ), "Savaş uçağı"), ((950, 62, 58), "Şehre çıkış")]
        if self.ready():
            marks.append(((1001, 60, -140), "Uçağa bin"))
        elif not t and not self.launch:
            marks.append(((1310, 80, 10), "Bilet gişesi"))
        if self.car is not None and self.car > 3 and not self.launch:
            marks.append(((720, 40, -70), "Araban"))
        for p, n in marks:
            if dist((self.x, self.y), (p[0], p[2])) > 90:
                bubble(s, p, n)
        draw_stats(s, self.v * KMH)
        if G.ticket:
            draw_ticket(s, TICKX(), H - 150, G.ticket)
        n = self.near()
        if n and not ui:
            prompt(s, "[E] " + n[0])
        phone_peek(s)


# ------------------------------------------------------------------ savaş uçağı
class Jet:
    """Savaş uçağını sen kullanırsın: kalk, uç, hedefte otomatik iner."""

    def __init__(self, to, top):
        self.to, self.top = to, float(max(400, top))
        Airport.assets()
        self.air = Airport.ground(is_snow(to))
        self.x, self.z, self.h = -3300., 0., 24.
        self.yaw = self.pitch = self.roll = 0.
        self.v = self.clk = 0.
        self.D = max(70000., self.top / KMH * .6 * 55)
        self.km = km(G.city, to)
        self.fly, self.land = False, None
        self.look = [0., 0.]
        self.mx = self.my = 0.
        self.warn = 0.
        toast("Gaz ver, 300 km/sa olunca burnu kaldır!", GOLD)

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            if TOUCHY:
                self.look[0] += e.rel[0] * .004
                self.look[1] = clamp(self.look[1] + e.rel[1] * .003, -.6, .9)
            else:                                            # bilgisayar: fare = uçağın kolu
                self.mx = clamp(self.mx + e.rel[0] * .012, -1, 1)
                self.my = clamp(self.my - e.rel[1] * .012, -1, 1)

    def left(self):
        return math.hypot(self.D - self.x, self.z)

    def update(self, dt):
        global scene
        self.clk += dt
        self.warn -= dt
        if self.land is not None:                            # otomatik iniş
            self.land += dt
            self.v += (260 - self.v) * min(1, dt * 3)
            self.pitch += (-.12 - self.pitch) * dt * 2
            self.roll *= 1 - min(1, dt * 3)
            self.h = max(60, self.h - self.h * .5 * dt)
            self.x += min(self.v, 2000.) / KMH * .6 * dt
            if self.land > 3:
                G.city = self.to
                G.gps = G.task = G.ticket = None
                G.stars = G.dirty = 0
                G.time += 30
                scene = Airport("jet")
                save_game(True)
            return
        k = KEYS()
        gas = k[pygame.K_w] - k[pygame.K_s]
        turbo = k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT] or k[pygame.K_SPACE]
        tx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT]) + self.mx
        ty = k[pygame.K_UP] - k[pygame.K_DOWN] + self.my
        self.mx *= 1 - min(1, dt * 2.2)
        self.my *= 1 - min(1, dt * 2.2)
        if TOUCHY and TOUCH.stick:
            tx, ty = TOUCH.stick[0], -TOUCH.stick[1]
        self.look[0] *= 1 - min(1, dt * .8)
        self.look[1] *= 1 - min(1, dt * .8)
        tx, ty = clamp(tx, -1, 1), clamp(ty, -1, 1)
        lim = self.top * (1.35 if turbo else 1.)
        self.burn = gas > 0 or turbo
        if self.burn:
            self.v += self.top / (5 if turbo else 9) * dt if self.v < lim else 0
        elif gas < 0:
            self.v -= self.top / 6 * dt
        if self.v > lim:
            self.v -= self.top / 10 * dt
        self.v = clamp(self.v, 230 if self.fly else 0, self.top * 1.36)
        self.roll += (tx * (1.15 if self.fly else 0) - self.roll) * min(1, dt * 3)
        if self.fly:
            self.yaw += self.roll * .62 * dt
            self.pitch = clamp(self.pitch + ty * .95 * dt, -.9, .9)
            if abs(ty) < .08:
                self.pitch *= 1 - min(1, dt * .7)
        elif self.v > 300 and ty > .25:
            self.fly, self.pitch = True, .18
            play("tren")
            toast("Havalandın! Oku takip et, hedefte kendisi iner.", GREEN)
        u = self.v / KMH * .6 * dt
        self.x += math.cos(self.yaw) * math.cos(self.pitch) * u
        self.z += math.sin(self.yaw) * math.cos(self.pitch) * u
        if self.fly:
            self.h = max(24., self.h + math.sin(self.pitch) * u * .7)
            self.up = getattr(self, "up", False) or self.h > 170
            if self.up and self.h < 110 and self.left() > 9000:
                self.h, self.pitch = 110., max(self.pitch, .12)
                if self.warn <= 0:
                    self.warn = 3.
                    play("hata")
                    toast("Çok alçaksın, yüksel!", RED)
            self.h = min(self.h, 9000.)
        elif self.x > 5200 and self.v > 300:                 # çok hızlıysa kendisi havalanır
            self.x, self.fly, self.pitch = 5200., True, .3
            toast("Havalandın!", GREEN)
        elif self.x > 5200:                                  # pist bitti
            self.x, self.v = -3300., 0.
            toast("Pist bitti! Gazla, sonra çubuğu yukarı it.", RED)
        if self.fly and self.left() < max(6000., self.D * .03):
            self.land = 0.
            toast("%s göründü, iniş yapılıyor..." % self.to, GOLD)

    def draw3d(self):
        a = Airport.a
        env = E3.Env(sky_time())
        env.lamp = (0., 0., 0.)
        first = CAM.first
        y, p = self.yaw + self.look[0], self.pitch * (1. if first else .45) - self.look[1]
        c, n, cp, sp = math.cos(y), math.sin(y), math.cos(p), math.sin(p)
        if first:
            cam, look, roll = (30 * c, self.h + 13, 30 * n), (30 * c + 100 * c * cp, self.h + 13 + 100 * sp, 30 * n + 100 * n * cp), self.roll
        else:
            d = 250 + self.v * .03
            cam = (-d * c * cp, max(8., self.h + 58 - d * sp), -d * n * cp)
            look, roll = (200 * c * cp, self.h + 20 + 200 * sp, 200 * n * cp), self.roll * .3
        if self.v > self.top * 1.05:
            cam = (cam[0], cam[1] + math.sin(self.clk * 50) * .8, cam[2])
        R.begin(cam, look, 64 + min(14, self.v / self.top * 10), env, (3500, 13000), self.clk, roll)
        R.draw_sky()
        A = U3.AIR
        base = -14. if self.h < 1500 else 0.
        for i in range(-1, 2):
            for j in range(-1, 2):
                ox, oz = i * A - self.x % A, j * A - self.z % A
                if (ox + A / 2) * c + (oz + A / 2) * n > -A * .75:
                    R.mesh(self.air, ox, base, oz)
                    if self.h > 300:
                        R.mesh(a["clouds"], ox, 2600, oz)
        for px in (0., self.D):
            if abs(px - self.x) < 14000 and abs(self.z) < 12000:
                R.mesh(a["mesh"], px - self.x, 0, 700 - self.z)
        if first:
            R.mesh6(a["cockpit"], cam[0], cam[1], cam[2], self.yaw, self.pitch, self.roll)
        else:
            R.mesh6(a["jet"], 0, self.h, 0, self.yaw, self.pitch, self.roll)
            if not self.fly or self.land is not None:
                R.mesh6(a["gear"], 0, self.h, 0, self.yaw, self.pitch, self.roll)
            if getattr(self, "burn", False) or self.v > self.top:
                R.mesh6(a["flame"], 0, self.h, 0, self.yaw, self.pitch, self.roll)

    def draw(self, s):
        panel(s, (0, 0, W, 60), (18, 20, 30), 225, 0)
        text(s, "%s  >  %s" % (G.city, self.to), (24, 5), 20, GOLD, True)
        text(s, "Savaş uçağı" + ("" if TOUCHY else "   W/S gaz-fren, fare/oklar yön, SHIFT turbo, V kokpit"), (24, 33), 14, GREY)
        text(s, "%d km kaldı" % (self.km * clamp(self.left() / (self.D + 3300), 0, 9)), (W - 24, 16), 22, WHITE, True, right=True)
        a = math.atan2(-self.z, self.D - self.x) - self.yaw - math.pi / 2
        x, y = W // 2 + 60, 30
        pygame.draw.polygon(s, GOLD, [(x + math.cos(a + o) * l, y + math.sin(a + o) * l) for o, l in ((0, 24), (2.5, 18), (math.pi, 7), (-2.5, 18))])
        for i, (n, v) in enumerate((("HIZ", (nokta(self.v) if self.v < 1e6 else kisa(self.v)) + " km/sa"), ("YÜKSEKLİK", "%d m" % ((self.h - 24) * 1.2)))):
            panel(s, (W // 2 - 215 + i * 220, 66, 210, 58), alpha=200)
            text(s, n, (W // 2 - 110 + i * 220, 78), 13, GREY, center=True)
            text(s, v, (W // 2 - 110 + i * 220, 102), 26, WHITE, True, center=True)
        msg = "İniş yapılıyor..." if self.land is not None else "" if self.fly else "Gaz ver!" if self.v < 300 else "Burnu kaldır!" + ("" if TOUCHY else " (yukarı ok / fare)")
        if msg:
            text(s, msg, (W // 2, 160), 30, GOLD, True, center=True)
        cx, cy = W // 2, H // 2 - 20                         # nişangâh değil, uçuş yönü işareti
        pygame.draw.line(s, (140, 255, 170), (cx - 46, cy), (cx - 16, cy), 2)
        pygame.draw.line(s, (140, 255, 170), (cx + 16, cy), (cx + 46, cy), 2)
        if self.land is not None:
            panel(s, (0, 0, W, H), (10, 12, 24), int(255 * clamp((self.land - 1.6) / 1.4, 0, 1)), 0)
        phone_peek(s)


# ------------------------------------------------------------------ yolcu uçağının içi
class Flight(Train):
    LEN, WID = 600, 14
    cabin = None

    def near(self):
        if not self.sit and self.x > self.LEN - 62:
            return "Kaptanla konuş", self.captain
        return super().near()

    def captain(self):
        set_ui(Menu("Kaptan pilot", [("Teşekkürler kaptan", None)], "Uçağımıza hoş geldin! Yükseklik %d metre, hız %s km/sa. %s şehrine %s kaldı. Yardımcı pilotum şimdi kumandada.\nSen de kaptan olmak istersen havalimanındaki gişeye söyle." % (self.alt() * 2.4, nokta(self.v), self.t["to"], dur(max(1, self.left), True)), who="kaptan"))

    def __init__(self, t):
        self.t = t
        self.clock_setup()
        self.x, self.z, self.ang, self.walk, self.amp, self.v2 = 55., 0., 0., 0., 0., 0.
        self.sit = None
        self.d = self.v = self.clk = 0.
        self.seats = [(80 + i * 30, z) for i in range(15) for z in (-21.6, -15, -8.4, 8.4, 15, 21.6)]
        self.pas = {q: self.someone() for q in self.seats if random.random() < .5}
        CAM.yaw, CAM.pitch = 0., .1
        Airport.assets()
        if Flight.cabin is None:
            loading("Uçak hazırlanıyor...")
            Flight.cabin = U3.cabin_mesh()
            R.bound = None
        self.out = Airport.ground(is_snow(t["to"]))
        toast("Uçağa hoş geldin! Yerine otur, camdan bak.", GOLD)

    @staticmethod
    def facing(q):
        return 0.

    def at_cafe(self):
        return self.x < 46

    def label(self):
        return "Uçak, yükseklik %d m" % (self.alt() * 2.4)

    def alt(self):
        """Kalkış ve iniş eğrisi."""
        if self.waiting():
            return 0.
        r = min(20., self.total * .3)
        f = lambda q: q * q * (3 - 2 * q)
        return 4300 * min(f(clamp((self.total - self.left - r * .25) / r, 0, 1)), f(clamp((self.left - r * .2) / r, 0, 1)))

    def arrive(self):
        car = bool(self.t.get("araba"))
        if car:
            G.car.update(city=G.city, x=None, y=None, hava=1)
        go_airport("ucak", car)

    def draw3d(self):
        a = Airport.a
        out, inn = E3.Env(sky_time(), is_snow(self.t["to"])), E3.Env(sky_time(), indoor=True)
        out.lamp = (0., 0., 0.)
        alt = self.alt()
        jig = .10 * math.sin(self.clk * 19) * min(self.v, 800) / 800
        if self.sit:
            x, z, h = self.sit[0] + 1.5, self.sit[1], 17.
        else:
            x, z, h = self.x, self.z, 22.5

        def ok(cx, ch, cz):
            return 34 < cx < self.LEN - 44 and abs(cz) < 15 and 4 < ch < 25.5 + (7 if abs(cz) < 7 else 0)
        first, CAM.first = CAM.first, CAM.first or bool(self.sit)
        cam, look = CAM.place(x, h + jig, z, 34, ok)
        CAM.first = first
        R.begin(cam, look, 66, out, (4000, 13500), self.clk)
        R.draw_sky()
        A = U3.AIR
        o = -(self.d % A)
        for i in range(-1, 2):
            for j in (-1, 0):
                R.mesh(self.out, o + i * A, -alt - 50, j * A)
                if alt > 200:
                    R.mesh(a["clouds"], o + i * A, 2500 - alt, j * A)
        if self.d < 9000 and alt < 2500:                     # kalkış ve varış pisti
            R.mesh(a["mesh"], -self.d - 600, -alt - 36, 700)
        elif self.left < 9:
            R.mesh(a["mesh"], self.v / KMH * self.left * .5 - 600, -alt - 36, 700)
        R.env(inn, (4000, 9000))
        if hayalet_dis():
            R.env(out, (4000, 13500))
            R.mesh(a["plane"], self.LEN / 2, -24, 0, 0, (.96, .97, .99))
            if not CAM.first:
                R.person(0, MYPAL, self.x, 0, self.z, self.ang, self.walk, self.amp)
            return
        R.mesh(Flight.cabin)
        for q, p in self.pas.items():
            if abs(q[0] - cam[0]) < 260:
                R.person(p["kind"], p["pal"], q[0] - 1.4, 0, q[1], 0., sit=1.)
        R.person(1, CONDPAL, self.LEN - 18, 0, 12, math.pi)
        R.person(3, KAPPAL, self.LEN - 20, 0, -11, math.pi)
        mp_draw3d()
        if not (self.sit or CAM.first):
            R.shadows([(self.x, .1, self.z, 7, 7, 0)])
            R.person(0, MYPAL, self.x, 0, self.z, self.ang, self.walk, self.amp)


def go_airport(kind="", car=False):
    global scene
    scene = Airport(kind, car)


# ------------------------------------------------------------------ ilçeler
def geldin():
    """Varınca çıkan yazı."""
    a, _, p = G.city.partition(", ")
    toast("%s ilçesine hoş geldin! (%s)" % (a, p) if p else "%s şehrine hoş geldin! (%s)" % (G.city, CITIES[G.city]["anlam"]), GOLD)


class IlceGrid(CityGrid):
    """Seçilen ilin merkezi ve ilçeleri."""

    def __init__(self, prov, up):
        self.prov, self.up = prov, up
        self.done, self.skip, self.hot, self.both, self.tr = up.done, up.skip, None, False, True
        self.ilce, self.uygun, self.can = False, None, ()
        self.l = [(prov, "Şehir merkezi")] + [(k, a) for a, k in ILCE[prov]]
        if up.uygun:
            self.l = [q for q in self.l if up.uygun(q[0])]

    def cells(self):
        l = self.l
        nx = 3 if len(l) < 10 else 4 if len(l) < 17 else 5 if len(l) < 26 else 6
        ny = -(-len(l) // nx)
        w, h = (W - 40) / nx, min(100, (H - 124) / ny)
        for i, (c, _) in enumerate(l):
            yield c, pygame.Rect(int(20 + i % nx * w) + 3, int(106 + i // nx * h) + 3, int(w) - 7, int(h) - 7)

    def tabs(self):
        return []

    def event(self, e):
        back = pygame.Rect(20, 20, 120, 44)
        if (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE) or (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and back.collidepoint(e.pos)):
            play("ok")
            return set_ui(self.up)
        super().event(e)

    def draw(self, s):
        panel(s, (8, 8, W - 16, H - 16), alpha=248, border=GOLD)
        pygame.draw.rect(s, (74, 88, 135), (20, 20, 120, 44), border_radius=10)
        text(s, "< Şehirler", (80, 42), 17, WHITE, True, center=True)
        text(s, self.prov + ": hangi ilçe?", (W // 2, 36), 26, GOLD, True, center=True)
        text(s, "%d yer var" % len(self.l), (W // 2, 76), 15, GREY, center=True)
        for (c, r), (_, n) in zip(self.cells(), self.l):
            here = c == self.skip
            col = (50, 52, 60) if here else (176, 120, 40) if c == self.prov else (52, 104, 134)
            pygame.draw.rect(s, tuple(min(255, v + 45) for v in col) if c == self.hot else col, r, border_radius=8)
            size = 20
            while size > 10 and font(size, True).size(n)[0] > r.w - 8:
                size -= 1
            two = r.h > 54
            text(s, n, (r.centerx, r.centery - (9 if two else 0)), size, WHITE, True, center=True)
            if two:
                text(s, "buradasın" if here else yol(km(G.city, c) * 1000), (r.centerx, r.centery + 15), 13, (225, 228, 238), center=True)


# ------------------------------------------------------------------ yeni telefonlar
TEL = {  # ad: fiyat, açıklama, görünüş
    "Vela 1": dict(fiyat=900, info="İlk telefonun, sade ve sağlam.", w=330, body=(12, 13, 20), edge=(90, 95, 115), bg=((28, 33, 54), (28, 33, 54)), fg=WHITE, sub=GREY,
                   row=(44, 51, 78), sel=(74, 88, 135), title=GOLD, icon="kare", n=3, r=30),
    "Eski telefon": dict(fiyat=350, info="Tuşlu dönemden yeşil ekran, siyah beyaz simge.", w=330, body=(74, 80, 92), edge=(130, 138, 150), bg=((164, 186, 122), (150, 172, 108)), fg=(28, 40, 22), sub=(62, 78, 48),
                         row=(150, 172, 110), sel=(104, 126, 72), title=(20, 32, 16), icon="tus", n=3, r=16),
    "Akıllı telefon": dict(fiyat=3200, info="Beyaz, ferah ekran ve yuvarlak simgeler.", w=330, body=(232, 234, 240), edge=(170, 176, 188), bg=((248, 249, 252), (226, 234, 246)), fg=(32, 36, 48), sub=(96, 104, 122),
                           row=(255, 255, 255), sel=(206, 222, 248), title=(30, 90, 190), icon="daire", n=3, r=34),
    "Luma X": dict(fiyat=9500, info="Çerçevesiz ekran, gün batımı duvar kâğıdı.", w=330, body=(6, 6, 10), edge=(214, 178, 110), bg=((96, 44, 150), (240, 128, 84)), fg=WHITE, sub=(244, 224, 232),
                   row=(110, 60, 128), sel=(236, 120, 110), title=(255, 232, 190), icon="cam", n=3, r=40),
    "Katla Z": dict(fiyat=16000, info="Katlanır, açınca tablet gibi geniş ekran.", w=520, body=(20, 28, 38), edge=(110, 160, 170), bg=((10, 44, 60), (16, 92, 104)), fg=WHITE, sub=(176, 214, 218),
                    row=(20, 70, 86), sel=(32, 128, 138), title=(150, 240, 224), icon="kare", n=5, r=24),
}


def tel():
    return TEL.get(getattr(G, "tel", ""), TEL["Vela 1"])


def tel_got(n):
    """Yeni telefon geldi: ekran hemen değişir."""
    if n not in G.teller:
        G.teller.append(n)
    G.tel = n
    toast("Yeni telefonun %s geldi! T ile aç." % n if not TOUCHY else "Yeni telefonun %s geldi! Aşağıdan aç." % n, GOLD)


def app_tel():
    """Telefon mağazası ve eldeki telefonlar."""
    def use(n):
        G.tel = n
        play("bilet")
        set_ui(Phone())

    def buy(n):
        def ok():
            if pay(TEL[n]["fiyat"]):
                G.cargo.append(dict(item=dict(ad=n, tur="telefon", cond=100, calinti=False), t=20))
                toast("%s sipariş edildi, 20 saniyeye gelir." % n, GREEN)
        phone_menu(n, [("Sipariş ver", ok, str(TEL[n]["fiyat"]))], TEL[n]["info"] + "\nGelince telefonunun ekranı değişir.", back=lambda: (app_tel(), ui)[1])
    way = {c["item"]["ad"] for c in G.cargo}
    phone_menu("Telefon", [(n, (lambda n=n: use(n)) if n in G.teller else app_tel if n in way else (lambda n=n: buy(n)),
                            "kullanılıyor" if n == G.tel else "geç" if n in G.teller else "yolda" if n in way else "sipariş") for n in TEL],
               "Elindeki telefona geç ya da yenisini sipariş et.")


def tel_icon(s, r, n, c, th):
    """Uygulama simgesi, telefona göre değişir."""
    l = {"2. El": "2.", "İşim": "İş", "oBilet": "oB", "Arabayla": "Yol", "Şehirden çık": "Çık", "Telefon": "Tel"}.get(n, n[0])
    k = th["icon"]
    size = 24 if len(l) > 2 else 28
    if k == "tus":
        pygame.draw.rect(s, th["fg"], r, 2)
        pygame.draw.rect(s, th["fg"], r.inflate(-10, -10), 1)
        return text(s, l, r.center, size - 4, th["fg"], True, center=True)
    if k == "daire":
        pygame.draw.circle(s, c, r.center, r.w // 2)
    elif k == "cam":
        pygame.draw.rect(s, tuple(int(v * .55 + 100) for v in c), r, border_radius=22)
        pygame.draw.rect(s, tuple(int(v * .75 + 60) for v in c), (r.x, r.centery, r.w, r.h // 2), border_bottom_left_radius=22, border_bottom_right_radius=22)
        pygame.draw.rect(s, (255, 240, 240), r, 1, border_radius=22)
    else:
        pygame.draw.rect(s, c, r, border_radius=16)
    text(s, l, r.center, size, WHITE, True, center=True)


# ------------------------------------------------------------------ şehir yolları ve taksi
EY = RD / 2 + (NY // 2) * P                                   # çıkış yolunun y'si (doğu kenarı)
EXIT = (WW + 620, EY + 24)


def stop_at(x, y):
    """En yakın sokaktaki nokta: (yatay mı, sokak no, konum)."""
    if x > WW - RD:
        return 0, NX, clamp(y, 20, WH - 20)
    i, j = clamp(round((x - RD / 2) / P), 0, NX), clamp(round((y - RD / 2) / P), 0, NY)
    if abs(x - RD / 2 - i * P) < abs(y - RD / 2 - j * P):
        return 0, i, clamp(y, 20, WH - 20)
    return 1, j, clamp(x, 20, WW - 20)


def node(i, j):
    return RD / 2 + i * P, RD / 2 + j * P


def route(a, b, out=False):
    """a'dan b'ye sokaklardan giden köşe noktaları (yol ortası). out: şehir çıkışına."""
    sa, sb = stop_at(*a), stop_at(*b)

    def xy(s):
        return (s[2], RD / 2 + s[1] * P) if s[0] else (RD / 2 + s[1] * P, s[2])

    def ends(s):
        k = clamp(int((s[2] - RD / 2) // P), 0, (NX if s[0] else NY) - 1)
        return [(k, s[1]), (k + 1, s[1])] if s[0] else [(s[1], k), (s[1], k + 1)]
    pa, pb = xy(sa), node(NX, NY // 2) if out else xy(sb)
    if not out and sa[:2] == sb[:2]:
        return [pa, pb]
    best = None
    for n in ends(sa):
        for q in [(NX, NY // 2)] if out else ends(sb):
            for mid in ((q[0], n[1]), (n[0], q[1])):
                l = [pa, node(*n), node(*mid), node(*q), pb]
                d = sum(abs(u[0] - v[0]) + abs(u[1] - v[1]) for u, v in zip(l, l[1:]))
                if best is None or d < best[0]:
                    best = d, l
    l = []
    for q in best[1] + ([(WW + 640, EY)] if out else []):
        if not l or dist(l[-1], q) > 3:
            if len(l) > 1 and ((l[-1][0] == l[-2][0] == q[0]) or (l[-1][1] == l[-2][1] == q[1])):
                l[-1] = q                                    # aynı doğrultu: ara noktayı at
            else:
                l.append(q)
    return l


def lanes(l):
    """Yol ortası köşeleri sağ şeritten giden noktalara çevirir."""
    out = []
    for k, (p, q) in enumerate(zip(l, l[1:])):
        d = dist(p, q) or 1
        a, b = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        s, e = (45 if k and d > 95 else 0), (45 if k < len(l) - 2 and d > 95 else 0)
        out += [(p[0] + a * s - b * 24, p[1] + b * s + a * 24), (q[0] - a * e - b * 24, q[1] - b * e + a * 24)]
    return out


class Taxi(Car):
    """Çağırınca gelir, bekler, seni sokaklardan götürür."""
    COL = (246, 196, 40)

    def __init__(self, city, to=None, out=None):
        super().__init__(0, 0, 0., self.COL, model="sedan")
        self.kind = "taksi"
        self.to, self.out = to, out                          # (ad, konum) ya da (şehir, hız)
        self.state, self.wait, self.busy = "gel", 0., 0.
        me = (city.x, city.y)
        far = [node(i, j) for i in range(NX + 1) for j in range(NY + 1)]
        p = min(far, key=lambda q: abs(dist(q, me) - 1000) + random.uniform(0, 160))
        self.go(lanes(route(p, me)))
        self.x, self.y = self.pts.pop(0)

    def go(self, pts):
        self.pts = list(pts)
        if len(self.pts) > 1:
            self.ang = math.atan2(self.pts[1][1] - self.pts[0][1], self.pts[1][0] - self.pts[0][0])

    def left(self):
        l = [(self.x, self.y)] + self.pts
        return sum(dist(a, b) for a, b in zip(l, l[1:]))

    def ride(self, city):
        """Yolcu bindi."""
        self.state = "git"
        self.go(lanes(route((self.x, self.y), self.to[1] if self.to else EXIT, bool(self.out))))
        self.pts = self.pts[1:]
        if self.pts and dist((self.x, self.y), self.pts[0]) > 5:
            self.ang = math.atan2(self.pts[0][1] - self.y, self.pts[0][0] - self.x)

    def update(self, dt, city):
        if self.state == "bekle" or not self.pts:
            self.v = 0.
            return
        c, n = math.cos(self.ang), math.sin(self.ang)
        block = False
        for o in city.obstacles(self):
            dx, dy = o[0] - self.x, o[1] - self.y
            f = dx * c + dy * n
            if 0 < f < 78 and abs(-dx * n + dy * c) < 21 and (city.ride is not self or dist(o, (self.x, self.y)) > 12):
                block = True
                break
        self.busy = self.busy + dt if block else max(0., self.busy - dt * 2)
        if self.busy > 2.5:                                  # uzun süre önü kapalıysa yanından geçer
            block = False
        left = self.left()
        top = 330. if self.state == "git" else 380.
        want = 0. if block else min(top, 40 + left * 1.6)
        self.v += clamp(want - self.v, -520 * dt, 210 * dt)
        t = self.pts[0]
        d = dist((self.x, self.y), t)
        if d < 7:
            self.pts.pop(0)
            if not self.pts:
                self.v = 0.
                city.taxi_there()
            return
        a = math.atan2(t[1] - self.y, t[0] - self.x)
        self.ang += clamp((a - self.ang + math.pi) % (2 * math.pi) - math.pi, -4.2 * dt, 4.2 * dt)
        turn_k = 1 - min(.7, abs((a - self.ang + math.pi) % (2 * math.pi) - math.pi))
        m = min(d, self.v * turn_k * dt)
        self.x += math.cos(a) * m
        self.y += math.sin(a) * m


def city_call(self, to=None, out=None):
    """Taksi çağır: to=(ad, konum) şehir içi, out=(şehir, hız) şehir dışı."""
    if self.drive:
        return toast("Önce arabadan in.", RED)
    if G.stars:
        return toast("Taksici polisten korktu, gelmedi!", RED)
    if self.ride:
        self.ride.to, self.ride.out = to, out
        self.ride.ride(self)
        return toast("Taksi yeni adrese gidiyor: " + (to[0] if to else out[0]), GREEN)
    self.cab = Taxi(self, to, out)
    G.gps = None
    play("ok")
    toast("Taksi yola çıktı, seni burada alacak.", GOLD)


def city_taxi_there(self):
    """Taksi gideceği yere vardı."""
    global scene
    c = self.cab
    if c.state == "gel":
        c.state = "bekle"
        play("korna")
        return toast("Taksi geldi, yanına git ve bin.", GOLD)
    if c.out:
        out = c.out
        self.store_car()
        self.cab = self.ride = None
        scene = Road(out[0], out[1], True)
        return
    if self.ride:
        self.get_off(True)
        p = c.to[1]
        if c.to[2] and dist(p, (self.x, self.y)) < 330:       # kapının önüne iner
            self.x, self.y = p[0], p[1] + 14
        toast("Geldik: %s. İyi günler!" % c.to[0], GREEN)


def city_get_off(self, done=False):
    c = self.ride
    self.ride = None
    for a in (math.pi / 2, -math.pi / 2, math.pi, 0):
        x, y = c.x + math.cos(c.ang + a) * 60, c.y + math.sin(c.ang + a) * 60
        if self.free(x, y):
            self.x, self.y = x, y
            break
    self.v = 0.
    c.state, c.pts, c.v = "bitti", [], 0.
    if not done:
        toast("Taksiden indin.")


def city_taxi_near(self):
    c = self.cab
    if self.ride:
        return "Taksiden in", self.get_off
    if c and c.state == "bekle" and dist((c.x, c.y), (self.x, self.y)) < 120:
        def on():
            if pay(45):
                self.ride = c
                self.v = self.amp = 0.
                CAM.yaw, CAM.pitch = c.ang, .24
                c.ride(self)
                toast("Taksici: Salo! %s, gidiyoruz." % (c.to[0] if c.to else c.out[0]), GOLD)
        return "Taksiye bin", on
    return None


def city_taxi_tick(self, dt):
    c = self.cab
    if not c:
        return
    c.update(dt, self)
    if c is not self.cab:
        return
    if self.ride:
        self.x, self.y = c.x, c.y
        CAM.idle += dt
        if CAM.idle > 1.2:
            CAM.yaw = turn(CAM.yaw, c.ang, dt * 2.6)
    elif c.state == "bekle":
        c.wait += dt
        if c.wait > 120:
            self.cab = None
            toast("Taksi çok bekledi, gitti.", RED)
    elif c.state == "bitti":
        c.wait += dt
        if c.wait > 12 and dist((c.x, c.y), (self.x, self.y)) > 500 or c.wait > 60:
            self.cab = None


City.call, City.taxi_there, City.get_off, City.taxi_near, City.taxi_tick = city_call, city_taxi_there, city_get_off, city_taxi_near, city_taxi_tick


def app_taxi():
    """Taksi uygulaması: araç gerçekten gelir."""
    if not isinstance(scene, City):
        return toast("Önce dışarı çık, taksi sokağa gelir.", RED)

    def drop():
        scene.cab = None
        toast("Taksi iptal edildi.")
    o = [("Taksiyi iptal et", drop)] if scene.cab and not scene.ride else []
    o += [("Başka şehre git", lambda: app_road(True), ">")]
    o += [(PLACES[b["type"]][0], (lambda b=b: scene.call((PLACES[b["type"]][0], b["door"], True))), "45") for b in scene.b if b["type"] in PLACES]
    phone_menu("Taksi", o, "Taksi yanına gelir. Şehir içinde de, başka şehre ya da ilçeye de götürür.")


def place_menu(name, p, b=None):
    """Haritada bir yere dokununca."""
    c = scene

    def gps():
        G.gps = list(p)
        toast("Yol haritada çizildi: " + name, GOLD)
    o = [("Yolu göster", gps)]
    if not c.drive:
        o.insert(0, ("Taksi çağır", lambda: c.call((name, p, bool(b))), "45"))
    if not c.ride:
        o.append(("Işınlan", lambda: c.teleport(p, b)))
    set_ui(Menu(name, o + [("Vazgeç", None)], "Uzaklık: %d metre" % (dist(p, (c.x, c.y)) / 14)))


def draw_route(s, pt):
    """Hedefe giden sokakları sarı çizer."""
    c = scene
    q = c.ride
    if q:
        l = [(q.x, q.y)] + q.pts
    elif G.gps:
        l = route((c.x, c.y), G.gps, G.gps[0] > WW)
    else:
        return
    if len(l) > 1:
        pygame.draw.lines(s, GOLD, False, [pt(k) for k in l], 3)


def app_road(taxi=False):
    """Şehirden çık: arabanla ya da taksiyle, önce şehrin yollarından çıkışa gidilir."""
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Önce yolculuğun bitsin.", RED)
    if not isinstance(scene, City):
        return toast("Önce dışarı çık.", RED)
    S = scene
    mine = S.drive is not None and S.drive is S.mycar

    def speed(c):
        def go(v):
            v = int(v or 0)
            if v < 20:
                toast("Hız en az 20 km/sa olmalı.", RED)
                return speed(c)

            def car():
                G.cikis = [c, v]
                G.gps = list(EXIT)
                toast("Sarı yolu izle, yeşil tabelalı çıkışa sür." if S.drive else "Arabana bin, sarı yolu izleyip çıkışa sür.", GOLD)
            if S.ride or taxi or not S.mycar:
                return S.call(None, (c, v))
            if mine:
                return car()
            set_ui(Menu("Neyle gidelim?", [("Kendi arabamla", car), ("Taksiyle", lambda: S.call(None, (c, v)), "45")], "Önce şehrin yollarından çıkışa gidilir, sonra %s yolu başlar." % c))
        far = km(G.city, c)
        set_ui(TextInput("Taksi en çok kaç km/sa gitsin?" if taxi else "Yolda en çok kaç km/sa gidilsin?", "120" if taxi else "", go, lambda: app_road(taxi), 60, num=True, hint="Yol %s. 120 ile yaklaşık %s. Sınır yok." % (yol(far * 1000), dur(int(far * 30), True))))
    set_ui(CityGrid("Taksi: hangi şehre?" if taxi else "Şehirden çık: nereye?", speed, None, None, skip=G.city))


def taxi_ask():
    """Yeni şehre girince taksici nereye bırakacağını sorar."""
    S = scene

    def go(b):
        if S.ride:
            S.call((PLACES[b["type"]][0], b["door"], True))
    set_ui(Menu("Taksici: Nereye bırakayım?", [(PLACES[b["type"]][0], (lambda b=b: go(b))) for b in sorted((b for b in S.b if b["type"] in PLACES), key=lambda b: b["type"] != "istasyon")],
                "%s göründü. Seçmezsen tren istasyonuna bırakır." % G.city, who="taksi"))


def at_exit(self):
    """Arabayla çıkış yolunun sonuna gelindi."""
    global scene
    c = self.drive
    if c is not self.mycar:
        c.v, c.x, c.ang = 0., WW + 380, math.pi
        c.y = EY - 24
        return toast("Çalıntı arabayla şehirden çıkılmaz!", RED)
    out = getattr(G, "cikis", None)
    c.v = 0.
    if not out or out[0] == G.city:
        c.x, c.y, c.ang = WW + 380, EY - 24, math.pi          # dönüp bekler
        self.x, self.y = c.x, c.y
        return app_road()
    c.x, c.y, c.ang = WW + 380, EY - 24, math.pi
    G.cikis = G.gps = None
    self.store_car()
    scene = Road(*out)


# ------------------------------------------------------------------ evin içi
def tv_paint(s, app, t):
    """Televizyonun ekranı: s her boyda olabilir."""
    w, h = s.get_size()
    k = w / 480
    q = lambda *a: tuple(int(v * k) for v in a)
    tx = lambda m, p, z, c=WHITE, b=True, center=True: text(s, m, q(*p), max(6, int(z * k)), c, b, center=center)
    if app == "ev":
        for i in range(9):
            pygame.draw.rect(s, (16 + i * 3, 22 + i * 4, 48 + i * 6), (0, h * i // 9, w, h // 9 + 1))
        tx("VELA TV", (60, 22), 20, GOLD)
        tx("%02d:%02d" % (G.time // 60, G.time % 60), (440, 22), 18)
        tx("Bugün ne izleyelim?", (240, 62), 20)
        for i, (n, c) in enumerate(TVAPPS):
            r = pygame.Rect(*q(18 + i % 4 * 113, 92 + i // 4 * 84, 104, 74))
            pygame.draw.rect(s, c, r, border_radius=int(10 * k))
            tx(n, (70 + i % 4 * 113, 129 + i // 4 * 84), 17)
    elif app == "Haberler":
        s.fill((30, 60, 120))
        for i in range(12):
            pygame.draw.circle(s, (44, 84, 156), q(240 + math.cos(t * .2 + i) * 200, 100 + math.sin(i * 2 + t * .2) * 80), int(30 * k))
        pygame.draw.rect(s, (222, 176, 140), (*q(212, 78), *q(56, 66)), border_radius=int(22 * k))
        pygame.draw.rect(s, (60, 40, 32), (*q(208, 66), *q(64, 28)), border_radius=int(14 * k))
        pygame.draw.rect(s, (150, 40, 50), (*q(176, 142), *q(128, 60)), border_radius=int(20 * k))
        for x in (228, 252):
            pygame.draw.circle(s, INK, q(x, 108), max(1, int(3 * k)))
        pygame.draw.ellipse(s, (150, 50, 50), (*q(230, 124), *q(20, 2 + 8 * abs(math.sin(t * 9)))))
        pygame.draw.rect(s, (90, 60, 44), (*q(100, 192), *q(280, 40)))
        news = tv_news()
        pygame.draw.rect(s, (200, 36, 44), (0, h - int(52 * k), w, int(26 * k)))
        tx("SON DAKİKA  " + news[int(t / 7) % len(news)], (240, 231), 14)
        pygame.draw.rect(s, (16, 18, 30), (0, h - int(26 * k), w, int(27 * k)))
        l = "   •   ".join(news)
        z = max(6, int(13 * k))
        tw = render(l, z).get_width() + w
        text(s, l, (w - int(t * 60 * k) % tw, h - int(22 * k)), z, GOLD)
    elif app == "Hava":
        snow = is_snow(G.city)
        s.fill((150, 170, 196) if snow else (86, 160, 226))
        r = random.Random(G.day * 7 + len(G.city))
        for d in range(4):
            x, deg = 66 + d * 116, r.randint(-8, 3) if snow else r.randint(14, 31)
            wet = r.random() < .4
            pygame.draw.rect(s, (60, 110, 170), (*q(x - 50, 74), *q(100, 156)), border_radius=int(12 * k))
            tx(["Bugün", "Yarın", "2 gün", "3 gün"][d], (x, 96), 16)
            if not wet:
                pygame.draw.circle(s, GOLD, q(x, 146), int((22 + 2 * math.sin(t * 2 + d)) * k))
            else:
                for a, b, c in ((-14, 0, 15), (4, -7, 19), (18, 2, 13)):
                    pygame.draw.circle(s, WHITE, q(x + a, 142 + b), int(c * k))
                for i in range(5):
                    y = 160 + (t * 40 + i * 9) % 26
                    pygame.draw.circle(s, WHITE if snow else (170, 210, 255), q(x - 18 + i * 9, y), max(1, int(2.4 * k)))
            tx("%d°" % deg, (x, 208), 24)
        tx(G.city + " hava durumu", (240, 36), 22)
    elif app == "Çizgi film":                                # Pamuk ile Işık: kedi fener böceğini kovalar
        s.fill((255, 214, 150))
        pygame.draw.circle(s, (255, 244, 200), q(400, 60), int(34 * k))
        for i in range(7):
            x = (i * 90 - t * 26) % 630 - 70
            pygame.draw.ellipse(s, (120, 186, 120), (*q(x, 170), *q(170, 120)))
        pygame.draw.rect(s, (88, 150, 92), (0, int(222 * k), w, h))
        for i in range(9):
            x = (i * 70 - t * 130) % 630 - 60
            pygame.draw.rect(s, (246, 246, 240), (*q(x, 206), *q(10, 30)))
        jump = max(0, math.sin(t * 2.4)) * 60
        cx, cy = 170 + math.sin(t * .8) * 30, 200 - jump
        for a in (-24, -12, 14, 26):
            pygame.draw.rect(s, (240, 240, 244), (*q(cx + a + math.sin(t * 14 + a) * 6, cy + 14), *q(7, 20)), border_radius=int(3 * k))
        pygame.draw.ellipse(s, (250, 250, 252), (*q(cx - 36, cy - 16), *q(74, 38)))
        pygame.draw.circle(s, (250, 250, 252), q(cx + 42, cy - 22), int(22 * k))
        for a in (28, 48):
            pygame.draw.polygon(s, (240, 170, 180), [q(cx + a, cy - 36), q(cx + a + 5, cy - 56), q(cx + a + 11, cy - 36)])
        for a in (40, 54):
            pygame.draw.circle(s, INK, q(cx + a, cy - 24), max(1, int(3 * k)))
        pygame.draw.lines(s, (250, 250, 252), False, [q(cx - 34 - i * 7, cy - 4 - math.sin(t * 6 + i * .7) * i * 3) for i in range(8)], max(2, int(8 * k)))
        fx, fy = 330 + math.sin(t * 1.3) * 60, 120 + math.sin(t * 3.1) * 40
        pygame.draw.circle(s, (255, 236, 120), q(fx, fy), int((16 + 4 * math.sin(t * 9)) * k))
        pygame.draw.circle(s, (120, 80, 40), q(fx, fy), int(6 * k))
        tx("Pamuk ile Işık", (90, 20), 16, INK)
    elif app == "Tren kanalı":
        n = 1 if G.time < 360 or G.time > 1200 else 0
        s.fill((20, 26, 60) if n else (150, 206, 240))
        pygame.draw.circle(s, (240, 240, 220) if n else (255, 236, 140), q(390, 50), int(22 * k))
        for sp, y, c, r in ((14, 150, (110, 140, 150), 90), (40, 180, (90, 150, 100), 70)):
            for i in range(6):
                pygame.draw.circle(s, tuple(v // 3 for v in c) if n else c, q((i * 130 - t * sp) % 780 - 130, y + 60), int(r * k))
        pygame.draw.rect(s, (90, 84, 76), (0, int(224 * k), w, h))
        for i in range(24):
            pygame.draw.rect(s, (60, 48, 40), (*q((i * 24 - t * 260) % 576 - 40, 236), *q(12, 8)))
        for i in range(4):
            x = 20 + i * 112 + math.sin(t * 11 + i) * .8
            pygame.draw.rect(s, (236, 240, 246), (*q(x, 166), *q(108, 58)), border_radius=int((16 if i == 3 else 5) * k))
            pygame.draw.rect(s, (200, 50, 50), (*q(x, 206), *q(108, 8)))
            for j in range(4):
                pygame.draw.rect(s, (255, 226, 140) if n else (70, 100, 130), (*q(x + 8 + j * 25, 178), *q(19, 18)))
        tx("Kabin kamerası: %s hattı" % G.city, (240, 24), 16)
    elif app == "Akvaryum":
        for i in range(10):
            pygame.draw.rect(s, (8, 70 - i * 4, 130 - i * 7), (0, h * i // 10, w, h // 10 + 1))
        for i in range(9):
            pygame.draw.lines(s, (40, 150, 90), False, [q(30 + i * 54 + math.sin(t + i + j * .6) * j * 2, 270 - j * 14) for j in range(7)], max(2, int(6 * k)))
        for i in range(8):
            d = 1 if i % 2 else -1
            x, y = (i * 83 + d * t * (22 + i * 5)) % 560 - 40, 50 + i * 24 + math.sin(t * 1.6 + i) * 9
            c = [(255, 140, 50), (250, 220, 80), (240, 90, 120), (120, 210, 240)][i % 4]
            pygame.draw.ellipse(s, c, (*q(x - 18, y - 9), *q(36, 18)))
            pygame.draw.polygon(s, c, [q(x - d * 15, y), q(x - d * 30, y - 10), q(x - d * 30, y + 10)])
            pygame.draw.circle(s, INK, q(x + d * 10, y - 2), max(1, int(2 * k)))
        for i in range(14):
            pygame.draw.circle(s, (170, 220, 250), q(i * 37 % 470, 270 - (t * 30 + i * 41) % 280), max(1, int((2 + i % 3) * k)), 1)
    elif app == "Müzik":
        s.fill((24, 14, 40))
        for i in range(24):
            v = abs(math.sin(t * (2 + i % 5 * .7) + i)) * (.5 + .5 * abs(math.sin(t * 4)))
            pygame.draw.rect(s, (255, 90 + i * 6, 120 + i * 4), (*q(12 + i * 19, 220 - v * 150), *q(14, v * 150 + 4)))
        tx("Lumadoma Geceleri", (240, 34), 20)


TVAPPS = [("Haberler", (180, 50, 60)), ("Hava", (50, 130, 200)), ("Çizgi film", (240, 150, 60)), ("Tren kanalı", (60, 120, 90)),
          ("Akvaryum", (20, 100, 150)), ("Müzik", (140, 70, 160)), ("Konsol", (70, 80, 110)), ("Kapat", (90, 90, 100))]
_news = [None, []]


def tv_news():
    """Haberler oyunun içinden gelir."""
    key = (G.day, G.city, int(time.time() // 60))
    if _news[0] != key:
        r = random.Random(G.day)
        c = r.choice([q for q in TURKIYE if q != G.city])
        a, b, _ = seferler("tren", G.city, c)[0]
        _news[:] = [key, ["%s treni saat %s'de kalkıyor" % (c, saat(b)), "%s sokaklarında trafik akıcı" % G.city, "2. El'de bugün %d yeni ilan var" % len(G.listings),
                          "Bir kedi %s istasyonunda uyuyakaldı" % r.choice(TURKIYE), "Bugün %d. gün, hava %s" % (G.day, "karlı" if is_snow(G.city) else "güzel")]]
    return _news[1]


def tv_song():
    if "sarki" not in SND:
        n = [523, 659, 784, 659, 587, 698, 880, 698, 494, 587, 784, 587, 523, 659, 523, 392]
        SND["sarki"] = tone([(f, .22) for f in n], .10)
    if SES.ON[0] and SND["sarki"]:
        SND["sarki"].play(loops=7)


class SmartTV:
    """Koltuktan izlenen akıllı televizyon."""

    def __init__(self, house):
        self.h, self.t = house, 0.
        self.s = pygame.Surface((480, 270))

    def box(self):
        w = min(W - 60, int((H - 90) * 16 / 9))
        return pygame.Rect(W // 2 - w // 2, 34, w, w * 9 // 16)

    def tiles(self):
        r = self.box()
        k = r.w / 480
        for i, (n, _) in enumerate(TVAPPS):
            yield n, pygame.Rect(r.x + (18 + i % 4 * 113) * k, r.y + (92 + i // 4 * 84) * k, 104 * k, 74 * k)

    def show(self, app):
        play("ok")
        if SND.get("sarki"):
            SND["sarki"].stop()
        if app == "Konsol":
            return play_console(lambda: set_ui(self))
        if app == "Kapat":
            self.h.tv = None
            return set_ui(None)
        self.h.tv = app
        if app == "Müzik":
            tv_song()

    def event(self, e):
        home = self.h.tv == "ev"
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_e):
            if home:
                set_ui(None)
            else:
                self.show("ev")
        elif e.type == pygame.KEYDOWN and home and pygame.K_1 <= e.key <= pygame.K_8:
            self.show(TVAPPS[e.key - pygame.K_1][0])
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.box().collidepoint(e.pos):
                return set_ui(None)
            if not home:
                return self.show("ev")
            for n, r in self.tiles():
                if r.collidepoint(e.pos):
                    return self.show(n)

    def update(self, dt):
        self.t += dt
        self.h.clk += dt

    def draw(self, s):
        r = self.box()
        pygame.draw.rect(s, (10, 10, 12), r.inflate(20, 20), border_radius=10)
        tv_paint(self.s, self.h.tv or "ev", self.h.clk)
        s.blit(pygame.transform.smoothscale(self.s, r.size), r)
        text(s, ("Bir kanala dokun, kapatmak için dışına dokun" if self.h.tv == "ev" else "Ana ekran için ekrana dokun") if TOUCHY else
             ("Kanalı tıkla ya da 1-8, ESC: koltuktan kalk" if self.h.tv == "ev" else "ESC: ana ekran"), (W // 2, 11), 15, WHITE, center=True)


def play_console(back=None):
    own = [c for c in CONSOLES if any(i["ad"] == c for i in G.items)]
    if not own:
        return toast("Konsolun yok. Telefondan 2. El'e bak!", GOLD)
    set_ui(Menu("Hangi konsol?", [(n, (lambda n=n: set_ui(ConsoleGame(n)))) for n in own] + [("Vazgeç", back)]))


KIYAFET = [(255, 140, 40), (200, 60, 60), (70, 130, 210), (80, 170, 100), (236, 236, 240), (50, 54, 66), (150, 90, 190), (240, 200, 70)]


def dress():
    global MYPAL
    MYPAL = make_pal((KIYAFET[getattr(G, "kiyafet", 0) % len(KIYAFET)], MYLOOK[1], MYLOOK[2]), (46, 60, 104), (240, 240, 242))


class House:
    """Kendi evin: altta salon ve mutfak, üstte yatak odası."""
    a = {}

    def __init__(self):
        G.home = G.city
        self.x, self.y, self.f = 120., E3D.Z - 30., 0        # f: 0 alt kat, 1 merdiven, 2 üst kat
        self.ang, self.walk, self.v, self.amp = -math.pi / 2, 0., 0., 0.
        self.t = self.clk = self.last = 0.
        self.sit, self.tv = False, "ev"
        self.floor = 0.
        if not getattr(G, "hediye", False):
            G.hediye = True
            if not any(i["ad"] == "PS1" for i in G.items):
                G.items.append(dict(ad="PS1", tur="esya", cond=90, calinti=False))
                toast("Ev hediyen: televizyonun altında bir PS1 var!", GOLD)
        self.load()
        CAM.yaw, CAM.pitch = -math.pi / 2, .18

    def load(self):
        own = tuple(sorted({i["ad"] for i in G.items if i["tur"] == "esya"}, key=lambda n: list(GOODS).index(n)))
        self.key = own
        if House.a.get("key") != own:
            loading("Evin hazırlanıyor...")
            for q in ("mesh", "tv"):
                if q in House.a:
                    House.a[q].free()
            House.a.update(key=own, mesh=E3D.house_mesh(own, is_snow(G.city)), tv=E3D.tv_quad("LED televizyon" in own))
            R.bound = None

    def height(self, x):
        return {0: 0., 2: float(E3D.FH)}.get(self.f, E3D.FH * clamp((E3D.ST[1] - x) / (E3D.ST[1] - E3D.ST[0]), 0, 1))

    def step(self, x, z):
        """(x, z)'ye gidebiliyorsa yeni kat, gidemiyorsa None."""
        a, b, c, d = E3D.ST
        if not (7 < x < E3D.X - 7 and 7 < z < E3D.Z - 7):
            return None
        if self.f == 1:
            if not c + 5 < z < d - 4:
                return None
            return 0 if x > b else 2 if x < a else 1
        ins = a <= x <= b and c - 8 <= z <= d + 5
        if ins:
            if c + 5 < z < d - 4 and (self.x > b if self.f == 0 else self.x < a):
                return 1
            return None
        for q in E3D.DOWN if self.f == 0 else E3D.UP:
            if q[0] - 4 < x < q[2] + 4 and q[1] - 4 < z < q[3] + 4:
                return None
        return self.f

    def near(self):
        x, z = self.x, self.y
        at = lambda px, pz, r: dist((x, z), (px, pz)) < r
        if self.f == 0:
            if at(120, E3D.Z - 8, 26):
                return "Dışarı çık", self.leave
            if at(54, 92, 34) or at(22, 92, 26):
                return "Televizyon izle", lambda: self.watch()
            if at(232, 114, 24):
                return "Buzdolabı", self.fridge
            if at(44, 20, 24):
                return "Kitap oku", lambda: toast("%s  =  %s" % random.choice(TALK), GOLD)
        elif self.f == 2:
            if at(40, 100, 44):
                return "Yat, uyu ve kaydet", self.sleep
            if at(56, 160, 28):
                return "Kıyafet değiştir", self.wear
            if at(222, 98, 34):
                return "Bilgisayar", self.pc
        return None

    def watch(self):
        self.tv = self.tv or "ev"
        self.sit = True
        self.x, self.y, self.ang = 53., 92., math.pi
        self.v = self.amp = 0.
        CAM.yaw = math.pi
        CAM.pitch = .02
        set_ui(SmartTV(self))

    def fridge(self):
        def eat(n):
            consume(n)
            self.fridge()
        set_ui(Menu("Buzdolabı", [(n, (lambda n=n: eat(n))) for n in ("Su", "Elma", "Sandviç", "Pasta dilimi", "Çay")] + [("Kapat", None)], "Evdeki yemek ücretsiz."))

    def sleep(self):
        if G.stars:
            return toast("Polis peşindeyken uyuyamazsın!", RED)
        G.energy, G.hp = 100., min(100, G.hp + 40)
        G.time += 480
        play("tren")
        save_game(True)
        toast("8 saat uyudun, oyun kaydedildi.", GREEN)

    def wear(self):
        G.kiyafet = (getattr(G, "kiyafet", 0) + 1) % len(KIYAFET)
        dress()
        play("ok")
        CAM.first = False

    def pc(self):
        set_ui(Menu("Bilgisayar", [("Oyun oyna", lambda: set_ui(ConsoleGame("PS4"))), ("2. El alışveriş", app_market), ("Telefon sipariş et", app_tel), ("Kapat", None)], "Ne yapalım?"))

    def leave(self):
        global scene
        if SND.get("sarki"):
            SND["sarki"].stop()
        scene = City()

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_e:
            n = self.near()
            if n:
                n[1]()

    def update(self, dt):
        self.t += dt
        self.clk += dt
        self.sit = False
        CAM.keys(dt)
        k = KEYS()
        a = CAM.move()
        top = min(HIZ[0], 3) * (RUN if k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT] else WALK * 1.25) if a is not None else 0
        self.v += (top - self.v) * min(1, dt * 9)
        if a is not None:
            self.ang = turn(self.ang, a, dt * 11)
        elif self.v < 1:
            self.v = 0
        dx, dz = math.cos(self.ang) * self.v * dt, math.sin(self.ang) * self.v * dt
        for ax, az in ((dx, 0.), (0., dz)):                   # önce x, sonra z: duvar boyunca kayar
            x, z = self.x + ax, self.y + az
            f = self.step(x, z)
            if DUVAR[0]:
                self.x, self.y = x, z
                continue
            if f is not None:
                self.f, self.x, self.y = f, x, z
        self.floor += (self.height(self.x) - self.floor) * min(1, dt * 14)
        self.amp = clamp(self.v / RUN, 0, 1) ** .7
        self.walk += dt * self.v * (.30 if self.v < 60 else .20)

    def draw3d(self):
        env = E3.Env(sky_time(), indoor=True)
        fl = self.floor
        U = E3D.FH

        def ok(x, h, z):
            if not (5 < x < E3D.X - 5 and 5 < z < E3D.Z - 5):
                return False
            hole = E3D.ST[0] + 3 < x < E3D.ST[1] - 3 and 3 < z < E3D.ST[3] - 3
            if self.f == 1:
                return h > 3 and h < 2 * U - 5 and (hole or abs(h - U + 1.5) > 6) and (h > U) == (fl + 22 > U)
            return fl + 3 < h < fl + U - 6
        first, CAM.first = CAM.first, CAM.first or self.sit
        cam, look = CAM.place(self.x, fl + (17 if self.sit else 22.5), self.y, 40, ok)
        CAM.first = first
        R.begin(cam, look, 66, env, (2500, 6000), self.t)
        R.draw_sky()
        R.mesh(House.a["mesh"])
        app = self.tv or "kapali"
        if "tex" not in House.a or self.clk - self.last > .12 or self.last > self.clk:
            self.last = self.clk
            s = pygame.Surface((256, 144))
            tv_paint(s, app, self.clk)
            if "tex" in House.a:
                E3.glDeleteTextures([House.a["tex"]])
            House.a["tex"] = E3.texture(s, False, alpha=False)
        R.textured(House.a["tv"], House.a["tex"])
        if not (self.sit or CAM.first):
            R.shadows([(self.x, fl + .8, self.y, 7, 7, 0)])
            R.person(0, MYPAL, self.x, fl, self.y, self.ang, self.walk, self.amp)

    def draw(self, s):
        draw_stats(s, self.v * KMH)
        n = self.near()
        if n and not ui:
            prompt(s, "[E] " + n[0])
        phone_peek(s)


# ------------------------------------------------------------------ gemi yolculuğu
class Ferry(Train):
    """Arabalı vapur: güvertede ve salonda gezilir."""
    m = None

    def __init__(self, t):
        self.t = t
        self.clock_setup()
        self.x, self.z, self.ang, self.walk, self.amp, self.v2 = 0., 82., math.pi / 2, 0., 0., 0.
        self.sit = None
        self.d = self.v = self.clk = 0.
        rows = [(x, s * (24 + i * 9)) for x in G3.ROWS for s in (-1, 1) for i in range(3)]
        self.seats = rows + [(x + o, s * 68) for x in G3.OUT for s in (-1, 1) for o in (-6, 6)] + [(240, z + o) for z in (-34, 0, 34) for o in (-6, 6)]
        self.pas = {q: self.someone() for q in self.seats if random.random() < .4}
        self.stands = [dict(self.someone(), x=x, z=z, a=a) for x, z, a in ((-60, 86, 1.57), (150, 86, 1.4), (-20, -86, -1.57), (200, -84, -1.3), (330, 48, .9), (360, -34, -.6), (-170, 84, 1.57))]
        for q, x, z, w in ((3, 210, 24, -.3), (1, 214, -22, .3)):
            self.stands.append(dict(kind=q, pal=KAPPAL, name="Kaptan" if q == 3 else "İkinci kaptan", say=None, x=x, z=z, a=w))
        self.cars = [(x, z, *(random.choice(["mini", "sedan", "sedan", "4x4", "spor"]), random.choice(CARCOL))) for x in (-372, -286, -204) for z in (-64, -21, 21, 64) if random.random() < .6 and (x, z) != (-204, 64)]
        if t.get("araba"):
            c = CARS[G.car["ad"]]
            self.cars.append((-204, 64, c[4], c[3]))
        self.gulls = [(random.uniform(60, 330), random.uniform(50, 130), random.uniform(0, 6.28), random.uniform(.25, .5) * random.choice([-1, 1]), random.uniform(-260, 260)) for _ in range(9)]
        CAM.yaw, CAM.pitch = 1.1, .16
        c = t["to"]
        self.key = (is_snow(c), CITIES[c]["ev"])
        ferry_mesh(self.key)
        toast("Gemiye hoş geldin! Güvertede gez, salonda çay iç.", GOLD)

    @staticmethod
    def facing(q):
        return 0. if abs(q[1]) < 60 else math.copysign(math.pi / 2, q[1])

    def at_cafe(self):
        return abs(self.x + 118) < 14 and 18 < self.z < 58

    def label(self):
        return "Gemi" + (", araban güvertede" if self.t.get("araba") else "")

    def stand(self):
        q = self.sit
        self.x, self.z = (q[0] + 9, q[1]) if abs(q[1]) < 60 else (q[0], math.copysign(80, q[1]))
        self.sit = None

    def cafe(self):
        super().cafe()
        ui.title = "Gemi Büfesi"

    def blocked(self, x, z):
        if DUVAR[0]:
            return abs(x) > 2500 or abs(z) > 1500
        if x < G3.STERN + 8 or x > G3.BOW - 30 or abs(z) > G3.half(x) - 8:
            return True
        if G3.SX0 - 5 < x < G3.SX1 + 5:
            if abs(abs(z) - G3.SZ) < 5 and G3.SX0 - 5 < x < G3.SX1 + 5:
                return True
            if min(abs(x - G3.SX0), abs(x - G3.SX1)) < 5 and 9 < abs(z) < G3.SZ:
                return True
        if x < -124 and 20 < z < 58 and x > G3.SX0:
            return True
        return any(abs(x - q[0]) < 38 and abs(z - q[1]) < 17 for q in self.cars)

    def rem(self):
        """Varış iskelesine kalan yol (birim)."""
        top = self.t.get("hiz") or 40
        return (top * (max(0., self.left - 6) + 3) if self.left > 6 else self.v * self.left * .5) / KMH

    def update(self, dt):
        self.left = min(self.left, self.t["bitis"] - time.time())
        self.clk += dt
        top = self.t.get("hiz") or 40
        want = 0 if self.waiting() else top if self.left > 6 and self.total - self.left > 1 else top * clamp(self.left / 6, .03, 1)
        self.v += (want - self.v) * min(1, dt * .9)
        self.d += self.v / KMH * dt
        CAM.keys(dt)
        if self.sit:
            G.energy = min(100, G.energy + dt * .6)
            self.amp = 0.
        else:
            k = KEYS()
            a = CAM.move()
            fast = min(HIZ[0], 3) * RUN if k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT] else WALK * 1.4
            self.v2 += ((fast if a is not None else 0) - self.v2) * min(1, dt * 9)
            if a is not None:
                self.ang = turn(self.ang, a, dt * 11)
            elif self.v2 < 1:
                self.v2 = 0
            x, z = self.x + math.cos(self.ang) * self.v2 * dt, self.z + math.sin(self.ang) * self.v2 * dt
            if not self.blocked(x, self.z):
                self.x = x
            if not self.blocked(self.x, z):
                self.z = z
            self.amp = clamp(self.v2 / RUN, 0, 1) ** .7
            self.walk += dt * self.v2 * (.30 if self.v2 < 60 else .20)
        for p in list(self.pas.values()) + self.stands:
            if p["say"]:
                p["say"][1] -= dt
                if p["say"][1] <= 0:
                    p["say"] = None
        if self.left <= 0:
            G.city = self.t["to"]
            G.gps = G.task = None
            G.stars = G.dirty = 0
            G.time += 120
            play("tren")
            go_port(bool(self.t.get("araba")))

    def near(self):
        n = super().near()
        if n or self.sit:
            return n
        p = min(self.stands, key=lambda q: dist((self.x, self.z), (q["x"], q["z"])))
        if dist((self.x, self.z), (p["x"], p["z"])) < 24:
            def talk():
                p["say"] = [" / ".join(say()), 4]
            return p["name"] + " ile konuş", talk
        return None

    def draw3d(self):
        a = Ferry.m
        out = E3.Env(sky_time(), self.key[0])
        out.lamp = tuple(q * .5 for q in out.lamp)
        fast = min(1., self.v / 40)
        if self.sit:
            x, z, h = self.sit[0] + (2 if abs(self.sit[1]) < 60 else 0), self.sit[1], 17.
        else:
            x, z, h = self.x, self.z, 22.5
        inside = G3.SX0 < x < G3.SX1 and abs(z) < G3.SZ

        def ok(cx, ch, cz):
            box = G3.SX0 - 6 < cx < G3.SX1 + 6 and abs(cz) < G3.SZ + 6
            if inside:
                return G3.SX0 + 4 < cx < G3.SX1 - 4 and abs(cz) < G3.SZ - 4 and 3 < ch < 36
            return ch > 3 and not (box and ch < 90)
        first, CAM.first = CAM.first, CAM.first or bool(self.sit)
        cam, look = CAM.place(x, h, z, 62 if not inside else 40, ok)
        CAM.first = first
        R.sea = self.d % 1000
        R.begin(cam, look, 66, out, (5000, 13500), self.clk, math.sin(self.clk * .7) * .012 * (.4 + fast))
        R.draw_sky()
        dip = math.sin(self.clk * .9) * 1.6
        sea = G3.SEA + dip
        R.mesh(a["sea"], 0, sea)
        L = G3.COAST
        o = -(self.d % L)
        for k in range(-1, 3):
            if o + k * L < 13500 and o + (k + 1) * L > -13500 and (self.d > 6000 or k > 0) and (self.rem() > 9000 or k < 0):
                R.mesh(a["coast"], o + k * L, sea)
        port = None
        if self.d < 14000:
            port = -self.d
        elif self.rem() < 14000:
            port = self.rem()
        if port is not None:
            R.mesh(a["port"], port, dip)
        if self.v > 2:
            R.mesh(a["wake"], 0, sea + 1.4)
        R.mesh(a["ship"])
        if self.waiting() or self.d < 30:
            R.mesh(a["bridge"], 210)
        R.mesh6(a["flag"], -424, 23, 0, math.sin(self.clk * 3) * .18, 0, 0)
        for i, (r, hh, p, w, c) in enumerate(self.gulls):     # martılar gemiyi izler
            t = self.clk * w + p
            gx, gz, gy = c + math.cos(t) * r, math.sin(t) * r * .8, hh + math.sin(self.clk * .8 + i) * 12
            yaw = math.atan2(math.cos(t) * .8 * w, -math.sin(t) * w)
            f = math.sin(self.clk * 7 + i * 2) * (.55 if (self.clk * .4 + i) % 3 < 1.6 else .08)
            R.mesh(a["gull"], gx, gy, gz, yaw)
            R.mesh6(a["wing"], gx, gy, gz, yaw, 0, -f)
            R.mesh6(a["wing"], gx, gy, gz, yaw + math.pi, 0, -f)
        sh = []
        for cx, cz, model, col in self.cars:
            R.mesh(R.car(model, ""), cx, 0, cz, 0., [q / 255 for q in col])
            sh.append((cx, .3, cz, 38, 17, 0))
        for q, p in self.pas.items():
            if dist(q, cam[::2]) < 420:
                f = self.facing(q)
                R.person(p["kind"], p["pal"], q[0] - 1.4 * math.cos(f), 0, q[1] - 1.4 * math.sin(f), f, sit=1.)
        for p in self.stands:
            R.person(p["kind"], p["pal"], p["x"], 0, p["z"], p["a"])
            sh.append((p["x"], .3, p["z"], 7, 7, 0))
        R.person(1, BARISTA, -142, 0, 39, 0.)
        mp_draw3d()
        if not (self.sit or CAM.first):
            sh.append((self.x, .4, self.z, 7, 7, 0))
        R.shadows(sh)
        if not (self.sit or CAM.first):
            R.person(0, MYPAL, self.x, 0, self.z, self.ang, self.walk, self.amp)

    def draw(self, s):
        for p in self.stands:
            if p["say"]:
                bubble(s, (p["x"], 31, p["z"]), p["say"][0])
        super().draw(s)


def go_port(car=False):
    """Limandan şehre çıkış; araban varsa içinde."""
    global scene
    if car:
        G.car.update(city=G.city, x=None, y=None, yer="liman")
    scene = City()
    b = scene.find("liman") or scene.find("istasyon")
    if car and scene.mycar:
        scene.drive = scene.mycar
        scene.teleport(b["door"], b)
    else:
        scene.x, scene.y = b["door"][0], b["door"][1] + 14
    geldin()


def port_ok(c):
    return c != G.city and deniz(G.city, c)


def port_menu():
    """Liman binası: gemi bileti ve binme."""
    t = G.ticket

    def board():
        global scene
        G.ticket = None
        scene.store_car()
        t["araba"] = G.car["city"] == G.city
        play("tren")
        scene = Ferry(t)
        if t["araba"]:
            toast("Araban da gemiye bindi.", GREEN)
        save_game(True)

    def city(c):
        def buy(sure, hiz):
            if pay(120):
                new_ticket("gemi", c, sure, hiz)
                port_menu()
        set_ui(TimePicker("%s gemisi: süreyi ve hızı yaz" % c, buy, port_menu, 40))

    def cancel():
        G.ticket = None
        port_menu()
    if t and ticket_kind(t) == "gemi":
        if t.get("gelis") and time.time() < t["gelis"]:
            return set_ui(Menu("Liman", [("Yenile", port_menu), ("Bileti iptal et", cancel), ("Kapat", None)],
                               "%s gemisi daha gelmedi. Geliş %s, kalkış %s." % (t["to"], saat(t["gelis"]), saat(t["kalkis"])), who="liman"))
        return set_ui(Menu("Liman", [("Gemiye bin: " + t["to"], board), ("Gemi kaptanı ol", be_captain, "+700"), ("Bileti iptal et", cancel), ("Kapat", None)], "Gemin iskelede. Araban bu şehirdeyse o da biner.", who="liman"))
    if t:
        return toast("Elinde başka bilet var. Telefonda oBilet'ten iptal edebilirsin.", RED)
    set_ui(Menu("Liman", [("Gemi bileti al", lambda: set_ui(CityGrid("Gemi: nereye gidiyoruz?", city, port_menu, True, skip=G.city, uygun=port_ok)), "120"), ("Gemi kaptanı ol", be_captain, "+700"), ("Kapat", None)],
                "Limanı olan şehir ve ilçelere gemi kalkar.", who="liman"))


def app_ship():
    """Telefondaki Gemi: limandaysan menü, değilsen yol gösterir."""
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Önce yolculuğun bitsin.", RED)
    if G.city not in KIYI:
        return phone_menu("Gemi", [], "%s denize kıyısı olmayan bir yer, liman yok.\n\nÖnce trenle ya da arabayla kıyıdaki bir yere git (örnek: İstanbul, İzmir, Kadıköy)." % G.city)
    if not isinstance(scene, City):
        return toast("Önce dışarı çık, liman şehrin içinde.", RED)
    port_menu()


# ------------------------------------------------------------------ arabayla şehirler arası yol
class Road:
    """Kendi arabanla bölünmüş yolda sür: to şehri ya da ilçesi, top en yüksek hız (km/sa)."""
    LANES = (30., 78.)
    m = {}

    def __init__(self, to, top, taxi=False):
        self.to, self.top, self.taxi = to, float(top), taxi
        self.f = .8 * max(1., math.log10(max(10., self.top)) / 9)
        self.v = self.d = self.clk = self.hit = self.side = 0.
        self.z = 78.
        self.end = km(G.city, to) * 14000.
        self.auto = False
        self.lever = 0
        q = CARS[G.car["ad"]]
        self.model, self.col, self.extra = q[4], q[3], ""
        if taxi:                                             # yolcusun: taksici sürer
            self.model, self.col, self.extra, self.auto = "sedan", Taxi.COL, "taksi", True
        self.cars = []
        for _ in range(9 if self.top <= 1000 else 0):          # çok hızlıysa önün boş
            self.spawn(random.uniform(300, 5200), 1)
        for _ in range(8):
            self.spawn(random.uniform(300, 5600), -1)
        CAM.yaw, CAM.pitch, CAM.idle = 0., .2, 9.
        self.key = (is_snow(to), to in KIYI and G.city in KIYI and to not in ("Lumadoma", "Sunagari"), CITIES[to]["ev"])
        if Road.m.get("key") != self.key or Road.m.get("to") != to:
            loading("Yol hazırlanıyor...")
            for q in ("road", "gan", "sign"):
                if q in Road.m:
                    Road.m[q].free()
            if "tex" in Road.m:
                E3.glDeleteTextures([Road.m["tex"]])
            at = E3.Atlas(text)
            a, _, p = to.partition(", ")
            gan, sg = G3.gantry_mesh(at, a, p or "Şehir merkezi")
            Road.m = dict(key=self.key, to=to, road=G3.road_mesh(*self.key), gan=gan, sign=sg, tex=E3.texture(at.s))
            R.bound = None
        toast("Taksici: Arkana yaslan, %s yolundayız." % to if taxi else ROADTIP, GOLD)

    def spawn(self, x, way):
        """way 1: bizim yön, -1: karşı yön."""
        self.cars.append([x, random.choice(self.LANES) * way, way, random.uniform(70, 105), random.choice(["mini", "sedan", "sedan", "4x4", "spor"]), random.choice(CARCOL)])

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_h:
            play("korna")
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_c and not self.taxi:
            self.auto = not self.auto
            play("ok")
            toast("Otomatik sürüş açık: araba kendisi gidiyor." if self.auto else "Otomatik sürüş kapandı.", GREEN)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_b:
            set_ui(Menu("Yolculuğu bırakalım mı?", [("Yola devam", None), ("Geri dön: " + G.city, lambda: self.leave(False))], "Kalan yol: %s" % yol(max(0, self.end - self.d) / 14)))

    def leave(self, arrived):
        global scene
        if arrived:
            G.city = self.to
            G.gps = G.task = None
            G.time += 60
        G.stars = G.dirty = 0
        if self.taxi:                                        # taksi şehre girip istasyona bırakır
            scene = City()
            b = scene.find("istasyon")
            c = scene.cab = scene.ride = Taxi(scene, (PLACES["istasyon"][0], b["door"], True))
            c.state, c.x, c.y = "git", WW + 420, EY - 24
            c.go(lanes([(WW + 420, EY)] + route(node(NX, NY // 2), b["door"])))
            c.pts, c.ang = c.pts[1:], math.pi
            scene.x, scene.y = c.x, c.y
        else:                                                # kendi arabanla çıkış yolundan girersin
            G.car.update(city=G.city, x=WW + 420, y=EY - 24, ang=math.pi)
            scene = City()
            scene.drive = scene.mycar
            scene.x, scene.y = scene.mycar.x, scene.mycar.y
        CAM.yaw, CAM.pitch = math.pi, .24
        play("bilet")
        if arrived:
            geldin()
            if self.taxi:
                taxi_ask()

    def pilot(self):
        """Otomatik sürüş: boş şeride geç, gerekirse yavaşla."""
        def gap(l):
            return min([c[0] for c in self.cars if c[2] > 0 and abs(c[1] - l) < 24 and c[0] > -70] or [9e9])
        near = min(self.LANES, key=lambda l: abs(l - self.z))
        want = near
        other = self.LANES[1 - self.LANES.index(near)]
        need = 220 + self.v / KMH * 1.6
        if gap(near) < need and gap(other) > max(need, gap(near) + 200):
            want = other
        slow = self.v < 1000 and gap(near) < 110 + max(0., self.v - 60) / KMH * .5 and want == near
        return clamp((want - self.z) / 14, -1, 1), -1 if slow else 1

    def update(self, dt):
        self.clk += dt
        self.hit -= dt
        CAM.keys(0)
        if CAM.idle < 2:                                     # bakış bir süre sonra yola döner
            CAM.idle += dt
        else:
            CAM.yaw = turn(CAM.yaw, 0., dt * 1.4)
        k = KEYS()
        dx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        if TOUCHY and TOUCH.stick:
            dx = TOUCH.stick[0]
        self.lever = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN] or k[pygame.K_SPACE])
        if self.taxi:
            dx = self.lever = 0
        if self.auto:
            if self.lever < 0:
                self.auto = False
                toast("Fren yaptın, otomatik sürüş kapandı.", GOLD)
            else:
                q, self.lever = self.pilot()
                dx = dx or q
        lo = min(self.top, 1000.)
        if self.lever > 0:
            self.v += (max(lo, 90.) / 7 * max(.15, 1.15 - self.v / lo) + max(0., self.v - 700) * self.f * (self.top > 1000)) * dt
        elif self.lever < 0:
            self.v -= (max(45., lo / 4) + max(0., self.v - 1000) * self.f) * dt
        else:
            self.v -= (3 + self.v / 40) * dt
        self.v = clamp(self.v, 0, self.top)
        self.side += (dx * min(1., self.v / 40) * 62 - self.side) * min(1, dt * 6)
        self.z += self.side * dt
        if not 21 < self.z < 101:                            # bariyere sürtme
            self.z = clamp(self.z, 21, 101)
            self.side = 0.
        if self.z > 97 and self.v > 80:
            self.v -= min(self.v, 1000.) * .25 * dt
        step = self.v / KMH * dt
        self.d += step
        if not TRAFIK[0]:
            self.cars = []
        for c in self.cars[:]:
            c[0] += c[2] * c[3] / KMH * dt - step
            if c[2] > 0:                                     # öndekine çarpmasınlar
                for o in self.cars:
                    if o is not c and o[2] > 0 and abs(o[1] - c[1]) < 20 and 0 < o[0] - c[0] < 130:
                        c[3] = min(c[3], o[3])
                if -170 < c[0] < 0 and abs(c[1] - self.z) < 28 and c[3] > self.v:
                    c[3] = max(self.v, 5.)
                elif c[3] < 70:
                    c[3] += 14 * dt
                if KAZA[0] and self.v < 1000 and abs(c[0]) < 62 and abs(c[1] - self.z) < 25:
                    if self.hit <= 0 and abs(self.v - c[3]) > 25:
                        self.hit = 2.
                        G.hp = max(5, G.hp - 6)
                        play("hata")
                        toast("Arabaya sürttün, dikkat et!", RED)
                    if c[0] > 0:
                        self.v = min(self.v, max(0., c[3] - 12))
                        c[0] = max(c[0], 58.)
                    else:
                        c[0] = min(c[0], -58.)
            if not -2600 < c[0] < 6400:
                self.cars.remove(c)
                self.spawn(random.uniform(5200, 6300) if c[2] < 0 or self.v > 88 or random.random() < .5 else -2400, c[2])
        if self.d >= self.end:
            self.leave(True)

    def draw3d(self):
        out = E3.Env(sky_time(), self.key[0])
        cam, look = CAM.place(0., 24 if not CAM.first else 17.5, self.z, 118, lambda x, h, z: h > 4)
        R.sea = self.d % 1000
        R.begin(cam, look, 64 + min(18, self.v / 60), out, (2600, 7600), self.clk)
        R.env(out, (2600, 7600), (30, self.z, 0.))
        R.draw_sky()
        L = G3.ROAD
        o = -(self.d % L)
        for k in range(-1, 3):
            if o + k * L < 7600 and o + (k + 1) * L > -3000:
                R.mesh(Road.m["road"], o + k * L)
        s = self.end - 14 * 220 - self.d                     # varış tabelası, bir de her 3 km'de bir
        if s < -300 or s > 7600:
            s = 42000 - self.d % 42000 if self.end - self.d > 45000 else 9e9
        if s < 7600:
            R.mesh(Road.m["gan"], s)
            R.textured(Road.m["sign"], Road.m["tex"], x=s)
        sh = [(0, .3, self.z, 38, 17, 0)]
        for x, z, way, _, model, col in self.cars:
            if x < 5600:
                R.mesh(R.car(model, ""), x, 0, z, 0. if way > 0 else math.pi, [q / 255 for q in col])
                if abs(x) < 1500:
                    sh.append((x, .3, z, 38, 17, 0))
        if not CAM.first:
            R.mesh(R.car(self.model, self.extra), 0, 0, self.z, math.atan2(self.side, max(150., self.v / KMH)), [q / 255 for q in self.col])
        R.shadows(sh)

    def draw(self, s):
        panel(s, (0, 0, W, 60), (18, 20, 30), 225, 0)
        text(s, "%s > %s" % (G.city, self.to), (24, 5), 20, GOLD, True)
        text(s, "Taksiyle" if self.taxi else "Arabayla" + (", otomatik sürüş" if self.auto else "") + ("" if TOUCHY else "   W gaz, S fren, A/D şerit, C otomatik, H korna, B bırak"), (24, 33), 14, GREY)
        left = max(0, self.end - self.d) / 14
        text(s, "Kalan " + yol(left), (W // 2 + 90, 30), 24, WHITE, True, center=True)
        text(s, nokta(self.v) + " km/sa", (W - 24, 5), 22, WHITE, True, right=True)
        if self.v > 5:
            t = left / (self.v / 3.6)
            text(s, "Varış " + (countdown(t) if t < 1e6 else "çok sonra"), (W - 24, 34), 15, GREY, right=True)
        pygame.draw.rect(s, (70, 74, 95), (0, 58, W, 5))
        pygame.draw.rect(s, GOLD, (0, 58, W * clamp(self.d / self.end, 0, 1), 5))
        phone_peek(s)


# ------------------------------------------------------------------ kaptanlar: yolcu uçağı ve gemi
KAPPAL = make_pal(((240, 242, 248), SKINS[1], (28, 38, 74)), (30, 38, 70), (24, 24, 28))
KAPJOB = {"Pilot": "havaalani", "Gemi Kaptanı": "liman"}


def crew_say(self, key, msg, now=True):
    """Yardımcı konuşur: hem ses hem altyazı."""
    self.sub = [msg, 4.5]
    SES.PLAYER.say(key, head=None, now=now)


def draw_sub(self, s):
    if self.sub and self.sub[1] > 0:
        l = "%s: %s" % (self.mate, self.sub[0])
        w = render(l, 18).get_width() + 36
        panel(s, (W // 2 - w // 2, 136, w, 36), border=GOLD)
        text(s, l, (W // 2, 154), 18, WHITE, center=True)


class Pilot(Jet):
    """Yolcu uçağını sen uçurursun; yanında yardımcı pilot oturur ve istersen devralır."""
    ck = None
    LIFT = 270.

    def __init__(self, to, top):
        super().__init__(to, top)
        toasts.clear()
        self.D = max(90000., self.top / KMH * .6 * 110)
        self.mate = "Yardımcı pilot " + random.choice(NAMES)
        self.auto, self.sub, self.done = False, None, set()
        self.look = [.8, .1]                                  # önce yardımcı pilota bakar
        CAM.first = True
        if Pilot.ck is None:
            loading("Kokpit hazırlanıyor...")
            Pilot.ck = K3.cockpit2_mesh()
            R.bound = None

    def once(self, k, key, msg):
        if k not in self.done:
            self.done.add(k)
            crew_say(self, key, msg)

    def event(self, e):
        super().event(e)
        if e.type == pygame.KEYDOWN and e.key == pygame.K_c and self.land is None:
            self.auto = not self.auto
            crew_say(self, *(("kp_devral", "Kumanda bende kaptanım.") if self.auto else ("kp_sende", "Kumanda sizde kaptanım.")))
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_b:
            set_ui(Menu("Uçuşu bırakalım mı?", [("Uçmaya devam", None), ("Geri dön: " + G.city, self.back)], "%d km kaldı." % self.far()))

    def far(self):
        return self.km * clamp(self.left() / (self.D + 3300), 0, 9)

    def back(self):
        global scene
        scene = Airport()

    def update(self, dt):
        global scene
        self.clk += dt
        self.warn -= dt
        if self.sub:
            self.sub[1] -= dt
        if self.clk > .8:
            self.once("hazir", "kp_hazir", "Kaptanım, kalkışa hazırız. Gaz verebilirsiniz.")
        if self.land is not None:                            # pist göründü, iniş
            self.land += dt
            self.v += (240 - self.v) * min(1, dt * 1.6)
            self.pitch += (-.07 - self.pitch) * dt * 2
            self.roll *= 1 - min(1, dt * 3)
            self.h = max(60, self.h - self.h * .42 * dt)
            self.x += min(self.v, 1500.) / KMH * .6 * dt
            if self.land > 5:
                p = int(JOBS["Pilot"][2] * (1. if not self.auto else .6))
                earn(p)
                G.city = self.to
                G.gps = G.task = G.ticket = None
                G.stars = G.dirty = 0
                G.time += 60
                scene = Airport("ucak")
                SES.PLAYER.say("kp_indik", head=None)
                toast("%s: Güzel iniş kaptanım. +%d luma" % (self.mate, p), GREEN)
                save_game(True)
            return
        k = KEYS()
        gas = k[pygame.K_w] - k[pygame.K_s]
        tx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT]) + self.mx
        ty = k[pygame.K_UP] - k[pygame.K_DOWN] + self.my
        self.mx *= 1 - min(1, dt * 2.2)
        self.my *= 1 - min(1, dt * 2.2)
        if TOUCHY and TOUCH.stick:
            tx, ty = TOUCH.stick[0], -TOUCH.stick[1]
        self.look[0] *= 1 - min(1, dt * .5)
        self.look[1] *= 1 - min(1, dt * .5)
        if self.auto:
            d = (math.atan2(-self.z, self.D - self.x) - self.yaw + math.pi) % (2 * math.pi) - math.pi
            gas, tx, ty = 1, clamp(d * 2.6, -1, 1), clamp((5200 - self.h) / 900 - self.pitch * 4, -1, 1) if self.fly else 1.
        tx, ty = clamp(tx, -1, 1), clamp(ty, -1, 1)
        if gas > 0:
            self.v += self.top / 20 * dt if self.v < self.top else 0
        elif gas < 0:
            self.v -= self.top / 9 * dt
        self.v = clamp(self.v, 220 if self.fly else 0, self.top)
        self.roll += (tx * (.62 if self.fly else 0) - self.roll) * min(1, dt * 1.7)
        if self.v > 100:
            self.once("yuz", "kp_yuz", "Hız yüz.")
        if self.fly:
            self.yaw += self.roll * .42 * dt
            self.pitch = clamp(self.pitch + ty * .42 * dt, -.42, .42)
            if abs(ty) < .08:
                self.pitch *= 1 - min(1, dt * .8)
        elif self.v > self.LIFT:
            self.once("kaldir", "kp_kaldir", "Kalkış hızı. Burnu kaldırın.")
            if ty > .25 or self.x > 4600:
                self.fly, self.pitch = True, .16
        if self.fly and self.h > 240:
            self.once("teker", "kp_teker", "Havalandık. İniş takımları yukarı.")
        if self.h > 4600:
            self.once("seyir", "kp_seyir", "Seyir yüksekliğindeyiz kaptanım.")
        u = self.v / KMH * .6 * dt
        self.x += math.cos(self.yaw) * math.cos(self.pitch) * u
        self.z += math.sin(self.yaw) * math.cos(self.pitch) * u
        if self.fly:
            self.h = clamp(self.h + math.sin(self.pitch) * u * .7, 24., 9000.)
            self.up = getattr(self, "up", False) or self.h > 420
            if self.up and self.h < 380 and self.left() > 12000:
                self.h, self.pitch = max(self.h, 200.), max(self.pitch, .1)
                if self.warn <= 0:
                    self.warn = 6.
                    play("hata")
                    crew_say(self, "kp_alcak", "Dikkat! Çok alçaksınız. Yükselin.")
        elif self.x > 5200:                                  # pist bitti
            self.x, self.v = -3300., 0.
            self.done.discard("yuz")
            toast("Pist bitti! Baştan: gazı bırakma.", RED)
        if self.fly and self.left() < max(9000., self.D * .05):
            self.land = 0.
            crew_say(self, "kp_inis", "Pist göründü kaptanım. İnişe geçiyoruz.")

    def draw3d(self):
        a = Airport.a
        env = E3.Env(sky_time())
        env.lamp = (0., 0., 0.)
        first = CAM.first
        lx, ly = self.look
        if first:
            y, p = self.yaw + lx, self.pitch - ly
            roll = self.roll * math.cos(lx)
        else:
            y, p, roll = self.yaw + lx, self.pitch * .4 - ly, self.roll * .25
        c, n, cp, sp = math.cos(y), math.sin(y), math.cos(p), math.sin(p)
        H = self.h + 46
        if first:
            shake = math.sin(self.clk * 31) * .10 * (0 if self.fly else min(1., self.v / 200))
            cam, look = (0., H + shake, 0.), (100 * c * cp, H + shake + 100 * sp, 100 * n * cp)
        else:
            d = 640 + min(200., self.v * .05)
            cam, look = (-d * c * cp, max(20., H + 130 - d * sp), -d * n * cp), (300 * c * cp, H + 30 + 300 * sp, 300 * n * cp)
        R.begin(cam, look, 72 if first else 62, env, (3500, 13000), self.clk, roll)
        R.draw_sky()
        A = U3.AIR
        base = -14. if self.h < 1500 else 0.
        for i in range(-1, 2):
            for j in range(-1, 2):
                ox, oz = i * A - self.x % A, j * A - self.z % A
                if (ox + A / 2) * c + (oz + A / 2) * n > -A * .75:
                    R.mesh(self.air, ox, base, oz)
                    if self.h > 300:
                        R.mesh(a["clouds"], ox, 2600, oz)
        for px in (0., self.D):
            if abs(px - self.x) < 14000 and abs(self.z) < 12000:
                R.mesh(a["mesh"], px - self.x, 0, 700 - self.z)
        if first:
            inn = E3.Env(sky_time(), indoor=True)
            R.env(inn, (4000, 9000))
            R.mesh6(Pilot.ck, 0, H, 0, self.yaw, self.pitch, self.roll)
        else:
            R.mesh6(a["plane"], 0, self.h - 24, 0, self.yaw, self.pitch, self.roll, (.96, .97, .99))

    def draw(self, s):
        panel(s, (0, 0, W, 60), (18, 20, 30), 225, 0)
        text(s, "%s  >  %s" % (G.city, self.to), (24, 5), 20, GOLD, True)
        text(s, "Kaptan pilotsun" + (", yardımcı pilot uçuruyor" if self.auto else "") + ("" if TOUCHY else "   W/S gaz-fren, fare/oklar yön, C yardımcı pilota ver, B bırak"), (24, 33), 14, GREY)
        text(s, "%d km kaldı" % self.far(), (W - 24, 16), 22, WHITE, True, right=True)
        a = math.atan2(-self.z, self.D - self.x) - self.yaw - math.pi / 2
        x, y = W // 2 + 90, 30
        pygame.draw.polygon(s, GOLD, [(x + math.cos(a + o) * l, y + math.sin(a + o) * l) for o, l in ((0, 24), (2.5, 18), (math.pi, 7), (-2.5, 18))])
        for i, (n, v) in enumerate((("HIZ", (nokta(self.v) if self.v < 1e6 else kisa(self.v)) + " km/sa"), ("YÜKSEKLİK", nokta((self.h - 24) * 1.2) + " m"))):
            panel(s, (W // 2 - 215 + i * 220, 66, 210, 58), alpha=200)
            text(s, n, (W // 2 - 110 + i * 220, 78), 13, GREY, center=True)
            text(s, v, (W // 2 - 110 + i * 220, 102), 26, WHITE, True, center=True)
        draw_sub(self, s)
        if not self.fly and not self.auto and self.land is None:
            text(s, "Gaz ver!" if self.v < self.LIFT else "Burnu kaldır: " + ("çubuğu yukarı it" if TOUCHY else "yukarı ok"), (W // 2, 200), 28, GOLD, True, center=True)
        if self.land is not None:
            panel(s, (0, 0, W, H), (10, 12, 24), int(255 * clamp((self.land - 3.6) / 1.4, 0, 1)), 0)
        phone_peek(s)


class Kaptan(Jet):
    """Gemiyi kaptan köşkünden sen sürersin; yanında ikinci kaptan var."""
    br = wh = None
    ISLES = ((1500, -2300, 520), (4300, 2100, 400), (6900, -1700, 340), (8000, 2900, 560))

    def __init__(self, to, top):
        self.to, self.top = to, float(top)
        self.x = self.z = self.yaw = self.v = self.rud = self.clk = self.warn = self.hit = 0.
        self.lever = 0
        self.f = .8 * max(1., math.log10(max(10., self.top)) / 9)
        self.end = km(G.city, to) * 14000.
        self.mate = "İkinci kaptan " + random.choice(NAMES)
        self.auto, self.sub, self.done, self.dock = False, None, set(), None
        self.fly, self.land = True, None
        self.key = (is_snow(to), CITIES[to]["ev"])
        ferry_mesh(self.key)
        if Kaptan.br is None:
            loading("Kaptan köşkü hazırlanıyor...")
            Kaptan.br, Kaptan.wh = K3.bridge_mesh(), K3.wheel_mesh()
            R.bound = None
        self.ships = [[random.uniform(2500, 12000) + i * 5000, random.choice([-1, 1]) * random.uniform(480, 950), random.uniform(18, 34)] for i in range(3)]
        CAM.first, CAM.yaw, CAM.pitch = True, 0., .06
        self.car = G.car["city"] == G.city

    once = Pilot.once

    def left(self):
        return max(0., self.end - self.x)

    def far(self):
        return self.left() / 14000

    def event(self, e):
        if e.type == pygame.MOUSEMOTION:
            CAM.mouse(e.rel)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_h:
            SES.play("duduk", .7)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_c and self.dock is None:
            self.auto = not self.auto
            crew_say(self, *(("gk_devral", "Dümen bende kaptanım.") if self.auto else ("gk_sende", "Dümen sizde kaptanım.")))
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_b:
            set_ui(Menu("Seferi bırakalım mı?", [("Yola devam", None), ("Geri dön: " + G.city, lambda: go_port())], "Kalan yol: " + yol(self.left() / 14)))

    def pilot(self):
        """İkinci kaptan: rotanın ortasında kalır, gemilerden kaçar."""
        want = 0.
        for x, z, _ in self.ships:
            if -200 < x - self.x < 3200 and abs(z - self.z) < 330:
                want = -260. if z > 0 else 260.
        a = clamp((want - self.z) / 900, -.4, .4)
        return clamp((a - self.yaw) * 5, -1, 1), 1

    def update(self, dt):
        self.clk += dt
        self.warn -= dt
        self.hit -= dt
        if self.sub:
            self.sub[1] -= dt
        if self.clk > .8:
            self.once("hazir", "gk_hazir", "Kaptanım, halatlar çözüldü. Yola çıkabiliriz.")
        CAM.keys(0)
        if self.dock is not None:                            # yanaşma: rıhtıma süzülür
            self.dock += dt
            rem = self.end - self.x
            self.v = max(3., min(self.v, rem * KMH * .55 + 2))
            self.x += self.v / KMH * dt
            self.z += (0. - self.z) * min(1, dt * .8)
            self.yaw += (0. - self.yaw) * min(1, dt * .9)
            self.rud *= 1 - min(1, dt * 2)
            if rem < 25 or self.dock > 14:
                p = int(JOBS["Gemi Kaptanı"][2] * (1. if not self.auto else .6))
                earn(p)
                G.city = self.to
                G.gps = G.task = None
                G.stars = G.dirty = 0
                G.time += 120
                SES.play("duduk", .6)
                go_port(self.car)
                SES.PLAYER.say("gk_yanas", head=None)
                toast("%s: Yanaştık kaptanım, halatlar bağlandı. +%d luma" % (self.mate, p), GREEN)
                save_game(True)
            return
        k = KEYS()
        dx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        if TOUCHY and TOUCH.stick:
            dx = TOUCH.stick[0]
        self.lever = (k[pygame.K_w] or k[pygame.K_UP]) - (k[pygame.K_s] or k[pygame.K_DOWN] or k[pygame.K_SPACE])
        if self.auto:
            dx, self.lever = self.pilot()
        lo = min(self.top, 1000.)
        if self.lever > 0:
            self.v += (max(lo, 20.) / 9 * max(.12, 1.1 - self.v / lo) + max(0., self.v - 700) * self.f * (self.top > 1000)) * dt
        elif self.lever < 0:
            self.v -= (max(6., lo / 6) + max(0., self.v - 1000) * self.f) * dt
        else:
            self.v -= self.v / 45 * dt
        self.v = clamp(self.v, 0, self.top)
        self.rud += (dx - self.rud) * min(1, dt * 1.6)
        self.yaw = clamp(self.yaw + self.rud * .2 * min(1., self.v / 14) * dt, -1.1, 1.1)
        if abs(dx) < .1 and not self.auto:
            self.yaw *= 1 - min(1, dt * .12)                 # rota kendiliğinden biraz düzelir
        u = self.v / KMH * dt
        self.x = max(0., self.x + math.cos(self.yaw) * u)
        self.z += math.sin(self.yaw) * min(u, 400 * dt)
        if self.x < 1300 and self.z > 0:                     # kalkış rıhtımına girme
            self.z = 0.
        if abs(self.z) > 3700:
            self.z, self.yaw = clamp(self.z, -3700, 3700), self.yaw * .5
        if abs(self.z) > 1000 and self.warn <= 0:
            self.warn = 14.
            crew_say(self, "gk_yol", "Dikkat kaptanım! Rotadan çıkıyoruz.")
        for q in self.ships:
            q[0] -= q[2] / KMH * dt
            d = q[0] - self.x
            if d < -3000:
                q[:] = [self.x + random.uniform(9000, 16000), random.choice([-1, 1]) * random.uniform(480, 950), random.uniform(18, 34)]
            if 900 < d < 3000 and abs(q[1] - self.z) < 260 and self.warn <= 0 and self.v < 1000:
                self.warn = 12.
                crew_say(self, "gk_gemi", "Dikkat! İleride gemi var.")
                SES.play("duduk", .4)
            if abs(d) < 860 and abs(q[1] - self.z) < 190 and self.v < 1000:
                self.bump(1 if self.z > q[1] else -1)
        if self.v < 1000:
            for ix, iz, r in self.ISLES:
                d = (self.x % G3.COAST) - ix
                if math.hypot(d, (self.z - iz) * 1.3) < r + 120:
                    self.bump(-1 if iz > self.z else 1)
        if self.left() < max(2600., self.v / KMH * 6):
            self.once("liman", "gk_liman", "Liman göründü kaptanım. Yavaşlıyoruz.")
        if self.left() < max(1500., min(self.v, 600.) / KMH * 3.2):
            self.dock = 0.
            self.v = min(self.v, 400.)
            self.x = max(self.x, self.end - 5200)

    def bump(self, way):
        self.z += way * 14
        if self.hit <= 0:
            self.hit = 5.
            self.v *= .15
            G.hp = max(5, G.hp - 5)
            play("hata")
            crew_say(self, "gk_carp", "Çarptık! Yavaşlayın.")

    def draw3d(self):
        a = Ferry.m
        out = E3.Env(sky_time(), self.key[0])
        out.lamp = tuple(q * .5 for q in out.lamp)
        c, n = math.cos(self.yaw), math.sin(self.yaw)
        dip = math.sin(self.clk * .9) * 1.4
        if CAM.first:
            bx, bz, bh = 184., 0., 66.
            ex, ez = bx * c - bz * n, self.z + bx * n + bz * c
            y, p = self.yaw + clamp(CAM.yaw, -2.4, 2.4), clamp(CAM.pitch, -.6, .8)
            cam = (ex, bh, ez)
            look = (ex + math.cos(y) * math.cos(p) * 50, bh - math.sin(p) * 50, ez + math.sin(y) * math.cos(p) * 50)
        else:
            y, p = self.yaw + CAM.yaw, clamp(CAM.pitch + .12, .02, 1.2)
            cam = (-math.cos(y) * 1150 * math.cos(p), 90 + 1150 * math.sin(p), self.z - math.sin(y) * 1150 * math.cos(p))
            look = (120 * c, 40, self.z + 120 * n)
        R.sea = self.x % 1000
        R.begin(cam, look, 68, out, (5000, 13500), self.clk, math.sin(self.clk * .7) * .010 + self.rud * .02)
        R.draw_sky()
        sea = G3.SEA + dip
        R.mesh(a["sea"], 0, sea)
        L = G3.COAST
        o = -(self.x % L)
        for k in range(-1, 3):
            if o + k * L < 13500 and (self.x > 6000 or k > 0) and (self.left() > 9000 or k < 0):
                R.mesh(a["coast"], o + k * L, sea)
        port = -self.x if self.x < 14000 else self.left() if self.left() < 14000 else None
        if port is not None:
            R.mesh(a["port"], port, dip)
        for x, z, _ in self.ships:
            if abs(x - self.x) < 11000:
                R.mesh(a["ship"], x - self.x, dip * .6, z, math.pi)
        if self.v > 2:
            R.mesh(a["wake"], 0, sea + 1.4, self.z, self.yaw)
        R.mesh(a["ship"], 0, 0, self.z, self.yaw)
        R.mesh6(a["flag"], -424 * c, 23, self.z - 424 * n, self.yaw + math.sin(self.clk * 3) * .18)
        for i in range(5):                                   # martılar
            t = self.clk * (.22 + i * .05) + i * 2
            gx, gz, gy = 260 + math.cos(t) * (120 + i * 40), self.z + math.sin(t) * 190, 100 + i * 9 + math.sin(self.clk + i) * 8
            f, w = math.sin(self.clk * 7 + i * 2) * .5, math.atan2(math.cos(t), -math.sin(t))
            R.mesh(a["gull"], gx, gy, gz, w)
            R.mesh6(a["wing"], gx, gy, gz, w, 0, -f)
            R.mesh6(a["wing"], gx, gy, gz, w + math.pi, 0, -f)
        if CAM.first:
            R.env(E3.Env(sky_time(), indoor=True), (4000, 9000))
            R.mesh(Kaptan.br, ex, bh, ez, self.yaw)
            at = lambda x, z: (ex + x * c - z * n, ez + x * n + z * c)
            x, z = at(9, 0)
            R.mesh6(Kaptan.wh, x, bh - 8.5, z, self.yaw, 0, self.rud * 2.6)
            x, z = at(4, 20)
            R.person(3, KAPPAL, x, bh - 22, z, self.yaw - .25)
            x, z = at(-24, -20)
            R.person(1, KAPPAL, x, bh - 22, z, self.yaw + math.pi * .85)

    def draw(self, s):
        panel(s, (0, 0, W, 60), (18, 20, 30), 225, 0)
        text(s, "%s  >  %s" % (G.city, self.to), (24, 5), 20, GOLD, True)
        text(s, "Gemi kaptanısın" + (", dümen ikinci kaptanda" if self.auto else "") + ("" if TOUCHY else "   W ileri, S yavaşla, A/D dümen, C ikinci kaptana ver, H düdük, B bırak"), (24, 33), 14, GREY)
        text(s, "Kalan " + yol(self.left() / 14), (W // 2 + 110, 30), 24, WHITE, True, center=True)
        text(s, nokta(self.v) + " km/sa", (W - 24, 5), 22, WHITE, True, right=True)
        if self.v > 3:
            t = self.left() / 14 / (self.v / 3.6)
            text(s, "Varış " + (countdown(t) if t < 1e6 else "çok sonra"), (W - 24, 34), 15, GREY, right=True)
        q = pygame.Rect(W // 2 - 110, H - 86 if not TOUCHY else 72, 220, 26)      # rota göstergesi: ortada kal
        panel(s, q.inflate(12, 12), alpha=190, radius=10)
        pygame.draw.line(s, GREY, (q.centerx, q.y), (q.centerx, q.bottom), 2)
        for x, z, _ in self.ships:
            if 0 < x - self.x < 6000:
                pygame.draw.circle(s, RED, (int(q.centerx + clamp(z / 1400, -1, 1) * 104), q.centery), 5)
        x = q.centerx + clamp(self.z / 1400, -1, 1) * 104
        pygame.draw.polygon(s, GREEN if abs(self.z) < 1000 else RED, [(x - 8, q.bottom - 4), (x + 8, q.bottom - 4), (x + self.yaw * 10, q.y + 3)])
        draw_sub(self, s)
        if self.dock is not None:
            text(s, "Yanaşılıyor...", (W // 2, 200), 28, GOLD, True, center=True)
        elif self.v < 1 and not self.auto and self.x < 10:
            text(s, "Yol ver!", (W // 2, 200), 28, GOLD, True, center=True)
        phone_peek(s)


def ferry_mesh(key):
    """Feribot ve kaptan sahnesinin ortak modelleri."""
    if Ferry.m is None or Ferry.m["key"] != key:
        loading("Gemi hazırlanıyor...")
        if Ferry.m is None:
            g, w = G3.gull_mesh()
            Ferry.m = dict(ship=G3.ship_mesh(), sea=G3.water_mesh(), wake=G3.wake_mesh(), flag=G3.flag_mesh(), bridge=G3.gangway_mesh(), gull=g, wing=w)
        else:
            for q in ("coast", "port"):
                Ferry.m[q].free()
        Ferry.m.update(key=key, coast=G3.coast_mesh(*key), port=G3.harbor_mesh(*key))
        R.bound = None


def be_pilot():
    """Kaptan pilot: şehir ve hız seç."""
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Zaten yoldasın.", RED)

    def go(c, v):
        global scene
        if isinstance(scene, City):
            scene.store_car()
        scene = Pilot(c, max(320, v))
    set_ui(CityGrid("Kaptan pilot: nereye uçuyoruz?", lambda c: set_ui(TimePicker("Uçak en çok kaç km/sa uçsun?", lambda _, v: go(c, v), None, 850, True)), None, True, skip=G.city))


def be_captain():
    """Gemi kaptanı: liman ve hız seç."""
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Zaten yoldasın.", RED)
    if G.city not in KIYI:
        return toast("%s kıyıda değil, gemi yok. Kıyıdaki bir yere git." % G.city, RED)

    def go(c, v):
        global scene
        if isinstance(scene, City):
            scene.store_car()
        scene = Kaptan(c, max(10, v))
    set_ui(CityGrid("Gemi kaptanı: hangi limana?", lambda c: set_ui(TimePicker("Gemi en çok kaç km/sa gitsin? Yol %s." % yol(km(G.city, c) * 1000), lambda _, v: go(c, v), None, 40, True)), None, True, skip=G.city, uygun=port_ok))


# ------------------------------------------------------------------ çok oyunculu
NET = ag.Net()
MPSET = os.path.join(os.path.dirname(SAVE), "velanya_oda.json")
MP = dict(ad="", oda="", son="", sifre={})
_ghost = {}                          # başka oyuncuların ekrandaki yumuşatılmış yeri


def mp_load():
    try:
        with open(MPSET, encoding="utf-8") as f:
            d = json.load(f)
        MP.update(ad=str(d.get("ad", ""))[:14], oda=str(d.get("oda", ""))[:20], son=str(d.get("son", ""))[:20], sifre=dict(d.get("sifre", {})))
    except (OSError, ValueError, TypeError):
        pass


def mp_save():
    try:
        with open(MPSET, "w", encoding="utf-8") as f:
            json.dump(MP, f, ensure_ascii=False)
    except OSError:
        pass


mp_load()


class TextInput:
    """Yazı kutusu: klavyeyle ya da ekrandaki tuşlarla."""
    ABC = ["1234567890", "qwertyuıopğü", "asdfghjklşi", "zxcvbnmöç._-"]
    NUM = ["123", "456", "789", ".0"]

    def __init__(self, title, value, done, back=None, limit=14, ip=False, hint="", num=False):
        self.title, self.v, self.done, self.back, self.limit, self.ip, self.hint = title, value, done, back, limit, ip, hint
        self.ip, self.num = ip or num, num                     # rakam tuşları
        self.up = not value and not self.ip

    def keys(self):
        rows = ["123", "456", "789", "0"] if self.num else self.NUM if self.ip else self.ABC
        w = min(86, (W - 40) // max(len(r) for r in rows))
        out = []
        for j, r in enumerate(rows):
            x0 = W // 2 - len(r) * w // 2
            out += [(c, pygame.Rect(x0 + i * w + 2, 210 + j * 72, w - 5, 67)) for i, c in enumerate(r)]
        y = 210 + len(rows) * 72
        out.append(("SİL", pygame.Rect(W // 2 - 390, y, 140, 62)))
        if not self.ip:
            out.append(("BÜYÜK" if not self.up else "küçük", pygame.Rect(W // 2 - 242, y, 140, 62)))
            out.append(("BOŞLUK", pygame.Rect(W // 2 - 94, y, 270, 62)))
        out.append(("TAMAM", pygame.Rect(W // 2 + 184, y, 206, 62)))
        return out

    def cap(self, c):
        return {"i": "İ", "ı": "I"}.get(c, c.upper()) if self.up and not self.ip else c

    def put(self, c):
        ok = c in "0123456789" if self.num else c in "0123456789." if self.ip else c.isprintable()
        if c and ok and len(self.v) < self.limit:
            self.v += c
            self.up = False

    def press(self, k):
        if k == "SİL":
            self.v = self.v[:-1]
        elif k == "BOŞLUK":
            self.put(" ")
        elif k in ("BÜYÜK", "küçük"):
            self.up = not self.up
        elif k == "TAMAM":
            set_ui(None)
            self.done(self.v.strip())
        else:
            self.put(self.cap(k))

    def update(self, dt):
        pass

    def event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                set_ui(None)
                if self.back:
                    self.back()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.press("TAMAM")
            elif e.key == pygame.K_BACKSPACE:
                self.press("SİL")
            elif len(e.unicode) == 1:
                self.put(e.unicode)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for k, r in self.keys():
                if r.collidepoint(e.pos):
                    play("ok")
                    return self.press(k)

    def draw(self, s):
        panel(s, (8, 8, W - 16, H - 16), alpha=246, border=GOLD)
        text(s, self.title, (W // 2, 42), 26, GOLD, True, center=True)
        text(s, self.hint, (W // 2, 76), 15, GREY, center=True)
        b = pygame.Rect(W // 2 - 260, 104, 520, 66)
        pygame.draw.rect(s, (44, 51, 78), b, border_radius=12)
        pygame.draw.rect(s, GOLD, b, 2, border_radius=12)
        l, size = "{:,}".format(int(self.v)).replace(",", ".") if self.num and self.v else self.v, 32
        while size > 9 and font(size, True).size(l)[0] > b.w - 24:
            size -= 1
        text(s, l + ("|" if pygame.time.get_ticks() // 500 % 2 else " "), b.center, size, WHITE, True, center=True)
        for k, r in self.keys():
            pygame.draw.rect(s, (60, 140, 90) if k == "TAMAM" else (130, 65, 70) if k == "SİL" else (74, 88, 135), r, border_radius=10)
            text(s, k if len(k) > 1 else self.cap(k), r.center, 20 if len(k) > 1 else 28, WHITE, True, center=True)


def mp_need_name(then):
    """Kullanıcı adı yoksa önce onu sorar."""
    if MP["ad"]:
        return then()

    def done(v):
        if not v:
            toast("Bir kullanıcı adı yaz.", RED)
            return mp_need_name(then)
        MP["ad"] = ag.clean_name(v)
        mp_save()
        then()
    set_ui(TextInput("Kullanıcı adın ne olsun?", "", done, mp_menu, hint="Arkadaşların seni bu adla görecek. Gerçek soyadını yazma."))


def mp_join(room, pw=None):
    toast("\"%s\" odasına bağlanılıyor..." % room, GOLD)
    NET.join(room, MP["ad"], str(MP["sifre"].get(ag.duz(room), "")) if pw is None else pw)


def mp_ask_pw(room, why=""):
    set_ui(TextInput("\"%s\" odasının şifresi" % room, "", lambda v: mp_join(room, v) if v else mp_menu(), mp_menu, 16, hint=why or "Bu oda şifreli."))


def mp_create():
    def room(v):
        MP["oda"] = ag.clean_room(v) or MP["ad"] + " odası"
        set_ui(TextInput("\"%s\" odasına şifre koy" % MP["oda"], "", done, mp_create, 16,
                         hint="Başka yerde kullandığın bir şifreyi yazma. Boş bırakırsan adını bilen herkes girer."))

    def done(pw):
        mp_save()
        toast("\"%s\" odası açılıyor..." % MP["oda"], GOLD)
        NET.create(MP["ad"], pw, MP["oda"])
    set_ui(TextInput("Odanın adı ne olsun?", MP["oda"], room, mp_menu, 20, hint="Ne istersen yaz. Arkadaşların katılırken aynı adı yazacak."))


def mp_ours():
    """Bizim Oda: oyunu açan herkesin buluştuğu ortak oda."""
    mp_join(ag.BIZIM, "")


def mp_other():
    def done(v):
        v = ag.clean_room(v)
        if not v:
            return mp_menu()
        MP["son"] = v
        mp_save()
        mp_join(v)
    set_ui(TextInput("Katılacağın odanın adı", MP["son"], done, mp_menu, 20, hint="Arkadaşın ne yazdıysa onu yaz. Büyük küçük harf fark etmez."))


def mp_place(q):
    """Oyuncunun yerini okunur yazar."""
    k, _, c = q["yer"].partition(":")
    return {"sehir": c, "istasyon": c + " istasyonu", "hava": c + " havalimanı", "tren": "trende", "ucak": "uçakta", "gemi": "gemide", "araba": "araba yolunda", "kaptan": "kaptanlık yapıyor", "jet": "savaş uçağında", "kabin": "tren sürüyor"}.get(k, "menüde")


def mp_menu():
    if NET.on:
        o = [("%s (%s)" % (q["ad"], mp_place(q)), (lambda i=i: mp_goto(i)), "Yanına git") for i, q in sorted(NET.players.items())]
        info = "Oda: %s\nAdın: %s   Kişi: %d" % (NET.room, NET.ad, len(NET.players) + 1)
        info += "\nArkadaşların katılırken yazsın: %s" % NET.room

        def out():
            NET.leave()
            _ghost.clear()
            toast("Odadan çıktın.")
        return set_ui(Menu("Çok oyunculu", o + [("Odadan çık", out)], info))

    def name():
        def done(v):
            if v:
                MP["ad"] = ag.clean_name(v)
                mp_save()
            mp_menu()
        set_ui(TextInput("Kullanıcı adı", MP["ad"], done, mp_menu, hint="Arkadaşların seni bu adla görecek. Gerçek soyadını yazma."))
    set_ui(Menu("Çok oyunculu", [("Bizim Oda'ya katıl", lambda: mp_need_name(mp_ours), "herkese açık"), ("Oda oluştur", lambda: mp_need_name(mp_create), "şifreli"),
                                 ("Odaya katıl", lambda: mp_need_name(mp_other), "adını yaz"), ("Kullanıcı adı", name, MP["ad"] or "yaz")],
                "İnternetten oynanır, aynı Wi-Fi gerekmez.\nAynı oda adını yazan herkes buluşur."))


def mp_goto(i):
    """Arkadaşının yanına ışınlan."""
    global scene
    q = NET.players.get(i)
    k, _, c = (q or {}).get("yer", "").partition(":")
    if k not in ("sehir", "istasyon", "hava") or c not in CITIES:
        return toast("Şu an yanına gidilemez, yolculukta ya da menüde.", RED)
    if isinstance(scene, (Train, Cab, Jet, Road)):
        return toast("Önce yolculuğun bitsin.", RED)
    if isinstance(scene, City):
        scene.store_car()
    G.city, G.gps, G.task = c, None, None
    if k == "sehir":
        scene = City((q["x"] + 16, q["y"] + 10))
    elif k == "istasyon":
        scene = Station()
        scene.x, scene.y = clamp(q["x"] + 14, 16, 1056), clamp(q["y"], 224, 620)
    else:
        scene = Airport()
        scene.x, scene.y = clamp(q["x"] + 14, -700, 2300), clamp(q["y"], -530, 48)
    play("bilet")
    toast("%s yanındasın!" % q["ad"], GREEN)


def mp_key():
    """Aynı yazıya sahip oyuncular birbirini görür."""
    s = scene
    if isinstance(s, City):
        return "sehir:" + G.city
    if isinstance(s, Station):
        return "istasyon:" + G.city
    if isinstance(s, Airport):
        return "hava:" + G.city
    if isinstance(s, Train):
        return "%s:%s>%s" % ("ucak" if isinstance(s, Flight) else "gemi" if isinstance(s, Ferry) else "tren", s.t["from"], s.t["to"])
    return "kaptan:" if isinstance(s, (Pilot, Kaptan)) else "jet:" if isinstance(s, Jet) else "kabin:" if isinstance(s, Cab) else "araba:" if isinstance(s, Road) else ""


def mp_mine():
    """Kendi durumum."""
    s, d = scene, dict(yer=mp_key(), k=0)
    if isinstance(s, City) and (s.drive or s.ride):
        c = s.drive or s.ride
        d.update(x=round(c.x, 1), y=round(c.y, 1), a=round(c.ang, 3), car=c.model, col=list(c.color))
    elif isinstance(s, Train):
        p = s.sit or (s.x, s.z)
        d.update(x=round(p[0], 1), y=round(p[1], 1), a=round(s.facing(s.sit) if s.sit else s.ang, 3), sit=1 if s.sit else 0)
    elif hasattr(s, "ang"):
        d.update(x=round(s.x, 1), y=round(s.y, 1), a=round(s.ang, 3))
    if NET.host:
        d["t"] = round(G.time, 1)
    return d


def mp_tick(dt):
    """Her karede: olaylar, yer gönderme, arkadaşların hareketini yumuşatma."""
    for e in NET.poll():
        if e[0] == "ok":
            MP["sifre"][ag.duz(e[2])] = e[3]
            mp_save()
            play("bilet")
            toast("%s: bağlandın! %s" % (e[1], "Odada %d kişi daha var." % e[4] if e[4] else "Şu an tek sensin."), GREEN)
            if not e[4]:
                toast("Arkadaşların katılırken yazsın: %s" % NET.room, GOLD)
            if isinstance(scene, Title):                     # başlıktaysa oyuna gir
                scene.cont() if os.path.exists(SAVE) else scene.new()
        elif e[0] == "sifre":
            if len(e) > 2:
                toast(e[2], RED)
            mp_ask_pw(e[1], e[2] if len(e) > 2 else "")
        elif e[0] == "hata":
            _ghost.clear()
            play("hata")
            toast(e[1], RED)
        elif e[0] == "uyari":
            toast(e[1], GOLD)
        else:
            play("ok")
            toast(e[1] + (" odaya girdi." if e[0] == "gir" else " odadan çıktı."), GREEN if e[0] == "gir" else GREY)
    if not NET.on:
        _yerler.clear()
        return
    NET.send(mp_mine())
    if NET.time is not None and not NET.host and not isinstance(scene, Title):    # gece ve gündüz herkeste aynı
        d = (NET.time - G.time + 720) % 1440 - 720
        if abs(d) > 4:
            G.time = (G.time + d) % 1440
    pl = NET.players
    for i in list(_ghost):
        if i not in pl:
            del _ghost[i]
    for i, q in pl.items():
        g = _ghost.get(i)
        if not g or g["yer"] != q["yer"] or abs(g["x"] - q["x"]) + abs(g["y"] - q["y"]) > 400:
            r = random.Random(q["ad"])
            g = _ghost[i] = dict(yer=q["yer"], x=q["x"], y=q["y"], a=q["a"], walk=0., amp=0., v=0.,
                                 pal=make_pal((r.choice(SHIRTS), r.choice(SKINS), r.choice(HAIRS)), r.choice(PANTS), r.choice(SHOES)), kind=r.randrange(5))
        k = min(1, dt * 10)
        dx, dy = (q["x"] - g["x"]) * k, (q["y"] - g["y"]) * k
        g["x"] += dx
        g["y"] += dy
        g["a"] = turn(g["a"], q["a"], k)
        v = math.hypot(dx, dy) / max(dt, .001)
        g["v"] += (v - g["v"]) * min(1, dt * 8)
        g["amp"] = clamp(g["v"] / RUN, 0, 1) ** .7 if g["v"] > 3 else 0.
        g["walk"] += dt * g["v"] * (.30 if g["v"] < 60 else .20)
    _yerler[:] = [(g["x"], g["y"]) for q, g in mp_here() if not q["car"]]
    mp_it(dt)


def mp_here():
    """Benimle aynı yerdeki oyuncular."""
    key = mp_key()
    return [(q, _ghost[i]) for i, q in NET.players.items() if key and q["yer"] == key and i in _ghost] if NET.on else []


def mp_bos(x, y):
    """Orada arkadaşın yoksa True: yolcu ve yayalar her cihazda ayrı, arkadaşının içinde durmasınlar."""
    return all((x - a) ** 2 + (y - b) ** 2 > 42 for a, b in _yerler)


def npc_person(kind, pal, x, y, z, *a, **k):
    if not _yerler or pal is MYPAL or mp_bos(x, z):
        _person(kind, pal, x, y, z, *a, **k)


_yerler = []                         # benimle aynı yerdeki arkadaşların yeri
_person, R.person = R.person, npc_person


def mp_it(dt):
    """Trende, uçakta, gemide herkes aynı kapıdan biner: iç içe duranlar yavaşça ayrılır."""
    s = scene
    if not isinstance(s, Train) or s.sit or DUVAR[0]:
        return
    for i, q in NET.players.items():
        g = _ghost.get(i)
        if not g or q["sit"] or q["yer"] != mp_key():
            continue
        dx, dz = s.x - g["x"], s.z - g["y"]
        d = math.hypot(dx, dz)
        if d >= 11:
            continue
        if d < .5:                                           # tam üst üste: biri öne, biri arkaya
            dx, dz, d = (1. if NET.id > i else -1.), .3, 1.
        k = min(11 - d, 30 * dt) / d
        x, z = s.x + dx * k, s.z + dz * k
        if isinstance(s, Ferry):
            if not s.blocked(x, s.z):
                s.x = x
            if not s.blocked(s.x, z):
                s.z = z
        else:
            w = 9 if 424 < x < 836 and s.LEN > 900 else s.WID
            s.x, s.z = clamp(x, 14, s.LEN - 14), clamp(z, -w, w)


def mp_draw3d(h=lambda x, y: 0.):
    l = mp_here()
    s = scene
    if CAM.first or getattr(s, "sit", None):                 # gözüm arkadaşımın kafasının içinde kalmasın
        me = (getattr(s, "sit", None) or (s.x, s.z)) if isinstance(s, Train) else (getattr(s, "x", 9e9), getattr(s, "y", 9e9))
        l = [(q, g) for q, g in l if q["car"] or dist(me, (g["x"], g["y"])) > 6]
    if not l:
        return
    R.shadows([(g["x"], h(g["x"], g["y"]) + .1, g["y"], *((38, 19) if q["car"] else (9, 9)), g["a"]) for q, g in l if not q["sit"]])
    for q, g in l:
        if q["car"]:
            R.mesh(R.car(q["car"]), g["x"], h(g["x"], g["y"]), g["y"], g["a"], [v / 255 for v in q["col"]])
        else:
            o = 1.4 if q["sit"] else 0.                      # koltuğa yaslansın
            _person(g["kind"], g["pal"], g["x"] - o * math.cos(g["a"]), h(g["x"], g["y"]), g["y"] - o * math.sin(g["a"]), g["a"], g["walk"], g["amp"], sit=1. if q["sit"] else 0.)


def mp_names(s):
    """Başlarının üstünde kullanıcı adları."""
    for q, g in mp_here():
        bubble(s, (g["x"], 36 if q["car"] else 31, g["y"]), q["ad"])
    if NET.on:
        l = "%s, %d kişi" % (NET.room, len(NET.players) + 1)
        x, y = (12, H - 118) if not TOUCHY else (262, 90)
        panel(s, (x, y, render(l, 14).get_width() + 20, 26), radius=8)
        text(s, l, (x + 10, y + 4), 14, GREEN)


BARISTA = make_pal(((150, 90, 60), SKINS[1], HAIRS[2]), PANTS[1], SHOES[0])


# ------------------------------------------------------------------ giriş
HELP = ("Sol çubuk: yürü, arabada direksiyon       Ekranı kaydır: etrafa bak\n"
        "KOŞ: koşmayı aç / kapat       Sarı düğme: konuş, gir, al       BİN: arabaya bin\n"
        "HARİTA: dokunduğun yere ışınlan       TELEFON: alttaki uca dokun       GÖZ: kamera")


GUN = guncel.Guncel(os.path.dirname(SAVE))


class GuncelUI:
    """Güncelleme ekranı: sürümler, yenilikler, indirme çubuğu, tek büyük düğme."""

    def __init__(self, back=None):
        self.back, self.t = back, 0.
        GuncelUI.gordu = True
        self.rect = pygame.Rect(W // 2 - 300, H // 2 - 215, 600, 430)
        if GUN.durum in ("bos", "guncel", "hata"):
            GUN.bak()

    def dugme(self):
        """(yazı, iş) ya da None"""
        return {"guncel": ("Tekrar bak", GUN.bak), "yeni": ("Güncelle", GUN.indir), "iniyor": ("Vazgeç", GUN.vazgec),
                "hazir": ("Kur", self.kur), "hata": ("Tekrar dene", self.tekrar)}.get(GUN.durum)

    def tekrar(self):
        (GUN.indir if GUN.yeni > SURUM else GUN.bak)()

    def kur(self):
        if not isinstance(scene, Title):
            save_game(True)
        if GUN.kur():
            GUN.yeniden()
            quit_game()

    def but(self):
        return pygame.Rect(self.rect.centerx - 150, self.rect.bottom - 80, 300, 58)

    def close(self):
        set_ui(self.back() if self.back else None)

    def event(self, e):
        d = self.dugme()
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.close()
            elif d and e.key in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE) and GUN.durum != "iniyor":
                d[1]()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if d and self.but().collidepoint(e.pos):
                play("ok")
                d[1]()
            elif not self.rect.inflate(30, 60).collidepoint(e.pos):
                self.close()

    def update(self, dt):
        self.t += dt
        self.rect.center = W // 2, H // 2
        if self.eski == "iniyor" and GUN.durum == "hazir":   # indi: kurulum kendiliğinden açılır
            self.eski = "hazir"
            return self.kur()
        self.eski = GUN.durum

    eski = ""
    gordu = False                                            # bu açılışta görüldü mü

    def draw(self, s):
        r, d = self.rect, GUN.durum
        panel(s, r, border=GOLD, alpha=245)
        text(s, "Güncelleme", (r.x + 28, r.y + 20), 30, GOLD, True)
        text(s, "Sendeki sürüm", (r.x + 28, r.y + 74), 17, (205, 210, 225))
        text(s, "1.0.%d" % SURUM, (r.x + 28, r.y + 96), 26, WHITE, True)
        if GUN.yeni:
            text(s, "En yeni sürüm", (r.x + 310, r.y + 74), 17, (205, 210, 225))
            text(s, "1.0.%d" % GUN.yeni, (r.x + 310, r.y + 96), 26, GREEN if GUN.yeni > SURUM else WHITE, True)
        y, msg, c = r.y + 148, "", WHITE
        if d in ("bos", "bakiyor"):
            msg = "Yeni sürüm var mı diye bakıyorum" + "." * (1 + int(self.t * 2) % 3)
        elif d == "guncel":
            msg, c = "Oyunun güncel, yapacak bir şey yok.", GREEN
        elif d == "hata":
            msg, c = GUN.mesaj, (255, 170, 120)
        elif d == "yeni":
            msg = "Yeni sürüm var!" + (" (%d MB)" % round(GUN.boy / 1e6) if GUN.boy else "") + ("\nYenilikler: " + GUN.notlar if GUN.notlar else "")
        elif d == "hazir":
            msg = "İndi. Kur'a bas, açılan pencerede Güncelle'ye bas.\nAndroid izin isterse \"Bu kaynağa izin ver\"i aç ve geri gel. Kayıtlı oyunun silinmez." if ANDROID else "İndi. Kur'a basınca oyun kapanıp yeni sürümle açılır."
        elif d == "iniyor":
            msg = "İnternet kesildi, gelince kaldığı yerden sürecek" + "." * (1 + int(self.t * 2) % 3) if GUN.bekle else "İndiriliyor, bu ekranı kapatsan da sürer."
        for n, l in enumerate(wrap(msg, 18, r.w - 56)[:6]):
            text(s, l, (r.x + 28, y + n * 26), 18, c)
        if d == "iniyor":
            k = clamp(GUN.inen / GUN.toplam, 0, 1) if GUN.toplam else 0
            b = pygame.Rect(r.x + 28, r.y + 210, r.w - 56, 30)
            pygame.draw.rect(s, (44, 51, 78), b, border_radius=10)
            if k > .02:
                pygame.draw.rect(s, GREEN, (b.x, b.y, int(b.w * k), b.h), border_radius=10)
            text(s, "%%%d" % (k * 100) if GUN.toplam else "...", b.center, 18, WHITE, True, center=True)
            text(s, "%.1f / %.1f MB" % (GUN.inen / 1e6, GUN.toplam / 1e6) if GUN.toplam else "%.1f MB" % (GUN.inen / 1e6), (b.x, b.bottom + 8), 17, (205, 210, 225))
            if GUN.hiz and not GUN.bekle:
                text(s, "%.1f MB/sn" % (GUN.hiz / 1e6), (b.right, b.bottom + 8), 17, (205, 210, 225), right=True)
        q = self.dugme()
        if q:
            b = self.but()
            pygame.draw.rect(s, (150, 60, 60) if d == "iniyor" else (45, 130, 75) if d in ("yeni", "hazir") else (74, 88, 135), b, border_radius=14)
            text(s, q[0], b.center, 24, WHITE, True, center=True)


def yeni_var():
    return GUN.durum in ("yeni", "hazir", "iniyor")


class Title:
    def __init__(self):
        self.t = 0.
        (self.g, G.city), h = (G.city, "Lumadoma"), G.home
        G.home = "Lumadoma"
        self.c = City()
        G.city, G.home = self.g, h

    def buttons(self):
        o = [("Yeni oyun", self.new), ("Çok oyunculu", mp_menu)]
        if os.path.exists(SAVE):
            o.insert(0, ("Devam et", self.cont))
        o += [("Güncelleme" + (" (yeni!)" if yeni_var() else ""), lambda: set_ui(GuncelUI())), ("Çıkış", quit_game)]
        return [(n, f, pygame.Rect(W // 2 - 130, 244 + i * 58, 260, 48)) for i, (n, f) in enumerate(o)]

    def new(self):
        def grid(tr):
            set_ui(CityGrid("Hangi şehirde yaşamak istersin?", self.start, self.new, tr=tr, ilce=tr))
        set_ui(Menu("Hangi ülkede yaşamak istersin?", [("Türkiye", lambda: grid(True), "81 şehir"), ("Velanya", lambda: grid(False), "5 şehir")],
                    "İstediğin zaman uçakla öbür ülkeye geçebilirsin."))

    def start(self, c):
        global G, scene
        G = State()
        G.city = G.home = G.car["city"] = c
        new_listings()
        scene = City()
        set_ui(Menu(c + (" ilçesine" if ", " in c else " şehrine") + " hoş geldin!", [("Başla", None)],
                    "Her şey ücretsiz, kapıda bir Kita Mini var. Haritada İ: iş, T: tren, U: havalimanı, L: liman, K: kahve. Telefonda oBilet'ten saatli bilet alabilirsin. "
                    "PS1'den PS6'ya, Xbox 360'a kadar konsollar telefonundaki 2. El uygulamasında.\n" + HELP.replace("       ", "\n")))

    def cont(self):
        global scene
        if load_game():
            if getattr(G, "trip", None):                     # yolculuk kaldığı yerden sürer
                scene = {"ucak": Flight, "gemi": Ferry}.get(ticket_kind(G.trip), Train)(G.trip)
            else:
                scene = City((G.px, G.py) if hasattr(G, "px") else None)
        else:
            toast("Kayıt okunamadı.", RED)

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for n, f, r in self.buttons():
                if r.collidepoint(e.pos):
                    play("ok")
                    return f()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.buttons()[0][1]()

    def update(self, dt):
        if GUN.durum == "hazir" and not GuncelUI.gordu:      # inmiş ama kurulmamış (Android izin verince oyunu kapatır)
            set_ui(GuncelUI())
        self.t += dt
        c = self.c
        c.t += dt
        for q in c.npcs + c.traffic:
            q.update(dt, c)

    def draw3d(self):
        a = self.t * .06 + .8
        cx, cz = WW / 2, WH / 2
        city, G.city = G.city, "Lumadoma"
        self.c.x, self.c.y = -500, -500
        self.c.scene3d((cx + math.cos(a) * 900, 330, cz + math.sin(a) * 820), (cx, 60, cz), 55, 18.9 * 60)
        G.city = city

    def draw(self, s):
        text(s, "VELANYACRAFT", (W // 2 + 4, 134), 92, INK, True, center=True)
        text(s, "VELANYACRAFT", (W // 2, 130), 92, GOLD, True, center=True)
        panel(s, (W // 2 - 190, 188, 380, 34), alpha=150)
        text(s, "Un vela, un doma.  (Bir dil, bir ev.)", (W // 2, 205), 20, center=True)
        for n, f, r in self.buttons():
            hot = False
            pygame.draw.rect(s, (74, 88, 135) if hot else (40, 47, 80), r, border_radius=12)
            pygame.draw.rect(s, GOLD, r, 2, border_radius=12)
            text(s, n, r.center, 20, WHITE, True, center=True)


def quit_game():
    global running
    NET.leave()
    running = False


def ayarlar():
    """Aç/kapat ayarları: (ad, kayıt adı, değer, kapalıyken yazan). İlk grup 'Hepsini kapat' ile kapanır."""
    return [("Benzin", "benzin", BENZIN, "Kapalı (hiç bitmez)"), ("Polis", "polis", POLIS, "Kapalı"), ("Can", "can", CAN, "Kapalı (yaralanmazsın)"),
            ("Araba çarpması", "kaza", KAZA, "Kapalı"), ("Açlık ve enerji", "aclik", NEEDS, "Kapalı"), ("Para", "para", MONEY, "Kapalı (ücretsiz)"),
            ("Trafik (arabalar)", "trafik", TRAFIK, "Kapalı (yollar boş)"), ("İnsanlar", "insan", INSAN, "Kapalı (sokak boş)"),
            ("Trafik ışıkları", "isik", ISIK, "Kapalı (hep yeşil)")], [
            ("Gece", "gece", GECE, "Kapalı (hep gündüz)"), ("Köşedeki harita", "mini", MINI, "Kapalı"),
            ("Sesler", "ses", SES.ON, "Kapalı"), ("Anonslar (konuşma)", "anons", SES.ANONS, "Kapalı")]


def sky_time():
    """Gökyüzünün saati; gece kapalıysa hep öğlen."""
    return G.time if GECE[0] else 780


def settings_menu(at=None):
    """Bütün ayarlar; basınca liste olduğu yerde kalır."""
    game, rest = ayarlar()
    at = at or [0, 0]

    def again():
        at[:] = [m.sel, m.off]
        play("ok")
        settings_menu(at)

    def flip(q):
        q[0] = not q[0]
        _slow[0] = 0.
        again()

    def view():
        CAM.first = not CAM.first
        again()

    def every(v):
        for q in game:
            if not v or q[1] not in ("aclik", "para"):         # bunlar ancak tek tek açılır
                q[2][0] = v
        again()
    some = any(q[2][0] for q in game if q[1] not in ("aclik", "para"))
    row = lambda q: (q[0], lambda: flip(q[2]), "Açık" if q[2][0] else q[3])
    m = Menu("Ayarlar", [("Hepsini kapat" if some else "Hepsini aç", lambda: every(not some), "benzin, polis, can...")] + [row(q) for q in game + rest] +
             [("Ses testi", lambda: set_ui(Menu("Ses testi", [("Tekrar dene", lambda: (SES.test(), settings_menu())), ("Tamam", settings_menu)], SES.test() + "\n\nKonuşma duymuyorsan bu yazının ekran görüntüsünü gönder.")), "Dinle"),
              ("Grafik", lambda: flip(QUALITY), "Yüksek" if QUALITY[0] else "Düşük (hızlı)"),
              ("Kamera", view, "Göz hizası" if CAM.first else "Arkadan"), ("Geri", pause_menu)],
             "Değiştirmek için üstüne bas, liste aşağı kayar. Oyunu kaydedince ayarlar da kaydedilir.", back=lambda: (pause_menu(), ui)[1])
    m.sel, m.off = at
    set_ui(m)


# ------------------------------------------------------------------ gizli hile menüsü
HIZ, ARABA, OYUN, BOY, HERKES, SAAT = [1], [1], [1.], [1.], [1.], [1.]   # çarpanlar
DUVAR, UC, KAR, YUK = [False], [False], [False], [0.]        # duvardan geç, uç, kar, uçuş yüksekliği
DUS = [0.]                                                  # zıplama ve düşme hızı
HILE_TUS, UC_TUS = -77, -78


def sade(s):
    """Aramada büyük küçük harf ve Türkçe harf fark etmesin."""
    return s.replace("İ", "i").replace("I", "ı").lower().translate(str.maketrans("ıüöçşğâ", "iuocsga"))


def hile_mesh():
    """İstasyonun sağ duvarındaki kırmızı düğme."""
    if not _hm:
        for on in (False, True):
            m = E3.Mesh()
            m.box(-1.2, -4, -4, 0, 4, 4, (62, 66, 76), E3.METAL, bottom=True)
            m.box(-1.9 if on else -2.8, -2.4, -2.4, -1.2, 2.4, 2.4, (235, 40, 40) if not on else (255, 90, 70), E3.LAMP, bottom=True)
            _hm.append(m.upload())
        R.bound = None
    return _hm


_hm = []


def hile_city():
    """Şehirdeyken ya da şehirden çıkılabilen bir yerdeyken City verir, yolculukta None."""
    global scene
    if not isinstance(scene, (City, Station, House, Airport)):
        toast("Önce yolculuğun bitsin.", RED)
        return None
    if not isinstance(scene, City):
        scene = City()
    return scene


def hile_git(tur):
    S = hile_city()
    b = S and S.find(tur)
    if b:
        S.drive = S.ride = S.cab = None
        S.x, S.y = b["door"][0], b["door"][1] + 14
        play("bilet")
        toast(PLACES[tur][0] + " önündesin.", GREEN)


def hile_sehir(c):
    """Başka şehre ışınlan."""
    global scene
    if not isinstance(scene, (City, Station, House, Airport)):
        return toast("Önce yolculuğun bitsin.", RED)
    if isinstance(scene, City):
        scene.store_car()
    G.city, G.gps, G.task = c, None, None
    scene = City()
    play("bilet")
    toast(c + " şehrindesin!", GREEN)


def hile_araba(ad):
    S = hile_city()
    if not S:
        return
    c = CARS[ad]
    G.car.update(ad=ad, fuel=100., city=G.city)
    a = CAM.yaw
    k = next(((x, y) for r in (60, 80, 110, 150) for o in (0, .8, -.8, 1.6, -1.6, 3.1) for x, y in [(S.x + math.cos(a + o) * r, S.y + math.sin(a + o) * r)]
              if all(S.free(*p, 0) for p in Car(x, y, a).points(x, y, a))), (S.x, S.y))
    old = S.mycar
    S.mycar = Car(k[0], k[1], a, c[3], c[1], c[2], 100., True, c[4])
    if S.drive and S.drive is old:
        S.mycar.x, S.mycar.y, S.mycar.ang, S.drive = old.x, old.y, old.ang, S.mycar
    S.drive, S.ride, S.cab = S.mycar, None, None
    S.x, S.y = S.mycar.x, S.mycar.y
    S.store_car()
    play("ok")
    toast(ad + " altında, sür!", GREEN)


def hile_esya(adlar):
    n = 0
    for a in adlar:
        if not any(i["ad"] == a for i in G.items):
            G.items.append(dict(ad=a, tur="esya", cond=100, calinti=False))
            n += 1
    play("ok")
    toast("%d yeni eşya çantanda." % n if n else "Hepsi zaten sende var.", GREEN)


def hile_tel():
    G.teller = list(dict.fromkeys(G.teller + list(TEL)))
    play("ok")
    toast("Bütün telefonlar senin! Telefon uygulamasından değiştir.", GREEN)


def hile_para(n):
    G.money += n
    play("para")
    toast("+%s luma" % nokta(n) + ("" if MONEY[0] else " (zaten her şey ücretsiz)"), GREEN)


def hile_saat(dk):
    G.time = float(dk)
    GECE[0] = True
    toast("Saat %02d:00 oldu." % (dk // 60), GREEN)


def hile_polis():
    POLIS[0] = True
    wanted(5, "Hile yaptın!")


def hile_temiz():
    G.stars = G.dirty = G.cool = 0
    if isinstance(scene, City):
        scene.cops = []
    toast("Polis seni unuttu.", GREEN)


def hile_tren():
    t = G.ticket
    if not isinstance(scene, Station) or not t or not t.get("kalkis") or ticket_kind(t) != "tren":
        return toast("Bunun için telefondan tren bileti al ve istasyona git.", GOLD)
    now = time.time()
    t["gelis"], t["kalkis"] = min(t["gelis"], now + 4), now + 120
    t.pop("bitis", None)
    toast("Tren geliyor!", GREEN)


def hile_bitir():
    S = scene
    if isinstance(S, Train):                                 # tren, uçak, gemi yolcusu
        now = time.time()
        if S.t.get("kalkis"):
            S.t["kalkis"] = min(S.t["kalkis"], now)
        S.t["bitis"] = min(S.t["bitis"], now + 7)
    elif isinstance(S, Road):
        S.d, S.v = max(S.d, S.end - 1800), min(S.v, 400.)
    elif isinstance(S, Cab) and S.to:
        S.d, S.v, S.stop = max(S.d, S.end - 2600), min(S.v, 300.), S.end
    else:
        return toast("Bu, yolcu olduğun ya da sürdüğün yolculuklarda çalışır.", GOLD)
    toast("Neredeyse vardın!", GREEN)


_vagon = {}


def vagon(on, hizli):
    """Trenin dıştan görünüşü (hayalet moduyla dışarı çıkınca)."""
    if (on, hizli) not in _vagon:
        _vagon[on, hizli] = E3.wagon_mesh(on, hizli)
        R.bound = None
    return _vagon[on, hizli]


def hayalet_dis():
    """Hayalet duvarların dışında mı? (kamera da serbest kalır)"""
    S = scene
    if not DUVAR[0] or isinstance(S, House):
        return False
    if isinstance(S, Ferry):
        return not (G3.SX0 < S.x < G3.SX1 and abs(S.z) < G3.SZ and YUK[0] < 9)
    if isinstance(S, Train):
        return not S.sit and not (0 < S.x < S.LEN and abs(S.z) < (18 if isinstance(S, Flight) else 24) and YUK[0] < 9)
    return True


def hayalet_cik():
    """Evin ya da istasyonun duvarından çıkan şehre çıkar."""
    global scene
    S = scene
    if DUVAR[0] and (isinstance(S, House) and not (-4 < S.x < E3D.X + 4 and -4 < S.y < E3D.Z + 4) or isinstance(S, Station) and not (-14 < S.x < 1114 and -60 < S.y < 654)):
        scene = City()
        b = scene.find("ev" if isinstance(S, House) else "istasyon")
        if b:
            scene.x, scene.y = b["door"][0], b["door"][1] + 14
        return True


def hayalet():
    """Hayalet modu: uçma ve duvardan geçme birlikte."""
    UC[0] = DUVAR[0] = not (UC[0] and DUVAR[0])
    play("ok")
    hile_kapa_duvar()
    toast("Hayalet oldun! Duvarlardan geç, trenin bile dışına çık." if UC[0] else "Hayalet modu kapandı.", GOLD)


def hile_kapa_duvar():
    """Binanın içinde kaldıysa en yakın kapıya çıkarır."""
    S = scene
    if isinstance(S, City) and not DUVAR[0] and not UC[0]:
        o = S.drive or S
        if not S.free(o.x, o.y):
            d = min((b["door"] for b in S.b), key=lambda q: dist(q, (o.x, o.y)))
            S.drive = None
            S.x, S.y = d[0], d[1] + 14
    elif not DUVAR[0] and isinstance(S, (Ferry, House)):     # en yakın boş yere
        ev = isinstance(S, House)
        bos = (lambda x, y: S.step(x, y) is not None) if ev else (lambda x, y: not S.blocked(x, y))
        x0, y0 = (S.x, S.y) if ev else (S.x, S.z)
        q = next(((x0 + math.cos(o * .52) * d, y0 + math.sin(o * .52) * d) for d in range(0, 3000, 6) for o in range(12) if bos(x0 + math.cos(o * .52) * d, y0 + math.sin(o * .52) * d)), None)
        if q and ev:
            S.x, S.y = q
        elif q:
            S.x, S.z = q
    elif isinstance(S, Station) and S.blocked(S.x, S.y):
        S.x, S.y = 620, 300


class Hile:
    """Açıkken oyun sürer: panel yalnız kendi üstüne gelen dokunuşu alır."""
    RH = 40

    def __init__(self):
        self.acik = self.yaz = False
        self.q, self.off, self.t0, self.t1, self.f = "", 0., 0., 0., {}

    # ------------------------------------------------------------ içerik
    def ac(self, v=None):
        self.acik = not self.acik if v is None else v
        self.yaz = False
        self.f.clear()
        play("ok")

    def ara(self, s):
        self.q, self.off = s[:24], 0.

    def liste(self):
        """(ad, işlev, sağdaki yazı) ya da (başlık, None, "")"""
        def ac(ad, q, ters=False, son=None):
            def f():
                q[0] = not q[0]
                play("ok")
                if son:
                    son()
            on = q[0] != ters
            return ad, f, "AÇIK" if on else "kapalı"

        def sec(ad, q, l):
            def f():
                q[0] = l[(l.index(q[0]) + 1) % len(l)] if q[0] in l else l[0]
                play("ok")
            return ad, f, "x%g" % q[0]
        o = [("HAREKET", None, ""), sec("Süper hız (yürüme)", HIZ, [1, 2, 4, 8]), ("Hayalet modu", hayalet, "AÇIK" if UC[0] and DUVAR[0] else "kapalı"), ("Uçma", self.uc, "AÇIK" if UC[0] else "kapalı"), ac("Duvardan geçme", DUVAR, son=hile_kapa_duvar),
             ("KENDİN", None, ""), ac("Ölümsüzlük", CAN, True), ac("Araba bana çarpmasın", KAZA, True), sec("Boyum (dev, minik)", BOY, [1., 2., 4., .4]), sec("Herkesin boyu", HERKES, [1., 2., 4., .4]),
             ("ARABA", None, ""), sec("Araba hızı", ARABA, [1, 2, 3]), ac("Sonsuz benzin", BENZIN, True)]
        o += [("Araba ver: " + n, (lambda n=n: hile_araba(n)), "") for n in CARS]
        o += [("POLİS", None, ""), ac("Polis yok", POLIS, True), ("Polisten kurtul", hile_temiz, ""), ("5 yıldızla aran", hile_polis, ""),
              ("PARA VE EŞYA", None, ""), ("+10.000 luma", lambda: hile_para(10000), ""), ("+1.000.000 luma", lambda: hile_para(1000000), ""), ac("Her şey ücretsiz", MONEY, True),
              ("Bütün konsollar", lambda: hile_esya(CONSOLES), ""), ("Bütün eşyalar", lambda: hile_esya(GOODS), ""), ("Bütün telefonlar", hile_tel, ""),
              ("ZAMAN VE HAVA", None, ""), sec("Oyunun hızı", OYUN, [1., 2., .5]), ("Zamanı durdur", lambda: SAAT.__setitem__(0, 0. if SAAT[0] else 1.), "kapalı" if SAAT[0] else "AÇIK")]
        o += [("Saati yap: " + a, (lambda d=d: hile_saat(d)), "") for a, d in (("sabah", 420), ("öğlen", 780), ("akşam", 1170), ("gece", 1380))]
        o += [ac("Kar yağdır", KAR), ("ŞEHİR", None, ""), ac("Trafik", TRAFIK), ac("İnsanlar", INSAN), ("YOLCULUK", None, ""), ("Treni hemen getir", hile_tren, ""), ("Yolculuğu bitir", hile_bitir, ""),
              ("IŞINLAN", None, "")]
        o += [("Git: " + v[0], (lambda k=k: hile_git(k)), "") for k, v in PLACES.items() if k != "liman" or is_coast(G.city)]
        q = sade(self.q.strip())
        if not q:
            return o + [("Şehir adı ararsan oraya da ışınlanırsın", None, "")]
        r = [p for p in o if p[1] and q in sade(p[0])]
        c = sorted((c for c in CITIES if q in sade(c)), key=lambda c: (not sade(c).startswith(q), "," in c, len(c)))[:30] if len(q) > 1 else []
        return r + [("Işınlan: " + n, (lambda n=n: hile_sehir(n)), "") for n in c] or [("Bulunamadı", None, "")]

    # ------------------------------------------------------------ yer
    def r(self):
        return pygame.Rect(W - 602, 100, 340, H - 234) if TOUCHY else pygame.Rect(W - 356, 96, 344, H - 170)

    def kutu(self):
        r = self.r()
        return pygame.Rect(r.x + 10, r.y + 46, r.w - 20, 38)

    def x(self):
        r = self.r()
        return pygame.Rect(r.right - 46, r.y + 4, 42, 38)

    def ic(self):
        r = self.r()
        return pygame.Rect(r.x + 8, r.y + 92, r.w - 16, r.h - 100)

    def kaydir(self, d):
        self.off = clamp(self.off + d, 0, max(0, len(self.liste()) * self.RH - self.ic().h))

    def bas(self, p):
        """Panele dokunuldu."""
        if self.x().collidepoint(p):
            return self.ac(False)
        self.yaz = False
        if self.kutu().collidepoint(p):
            if self.q and p[0] > self.kutu().right - 40:
                return self.ara("")
            if TOUCHY:
                return set_ui(TextInput("Hile ya da şehir ara", self.q, self.ara, None, 24))
            self.yaz = True
            return
        c = self.ic()
        if c.collidepoint(p):
            l, i = self.liste(), int((p[1] - c.y + self.off) // self.RH)
            if 0 <= i < len(l) and l[i][1]:
                l[i][1]()
                self.kaydir(0)

    # ------------------------------------------------------------ girdi
    def var(self):
        return bool(getattr(G, "hile", False)) and not isinstance(scene, (Title, type(None)))

    def event(self, e):
        """Klavye ve fare. True: olay burada bitti."""
        if not self.var() or ui:
            self.t0 = 0.
            return False
        if e.type == pygame.KEYDOWN and e.key == pygame.K_LSHIFT:
            self.t0 = time.time()
            return self.yaz
        if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE and not self.yaz and self.yuruyor():
            if time.time() - self.t1 < .3:                   # iki kez BOŞLUK: uç
                self.uc()
                self.t1 = 0.
            else:
                self.t1 = time.time()
        if e.type == pygame.KEYUP:
            if e.key == pygame.K_LSHIFT and time.time() - self.t0 < .28 and not self.yaz:   # kısa bas: menü, basılı tut: koş
                self.ac()
            return True
        if not self.acik:
            return False
        if e.type == pygame.KEYDOWN:
            if self.yaz:
                if e.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.yaz = False
                elif e.key == pygame.K_BACKSPACE:
                    self.ara(self.q[:-1])
                elif len(e.unicode) == 1 and e.unicode.isprintable():
                    self.ara(self.q + e.unicode)
                return True
            if e.key == pygame.K_ESCAPE:
                self.ac(False)
                return True
            return False
        if e.type == pygame.MOUSEWHEEL:
            self.kaydir(-e.y * self.RH)
            return True
        if e.type == pygame.MOUSEMOTION:
            return not e.buttons[2]                          # sağ tuş basılıyken bakış döner
        if e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                if self.r().collidepoint(e.pos):
                    self.bas(e.pos)
                else:
                    self.yaz = False
            return True
        return False

    def dokun(self, kind, k, p):
        """Parmak. True: panel aldı."""
        if kind == "down":
            if not (self.acik and self.var()) or ui or not self.r().collidepoint(p):
                return False
            self.f[k] = [p, p[1], False]
            return True
        f = self.f.get(k)
        if not f:
            return False
        if kind == "move":
            if f[2] or dist(p, f[0]) > 14:
                f[2] = True
                self.kaydir(f[1] - p[1])
                f[1] = p[1]
        else:
            del self.f[k]
            if not f[2] and not ui:
                self.bas(p)
        return True

    def yuruyor(self):
        """Ayakta gezilen sahne mi (zıplanır, uçulur)?"""
        return isinstance(scene, (Station, House, Airport)) or isinstance(scene, Train) and not scene.sit or isinstance(scene, City) and not scene.drive and not scene.ride

    def tavan(self):
        """En çok ne kadar yükselinir: içeride tavana, hayalette ve dışarıda göğe kadar."""
        S = scene
        if DUVAR[0] and not isinstance(S, House):
            return 900.
        if isinstance(S, Ferry):
            return 7. if G3.SX0 < S.x < G3.SX1 and abs(S.z) < G3.SZ else 900.
        return 72. if isinstance(S, Station) else 12. if isinstance(S, House) else 2.5 if isinstance(S, Flight) else 5. if isinstance(S, Train) else 900.

    def uc(self):
        UC[0] = not UC[0]
        play("ok")
        hile_kapa_duvar()
        toast(("Uçuyorsun! " + ("YUKARI ve AŞAĞI düğmelerini basılı tut." if TOUCHY else "BOŞLUK yukarı, C aşağı. Kapatmak için BOŞLUK'a iki kez bas.")) if UC[0] else "Uçma kapandı.", GOLD)

    def dugmeler(self):
        """Dokunmatikte ZIPLA, sağ üstteki HİLE ve UÇ, uçarken yukarı aşağı."""
        o, y = [], 256 if isinstance(scene, City) else 200 if isinstance(scene, Train) else 186
        w = self.yuruyor()
        x = W - 306 if isinstance(scene, Train) else W - 204     # yolculukta orada UYU düğmesi var
        if self.var():
            o.append(("HİLE", W - 46, y, 34, HILE_TUS, False, RED))
            if w:
                o.append(("UÇMA KAPAT" if UC[0] else "UÇ", W - 46, y + 78, 34, UC_TUS, False, GREEN if UC[0] else BLUE))
        if w and UC[0]:
            o += [("YUKARI", x, H - 78, 46, pygame.K_SPACE, True, BLUE), ("AŞAĞI", x - 102, H - 78, 46, pygame.K_c, True, BLUE)]
        elif w:
            o.append(("ZIPLA", x, H - 78, 46, pygame.K_SPACE, True, BLUE))
        return o

    def update(self, dt):
        if hayalet_cik() or not self.yuruyor():
            YUK[0] = DUS[0] = 0.
            return
        k = globals().get("keys", pygame.key.get_pressed)()
        bas = k[pygame.K_SPACE] and not ui
        if UC[0]:
            DUS[0] = 0.
            YUK[0] = clamp(YUK[0] + (bas - (k[pygame.K_c] and not ui)) * 90 * dt, 0, max(self.tavan(), YUK[0] - 260 * dt))
            return
        if bas and YUK[0] <= 0:
            DUS[0] = min(92., math.sqrt(500 * self.tavan()))
        if YUK[0] > 0 or DUS[0] > 0:
            DUS[0] = max(-300., DUS[0] - 250 * dt)
            YUK[0] += DUS[0] * dt
            if YUK[0] <= 0:
                YUK[0] = DUS[0] = 0.

    # ------------------------------------------------------------ çizim
    def draw(self, s):
        if ui or not self.var():
            return
        if not self.acik:
            return
        r, c, b = self.r(), self.ic(), self.kutu()
        panel(s, r, (30, 14, 22), 225, border=RED)
        text(s, "HİLE MENÜSÜ", (r.x + 16, r.y + 9), 21, (255, 120, 110), True)
        text(s, "X", self.x().center, 24, WHITE, True, center=True)
        pygame.draw.rect(s, (62, 36, 50), b, border_radius=10)
        pygame.draw.rect(s, GOLD if self.yaz else (130, 80, 95), b, 2, border_radius=10)
        if self.q or self.yaz:
            text(s, self.q + ("|" if self.yaz and pygame.time.get_ticks() // 500 % 2 else ""), (b.x + 12, b.y + 8), 17)
        else:
            text(s, "Ara...", (b.x + 12, b.y + 8), 17, GREY)
        if self.q:
            text(s, "x", (b.right - 20, b.centery - 1), 20, GREY, True, center=True)
        l = self.liste()
        self.off = clamp(self.off, 0, max(0, len(l) * self.RH - c.h))
        old = s.get_clip()
        s.set_clip(c)
        for i in range(int(self.off // self.RH), min(len(l), int((self.off + c.h) // self.RH) + 1)):
            n, f, v = l[i]
            q = pygame.Rect(c.x, c.y + i * self.RH - int(self.off), c.w - 8, self.RH - 4)
            if not f:
                text(s, n, (q.x + 6, q.y + 12), 14, GOLD, True)
                continue
            on = v == "AÇIK" or (v[:1] == "x" and v != "x1")
            pygame.draw.rect(s, (40, 110, 66) if on else (74, 48, 64), q, border_radius=8)
            vw = render(v, 15, WHITE, True).get_width() if v else 0
            size = 16
            while size > 10 and font(size).size(n)[0] > q.w - 28 - vw:
                size -= 1
            text(s, n, (q.x + 10, q.y + 8 + (16 - size) // 2), size)
            if v:
                text(s, v, (q.right - 10, q.y + 8), 15, WHITE if on else GREY, True, right=True)
        s.set_clip(old)
        if len(l) * self.RH > c.h:
            h = max(30, c.h * c.h // (len(l) * self.RH))
            pygame.draw.rect(s, (150, 100, 115), (c.right - 4, c.y + (c.h - h) * self.off / (len(l) * self.RH - c.h), 4, h), border_radius=2)
        if not TOUCHY:
            text(s, "SHIFT kapat, sağ tuşla bak" + (", BOŞLUK/C uç" if UC[0] else ""), (r.x + 4, r.bottom + 4), 13, GREY)


HILE = Hile()


class _Bos:
    def __getitem__(self, k):
        return False


_gercek_tus = pygame.key.get_pressed


def _tuslar():
    """Arama kutusuna yazarken karakter yürümesin."""
    return _Bos() if HILE.yaz and HILE.acik else _gercek_tus()


pygame.key.get_pressed = _tuslar
_kisi = E3.Renderer.person


def _boylu(self, kind, pal, x, h, z, ang, ph=0., amp=0., sit=0., hold=0., s=1.):
    _kisi(self, kind, pal, x, h + (YUK[0] if pal is MYPAL else 0.), z, ang, ph, amp, sit, hold, s * (BOY[0] if pal is MYPAL else HERKES[0]))


E3.Renderer.person = _boylu


def pause_menu():
    def title():
        global scene
        scene = Title()

    def sv():
        save_game()

    set_ui(Menu("Duraklatıldı", [("Devam et", None), ("Kaydet", sv), ("Çok oyunculu", mp_menu, ("%d kişi" % (len(NET.players) + 1)) if NET.on else ">"), ("Ayarlar", settings_menu, ">"), ("Güncelleme", lambda: set_ui(GuncelUI(lambda: (pause_menu(), ui)[1])), "Yeni sürüm var!" if yeni_var() else ">"), ("Ana menü (kaydetmeden)", title), ("Kaydet ve çık", lambda: (save_game(True), quit_game()))],
                HELP.replace("       ", "\n")))


_tick = [0]
_slow = [.016]
_fing = {}


def window_size():
    return pygame.display.get_window_size()


def fit():
    """Görüntü pencereyi tam doldurur; arayüz genişliği pencerenin oranına uyar."""
    global W, H, screen
    w, h = window_size()
    if w < 50 or h < 50:
        return
    R.vp = (0, 0, w, h)
    nw, nh = (round(640 * w / h), 640) if w / h >= 1100 / 640 else (1100, round(1100 * h / w))
    if (nw, nh) == (W, H):
        return
    W, H = nw, nh
    screen = ui_surface()
    R.resize(W, H)
    if isinstance(ui, Menu):                                 # açık pencereyi yeni boyuta göre ortala
        sel = ui.sel
        ui.__init__(ui.title, ui.opts, ui.info, ui.phone, ui.back, ui.who)
        ui.sel = sel
        ui.off = max(0, sel - ui.vis + 1)
    elif isinstance(ui, TimePicker):
        ui.layout()
    elif isinstance(ui, (Phone, MapUI)):
        ui.__init__()


def close_rect():
    return pygame.Rect(W - 74, 8, 64, 64)


def key_event(k):
    """Düğmeyi klavye tuşu gibi oyuna iletir."""
    if k in (HILE_TUS, UC_TUS):
        return HILE.ac() if k == HILE_TUS else HILE.uc()
    e = pygame.event.Event(pygame.KEYDOWN, key=k, unicode="", mod=0)
    if ui:
        ui.event(e)
    elif isinstance(scene, Title):
        if k == pygame.K_ESCAPE:
            quit_game()
        else:
            scene.event(e)
    elif k == pygame.K_ESCAPE:
        pause_menu()
    elif k == pygame.K_t:
        set_ui(Phone())
    elif k == pygame.K_v:
        CAM.first = not CAM.first
    elif k == pygame.K_m and isinstance(scene, City):
        open_map()
    else:
        scene.event(e)


def ui_touch(kind, k, p):
    """Menü açıkken: dokun = seç, sürükle = kaydır."""
    if kind == "down":
        _fing[k] = [p, p[1], False, ui]
        if isinstance(ui, ConsoleGame) and not close_rect().collidepoint(p):
            HOLD[p[0] > W // 2] = 1
        elif isinstance(ui, LockGame) and not close_rect().collidepoint(p):
            _fing[k][2] = True                               # tepki oyunu: parmak değdiği an
            ui.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=p, button=1))
        return
    f = _fing.get(k)
    if not f:
        return
    if kind == "move":
        if not f[2] and dist(p, f[0]) > 16:
            f[2] = True
        if f[2] and isinstance(ui, Menu):
            while abs(p[1] - f[1]) >= 34:
                d = 1 if p[1] > f[1] else -1
                f[1] += 34 * d
                ui.event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=d, flipped=False))
        return
    del _fing[k]
    HOLD[0] = HOLD[1] = 0
    if f[2] or f[3] is not ui:                               # sürükleme ya da bu arada menü değişti
        return
    if ui and close_rect().collidepoint(p):
        ui.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0))
    elif ui:
        ui.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=p, button=1))
    elif isinstance(scene, Title):
        scene.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=p, button=1))


def fare(e):
    """Akıllı tahtada fare (ya da fare gibi davranan dokunmatik) parmak sayılır."""
    t = {pygame.MOUSEBUTTONDOWN: pygame.FINGERDOWN, pygame.MOUSEBUTTONUP: pygame.FINGERUP, pygame.MOUSEMOTION: pygame.FINGERMOTION}.get(e.type)
    if t is None or getattr(e, "touch", False) or (e.type != pygame.MOUSEMOTION and e.button != 1) or (e.type == pygame.MOUSEMOTION and not e.buttons[0]):
        return e
    w, h = pygame.display.get_window_size()
    return pygame.event.Event(t, x=e.pos[0] / w, y=e.pos[1] / h, dx=0, dy=0, finger_id=-7, touch_id=-7)


def frame(dt):
    """Tek kare: olaylar, güncelleme, çizim."""
    fit()
    if not isinstance(scene, Title):
        dt *= OYUN[0]
    was = ui
    for e in pygame.event.get():
        if not ANDROID:
            e = fare(e)
        if e.type == pygame.QUIT:
            quit_game()
        elif e.type == pygame.MOUSEWHEEL and not ANDROID:
            ui.event(e) if ui else HILE.event(e)
        elif e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            p, k = (int(e.x * W), int(e.y * H)), e.finger_id
            kind = {pygame.FINGERDOWN: "down", pygame.FINGERMOTION: "move"}.get(e.type, "up")
            if HILE.dokun(kind, k, p):
                continue
            if ui or isinstance(scene, Title) or k in _fing:
                TOUCH.up(k)
                ui_touch(kind, k, p)
            elif kind == "down":
                key = TOUCH.down(k, p)
                if key:
                    key_event(key)
            elif kind == "move":
                TOUCH.move(k, p)
            else:
                TOUCH.up(k)
        elif e.type in (pygame.KEYUP, pygame.KEYDOWN) and HILE.event(e):
            pass
        elif e.type == pygame.KEYDOWN:
            key_event(pygame.K_ESCAPE if e.key == pygame.K_AC_BACK else e.key)
        elif e.type in (getattr(pygame, "APP_WILLENTERBACKGROUND", -1), getattr(pygame, "APP_TERMINATING", -1)):
            if not isinstance(scene, (Title, type(None))):   # başka uygulamaya geçince otomatik kaydet
                save_game(True)
    if ui and TOUCH.f:
        TOUCH.reset()
    mp_tick(dt)
    if not isinstance(scene, Title):
        tick(dt)
    HILE.update(dt)
    if ui:
        ui.update(dt)
    else:
        scene.update(dt)
    SES.PLAYER.tick(scene, G, bool(ui), dt)
    scene.draw3d()
    _tick[0] += 1
    dirty = bool(ui) or ui is not was or _tick[0] % 3 == 0   # arayüz üç karede bir yenilenir
    if dirty:
        screen.fill((0, 0, 0, 0))
        scene.draw(screen)
        if not isinstance(scene, Title):
            mp_names(screen)
        HILE.draw(screen)
        if ui:
            ui.draw(screen)
            q = close_rect()
            pygame.draw.circle(screen, RED, q.center, 28)
            pygame.draw.circle(screen, WHITE, q.center, 28, 3)
            text(screen, "X", q.center, 28, WHITE, True, center=True)
        elif not isinstance(scene, Title):
            TOUCH.draw(screen)
        y = (146 if NEEDS[0] else 106) if not isinstance(scene, (Title, Train, Cab, Jet, Road)) else 70
        for t in toasts:
            w = render(t[0], 16, tuple(t[2])).get_width() + 26
            panel(screen, (12, y, w, 30), alpha=int(230 * clamp(t[1] * 2, 0, 1)), radius=8)
            text(screen, t[0], (25, y + 4), 16, t[2])
            y += 35
    for t in toasts[:]:
        t[1] -= dt
        if t[1] <= 0:
            toasts.remove(t)
    R.overlay(screen, dirty)


def main():
    global scene
    fit()
    loading()
    SES.start()
    scene = Title()
    GUN.bak()
    while running:
        frame(min(clock.tick(60) / 1000, .05))
        pygame.display.flip()
    pygame.quit()


def crash_screen():
    """Hata olursa siyah ekran yerine nedenini gösterir."""
    import traceback
    msg = traceback.format_exc()
    print(msg)
    try:
        with open(os.path.join(os.path.dirname(SAVE), "velanya_hata.txt"), "w", encoding="utf-8") as f:
            f.write(msg)
        R.in3d = False
        R.cur = R.bound = None
        screen.fill((30, 20, 40, 255))
        text(screen, "VelanyaCraft hata verdi. Bu ekranın görüntüsünü at:", (30, 20), 22, GOLD, True)
        for i, l in enumerate([q for p in msg.split("\n") for q in wrap(p, 15, W - 60)][-26:]):
            text(screen, l, (30, 60 + i * 21), 15)
        R.overlay(screen, True)
        pygame.display.flip()
        while not any(e.type in (pygame.QUIT, pygame.KEYDOWN) for e in pygame.event.get()):
            time.sleep(.05)
    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        crash_screen()
