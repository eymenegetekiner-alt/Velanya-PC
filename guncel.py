"""Oyun içinden güncelleme: yeni sürümü sorar, indirir, denetler, kurar."""
import hashlib, json, os, re, shutil, ssl, subprocess, sys, threading, time, zipfile
import urllib.error, urllib.request
import surum

for _o in (sys.stdout, sys.stderr):                          # Türkçe harf bazı Windows'larda print'i çökertmesin
    if hasattr(_o, "reconfigure"):
        _o.reconfigure(errors="replace")

BURASI = os.path.dirname(os.path.abspath(__file__))
ANDROID = "ANDROID_ARGUMENT" in os.environ
APK = "https://github.com/eymenegetekiner-alt/Velanya/releases/"
PC_BILGI = "https://raw.githubusercontent.com/eymenegetekiner-alt/Velanya-PC/main/surum.py"
PC_ZIP = "https://github.com/eymenegetekiner-alt/Velanya-PC/archive/refs/heads/main.zip"
PC_SURUM = "https://github.com/eymenegetekiner-alt/Velanya-PC/releases/"
SABIR = 90                                                   # bu kadar saniye hiç veri gelmezse vazgeç


def paket():
    """Paketlenmiş sürümlerde (.exe, .app, .deb, .AppImage) güncellemenin dosya adı, yoksa boş."""
    if not getattr(sys, "frozen", False):
        return ""
    if sys.platform == "win32":
        return "VelanyaCraft.exe"
    if sys.platform == "darwin":
        return "VelanyaCraft-Mac.zip"
    try:
        with open(os.path.join(BURASI, "paket.txt")) as f:
            ad = f.read().strip()
    except OSError:
        ad = "Ubuntu"
    return "VelanyaCraft-%s.%s" % (ad, "AppImage" if os.environ.get("APPIMAGE") else "deb")


PAKET = paket()
SABIT = ANDROID or bool(PAKET)                               # dosya hep aynı: yarım kalan indirme sürdürülebilir


def veri(yan):
    """Kayıtların klasörü. Paketli sürümde kullanıcının kendi klasörü (yanında eski kayıt varsa orası)."""
    if not getattr(sys, "frozen", False) or os.path.exists(os.path.join(yan, "velanya_kayit.json")):
        return yan
    ev = os.path.expanduser("~")
    if sys.platform == "win32":
        k = os.environ.get("APPDATA") or ev
    elif sys.platform == "darwin":
        k = os.path.join(ev, "Library", "Application Support")
    else:
        k = os.environ.get("XDG_DATA_HOME") or os.path.join(ev, ".local", "share")
    k = os.path.join(k, "VelanyaCraft")
    os.makedirs(k, exist_ok=True)
    return k


def deb_oyun(b):
    """.deb'in içindeki oyun dosyasını verir (kurmak yönetici şifresi isterdi)."""
    import io, tarfile
    i = 8
    while i + 60 <= len(b):
        ad, boy = b[i:i + 16].decode().strip().rstrip("/"), int(b[i + 48:i + 58])
        if ad.startswith("data.tar"):
            with tarfile.open(fileobj=io.BytesIO(b[i + 60:i + 60 + boy])) as t:
                return t.extractfile("./opt/velanyacraft/VelanyaCraft").read()
        i += 60 + boy + boy % 2
    raise Hata("İnen dosya eksik. Tekrar dene.")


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
        self.hedef = os.environ.get("APPIMAGE") or sys.executable
        if PAKET:
            try:
                os.remove(self.hedef + ".eski")
            except OSError:
                pass
        self.dur = False

    @property
    def dosya(self):
        return os.path.join(self.klasor, "guncelleme.apk" if ANDROID else "guncelleme.paket" if PAKET else "guncelleme.zip")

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
        if PAKET:
            d = json.loads(ac(PC_SURUM + "latest/download/surum.json").read().decode("utf-8"))
            q = d["dosyalar"][PAKET]
            self.yeni, self.notlar, self.boy, self.ozet = int(d["surum"]), str(d.get("yeni", "")), int(q["boy"]), str(q["sha256"])
            return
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
        if PAKET:
            return PC_SURUM + "download/v1.0.%d/%s" % (self.yeni, PAKET)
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
            if not SABIT and var:                          # zip her seferinde yeniden üretilir, devam edilemez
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
        if PAKET:
            return self._paket()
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

    def _paket(self):
        """Çalışan dosyayı yenisiyle değiştirir; olmazsa eskisi yerinde kalır."""
        h = self.hedef
        if sys.platform == "darwin":
            h = self.hedef = h.split(".app/")[0] + ".app"
            if "/AppTranslocation/" in h or not os.access(os.path.dirname(h), os.W_OK):
                raise Hata("Önce VelanyaCraft'ı Uygulamalar klasörüne taşı, oradan açıp tekrar dene.")
            g = os.path.join(self.klasor, "yeni_app")
            shutil.rmtree(g, ignore_errors=True)
            subprocess.check_call(["ditto", "-xk", self.dosya, g])
            yeni = os.path.join(g, "VelanyaCraft.app")
            if not os.path.isdir(yeni):
                raise Hata("İnen dosya eksik. Tekrar dene.")
            shutil.rmtree(h + ".eski", ignore_errors=True)
            os.rename(h, h + ".eski")
            try:
                shutil.move(yeni, h)
            except OSError:
                shutil.rmtree(h, ignore_errors=True)
                os.rename(h + ".eski", h)
                raise Hata("Uygulama değiştirilemedi. Tekrar dene.")
            shutil.rmtree(h + ".eski", ignore_errors=True)
            shutil.rmtree(g, ignore_errors=True)
            self.sil()
            return
        with open(self.dosya, "rb") as f:
            b = f.read()
        if PAKET.endswith(".deb"):
            b = deb_oyun(b)
            if not os.access(os.path.dirname(h), os.W_OK):   # /opt yöneticinin: kendi klasörüne koy, menüdeki kısayol onu açar
                h = self.hedef = os.path.join(self.klasor, "VelanyaCraft")
        try:
            with open(h + ".yeni", "wb") as f:
                f.write(b)
            os.chmod(h + ".yeni", 0o755)
            if os.path.exists(h):
                if os.path.exists(h + ".eski"):
                    os.remove(h + ".eski")
                os.rename(h, h + ".eski")                    # Windows çalışan .exe'yi silmez ama adını değiştirir
            try:
                os.rename(h + ".yeni", h)
            except OSError:
                os.rename(h + ".eski", h)
                raise
        except OSError:
            raise Hata("Dosya değiştirilemedi. Oyunu masaüstüne taşıyıp tekrar dene.")
        self.sil()

    def yeniden(self):
        if PAKET:
            e = {k: v for k, v in os.environ.items() if k not in ("APPIMAGE", "APPDIR", "ARGV0", "OWD")}
            e["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
            if "LD_LIBRARY_PATH_ORIG" in e:
                e["LD_LIBRARY_PATH"] = e.pop("LD_LIBRARY_PATH_ORIG")
            elif sys.platform.startswith("linux"):
                e.pop("LD_LIBRARY_PATH", None)
            subprocess.Popen(["open", "-n", self.hedef] if sys.platform == "darwin" else [self.hedef], env=e, start_new_session=sys.platform != "win32")
            return
        subprocess.Popen([sys.executable, os.path.join(BURASI, "main.py")], cwd=BURASI)
