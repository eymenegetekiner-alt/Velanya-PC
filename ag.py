# -*- coding: utf-8 -*-
"""VelanyaCraft çok oyunculu: internet üzerinden, WebSocket ile. Aynı oda adını yazan herkes, nerede olursa olsun buluşur.

Oda kimsenin cihazında durmaz. Herkes yerini, herkese açık ücretsiz MQTT sunucularına şifreli yollar, ötekiler oradan alır.
Aynı anda hepsine bağlanılır: biri kapalıysa öbürleri yeter. Sunucu sadece karışık veri görür, ad ve yer göremez."""
import base64, hashlib, hmac, json, math, os, select, socket, ssl, struct, threading, time
from collections import deque
from urllib.parse import urlsplit

SUNUCU = ["wss://broker.hivemq.com:8884/mqtt", "wss://broker.emqx.io:8084/mqtt", "wss://mqtt.eclipseprojects.io:443/mqtt"]
BIZIM = "Bizim Oda"
MAXP = 12
HIZ = 1 / 7                                                  # yer en sık bu arayla gider
KALP = 1.2                                                   # hiç kıpırdamasa da bu arayla "buradayım" der
SUS = 9                                                      # bu kadar saniye ses gelmeyen çıkmış sayılır
DINLE = 3.2                                                  # girerken odada kim var diye dinleme süresi


def num(v, lim=1e7):
    try:
        v = float(v)
    except (TypeError, ValueError, OverflowError):
        return 0.
    return max(-lim, min(lim, v)) if math.isfinite(v) else 0.


def clean_name(v):
    v = "".join(c for c in str(v) if c.isalnum() or c in " _-").strip()[:14]
    return v or "Oyuncu"


def clean_room(v):
    """Oda adı: ne yazılırsa kabul (nokta, boşluk, sayı, her harf)."""
    return " ".join("".join(c for c in str(v) if c.isprintable()).split())[:20]


def duz(v):
    """Büyük küçük harf ve boşluk farkı önemli değil."""
    return "".join(clean_room(v).replace("İ", "i").replace("I", "i").replace("ı", "i").lower().split())


def clean(d):
    """Başkasından gelen bilgiyi denetler; sadece beklenen alanlar geçer."""
    if not isinstance(d, dict):
        return None
    out = dict(yer=str(d.get("yer", ""))[:60], x=num(d.get("x")), y=num(d.get("y")), a=num(d.get("a"), 1e4), h=num(d.get("h"), 1e5),
               k=int(num(d.get("k"), 4)) % 5, sit=1 if d.get("sit") else 0, car=None, col=None)
    if d.get("car") in ("mini", "sedan", "4x4", "spor"):
        out["car"] = d["car"]
    c = d.get("col")
    out["col"] = [int(max(0, min(255, num(v)))) for v in c] if isinstance(c, list) and len(c) == 3 else [200, 200, 200]
    return out


