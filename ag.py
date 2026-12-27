# -*- coding: utf-8 -*-
"""VelanyaCraft çok oyunculu: aynı Wi-Fi'daki bilgisayar, tablet ve telefonlar. Bir cihaz odayı kurar, diğerleri IP ile girer."""
import hashlib, hmac, json, math, os, select, socket, threading, time

PORT = 50513
BIZIM = "192.168.1.13"
MAXP = 8
ALAN = ("yer", "x", "y", "a", "h", "car", "col", "k", "sit")


def my_ip():
    """Bu cihazın ev ağındaki adresi."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.1.1", 9))                        # veri göndermez, sadece adresi öğrenir
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def proof(nonce, pw):
    """Şifre ağda açık gitmez: sadece bu kanıt gider."""
    return hmac.new(pw.encode("utf-8"), nonce.encode("ascii"), hashlib.sha256).hexdigest()


def num(v, lim=1e7):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.
    return max(-lim, min(lim, v)) if math.isfinite(v) else 0.


def clean_name(v):
    v = "".join(c for c in str(v) if c.isalnum() or c in " _-").strip()[:14]
    return v or "Oyuncu"


def clean_room(v):
    """Oda adı: ne yazılırsa kabul (nokta, boşluk, sayı, her harf)."""
    return " ".join("".join(c for c in str(v) if c.isprintable()).split())[:20]


def same(a, b):
    """Büyük küçük harf ve boşluk farkı önemli değil."""
    f = lambda t: "".join(clean_room(t).replace("İ", "i").replace("I", "i").replace("ı", "i").lower().split())
    return f(a) == f(b)


def is_ip(v):
    p = v.strip().split(".")
    return len(p) == 4 and all(q.isascii() and q.isdigit() and int(q) < 256 for q in p)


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


class Lines:
    """Satır satır JSON okuyan bağlantı."""

    def __init__(self, sock):
        self.s, self.buf, self.lock = sock, b"", threading.Lock()
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def read(self):
        while b"\n" not in self.buf:
            d = self.s.recv(4096)
            if not d:
                raise OSError("kapandı")
            self.buf += d
            if len(self.buf) > 65536:
                raise OSError("çok uzun")
        l, self.buf = self.buf.split(b"\n", 1)
        return json.loads(l.decode("utf-8"))

    def send(self, d):
        with self.lock:
            self.s.sendall(json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n")

    def close(self):
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.s.close()


class Server:
    """Odayı kuran cihazda çalışır."""

    def __init__(self, room, pw):
        self.room, self.pw = room, pw
        self.cl, self.next, self.on, self.time = {}, 1, True, None
        self.lock = threading.Lock()
        self.bad = {}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name != "nt":
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        for k in range(12):                                  # az önce kapanan oda yeri bırakana kadar bekle
            try:
                self.sock.bind(("0.0.0.0", PORT))
                break
            except OSError:
                if k == 11:
                    self.sock.close()
                    raise
                time.sleep(.15)
        self.sock.settimeout(.5)
        self.sock.listen(8)
        for f in (self.accept, self.share, self.answer):
            threading.Thread(target=f, daemon=True).start()

    def accept(self):
        while self.on:
            try:
                s, a = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            s.settimeout(8)
            threading.Thread(target=self.client, args=(s, a[0]), daemon=True).start()

    def client(self, s, ip):
        c, me = Lines(s), None
        try:
            nonce = os.urandom(16).hex()
            c.send(dict(oda=self.room, sifre=bool(self.pw), n=nonce, kisi=len(self.cl)))
            d = c.read()
            n, t = self.bad.get(ip, (0, 0))
            if n >= 5 and time.time() - t < 30:              # şifre denemesini yavaşlat
                return c.send(dict(hata="Çok yanlış denedin, 30 saniye bekle."))
            if self.pw and not hmac.compare_digest(str(d.get("p", "")).encode("utf-8"), proof(nonce, self.pw).encode()):
                self.bad[ip] = (n + 1 if n < 5 else 1, time.time())
                return c.send(dict(hata="Şifre yanlış!"))
            self.bad.pop(ip, None)
            with self.lock:
                if len(self.cl) >= MAXP:
                    return c.send(dict(hata="Oda dolu (en çok %d kişi)." % MAXP))
                me, self.next = self.next, self.next + 1
                ad = clean_name(d.get("ad"))
                names = {q["ad"] for q in self.cl.values()}
                base, i = ad, 2
                while ad in names:
                    ad, i = "%s %d" % (base, i), i + 1
            c.send(dict(id=me, ad=ad))
            with self.lock:
                self.cl[me] = dict(c=c, ad=ad, st=None)
            s.settimeout(20)
            while self.on:
                d = c.read()
                st = clean(d)
                if st:
                    self.cl[me]["st"] = st
                    if me == 1 and "t" in d:
                        self.time = num(d["t"], 1440)
        except (OSError, ValueError, AttributeError, KeyError):
            pass
        finally:
            self.cl.pop(me, None)
            c.close()

    def share(self):
        """Herkesin yerini herkese saniyede 15 kez yollar."""
        while self.on:
            time.sleep(1 / 15)
            with self.lock:
                l = list(self.cl.items())
            msg = dict(o={str(i): dict(q["st"], ad=q["ad"]) if q["st"] else dict(ad=q["ad"], yer="") for i, q in l}, t=self.time)
            for i, q in l:
                try:
                    q["c"].send(msg)
                except OSError:
                    q["c"].close()

    def answer(self):
        """'Odaları ara' diyenlere cevap verir."""
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            u.bind(("0.0.0.0", PORT))
            u.settimeout(1)
            while self.on:
                try:
                    d, a = u.recvfrom(64)
                    if d == b"VELANYACRAFT?":
                        u.sendto(json.dumps(dict(oda=self.room, sifre=bool(self.pw), n=len(self.cl))).encode("utf-8"), a)
                except socket.timeout:
                    pass
                except OSError:
                    time.sleep(.2)
        except OSError:
            pass
        finally:
            u.close()

    def stop(self):
        self.on = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()
        for q in list(self.cl.values()):
            q["c"].close()


def knock(ips, wait=1.6):
    """Ev ağındaki cihazların oyun kapısını (sadece PORT) aynı anda çalar; oda varsa kendini tanıtır."""
    out, wait_c, wait_r = {}, {}, {}
    for ip in ips:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setblocking(False)
        try:
            s.connect_ex((ip, PORT))
            wait_c[s] = ip
        except OSError:
            s.close()
    end = time.time() + wait
    while (wait_c or wait_r) and time.time() < end:
        try:
            r, w, x = select.select(list(wait_r), list(wait_c), list(wait_c), .1)
        except (OSError, ValueError):
            break
        for s in set(w) | set(x):
            ip = wait_c.pop(s, None)
            if ip and s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR) == 0 and s not in x:
                wait_r[s] = [ip, b""]
            else:
                s.close()
        for s in r:
            q = wait_r[s]
            try:
                d = s.recv(1024)
            except OSError:
                d = b""
            q[1] += d
            if not d or b"\n" in q[1] or len(q[1]) > 4000:
                try:
                    h = json.loads(q[1].split(b"\n")[0].decode("utf-8"))
                    if "oda" in h:
                        out[q[0]] = dict(oda=str(h["oda"])[:30], sifre=bool(h.get("sifre")), n=int(num(h.get("kisi"), 99)))
                except (ValueError, TypeError):
                    pass
                del wait_r[s]
                s.close()
    for s in list(wait_c) + list(wait_r):
        s.close()
    return out


def search():
    """Ağdaki açık odalar: [(ip, bilgi)]. Önce duyuru, sonra tek tek kapı çalma."""
    out = {}
    ip = my_ip()
    if ip != "127.0.0.1":
        net = ip.rsplit(".", 1)[0]
        for k in range(1, 255, 64):
            out.update(knock(["%s.%d" % (net, q) for q in range(k, min(255, k + 64))], 1.))
    out.update({k: v for k, v in announce().items() if k not in out})
    return sorted(out.items())


def announce():
    """Yayınla sorar: 'oda var mı?'"""
    out = {}
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        u.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        u.settimeout(.25)
        ip = my_ip()
        for k in range(3):
            for a in ("255.255.255.255", ip.rsplit(".", 1)[0] + ".255", BIZIM, "127.0.0.1"):
                try:
                    u.sendto(b"VELANYACRAFT?", (a, PORT))
                except OSError:
                    pass
            t = time.time() + .3
            while time.time() < t:
                try:
                    d, a = u.recvfrom(512)
                    q = json.loads(d.decode("utf-8"))
                    out[ip if a[0] == "127.0.0.1" else a[0]] = dict(oda=str(q.get("oda"))[:30], sifre=bool(q.get("sifre")), n=int(num(q.get("n"), 99)))
                except (socket.timeout, OSError, ValueError, AttributeError):
                    pass
    finally:
        u.close()
    return out


class Net:
    """Oyunun ağ tarafı. Bağlantı ayrı iş parçacığında; olaylar poll() ile alınır."""

    def __init__(self):
        self.server = self.c = None
        self.id = None
        self.ad = self.room = ""
        self.players, self.time = {}, None
        self.ev, self.busy = [], False
        self.last, self.gen = 0., 0

    on = property(lambda s: s.id is not None)
    host = property(lambda s: s.server is not None)

    def poll(self):
        e, self.ev = self.ev, []
        return e

    def create(self, name, pw, room=""):
        self.leave()
        try:
            self.server = Server(clean_room(room) or clean_name(name) + " odası", pw)
        except OSError:
            self.ev.append(("hata", "Oda kurulamadı. Bu cihazda zaten açık bir oda olabilir."))
            return
        self.join("127.0.0.1", name, pw)

    def join(self, ip, name, pw):
        if self.c:
            self.leave()
        self.busy, self.gen = True, self.gen + 1
        threading.Thread(target=self._run, args=(ip, name, pw, self.gen), daemon=True).start()

    def _run(self, ip, name, pw, gen):
        c, was = None, False
        try:
            s = socket.create_connection((ip, PORT), 4)
            s.settimeout(8)
            c = Lines(s)
            h = c.read()
            if h.get("sifre") and not pw:
                self.ev.append(("sifre", ip))
                return
            c.send(dict(ad=clean_name(name), p=proof(str(h["n"]), pw)))
            r = c.read()
            if "hata" in r:
                self.ev.append(("sifre" if "Şifre" in r["hata"] else "hata", ip if "Şifre" in r["hata"] else str(r["hata"])[:80], str(r["hata"])[:80]))
                return
            if gen != self.gen:
                return
            self.c, self.room, self.ad, self.players = c, str(h.get("oda"))[:30], str(r["ad"])[:20], {}
            self.id, was = int(r["id"]), True
            self.ev.append(("ok", self.room, ip, pw))
            while gen == self.gen:
                d = c.read()
                new = {}
                for k, v in list(d.get("o", {}).items())[:MAXP]:
                    if int(k) != self.id and isinstance(v, dict):
                        new[int(k)] = dict(clean(v), ad=clean_name(v.get("ad")))
                for k in new:
                    if k not in self.players:
                        self.ev.append(("gir", new[k]["ad"]))
                for k in self.players:
                    if k not in new:
                        self.ev.append(("cik", self.players[k]["ad"]))
                self.players = new
                self.time = num(d["t"], 1440) if d.get("t") is not None else None
        except socket.timeout:
            if gen == self.gen:
                self.ev.append(("hata", "Oda bağlantısı koptu." if was else "%s cevap vermiyor. Oda açık mı, aynı Wi-Fi'da mısınız?" % ip))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            if gen == self.gen:
                self.ev.append(("hata", "Oda kapandı." if was else "%s adresinde açık oda yok." % ip))
        finally:
            if c:
                c.close()
            if gen == self.gen:
                self.busy = False
                if was or not self.on:
                    self.c, self.id, self.players, self.time = None, None, {}, None
                if self.server:
                    self.server.stop()
                    self.server = None

    def send(self, st):
        """Kendi yerini saniyede en çok 15 kez yollar."""
        now = time.time()
        if not self.c or now - self.last < 1 / 15:
            return
        self.last = now
        try:
            self.c.send(st)
        except OSError:
            pass

    def leave(self):
        self.gen += 1
        if self.c:
            self.c.close()
        if self.server:
            self.server.stop()
        self.server = self.c = self.id = self.time = None
        self.players, self.busy = {}, False
