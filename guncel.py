"""Oyun içinden güncelleme: yeni sürümü sorar, indirir, denetler, kurar."""
import hashlib, json, os, re, shutil, ssl, subprocess, sys, threading, time, zipfile
import urllib.error, urllib.request
import surum

BURASI = os.path.dirname(os.path.abspath(__file__))
ANDROID = "ANDROID_ARGUMENT" in os.environ
APK = "https://github.com/eymenegetekiner-alt/Velanya/releases/"
PC_BILGI = "https://raw.githubusercontent.com/eymenegetekiner-alt/Velanya-PC/main/surum.py"
PC_ZIP = "https://github.com/eymenegetekiner-alt/Velanya-PC/archive/refs/heads/main.zip"
SABIR = 90                                                   # bu kadar saniye hiç veri gelmezse vazgeç


class Hata(Exception):
    """Oyuncuya olduğu gibi gösterilen mesaj."""


def baglam():
    c = ssl.create_default_context()
    try:
        c.load_verify_locations(os.path.join(BURASI, "cacert.pem"))
    except Exception:
        pass
    return c


def ac(url, basla=0, sure=15):
    h = {"User-Agent": "VelanyaCraft", "Cache-Control": "no-cache"}
    if basla:
        h["Range"] = "bytes=%d-" % basla
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=sure, context=baglam())


def anlat(e):
    if isinstance(e, Hata):
        return str(e)
    if isinstance(e, urllib.error.HTTPError):
        return "GitHub şu an cevap vermiyor (%d). Biraz sonra tekrar dene." % e.code
    if "CERTIFICATE" in str(e):
        return "Güvenli bağlantı kurulamadı. Cihazın tarihi ve saati doğru mu?"
    if getattr(e, "errno", 0) == 28:
        return "Cihazda yer kalmamış. Biraz yer açıp tekrar dene."
    if isinstance(e, (OSError, urllib.error.URLError)):
        return "İnternete bağlanılamadı. Bağlantını açıp tekrar dene."
    return "Olmadı, tekrar dene. (%s)" % type(e).__name__


