#!/bin/bash
# Ubuntu / ETAP: dist/VelanyaCraft dosyasından .deb ve .AppImage yapar.  linux.sh Ubuntu|ETAP
set -e
AD=$1; cd "$(dirname "$0")/.."; V=1.0.$(sed -n 's/^SURUM = //p' surum.py); K=$(mktemp -d)
GEREK="libc6 (>= 2.28), libgl1, libx11-6"; [ "$AD" = ETAP ] && GEREK="$GEREK, libgles2, libegl1"
masa() { printf '[Desktop Entry]\nType=Application\nName=VelanyaCraft\nComment=3D şehir yaşam oyunu\nExec=%s\nIcon=velanyacraft\nCategories=Game;\nTerminal=false\n' "$1"; }
mkdir -p $K/deb/{DEBIAN,opt/velanyacraft,usr/bin,usr/share/applications,usr/share/icons/hicolor/256x256/apps}
install -m755 dist/VelanyaCraft $K/deb/opt/velanyacraft/VelanyaCraft
echo $V > $K/deb/opt/velanyacraft/surum
cat > $K/deb/usr/bin/velanyacraft <<'EOF'
#!/bin/sh
# Oyunun içinden güncellendiyse yenisi kullanıcının klasöründedir
Y="${XDG_DATA_HOME:-$HOME/.local/share}/VelanyaCraft/VelanyaCraft"
if [ -x "$Y" ] && [ "$Y" -nt /opt/velanyacraft/VelanyaCraft ]; then exec "$Y" "$@"; fi
exec /opt/velanyacraft/VelanyaCraft "$@"
EOF
chmod 755 $K/deb/usr/bin/velanyacraft
masa velanyacraft > $K/deb/usr/share/applications/velanyacraft.desktop
cp paket/simge.png $K/deb/usr/share/icons/hicolor/256x256/apps/velanyacraft.png
printf 'Package: velanyacraft\nVersion: %s\nArchitecture: amd64\nMaintainer: eymenegetekiner-alt <eymenegetekiner-alt@users.noreply.github.com>\nDepends: %s\nSection: games\nPriority: optional\nInstalled-Size: %s\nHomepage: https://github.com/eymenegetekiner-alt/Velanya-PC\nDescription: VelanyaCraft, 3D şehir yaşam oyunu\n Python kurmak gerekmez, içinde gelir.\n' "$V" "$GEREK" "$(du -sk $K/deb | cut -f1)" > $K/deb/DEBIAN/control
dpkg-deb --root-owner-group -Zxz --build $K/deb VelanyaCraft-$AD.deb
mkdir $K/app; install -m755 dist/VelanyaCraft $K/app/AppRun; masa VelanyaCraft > $K/app/velanyacraft.desktop; cp paket/simge.png $K/app/velanyacraft.png
ARCH=x86_64 "${APPIMAGETOOL:-appimagetool}" --appimage-extract-and-run -n $K/app VelanyaCraft-$AD.AppImage
chmod +x VelanyaCraft-$AD.AppImage; ls -la VelanyaCraft-$AD.*