class Kasa:
    """Oda adı ve şifreden çıkan anahtarla mesajları kilitler, açar. Şifre hiçbir yere gitmez."""

    def __init__(self, room, pw):
        k = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), b"VelanyaCraft2:" + duz(room).encode("utf-8"), 60000, 64)
        self.k, self.m = k[:32], k[32:]

    def _akis(self, n, boy):
        return b"".join(hmac.new(self.k, n + struct.pack(">I", i), hashlib.sha256).digest() for i in range((boy + 31) // 32))[:boy]

    def _xor(self, n, b):
        return (int.from_bytes(b, "big") ^ int.from_bytes(self._akis(n, len(b)), "big")).to_bytes(len(b), "big")

    def kilitle(self, d):
        n = os.urandom(12)
        g = n + self._xor(n, json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        return hmac.new(self.m, g, hashlib.sha256).digest()[:16] + g

    def ac(self, b):
        """Açılamazsa (şifre başka) None."""
        if len(b) < 30 or not hmac.compare_digest(b[:16], hmac.new(self.m, b[16:], hashlib.sha256).digest()[:16]):
            return None
        try:
            d = json.loads(self._xor(b[16:28], b[28:]).decode("utf-8"))
        except ValueError:
            return None
        return d if isinstance(d, dict) else None


def konu(room):
    return "velanyacraft/2/" + hashlib.sha256(b"oda:" + duz(room).encode("utf-8")).hexdigest()[:32]


def _boy(n):
    out = b""
    while True:
        n, b = n >> 7, n & 127
        out += bytes([b | (128 if n else 0)])
        if not n:
            return out


def _yazi(s):
    s = s.encode("utf-8")
    return struct.pack(">H", len(s)) + s


class Hat:
    """Bir sunucuya WebSocket bağlantısı. Kendi iş parçacığında çalışır, koparsa yeniden bağlanır."""

    def __init__(self, url, konu, gelen):
        self.url, self.konu, self.gelen = url, konu, gelen
        self.hazir, self.dur, self.hata = False, False, ""
        self.kuyruk = deque(maxlen=40)
        self.t = threading.Thread(target=self._run, daemon=True)
        self.t.start()

    def yolla(self, b):
        if self.hazir:
            self.kuyruk.append(b)

    def kapat(self):
        self.dur = True

    def _run(self):
        bekle = 1.
        while not self.dur:
            s = None
            try:
                s = self._baglan()
                self._konus(s)
            except (OSError, ValueError, IndexError, struct.error) as e:
                self.hata = "%s: %s" % (type(e).__name__, e)
            finally:
                if self.hazir:
                    bekle = 1.
                self.hazir = False
                if s:
                    try:
                        s.close()
                    except OSError:
                        pass
            t = time.monotonic() + bekle
            while not self.dur and time.monotonic() < t:
                time.sleep(.1)
            bekle = min(bekle * 2, 15)

    def _baglan(self):
        u = urlsplit(self.url)
        port = u.port or (443 if u.scheme == "wss" else 80)
        s = socket.create_connection((u.hostname, port), 8)
        try:
            s.settimeout(8)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            if u.scheme == "wss":
                import guncel
                s = guncel.baglam().wrap_socket(s, server_hostname=u.hostname)
            k = base64.b64encode(os.urandom(16)).decode()
            s.sendall(("GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
                       "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: mqtt\r\n\r\n" % (u.path or "/", u.hostname, port, k)).encode())
            b = b""
            while b"\r\n\r\n" not in b:
                d = s.recv(1)                                # başlıktan fazlasını okuma
                if not d or len(b) > 8192:
                    raise OSError("WebSocket açılmadı")
                b += d
            l = b.decode("latin-1").split("\r\n")
            ok = base64.b64encode(hashlib.sha1((k + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
            h = {q.split(":", 1)[0].strip().lower(): q.split(":", 1)[1].strip() for q in l[1:] if ":" in q}
            if l[0].split(" ")[1:2] != ["101"] or h.get("sec-websocket-accept") != ok:
                raise OSError("WebSocket reddedildi: " + l[0][:60])
            return s
        except BaseException:
            s.close()
            raise

    @staticmethod
    def _cerceve(b, tur=2):
        m = os.urandom(4)
        n = len(b)
        bas = bytes([128 | tur]) + (bytes([128 | n]) if n < 126 else bytes([254]) + struct.pack(">H", n) if n < 65536 else bytes([255]) + struct.pack(">Q", n))
        return bas + m + bytes(c ^ m[i & 3] for i, c in enumerate(b))

    def _konus(self, s):
        govde = _yazi("MQTT") + bytes([4, 2]) + struct.pack(">H", 40) + _yazi("vc" + os.urandom(8).hex())
        cikan = bytearray(self._cerceve(b"\x10" + _boy(len(govde)) + govde))
        ws, mq = b"", b""
        s.setblocking(False)
        son = ping = time.monotonic()
        veda = 0.
        while True:
            now = time.monotonic()
            while self.kuyruk:
                b = self.kuyruk.popleft()
                p = _yazi(self.konu) + b
                cikan += self._cerceve(b"\x30" + _boy(len(p)) + p)
            if self.dur and not veda:
                cikan += self._cerceve(b"\xe0\x00")
                veda = now + 1
            if veda and (not cikan or now > veda):
                return
            if now - ping > 18:
                ping = now
                cikan += self._cerceve(b"\xc0\x00")
            if now - son > 45 or len(cikan) > 200000 or (not self.hazir and now - ping > 10 and son == ping):
                raise OSError("cevap gelmiyor")
            if not (isinstance(s, ssl.SSLSocket) and s.pending()):
                select.select([s], [s] if cikan else [], [], .03)
            if cikan:
                try:
                    del cikan[:s.send(cikan)]
                except (ssl.SSLWantReadError, ssl.SSLWantWriteError, BlockingIOError):
                    pass
            try:
                d = s.recv(65536)
                if not d:
                    raise OSError("kapandı")
                ws += d
                son = now
            except (ssl.SSLWantReadError, ssl.SSLWantWriteError, BlockingIOError):
                continue
            while len(ws) >= 2:                              # WebSocket çerçeveleri
                n, i = ws[1] & 127, 2
                if n > 125:
                    i = 4 if n == 126 else 10
                    if len(ws) < i:
                        break
                    n = int.from_bytes(ws[2:i], "big")
                if n > 1 << 20:
                    raise OSError("çok uzun")
                if len(ws) < i + n:
                    break
                tur, b, ws = ws[0] & 15, ws[i:i + n], ws[i + n:]
                if tur == 8:
                    raise OSError("sunucu kapattı")
                if tur == 9:
                    cikan += self._cerceve(b, 10)
                elif tur < 3:
                    mq += b
            while len(mq) >= 2:                              # içindeki MQTT paketleri
                n, i, k = 0, 1, 0
                while i < len(mq) and i < 5:
                    n |= (mq[i] & 127) << k
                    k, i = k + 7, i + 1
                    if not mq[i - 1] & 128:
                        break
                else:
                    if i > 4:
                        raise OSError("bozuk paket")
                    break
                if n > 1 << 20:
                    raise OSError("çok uzun")
                if len(mq) < i + n:
                    break
                tur, b, mq = mq[0], mq[i:i + n], mq[i + n:]
                if tur >> 4 == 2:
                    if b[1]:
                        raise OSError("sunucu almadı (%d)" % b[1])
                    p = b"\x00\x01" + _yazi(self.konu) + b"\x00"
                    cikan += self._cerceve(b"\x82" + _boy(len(p)) + p)
                elif tur >> 4 == 9:
                    if b[2] & 128:
                        raise OSError("sunucu odayı açmadı")
                    self.hazir, self.hata = True, ""
                elif tur >> 4 == 3 and not tur & 1:          # &1: eskiden saklanmış mesaj
                    j = 2 + int.from_bytes(b[:2], "big") + (2 if tur & 6 else 0)
                    if len(b) - j < 2000:
                        self.gelen(b[j:])


class Net:
    """Oyunun ağ tarafı. Bağlantı ayrı iş parçacıklarında; olaylar poll() ile alınır."""

    def __init__(self):
        self.id = None
        self.ad = self.room = ""
        self.players, self.time = {}, None
        self.ev, self.busy = [], False
        self.gen, self.host = 0, False                       # host: odada en eski olan, saati o belirler
        self.oturum = None

    on = property(lambda s: s.id is not None)

    def poll(self):
        e, self.ev = self.ev, []
        return e

    def create(self, name, pw, room=""):
        self.join(clean_room(room) or clean_name(name) + " odası", name, pw, True)

    def join(self, room, name, pw, yeni=False):
        self.leave()
        self.busy = True
        o = self.oturum = Oturum(self, self.gen, clean_room(room), clean_name(name), pw, yeni)
        threading.Thread(target=o.run, daemon=True).start()

    def send(self, st):
        """Kendi yerini yollar: kıpırdıyorsa saniyede en çok 7 kez."""
        if self.on and self.oturum:
            self.oturum.send(st)

    def leave(self):
        self.gen += 1
        if self.oturum:
            self.oturum.kapat()
        self.oturum = self.id = self.time = None
        self.players, self.busy, self.host = {}, False, False


class Oturum:
    """Bir odada geçen süre."""

    def __init__(self, net, gen, room, name, pw, yeni):
        self.net, self.gen, self.room, self.ad, self.pw, self.yeni = net, gen, room, name, pw, yeni
        self.id = int.from_bytes(os.urandom(6), "big") + 1
        self.bas = time.monotonic()
        self.kilit = threading.Lock()
        self.gorulen, self.sira = deque(maxlen=600), 0
        self.kisi, self.eski = {}, {}                        # id -> bilgi, id -> son sıra numarası
        self.yabanci = 0.                                    # bizim şifreyle açılmayan son mesaj
        self.st, self.son, self.son_st = dict(yer=""), 0., None
        self.bitti, self.hat, self.kasa = False, [], None

    gecerli = property(lambda s: s.gen == s.net.gen and not s.bitti)

    def olay(self, *e):
        if self.gecerli:
            self.net.ev.append(e)

    def gelen(self, b):
        """Hatlardan gelir; aynı mesaj birkaç sunucudan gelebilir, biri sayılır."""
        with self.kilit:
            if b[:16] in self.gorulen:
                return
            self.gorulen.append(b[:16])
            d = self.kasa.ac(b)
            now = time.monotonic()
            if d is None:
                self.yabanci = now
                return
            i, q = d.get("i"), d.get("q")
            if type(i) is not int or type(q) is not int or i == self.id or q <= self.eski.get(i, -1):
                return
            if len(self.eski) > 500:
                self.eski = {k: v for k, v in self.eski.items() if k in self.kisi}
            self.eski[i] = q
            if d.get("b"):
                self.kisi.pop(i, None)
            elif i in self.kisi or len(self.kisi) < MAXP - 1 or not self.net.on:
                self.kisi[i] = dict(clean(d), ad=clean_name(d.get("ad")), t=num(d["t"], 1440) if "t" in d else None, gor=now, bas=now - num(d.get("s")))

    def yay(self, d):
        self.sira += 1
        b = self.kasa.kilitle(dict(d, i=self.id, q=self.sira))
        with self.kilit:
            self.gorulen.append(b[:16])
        for h in self.hat:
            h.yolla(b)

    def yer(self, st):
        self.son, self.son_st = time.monotonic(), st
        self.yay(dict(st, ad=self.ad, s=round(time.monotonic() - self.bas, 1)))

    def send(self, st):
        self.st = st
        f = {k: v for k, v in st.items() if k != "t"}
        g = {k: v for k, v in (self.son_st or {}).items() if k != "t"}
        if time.monotonic() - self.son >= (HIZ if f != g else KALP):
            self.yer(st)

    def kapat(self):
        self.bitti = True
        if self.net.on and self.hat:
            self.yay(dict(b=1))
        for h in self.hat:
            h.kapat()

    def uyu(self, sure, sart=lambda: False):
        t = time.monotonic() + sure
        while self.gecerli and time.monotonic() < t and not sart():
            time.sleep(.05)
        return self.gecerli

    def bitir(self, *e):
        """Olayı söyler, odadan çıkar."""
        self.olay(*e)
        if self.gecerli:
            self.net.leave()

    def run(self):
        self.kasa = Kasa(self.room, self.pw)
        self.hat = [Hat(u, konu(self.room), self.gelen) for u in SUNUCU]
        acik = lambda: any(h.hazir for h in self.hat)
        if not self.uyu(12, acik):
            return self.kapat()
        if not acik():
            return self.bitir("hata", "Oda sunucusuna ulaşılamadı. İnternetin açık mı?")
        if not self.uyu(DINLE):
            return self.kapat()
        with self.kilit:
            kisi, yabanci = dict(self.kisi), self.yabanci
        if self.yeni and (kisi or yabanci):
            return self.bitir("hata", "\"%s\" adında açık bir oda var. Başka bir ad seç." % self.room)
        if yabanci and not kisi:
            return self.bitir("sifre", self.room, "Şifre yanlış!" if self.pw else "\"%s\" odası şifreli." % self.room)
        if len(kisi) >= MAXP:
            return self.bitir("hata", "Oda dolu (en çok %d kişi)." % MAXP)
        ad, k, adlar = self.ad, 2, {q["ad"] for q in kisi.values()}
        while self.ad in adlar:
            self.ad, k = "%s %d" % (ad[:11], k), k + 1
        n = self.net
        if not self.gecerli:
            return self.kapat()
        self.bas = time.monotonic()
        n.room, n.ad, n.players, n.time, n.host = self.room, self.ad, kisi, None, not kisi
        n.id, n.busy = self.id, False
        self.olay("ok", self.room, self.room, self.pw, len(kisi))
        uyari, kopuk = False, 0.
        while self.uyu(.1):
            now = time.monotonic()
            if now - self.son > KALP * 1.5:                  # pencere sürüklenirken oyun durur, oda durmasın
                self.yer(self.st)
            with self.kilit:
                for i in [i for i, q in self.kisi.items() if now - q["gor"] > SUS]:
                    del self.kisi[i]
                yeni, yabanci = dict(self.kisi), self.yabanci
            for i in yeni:
                if i not in n.players:
                    self.olay("gir", yeni[i]["ad"])
            for i in n.players:
                if i not in yeni:
                    self.olay("cik", n.players[i]["ad"])
            if not self.gecerli:
                break
            n.players = yeni
            eski = min(yeni.items(), key=lambda q: (round(q[1]["bas"] / 2), q[0]), default=None)
            n.host = not eski or (round(self.bas / 2), self.id) < (round(eski[1]["bas"] / 2), eski[0])
            n.time = None if n.host else eski[1]["t"]
            if yabanci and not uyari and now - yabanci < 5:
                uyari = True
                self.olay("uyari", "Bu odaya başka şifre yazan biri var. Birbirinizi göremezsiniz.")
            kopuk = 0. if acik() else kopuk or now
            if kopuk and now - kopuk > 25:
                return self.bitir("hata", "İnternet koptu, odadan çıkıldı.")
        self.kapat()