class Guncel:
    """durum: bos, bakiyor, guncel, yeni, iniyor, hazir, kuruluyor, hata"""

    def __init__(self, klasor):
        self.klasor, self.durum, self.mesaj = klasor, "bos", ""
        self.yeni, self.notlar, self.boy, self.ozet = 0, "", 0, ""
        self.inen, self.toplam, self.hiz, self.bekle = 0, 0, 0., False
        self.is_ = None
        self.dur = False

    @property
    def dosya(self):
        return os.path.join(self.klasor, "guncelleme.apk" if ANDROID else "guncelleme.zip")

    def calis(self, f):
        if self.is_ and self.is_.is_alive():
            return
        def g():
            try:
                f()
            except Exception as e:
                self.durum, self.mesaj = "hata", anlat(e)
        self.dur = False
        self.is_ = threading.Thread(target=g, daemon=True)
        self.is_.start()

    # ---------------------------------------------------------------- sor
    def bak(self):
        if not (self.is_ and self.is_.is_alive()):
            self.durum = "bakiyor"
            self.calis(self._bak)

    def _bak(self):
        for n in range(3):
            try:
                self._sor()
                break
            except urllib.error.HTTPError:
                raise
            except OSError:
                if n == 2:
                    raise
                time.sleep(1.5)
        if self.yeni <= surum.SURUM:
            self.sil()
            self.durum = "guncel"
        else:
            self.durum = "hazir" if self.saglam() else "yeni"

    def _sor(self):
        self.boy, self.ozet, self.notlar = 0, "", ""
        if not ANDROID:
            t = ac(PC_BILGI).read().decode("utf-8")
            self.yeni = int(re.search(r"SURUM = (\d+)", t)[1])
            q = re.search(r'YENI = "(.*)"', t)
            self.notlar = q[1] if q else ""
            return
        try:
            d = json.loads(ac(APK + "latest/download/surum.json").read().decode("utf-8"))
            self.yeni, self.notlar, self.boy, self.ozet = int(d["surum"]), str(d.get("yeni", "")), int(d.get("boy", 0)), str(d.get("sha256", ""))
        except (urllib.error.HTTPError, ValueError, KeyError):   # bilgi dosyası yoksa sürüm sayfasının adresinden
            with ac(APK + "latest") as c:
                self.yeni = int(re.search(r"v1\.0\.(\d+)", c.geturl())[1])

    # ---------------------------------------------------------------- indir
    def adres(self):
        return APK + "download/v1.0.%d/Velanya.apk" % self.yeni if ANDROID else PC_ZIP

    def iz(self):
        return self.dosya + ".%d.yarim" % self.yeni

    def sil(self, hepsi=True):
        try:
            for f in os.listdir(self.klasor):
                if f.startswith("guncelleme.") and (hepsi or os.path.join(self.klasor, f) != self.iz()):
                    os.remove(os.path.join(self.klasor, f))
        except OSError:
            pass

    def saglam(self):
        """İnen dosya tam, bozulmamış ve doğru sürüm mü?"""
        try:
            with open(self.dosya + ".surum") as f:
                if int(f.read()) != self.yeni:
                    return False
            return self.denetle(self.dosya)
        except (OSError, ValueError):
            return False

    def denetle(self, f):
        if self.boy and os.path.getsize(f) != self.boy:
            return False
        if self.ozet:
            h = hashlib.sha256()
            with open(f, "rb") as q:
                for p in iter(lambda: q.read(1 << 18), b""):
                    h.update(p)
            return h.hexdigest() == self.ozet
        try:
            with zipfile.ZipFile(f) as z:
                return z.testzip() is None
        except Exception:
            return False

    def indir(self):
        if not (self.is_ and self.is_.is_alive()):
            self.durum, self.inen, self.hiz, self.bekle = "iniyor", 0, 0., False
            self.calis(self._indir)

    def vazgec(self):
        self.dur = True

    def _indir(self):
        self.sil(False)
        if shutil.disk_usage(self.klasor).free < 120e6:
            raise Hata("Cihazda yer az kalmış. 120 MB yer açıp tekrar dene.")
        for deneme in range(2):
            if not self._cek():
                self.durum = "yeni"
                return
            if self.denetle(self.iz()):
                os.replace(self.iz(), self.dosya)
                with open(self.dosya + ".surum", "w") as f:
                    f.write(str(self.yeni))
                self.durum = "hazir"
                return
            os.remove(self.iz())                             # bozuk indi: baştan
        raise Hata("Dosya bozuk indi. Tekrar dene.")

    def _cek(self):
        """Kopunca kaldığı yerden sürer. Vazgeçilirse False."""
        son = time.time()
        while True:
            var = os.path.getsize(self.iz()) if os.path.exists(self.iz()) else 0
            if not ANDROID and var:                          # zip her seferinde yeniden üretilir, devam edilemez
                os.remove(self.iz())
                var = 0
            self.inen = var
            if self.boy and var == self.boy:
                return True
            try:
                with ac(self.adres(), var) as c:
                    if var and c.status != 206:              # sunucu devam ettirmedi: baştan
                        var = self.inen = 0
                    n = int(c.headers.get("Content-Length") or 0)
                    self.toplam = var + n if n else self.boy
                    t0, b0 = time.time(), self.inen
                    with open(self.iz(), "ab" if var else "wb") as f:
                        while True:
                            if self.dur:
                                return False
                            p = c.read(1 << 16)
                            if not p:
                                break
                            f.write(p)
                            self.inen += len(p)
                            son, self.bekle = time.time(), False
                            self.hiz = (self.inen - b0) / max(.2, son - t0)
                if not self.toplam or self.inen >= self.toplam:
                    return True
            except urllib.error.HTTPError as e:
                if e.code == 416:                            # yarım dosya zaten uymuyor
                    os.remove(self.iz())
                elif e.code < 500:
                    raise
            except OSError as e:
                if e.errno == 28:
                    raise
            except Exception:                                # http.client'in yarıda kesilme hataları
                pass
            self.bekle = True
            if time.time() - son > SABIR:
                raise Hata("İnternet kesildi. Açılınca tekrar dene, kaldığı yerden sürer.")
            for _ in range(20):
                if self.dur:
                    return False
                time.sleep(.1)

    # ---------------------------------------------------------------- kur
    def kur(self):
        """Ana iş parçacığından çağrılır. PC'de True dönerse oyun kapanıp yenisi açılır."""
        try:
            if not os.path.exists(self.dosya):
                self.durum = "yeni"
                return False
            if ANDROID:
                from jnius import autoclass
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                autoclass("org.velanya.velanya.Kur").ac(act, self.dosya)
                self.durum = "hazir"
                return False
            self._pc()
            return True
        except Exception as e:
            print("guncelleme:", repr(e))
            self.durum = "hata"
            self.mesaj = str(e) if isinstance(e, Hata) else "Kurulum başlatılamadı. Tekrar dene. (%s)" % type(e).__name__
            return False

    def _pc(self):
        if getattr(sys, "frozen", False):
            raise Hata("Bu .exe sürümü kendini yenileyemez. GitHub'daki Velanya-PC'yi indir.")
        yeni = {}
        with zipfile.ZipFile(self.dosya) as z:
            for n in z.namelist():
                q = n.split("/")
                if len(q) == 2 and q[1].endswith((".py", ".pak", ".pem")):
                    yeni[q[1]] = z.read(n)
        if "main.py" not in yeni or "surum.py" not in yeni:
            raise Hata("İnen dosya eksik. Tekrar dene.")
        for n, b in yeni.items():
            if n.endswith(".py"):
                compile(b, n, "exec")                        # bozuk dosya oyunun üstüne yazılmasın
        eski = {}
        try:
            for n, b in yeni.items():
                y = os.path.join(BURASI, n)
                if os.path.exists(y):
                    with open(y, "rb") as f:
                        eski[n] = f.read()
                else:
                    eski[n] = None
                with open(y + ".yeni", "wb") as f:
                    f.write(b)
                os.replace(y + ".yeni", y)
        except OSError:
            for n, b in eski.items():                        # yarım kalmasın: eskisine dön
                y = os.path.join(BURASI, n)
                if b is not None:
                    with open(y, "wb") as f:
                        f.write(b)
            raise Hata("Dosyalar yazılamadı. Oyunun klasörünü masaüstüne taşıyıp tekrar dene.")
        self.sil()

    def yeniden(self):
        subprocess.Popen([sys.executable, os.path.join(BURASI, "main.py")], cwd=BURASI)
