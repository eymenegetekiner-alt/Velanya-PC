# PyInstaller tarifi.  SURUMU=ETAP ise dokunmatik sürüm.
import os, sys
KOK = os.path.abspath(os.path.join(SPECPATH, ".."))
AD = os.environ.get("SURUMU", "")
DOK = os.path.join(KOK, "dokunmatik")
yol = ([DOK] if AD == "ETAP" else []) + [KOK]
with open(os.path.join(SPECPATH, "paket.txt"), "w") as f:
    f.write(AD)
veri = [(os.path.join(KOK, "ses.pak"), "."), (os.path.join(KOK, "cacert.pem"), "."), (os.path.join(KOK, "fonts"), "fonts"), (os.path.join(SPECPATH, "paket.txt"), ".")]
MAC = sys.platform == "darwin"
a = Analysis([os.path.join(yol[0], "main.py")], pathex=yol, datas=veri, hiddenimports=["OpenGL.platform.egl", "OpenGL.platform.glx"] if sys.platform.startswith("linux") else [],
             excludes=["tkinter", "numpy", "PIL", "test", "unittest", "pydoc", "OpenGL_accelerate"])
# bunlar bilgisayarın kendisinden gelmeli, yoksa ekran kartı sürücüsü yüklenemez
KALSIN = ("libstdc++", "libgcc_s", "libGL", "libEGL", "libdrm", "libgbm", "libX", "libxcb", "libexpat", "libasound", "libpulse", "libwayland")
if sys.platform.startswith("linux"):
    a.binaries = [b for b in a.binaries if "pygame_ce.libs" in b[0] or not os.path.basename(b[0]).startswith(KALSIN)]
pyz = PYZ(a.pure)
simge = os.path.join(SPECPATH, "simge.png")
if MAC:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="VelanyaCraft", console=False, icon=simge, target_arch="universal2")
    c = COLLECT(exe, a.binaries, a.datas, name="VelanyaCraft")
    s = open(os.path.join(KOK, "surum.py"), encoding="utf-8").read().split("SURUM = ")[1].split()[0]
    app = BUNDLE(c, name="VelanyaCraft.app", icon=simge, bundle_identifier="org.velanya.velanyacraft", version="1.0." + s,
                 info_plist={"NSHighResolutionCapable": False, "CFBundleShortVersionString": "1.0." + s, "LSMinimumSystemVersion": "10.13", "NSLocalNetworkUsageDescription": "Çok oyunculu odalar için."})
else:
    vi = None
    if sys.platform == "win32":                              # kurulum sihirbazı yüklü sürümü buradan okur
        from PyInstaller.utils.win32.versioninfo import VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct
        n = int(open(os.path.join(KOK, "surum.py"), encoding="utf-8").read().split("SURUM = ")[1].split()[0])
        vi = VSVersionInfo(ffi=FixedFileInfo(filevers=(1, 0, n, 0), prodvers=(1, 0, n, 0)),
                           kids=[StringFileInfo([StringTable("041f04b0", [StringStruct("ProductName", "VelanyaCraft"), StringStruct("FileDescription", "VelanyaCraft"), StringStruct("FileVersion", "1.0.%d" % n), StringStruct("ProductVersion", "1.0.%d" % n)])]),
                                 VarFileInfo([VarStruct("Translation", [0x041f, 1200])])])
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="VelanyaCraft", console=False, upx=False, icon=simge if sys.platform == "win32" else None, version=vi)
