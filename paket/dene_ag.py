"""Çok oyunculuyu gerçek internet sunucularında dener: her sunucuda tek tek, sonra hepsiyle (GitHub'da çalışır)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ag


def dene(l):
    ag.SUNUCU = l
    oda = "deneme " + os.urandom(4).hex()
    a, b, c = ag.Net(), ag.Net(), ag.Net()

    def don(sure, sart=lambda: False):
        t = time.time()
        while time.time() - t < sure and not sart():
            for i, n in enumerate((a, b, c)):
                for e in n.poll():
                    print("   ", "ABC"[i], e[:3])
                n.send(dict(yer="sehir:X", x=round(time.time() % 1000, 3), y=i, a=0, k=0))
            time.sleep(1 / 60)
    a.create("Ali", "sifre1", oda)
    don(16, lambda: a.on)
    b.join(oda.upper(), "Veli", "sifre1")
    c.join(oda, "Can", "yanlis")
    don(16, lambda: b.on and b.players and a.players)
    ok, g = bool(a.players and b.players), []
    t = time.time()
    while ok and time.time() - t < 5:
        a.send(dict(yer="sehir:X", x=round(time.time() % 1000, 3), y=0, a=0, k=0))
        for q in list(b.players.values()):
            g.append(time.time() % 1000 - q["x"])
        time.sleep(1 / 60)
    ok = ok and not c.on
    print("TAMAM" if ok else "OLMADI", l if len(l) == 1 else "hepsi", "gecikme %.0f ms" % (1000 * sorted(g)[len(g) // 2]) if g else [h.hata for h in a.oturum.hat] if a.oturum else "")
    for n in (a, b, c):
        n.leave()
    time.sleep(1)
    return ok


hepsi = list(ag.SUNUCU)
for u in hepsi:
    dene([u])
sys.exit(0 if dene(hepsi) else 1)
