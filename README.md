# VelanyaCraft (PC)

3D şehir yaşam oyunu: Windows, Mac, Ubuntu ve Pardus ETAP. Android sürümü: https://github.com/eymenegetekiner-alt/Velanya

## İndir (Python kurmak gerekmez)
| Bilgisayar | Dosya |
|---|---|
| Windows 10/11 | [Setup.exe](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-Setup.exe) (kurulumlu) ya da [VelanyaCraft.exe](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft.exe) (kurulumsuz) |
| Mac (M serisi ve Intel) | [.dmg](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-Mac.dmg) (sürükle bırak), [.pkg](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-Mac.pkg) (sihirbaz) ya da [.zip](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-Mac.zip) |
| Ubuntu, Pardus (klavyeli) | [.deb](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-Ubuntu.deb) ya da [AppImage](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-Ubuntu.AppImage) |
| Pardus ETAP akıllı tahta (dokunmatik) | [.deb](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-ETAP.deb) ya da [AppImage](https://github.com/eymenegetekiner-alt/Velanya-PC/releases/latest/download/VelanyaCraft-ETAP.AppImage) |
| Android | [Velanya.apk](https://github.com/eymenegetekiner-alt/Velanya/releases/latest/download/Velanya.apk) |

- **Windows:** imzasız olduğu için uyarı çıkarsa *Ek bilgi > Yine de çalıştır*.
- **Mac:** DMG'yi aç, VelanyaCraft'ı Uygulamalar'a sürükle. İlk açılışta engellenirse *Sistem Ayarları > Gizlilik ve Güvenlik > Yine de Aç*.
- **.deb:** çift tıkla, kur (yönetici şifresi ister). **AppImage:** sağ tık > Özellikler > çalıştırma izni ver, çift tıkla (şifre istemez).
- Yeni sürümler oyunun içinden gelir: ana menü > **Güncelleme**.

## Python ile açmak (isteyene)
[Kaynak ZIP](https://github.com/eymenegetekiner-alt/Velanya-PC/archive/refs/heads/main.zip) içinde:
- **Windows:** OYNA.bat. Python yoksa PythonSetup.exe açılır (yaklaşık 2 GB, kaynağı: https://github.com/eymenegetekiner-alt/python-setup).
- **Mac, Linux:** `sh OYNA.sh`. Linux'ta Python yoksa apt ile kurar.

## Çok oyunculu
İnternetten oynanır, aynı Wi-Fi gerekmez. Ana menü > **Çok oyunculu**: aynı oda adını yazan herkes buluşur (bilgisayar, telefon, tablet, akıllı tahta).
Bağlantı WebSocket ile, herkese açık ücretsiz MQTT sunucuları (HiveMQ, EMQX) üzerindendir; ad ve yer bilgisi şifreli gider.
Şifresiz odaya adını bilen herkes girebilir, arkadaşlarınla oynarken şifre koy.

## Tuşlar
W A S D: yürü, araba sür. SHIFT: koş. Fare: etrafa bak. E: konuş, kapıdan gir. F: arabaya bin, in.
T: telefon. M: harita. O: şehirden çık. V: kamera. F11: tam ekran. ESC: menü ve ayarlar.

İlçe konumları: GeoNames (CC BY 4.0).
