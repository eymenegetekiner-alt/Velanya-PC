"""Paketi açar, menüden yeni oyuna girer, yürür ve ekran görüntüsü alır (GitHub'da çalışır)."""
import os, subprocess, sys, time
os.makedirs("goruntu", exist_ok=True)
sys.stderr = sys.stdout = open("goruntu/deneme.txt", "w", buffering=1, encoding="utf-8")
import pyautogui as p
p.FAILSAFE = False
n = [0]


def cek(ad):
    n[0] += 1
    if sys.platform.startswith("linux"):
        subprocess.call(["scrot", "goruntu/%d_%s.png" % (n[0], ad)])
    elif sys.platform == "darwin":
        subprocess.call(["screencapture", "-x", "goruntu/%d_%s.png" % (n[0], ad)])
    else:
        p.screenshot("goruntu/%d_%s.png" % (n[0], ad))


o = subprocess.Popen([sys.argv[1]], stdout=open("goruntu/cikti.txt", "w"), stderr=subprocess.STDOUT)
time.sleep(45)
cek("baslik")
for i in range(9):                                           # yeni oyun, ülke, şehir...
    p.press("enter") if i < 2 or i > 4 else p.click(610, 400) if i == 2 else p.click(211, 224)
    time.sleep(4)
    cek("enter%d" % i)
p.keyDown("w")
time.sleep(4)
p.keyUp("w")
cek("oyun")
print("cikis kodu:", o.poll())
print(open("goruntu/cikti.txt", errors="replace").read()[-3000:])
sys.exit(0 if o.poll() is None else 1)
