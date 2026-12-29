"""Kurulum sihirbazını gerçekten açıp ekran görüntüsü alır (GitHub'da çalışır)."""
import os, subprocess, sys, time
import pyautogui as p
p.FAILSAFE = False
os.makedirs("goruntu", exist_ok=True)
EXE = os.path.join(os.environ["ProgramFiles"], "VelanyaCraft", "VelanyaCraft.exe")
S = os.path.abspath("VelanyaCraft-Setup.exe")


def ac():
    q = subprocess.Popen([S])
    time.sleep(7)
    return q


def cek(ad):
    p.screenshot("goruntu/%s.png" % ad)


q = ac()                                                     # ilk kurulum
cek("1_klasor")
p.press("enter"); time.sleep(2); cek("2_kisayol")
p.press("enter"); time.sleep(2); cek("3_kur")
p.press("enter"); time.sleep(14); cek("4_bitti")
subprocess.call(["taskkill", "/f", "/im", "VelanyaCraft-Setup.exe"]); subprocess.call(["taskkill", "/f", "/im", "VelanyaCraft-Setup.tmp"])
assert os.path.exists(EXE), "kurulmadi"
k = r"HKLM\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{7C0C1B0E-6B7D-4C0B-9C55-6F1D5B0E24A1}_is1".replace("\\\\", "\\")
q = ac(); cek("5_ayni_surum")                                # Onar, Kaldır
subprocess.call(["taskkill", "/f", "/im", "VelanyaCraft-Setup.tmp"]); subprocess.call(["taskkill", "/f", "/im", "VelanyaCraft-Setup.exe"])
subprocess.check_call(["reg", "add", k, "/v", "DisplayVersion", "/d", "1.0.1", "/f"])
os.remove(EXE)
q = ac(); cek("6_eski_surum")                                # Güncelle, Onar, Kaldır
p.press("enter"); time.sleep(2); cek("7_guncelle"); p.press("enter"); time.sleep(14)
subprocess.call(["taskkill", "/f", "/im", "VelanyaCraft-Setup.tmp"]); subprocess.call(["taskkill", "/f", "/im", "VelanyaCraft-Setup.exe"])
assert os.path.exists(EXE), "guncellenmedi"
q = ac(); p.click(330, 285); time.sleep(1); cek("8_kaldir_secili"); p.press("enter"); time.sleep(2); cek("9_soru")
p.press("enter"); time.sleep(12); cek("10_kaldirildi"); p.press("enter"); time.sleep(3)
assert not os.path.exists(EXE), "kaldirilmadi"
print("sihirbaz tamam", q.poll())
