# -*- coding: utf-8 -*-
"""Türkiye'nin 81 ili, 973 ilçesi ve gerçek saatli sefer tarifesi."""
import math, time, zlib

_R = {  # bölge: (çim rengi, ev renkleri)
    "Marmara": ((112, 160, 98), [(232, 214, 184), (214, 150, 120), (236, 232, 224)]),
    "Ege": ((140, 166, 98), [(244, 242, 236), (238, 226, 200), (206, 222, 232)]),
    "Akdeniz": ((132, 172, 96), [(246, 238, 220), (240, 206, 160), (232, 190, 150)]),
    "İç Anadolu": ((172, 170, 110), [(226, 200, 160), (200, 160, 124), (216, 206, 190)]),
    "Karadeniz": ((84, 150, 84), [(170, 120, 84), (232, 226, 210), (190, 90, 74)]),
    "Doğu Anadolu": ((150, 158, 112), [(176, 150, 128), (150, 120, 104), (206, 196, 184)]),
    "Güneydoğu Anadolu": ((184, 168, 112), [(222, 190, 140), (206, 170, 120), (232, 212, 176)]),
}
# plaka sırasıyla: ad, bölge harfi, enlem, boylam
_D = """Adana A 37.0 35.3|Adıyaman G 37.8 38.3|Afyonkarahisar E 38.8 30.5|Ağrı D 39.7 43.0|Amasya K 40.7 35.8|Ankara İ 39.9 32.9|Antalya A 36.9 30.7
Artvin K 41.2 41.8|Aydın E 37.8 27.8|Balıkesir M 39.6 27.9|Bilecik M 40.1 30.0|Bingöl D 38.9 40.5|Bitlis D 38.4 42.1|Bolu K 40.7 31.6|Burdur A 37.7 30.3
Bursa M 40.2 29.1|Çanakkale M 40.2 26.4|Çankırı İ 40.6 33.6|Çorum K 40.6 35.0|Denizli E 37.8 29.1|Diyarbakır G 37.9 40.2|Edirne M 41.7 26.6|Elazığ D 38.7 39.2
Erzincan D 39.8 39.5|Erzurum D 39.9 41.3|Eskişehir İ 39.8 30.5|Gaziantep G 37.1 37.4|Giresun K 40.9 38.4|Gümüşhane K 40.5 39.5|Hakkâri D 37.6 43.7|Hatay A 36.2 36.2
Isparta A 37.8 30.6|Mersin A 36.8 34.6|İstanbul M 41.0 29.0|İzmir E 38.4 27.1|Kars D 40.6 43.1|Kastamonu K 41.4 33.8|Kayseri İ 38.7 35.5|Kırklareli M 41.7 27.2
Kırşehir İ 39.1 34.2|Kocaeli M 40.8 29.9|Konya İ 37.9 32.5|Kütahya E 39.4 30.0|Malatya D 38.4 38.3|Manisa E 38.6 27.4|Kahramanmaraş A 37.6 36.9|Mardin G 37.3 40.7
Muğla E 37.2 28.4|Muş D 38.7 41.5|Nevşehir İ 38.6 34.7|Niğde İ 38.0 34.7|Ordu K 41.0 37.9|Rize K 41.0 40.5|Sakarya M 40.8 30.4|Samsun K 41.3 36.3|Siirt G 37.9 41.9
Sinop K 42.0 35.2|Sivas İ 39.7 37.0|Tekirdağ M 41.0 27.5|Tokat K 40.3 36.6|Trabzon K 41.0 39.7|Tunceli D 39.1 39.5|Şanlıurfa G 37.2 38.8|Uşak E 38.7 29.4|Van D 38.5 43.4
Yozgat İ 39.8 34.8|Zonguldak K 41.5 31.8|Aksaray İ 38.4 34.0|Bayburt K 40.3 40.2|Karaman İ 37.2 33.2|Kırıkkale İ 39.8 33.5|Batman G 37.9 41.1|Şırnak G 37.5 42.5
Bartın K 41.6 32.3|Ardahan D 41.1 42.7|Iğdır D 39.9 44.0|Yalova M 40.7 29.3|Karabük K 41.2 32.6|Kilis G 36.7 37.1|Osmaniye A 37.1 36.2|Düzce K 40.8 31.2"""
_B = {"M": "Marmara", "E": "Ege", "A": "Akdeniz", "İ": "İç Anadolu", "K": "Karadeniz", "D": "Doğu Anadolu", "G": "Güneydoğu Anadolu"}
KARLI = {"Vadavadi", "Erzurum", "Kars", "Ardahan", "Ağrı", "Muş", "Bitlis", "Bayburt"}
KIYI = {"Lumadoma", "Sunagari"}                              # denizi (ve limanı) olan yerler
TURKIYE = []
SEHIR = {}
KONUM = {"Lumadoma": (43.6, 34.0), "Sunagari": (44.0, 34.9), "Tekadoma": (44.3, 33.6), "Doragari": (44.7, 34.5), "Vadavadi": (45.3, 34.1)}
for _i, _s in enumerate(_D.replace("\n", "|").split("|")):
    _ad, _b, _la, _lo = _s.rsplit(" ", 3)
    _r = _B[_b]
    TURKIYE.append(_ad)
    SEHIR[_ad] = dict(anlam=_r + " Bölgesi", cim=(226, 234, 242) if _ad in KARLI else _R[_r][0], ev=_R[_r][1], plaka=_i + 1)
    KONUM[_ad] = (float(_la), float(_lo))

# ilçeler: "ad enlem boylam"; ~ işareti = kıyıda (konumlar: GeoNames, CC BY 4.0)
_I = """Adana:Aladağ 37.55 35.40|Ceyhan 37.02 35.82|Çukurova 37.05 35.26|Feke 37.81 35.91|İmamoğlu 37.27 35.66|Karaisalı 37.26 35.06|~Karataş 36.58 35.37|Kozan 37.46 35.82|Pozantı 37.43 34.87|Saimbeyli 37.99 36.09|Sarıçam 37.15 35.51|Seyhan 36.99 35.31|Tufanbeyli 38.26 36.22|~Yumurtalık 36.77 35.79|Yüreğir 36.97 35.36
Adıyaman:Besni 37.69 37.86|Çelikhan 38.03 38.24|Gerger 38.03 39.03|Gölbaşı 37.78 37.64|Kahta 37.79 38.62|Samsat 37.58 38.47|Sincik 38.04 38.61|Tut 37.80 37.92
Afyonkarahisar:Başmakçı 37.90 30.01|Bayat 38.98 30.92|Bolvadin 38.71 31.05|Çay 38.59 31.03|Çobanlar 38.70 30.78|Dazkırı 37.92 29.86|Dinar 38.06 30.17|Emirdağ 39.02 31.15|Evciler 38.04 29.89|Hocalar 38.58 29.97|İhsaniye 39.03 30.42|İscehisar 38.86 30.75|Kızılören 38.26 30.15|Sandıklı 38.46 30.27|Sinanpaşa 38.74 30.24|Sultandağı 38.53 31.23|Şuhut 38.53 30.55
Ağrı:Diyadin 39.54 43.67|Doğubayazıt 39.55 44.08|Eleşkirt 39.80 42.68|Hamur 39.61 42.98|Patnos 39.22 42.86|Taşlıçay 39.63 43.37|Tutak 39.54 42.77
Amasya:Göynücek 40.40 35.52|Gümüşhacıköy 40.87 35.21|Hamamözü 40.78 35.03|Merzifon 40.87 35.46|Suluova 40.83 35.65|Taşova 40.76 36.32
Ankara:Akyurt 40.14 33.09|Altındağ 39.96 32.90|Ayaş 40.02 32.33|Bala 39.55 33.12|Beypazarı 40.17 31.92|Çamlıdere 40.49 32.47|Çankaya 39.92 32.86|Çubuk 40.24 33.03|Elmadağ 39.92 33.23|Etimesgut 39.95 32.63|Evren 39.02 33.81|Gölbaşı 39.79 32.81|Güdül 40.21 32.25|Haymana 39.43 32.50|Kahramankazan 40.23 32.68|Kalecik 40.10 33.41|Keçiören 39.99 32.86|Kızılcahamam 40.47 32.65|Mamak 39.94 32.91|Nallıhan 40.19 31.35|Polatlı 39.58 32.14|Pursaklar 40.03 32.90|Sincan 39.97 32.58|Şereflikoçhisar 38.94 33.54|Yenimahalle 39.97 32.80
~Antalya:Akseki 37.05 31.79|~Aksu 36.94 30.82|~Alanya 36.54 32.00|~Demre 36.24 29.98|Döşemealtı 37.02 30.60|Elmalı 36.74 29.92|~Finike 36.30 30.14|~Gazipaşa 36.27 32.32|Gündoğmuş 36.81 32.00|İbradı 37.10 31.60|~Kaş 36.20 29.64|~Kemer 36.60 30.56|Kepez 36.92 30.71|~Konyaaltı 36.87 30.63|Korkuteli 37.06 30.20|~Kumluca 36.37 30.29|~Manavgat 36.79 31.44|~Muratpaşa 36.89 30.76|~Serik 36.92 31.10
Artvin:Ardanuç 41.12 42.07|~Arhavi 41.35 41.30|Borçka 41.36 41.67|~Hopa 41.39 41.42|~Kemalpaşa 41.48 41.53|Murgul 41.28 41.56|Şavşat 41.25 42.36|Yusufeli 40.82 41.54
Aydın:Bozdoğan 37.67 28.31|Buharkent 37.96 28.74|Çine 37.61 28.06|~Didim 37.38 27.26|Efeler 37.85 27.85|Germencik 37.87 27.60|İncirliova 37.85 27.72|Karacasu 37.73 28.61|Karpuzlu 37.56 27.84|Koçarlı 37.76 27.71|Köşk 37.85 28.05|~Kuşadası 37.86 27.26|Kuyucak 37.91 28.46|Nazilli 37.92 28.32|~Söke 37.75 27.41|Sultanhisar 37.89 28.15|Yenipazar 37.82 28.20
Balıkesir:Altıeylül 39.65 27.87|~Ayvalık 39.32 26.69|Balya 39.75 27.58|~Bandırma 40.35 27.98|Bigadiç 39.39 28.13|~Burhaniye 39.50 26.97|Dursunbey 39.59 28.63|~Edremit 39.60 27.02|~Erdek 40.40 27.79|~Gömeç 39.39 26.84|~Gönen 40.10 27.65|Havran 39.56 27.10|İvrindi 39.58 27.49|Karesi 39.65 27.90|Kepsut 39.69 28.15|Manyas 40.05 27.97|~Marmara 40.59 27.56|Savaştepe 39.38 27.66|Sındırgı 39.24 28.18|Susurluk 39.91 28.16
Bilecik:Bozüyük 39.91 30.04|Gölpazarı 40.28 30.32|İnhisar 40.05 30.39|Osmaneli 40.36 30.01|Pazaryeri 39.99 29.90|Söğüt 40.01 30.18|Yenipazar 40.18 30.52
Bingöl:Adaklı 39.23 40.48|Genç 38.75 40.55|Karlıova 39.29 41.01|Kiğı 39.31 40.35|Solhan 38.97 41.05|Yayladere 39.23 40.07|Yedisu 39.43 40.53
Bitlis:~Adilcevaz 38.80 42.73|~Ahlat 38.75 42.48|Güroymak 38.58 42.02|Hizan 38.22 42.42|Mutki 38.41 41.92|~Tatvan 38.49 42.28
Bolu:Dörtdivan 40.72 32.06|Gerede 40.80 32.20|Göynük 40.40 30.79|Kıbrıscık 40.41 31.85|Mengen 40.94 32.08|Mudurnu 40.47 31.21|Seben 40.41 31.57|Yeniçağa 40.77 32.03
Burdur:Ağlasun 37.65 30.53|Altınyayla 37.00 29.55|Bucak 37.46 30.59|Çavdır 37.16 29.69|Çeltikçi 37.53 30.48|Gölhisar 37.15 29.51|Karamanlı 37.37 29.82|Kemer 37.35 30.06|Tefenni 37.31 29.78|Yeşilova 37.51 29.75
Bursa:Büyükorhan 39.77 28.89|~Gemlik 40.43 29.16|Gürsu 40.22 29.19|Harmancık 39.68 29.16|İnegöl 40.08 29.51|İznik 40.43 29.72|~Karacabey 40.21 28.36|Keles 39.91 29.23|Kestel 40.20 29.21|~Mudanya 40.38 28.88|Mustafakemalpaşa 40.04 28.41|Nilüfer 40.21 28.92|Orhaneli 39.90 28.99|Orhangazi 40.49 29.31|Osmangazi 40.20 29.06|Yenişehir 40.26 29.65|Yıldırım 40.19 29.11
~Çanakkale:~Ayvacık 39.60 26.40|Bayramiç 39.81 26.61|~Biga 40.23 27.24|~Bozcaada 39.84 26.07|Çan 40.03 27.05|~Eceabat 40.18 26.36|~Ezine 39.79 26.34|~Gelibolu 40.41 26.67|~Gökçeada 40.20 25.91|~Lapseki 40.34 26.69|Yenice 39.93 27.26
Çankırı:Atkaracalar 40.82 33.08|Bayramören 40.94 33.20|Çerkeş 40.81 32.89|Eldivan 40.53 33.50|Ilgaz 40.93 33.63|Kızılırmak 40.35 33.99|Korgun 40.73 33.52|Kurşunlu 40.84 33.26|Orta 40.62 33.11|Şabanözü 40.48 33.28|Yapraklı 40.76 33.78
Çorum:Alaca 40.17 34.84|Bayat 40.65 34.26|Boğazkale 40.02 34.61|Dodurga 40.85 34.81|İskilip 40.74 34.47|Kargı 41.13 34.49|Laçin 40.77 34.88|Mecitözü 40.52 35.30|Oğuzlar 40.75 34.70|Ortaköy 40.27 35.25|Osmancık 40.98 34.80|Sungurlu 40.17 34.37|Uğurludağ 40.45 34.45
Denizli:Acıpayam 37.42 29.35|Babadağ 37.81 28.86|Baklan 37.98 29.61|Bekilli 38.23 29.42|Beyağaç 37.24 28.90|Bozkurt 37.82 29.61|Buldan 38.05 28.83|Çal 38.08 29.40|Çameli 37.08 29.34|Çardak 37.83 29.67|Çivril 38.30 29.74|Güney 38.15 29.07|Honaz 37.76 29.27|Kale 37.44 28.85|Merkezefendi 37.81 29.04|Pamukkale 37.92 29.12|Sarayköy 37.92 28.93|Serinhisar 37.58 29.27|Tavas 37.57 29.07
Diyarbakır:Bağlar 37.91 40.21|Bismil 37.85 40.66|Çermik 38.14 39.45|Çınar 37.72 40.41|Çüngüş 38.21 39.29|Dicle 38.37 40.06|Eğil 38.26 40.07|Ergani 38.27 39.75|Hani 38.41 40.39|Hazro 38.25 40.77|Kayapınar 37.94 40.18|Kocaköy 38.29 40.50|Kulp 38.50 41.01|Lice 38.46 40.64|Silvan 38.14 41.01|Sur 37.91 40.23|Yenişehir 37.94 40.14
Edirne:~Enez 40.72 26.08|Havsa 41.55 26.82|İpsala 40.92 26.38|~Keşan 40.86 26.63|Lalapaşa 41.84 26.74|Meriç 41.19 26.42|Süloğlu 41.77 26.91|Uzunköprü 41.27 26.69
Elazığ:Ağın 38.94 38.71|Alacakaya 38.46 39.86|Arıcak 38.56 40.12|Baskil 38.57 38.82|Karakoçan 38.95 40.03|Keban 38.79 38.74|Kovancılar 38.72 39.86|Maden 38.39 39.66|Palu 38.69 39.92|Sivrice 38.44 39.31
Erzincan:Çayırlı 39.81 40.03|İliç 39.46 38.56|Kemah 39.60 39.02|Kemaliye 39.26 38.50|Otlukbeli 39.97 40.02|Refahiye 39.89 38.77|Tercan 39.78 40.38|Üzümlü 39.71 39.70
Erzurum:Aşkale 39.92 40.70|Aziziye 39.94 41.10|Çat 39.61 40.97|Hınıs 39.36 41.69|Horasan 40.04 42.16|İspir 40.48 40.99|Karaçoban 39.34 42.10|Karayazı 39.70 42.14|Köprüköy 39.97 41.87|Narman 40.34 41.86|Oltu 40.54 41.99|Olur 40.82 42.13|Palandöken 39.89 41.28|Pasinler 39.98 41.67|Pazaryolu 40.41 40.77|Şenkaya 40.56 42.34|Tekman 39.64 41.51|Tortum 40.29 41.54|Uzundere 40.53 41.54|Yakutiye 39.90 41.27
Eskişehir:Alpu 39.77 30.96|Beylikova 39.69 31.21|Çifteler 39.38 31.04|Günyüzü 39.38 31.81|Han 39.16 30.86|İnönü 39.82 30.15|Mahmudiye 39.50 30.99|Mihalgazi 40.03 30.58|Mihalıççık 39.87 31.50|Odunpazarı 39.77 30.54|Sarıcakaya 40.04 30.63|Seyitgazi 39.44 30.69|Sivrihisar 39.45 31.53|Tepebaşı 39.81 30.53
Gaziantep:Araban 37.43 37.69|İslahiye 37.02 36.63|Karkamış 36.83 38.00|Nizip 37.01 37.79|Nurdağı 37.17 36.74|Oğuzeli 36.97 37.51|Şahinbey 36.91 37.20|Şehitkamil 37.08 37.38|Yavuzeli 37.32 37.57
~Giresun:Alucra 40.32 38.76|~Bulancak 40.94 38.23|Çamoluk 40.13 38.73|Çanakçı 40.91 38.99|Dereli 40.74 38.44|Doğankent 40.81 38.92|~Espiye 40.95 38.70|~Eynesil 41.06 39.14|~Görele 41.03 39.00|Güce 40.89 38.80|~Keşap 40.91 38.50|~Piraziz 40.92 38.12|Şebinkarahisar 40.29 38.42|~Tirebolu 41.01 38.81|Yağlıdere 40.86 38.62
Gümüşhane:Kelkit 40.13 39.43|Köse 40.21 39.65|Kürtün 40.70 39.09|Şiran 40.19 39.12|Torul 40.55 39.28
Hakkâri:Çukurca 37.25 43.61|Derecik 37.08 44.32|Şemdinli 37.31 44.57|Yüksekova 37.57 44.29
Hatay:Altınözü 36.12 36.25|Antakya 36.21 36.16|~Arsuz 36.41 35.89|Belen 36.49 36.19|Defne 36.18 36.14|~Dörtyol 36.84 36.23|~Erzin 36.95 36.20|Hassa 36.80 36.52|~İskenderun 36.59 36.17|Kırıkhan 36.50 36.36|Kumlu 36.36 36.46|~Payas 36.76 36.21|Reyhanlı 36.27 36.57|~Samandağ 36.08 35.98|Yayladağı 35.90 36.06
Isparta:Aksu 37.80 31.07|Atabey 37.95 30.64|Eğirdir 37.87 30.85|Gelendost 38.12 31.02|Gönen 37.96 30.51|Keçiborlu 37.94 30.30|Senirkent 38.10 30.55|Sütçüler 37.50 30.98|Şarkikaraağaç 38.08 31.37|Uluborlu 38.08 30.45|Yalvaç 38.30 31.18|Yenişarbademli 37.71 31.39
~Mersin:~Akdeniz 36.81 34.64|~Anamur 36.08 32.84|~Aydıncık 36.14 33.32|~Bozyazı 36.11 32.96|Çamlıyayla 37.17 34.59|~Erdemli 36.60 34.31|Gülnar 36.34 33.40|~Mezitli 36.75 34.52|Mut 36.64 33.44|~Silifke 36.38 33.93|Tarsus 36.92 34.89|Toroslar 36.83 34.61|~Yenişehir 36.80 34.59
~İstanbul:~Adalar 40.87 29.13|~Arnavutköy 41.18 28.74|Ataşehir 40.98 29.12|~Avcılar 40.98 28.72|Bağcılar 41.04 28.86|Bahçelievler 41.00 28.86|~Bakırköy 40.98 28.87|Başakşehir 41.11 28.79|Bayrampaşa 41.05 28.90|~Beşiktaş 41.04 29.01|~Beykoz 41.13 29.10|~Beylikdüzü 40.98 28.64|~Beyoğlu 41.03 28.98|~Büyükçekmece 41.02 28.59|~Çatalca 41.14 28.46|Çekmeköy 41.04 29.18|Esenler 41.04 28.88|Esenyurt 41.03 28.68|~Eyüpsultan 41.05 28.93|~Fatih 41.02 28.94|Gaziosmanpaşa 41.06 28.91|Güngören 41.02 28.88|~Kadıköy 40.98 29.03|Kağıthane 41.08 28.97|~Kartal 40.89 29.19|~Küçükçekmece 40.99 28.77|~Maltepe 40.94 29.16|~Pendik 40.88 29.27|Sancaktepe 41.00 29.23|~Sarıyer 41.17 29.05|~Silivri 41.07 28.25|Sultanbeyli 40.96 29.27|Sultangazi 41.11 28.87|~Şile 41.18 29.61|Şişli 41.06 28.99|~Tuzla 40.82 29.30|Ümraniye 41.02 29.12|~Üsküdar 41.02 29.01|~Zeytinburnu 40.99 28.90
~İzmir:~Aliağa 38.80 26.97|~Balçova 38.39 27.05|Bayındır 38.22 27.65|~Bayraklı 38.47 27.16|Bergama 39.12 27.18|Beydağ 38.09 28.21|Bornova 38.48 27.24|Buca 38.40 27.17|~Çeşme 38.33 26.31|~Çiğli 38.50 27.07|~Dikili 39.07 26.89|~Foça 38.67 26.76|Gaziemir 38.32 27.13|~Güzelbahçe 38.37 26.89|Karabağlar 38.38 27.13|~Karaburun 38.64 26.51|~Karşıyaka 38.46 27.11|Kemalpaşa 38.43 27.42|Kınık 39.09 27.38|Kiraz 38.23 28.20|~Konak 38.40 27.10|~Menderes 38.25 27.13|Menemen 38.61 27.07|~Narlıdere 38.40 27.00|Ödemiş 38.23 27.97|~Seferihisar 38.20 26.84|~Selçuk 37.95 27.37|Tire 38.09 27.74|Torbalı 38.18 27.34|~Urla 38.32 26.76
Kars:Akyaka 40.74 43.61|Arpaçay 40.85 43.33|Digor 40.37 43.41|Kağızman 40.16 43.13|Sarıkamış 40.33 42.59|Selim 40.46 42.78|Susuz 40.78 43.13
Kastamonu:~Abana 41.98 34.01|Ağlı 41.69 33.55|Araç 41.24 33.33|Azdavay 41.64 33.30|Bozkurt 41.96 34.01|~Cide 41.89 33.00|~Çatalzeytin 41.95 34.22|Daday 41.48 33.47|Devrekani 41.60 33.84|~Doğanyurt 42.00 33.46|Hanönü 41.63 34.47|İhsangazi 41.20 33.55|~İnebolu 41.98 33.76|Küre 41.81 33.71|Pınarbaşı 41.60 33.11|Seydiler 41.62 33.72|Şenpazar 41.81 33.23|Taşköprü 41.51 34.21|Tosya 41.02 34.04
Kayseri:Akkışla 39.00 36.17|Bünyan 38.85 35.86|Develi 38.39 35.49|Felahiye 39.09 35.57|Hacılar 38.65 35.45|İncesu 38.62 35.18|Kocasinan 38.77 35.57|Melikgazi 38.75 35.45|Özvatan 39.11 35.70|Pınarbaşı 38.72 36.39|Sarıoğlan 39.08 35.97|Sarız 38.48 36.50|Talas 38.69 35.55|Tomarza 38.45 35.80|Yahyalı 38.10 35.36|Yeşilhisar 38.35 35.09
Kırklareli:Babaeski 41.43 27.10|~Demirköy 41.82 27.77|Kofçaz 41.94 27.16|Lüleburgaz 41.40 27.36|Pehlivanköy 41.35 26.93|Pınarhisar 41.63 27.51|~Vize 41.58 27.77
Kırşehir:Akçakent 39.62 34.10|Akpınar 39.45 33.96|Boztepe 39.27 34.26|Çiçekdağı 39.61 34.41|Kaman 39.36 33.72|Mucur 39.06 34.38
~Kocaeli:~Başiskele 40.71 29.93|Çayırova 40.83 29.40|~Darıca 40.78 29.39|~Derince 40.76 29.81|~Dilovası 40.78 29.54|~Gebze 40.80 29.43|~Gölcük 40.72 29.82|~İzmit 40.76 29.93|~Kandıra 41.07 30.15|~Karamürsel 40.69 29.62|Kartepe 40.75 30.02|~Körfez 40.77 29.78
Konya:Ahırlı 37.24 32.12|Akören 37.45 32.37|Akşehir 38.36 31.42|Altınekin 38.31 32.87|Beyşehir 37.68 31.72|Bozkır 37.19 32.25|Cihanbeyli 38.66 32.92|Çeltik 39.02 31.79|Çumra 37.57 32.77|Derbent 38.01 32.02|Derebucak 37.39 31.51|Doğanhisar 38.15 31.68|Emirgazi 37.90 33.84|Ereğli 37.51 34.05|Güneysınır 37.27 32.73|Hadim 36.99 32.46|Halkapınar 37.43 34.19|Hüyük 37.95 31.60|Ilgın 38.28 31.91|Kadınhanı 38.24 32.21|Karapınar 37.72 33.55|Karatay 37.87 32.53|Kulu 39.10 33.08|Meram 37.83 32.47|Sarayönü 38.26 32.40|Selçuklu 37.88 32.49|Seydişehir 37.42 31.85|Taşkent 36.92 32.49|Tuzlukçu 38.48 31.63|Yalıhüyük 37.30 32.09|Yunak 38.81 31.73
Kütahya:Altıntaş 39.06 30.11|Aslanapa 39.22 29.87|Çavdarhisar 39.19 29.62|Domaniç 39.80 29.61|Dumlupınar 38.85 29.98|Emet 39.34 29.26|Gediz 38.99 29.39|Hisarcık 39.25 29.23|Pazarlar 38.99 29.13|Simav 39.09 28.98|Şaphane 39.03 29.22|Tavşanlı 39.54 29.50
Malatya:Akçadağ 38.34 37.97|Arapgir 39.04 38.50|Arguvan 38.77 38.26|Battalgazi 38.42 38.36|Darende 38.55 37.51|Doğanşehir 38.09 37.87|Doğanyol 38.31 39.03|Hekimhan 38.82 37.93|Kale 39.03 38.00|Kuluncak 38.88 37.66|Pütürge 38.20 38.86|Yazıhan 38.59 38.17|Yeşilyurt 38.30 38.25
Manisa:Ahmetli 38.52 27.94|Akhisar 38.92 27.84|Alaşehir 38.35 28.52|Demirci 39.05 28.66|Gölmarmara 38.71 27.91|Gördes 38.93 28.29|Kırkağaç 39.11 27.67|Köprübaşı 38.75 28.40|Kula 38.55 28.65|Salihli 38.48 28.15|Sarıgöl 38.24 28.70|Saruhanlı 38.73 27.57|Selendi 38.74 28.87|Soma 39.19 27.61|Şehzadeler 38.61 27.43|Turgutlu 38.50 27.70|Yunusemre 38.62 27.40
Kahramanmaraş:Afşin 38.25 36.91|Andırın 37.58 36.35|Çağlayancerit 37.75 37.29|Dulkadiroğlu 37.58 36.94|Ekinözü 38.06 37.19|Elbistan 38.21 37.20|Göksun 38.02 36.50|Nurhak 37.96 37.44|Onikişubat 37.59 36.90|Pazarcık 37.49 37.30|Türkoğlu 37.39 36.84
Mardin:Artuklu 37.31 40.74|Dargeçit 37.55 41.72|Derik 37.36 40.26|Kızıltepe 37.19 40.58|Mazıdağı 37.48 40.48|Midyat 37.42 41.34|Nusaybin 37.07 41.21|Ömerli 37.40 40.95|Savur 37.54 40.88|Yeşilli 37.34 40.82
Muğla:~Bodrum 37.04 27.43|~Dalaman 36.77 28.80|~Datça 36.74 27.68|~Fethiye 36.64 29.13|Kavaklıdere 37.44 28.36|~Köyceğiz 36.97 28.68|~Marmaris 36.85 28.27|Menteşe 37.12 28.27|~Milas 37.32 27.78|~Ortaca 36.84 28.76|Seydikemer 36.65 29.35|~Ula 37.10 28.42|Yatağan 37.34 28.14
Muş:Bulanık 39.09 42.27|Hasköy 38.68 41.68|Korkut 38.73 41.78|Malazgirt 39.15 42.54|Varto 39.17 41.45
Nevşehir:Acıgöl 38.55 34.51|Avanos 38.72 34.85|Derinkuyu 38.38 34.73|Gülşehir 38.75 34.63|Hacıbektaş 38.94 34.56|Kozaklı 39.22 34.85|Ürgüp 38.63 34.91
Niğde:Altunhisar 37.99 34.37|Bor 37.89 34.56|Çamardı 37.83 34.98|Çiftlik 38.18 34.49|Ulukışla 37.55 34.49
~Ordu:Akkuş 40.79 37.02|~Altınordu 40.98 37.87|Aybastı 40.69 37.40|Çamaş 40.90 37.53|Çatalpınar 40.88 37.45|Çaybaşı 41.02 37.10|~Fatsa 41.03 37.50|Gölköy 40.69 37.62|~Gülyalı 40.96 38.05|Gürgentepe 40.79 37.60|İkizce 41.06 37.08|Kabadüz 40.86 37.88|Kabataş 40.75 37.45|Korgan 40.82 37.35|Kumru 40.87 37.26|Mesudiye 40.45 37.77|~Perşembe 41.07 37.77|Ulubey 40.87 37.75|~Ünye 41.14 37.29
~Rize:~Ardeşen 41.19 40.98|Çamlıhemşin 41.05 41.00|~Çayeli 41.09 40.72|~Derepazarı 41.02 40.42|~Fındıklı 41.27 41.14|Güneysu 40.98 40.60|Hemşin 41.05 40.90|İkizdere 40.77 40.55|~İyidere 41.01 40.36|Kalkandere 40.92 40.44|~Pazar 41.18 40.89
Sakarya:Adapazarı 40.78 30.40|Akyazı 40.69 30.62|Arifiye 40.70 30.35|Erenler 40.76 30.39|Ferizli 40.94 30.49|Geyve 40.51 30.29|Hendek 40.80 30.75|Karapürçek 40.64 30.54|~Karasu 41.10 30.70|~Kaynarca 41.03 30.31|~Kocaali 41.05 30.85|Pamukova 40.51 30.17|Sapanca 40.69 30.27|Serdivan 40.77 30.38|Söğütlü 40.91 30.47|Taraklı 40.40 30.49
~Samsun:19 Mayıs 41.50 36.07|~Alaçam 41.61 35.60|Asarcık 41.04 36.24|~Atakum 41.33 36.27|Ayvacık 40.99 36.63|~Bafra 41.57 35.90|~Canik 41.28 36.36|~Çarşamba 41.20 36.72|Havza 40.97 35.66|~İlkadım 41.29 36.29|Kavak 41.08 36.04|Ladik 40.91 35.89|Salıpazarı 41.08 36.83|~Tekkeköy 41.21 36.46|~Terme 41.21 36.97|Vezirköprü 41.14 35.45|~Yakakent 41.63 35.53
Siirt:Baykan 38.16 41.77|Eruh 37.74 42.17|Kurtalan 37.93 41.68|Pervari 37.94 42.55|Şirvan 38.06 42.03|Tillo 37.95 42.01
~Sinop:~Ayancık 41.94 34.59|Boyabat 41.47 34.77|Dikmen 41.65 35.27|Durağan 41.42 35.05|Erfelek 41.88 34.92|~Gerze 41.80 35.20|Saraydüzü 41.33 34.85|~Türkeli 41.95 34.34
Sivas:Akıncılar 40.07 38.34|Altınyayla 39.27 36.75|Divriği 39.37 38.11|Doğanşar 40.21 37.53|Gemerek 39.18 36.07|Gölova 40.06 38.61|Gürün 38.72 37.27|Hafik 39.86 37.39|İmranlı 39.88 38.11|Kangal 39.23 37.39|Koyulhisar 40.30 37.82|Suşehri 40.16 38.08|Şarkışla 39.35 36.41|Ulaş 39.44 37.04|Yıldızeli 39.87 36.60|Zara 39.90 37.76
~Tekirdağ:Çerkezköy 41.29 28.00|Çorlu 41.16 27.80|Ergene 41.20 27.76|Hayrabolu 41.21 27.11|Kapaklı 41.33 27.98|Malkara 40.89 26.90|~Marmaraereğlisi 40.97 27.96|Muratlı 41.17 27.50|Saray 41.44 27.92|~Süleymanpaşa 40.98 27.51|~Şarköy 40.61 27.12
Tokat:Almus 40.38 36.90|Artova 40.12 36.30|Başçiftlik 40.55 37.17|Erbaa 40.67 36.57|Niksar 40.59 36.95|Pazar 40.28 36.28|Reşadiye 40.39 37.34|Sulusaray 39.99 36.08|Turhal 40.39 36.08|Yeşilyurt 40.33 36.35|Zile 40.30 35.89
~Trabzon:~Akçaabat 41.02 39.57|~Araklı 40.94 40.06|~Arsin 40.95 39.93|~Beşikdüzü 41.05 39.23|~Çarşıbaşı 41.08 39.38|Çaykara 40.74 40.23|Dernekpazarı 40.80 40.24|Düzköy 40.87 39.42|Hayrat 40.89 40.36|Köprübaşı 40.81 40.11|Maçka 40.81 39.60|~Of 40.94 40.26|~Ortahisar 41.00 39.72|~Sürmene 40.91 40.13|Şalpazarı 40.94 39.19|Tonya 40.88 39.28|~Vakfıkebir 41.05 39.28|~Yomra 40.95 39.86
Tunceli:Çemişgezek 39.06 38.91|Hozat 39.10 39.21|Mazgirt 39.02 39.60|Nazımiye 39.18 39.83|Ovacık 39.35 39.21|Pertek 38.87 39.32|Pülümür 39.48 39.90
Şanlıurfa:Akçakale 36.71 38.95|Birecik 37.03 37.98|Bozova 37.36 38.53|Ceylanpınar 36.85 40.05|Eyyübiye 37.13 38.79|Halfeti 37.25 37.87|Haliliye 37.17 38.80|Harran 36.86 39.03|Hilvan 37.59 38.96|Karaköprü 37.20 38.80|Siverek 37.76 39.32|Suruç 36.98 38.43|Viranşehir 37.22 39.76
Uşak:Banaz 38.74 29.75|Eşme 38.40 28.97|Karahallı 38.32 29.53|Sivaslı 38.50 29.68|Ulubey 38.42 29.29
~Van:Bahçesaray 38.12 42.80|Başkale 38.05 44.02|Çaldıran 39.14 43.91|Çatak 38.00 43.05|~Edremit 38.42 43.26|~Erciş 39.03 43.36|~Gevaş 38.29 43.10|Gürpınar 38.32 43.41|~İpekyolu 38.50 43.38|~Muradiye 38.99 43.75|Özalp 38.65 43.99|Saray 38.65 44.16|~Tuşba 38.53 43.35
Yozgat:Akdağmadeni 39.66 35.88|Aydıncık 40.13 35.29|Boğazlıyan 39.19 35.25|Çandır 39.24 35.51|Çayıralan 39.30 35.64|Çekerek 40.07 35.49|Kadışehri 40.00 35.79|Saraykent 39.69 35.51|Sarıkaya 39.49 35.38|Sorgun 39.81 35.19|Şefaatli 39.50 34.76|Yenifakılı 39.21 35.00|Yerköy 39.64 34.47
~Zonguldak:~Alaplı 41.18 31.39|~Çaycuma 41.43 32.08|Devrek 41.22 31.96|~Ereğli 41.28 31.42|Gökçebey 41.31 32.14|~Kilimli 41.49 31.84|~Kozlu 41.43 31.75
Aksaray:Ağaçören 38.87 33.92|Eskil 38.40 33.41|Gülağaç 38.40 34.35|Güzelyurt 38.28 34.37|Ortaköy 38.74 34.04|Sarıyahşi 38.98 33.84|Sultanhanı 38.25 33.55
Bayburt:Aydıntepe 40.38 40.14|Demirözü 40.16 39.89
Karaman:Ayrancı 37.36 33.69|Başyayla 36.75 32.68|Ermenek 36.64 32.89|Kazımkarabekir 37.23 32.96|Sarıveliler 36.70 32.62
Kırıkkale:Bahşılı 39.80 33.44|Balışeyh 39.91 33.72|Çelebi 39.46 33.52|Delice 39.95 34.03|Karakeçili 39.59 33.38|Keskin 39.67 33.61|Sulakyurt 40.16 33.72|Yahşihan 39.85 33.45
Batman:Beşiri 37.92 41.29|Gercüş 37.56 41.38|Hasankeyf 37.71 41.40|Kozluk 38.19 41.48|Sason 38.33 41.41
Şırnak:Beytüşşebap 37.56 43.17|Cizre 37.33 42.18|Güçlükonak 37.47 41.91|İdil 37.33 41.89|Silopi 37.24 42.46|Uludere 37.44 42.85
Bartın:~Amasra 41.75 32.39|~Kurucaşile 41.84 32.72|Ulus 41.58 32.64
Ardahan:Çıldır 41.13 43.14|Damal 41.34 42.84|Göle 40.79 42.61|Hanak 41.23 42.84|Posof 41.51 42.73
Iğdır:Aralık 39.87 44.52|Karakoyunlu 39.87 43.63|Tuzluca 40.04 43.65
~Yalova:~Altınova 40.69 29.51|~Armutlu 40.52 28.83|~Çınarcık 40.65 29.12|~Çiftlikköy 40.66 29.32|Termal 40.61 29.17
Karabük:Eflani 41.42 32.96|Eskipazar 40.94 32.53|Ovacık 41.08 32.92|Safranbolu 41.25 32.69|Yenice 41.20 32.33
Kilis:Elbeyli 36.67 37.47|Musabeyli 36.89 36.92|Polateli 36.84 37.14
Osmaniye:Bahçe 37.20 36.58|Düziçi 37.24 36.45|Hasanbeyli 37.13 36.55|Kadirli 37.37 36.10|Sumbas 37.45 36.02|Toprakkale 37.07 36.15
Düzce:~Akçakoca 41.09 31.12|Cumayeri 40.87 30.95|Çilimli 40.89 31.05|Gölyaka 40.78 31.00|Gümüşova 40.85 30.94|Kaynaşlı 40.77 31.32|Yığılca 40.96 31.44"""
ILCE = {}                                                    # il -> [(ilçe, "ilçe, il")]
for _l in _I.split("\n"):
    _il, _q = _l.split(":")
    if _il[0] == "~":
        _il = _il[1:]
        KIYI.add(_il)
    ILCE[_il] = []
    for _s in _q.split("|"):
        _ad, _la, _lo = _s.rsplit(" ", 2)
        _k = _ad.strip("~") + ", " + _il
        ILCE[_il].append((_ad.strip("~"), _k))
        SEHIR[_k] = dict(SEHIR[_il], anlam=_il + " ilçesi")
        KONUM[_k] = (float(_la), float(_lo))
        if _ad[0] == "~":
            KIYI.add(_k)
        if _il in KARLI:
            KARLI.add(_k)


def il(c):
    """"Çankaya, Ankara" -> "Ankara" """
    return c.split(", ")[-1]


def deniz(a, b):
    """İki limanın arasında su yolu var mı: Van Gölü denize açılmaz."""
    return a in KIYI and b in KIYI and (il(a) in ("Van", "Bitlis")) == (il(b) in ("Van", "Bitlis"))

ISIMLER = ("Ahmet Mehmet Ayşe Fatma Emine Mustafa Ali Zeynep Elif Hasan Hüseyin Merve Emre Burak Kübra Esra Murat Yusuf Ömer Hatice "
           "Selin Deniz Can Ece Kerem Buse Onur Gizem Serkan Derya").split()
SOZLER = ["Merhaba, nasılsın?", "Bugün hava çok güzel.", "Çay içelim mi?", "Trene yetişmem lazım!", "Kolay gelsin.", "Simit aldım, ister misin?",
          "Uçakla gitmek çok rahat.", "Bu şehrin yemekleri harika.", "Trafik yine yoğun.", "Kediler ne tatlı, değil mi?", "Maç kaçta başlıyor?", "Kahvenin kırk yıl hatırı var."]


def km(a, b):
    """İki şehir arası kuş uçuşu kilometre."""
    (p, q), (r, s) = KONUM[a], KONUM[b]
    x = math.radians(s - q) * math.cos(math.radians((p + r) / 2))
    return max(2 if il(a) == il(b) else 20, int(6371 * math.hypot(math.radians(r - p), x)))


def seferler(tur, a, b, n=7):
    """Sıradaki seferler, gerçek saate göre: [(geliş, kalkış, hızlı mı)]. Herkes için aynı tarife."""
    ucak = tur == "ucak"
    ara, once = (480, 180) if ucak else (240, 120)          # kaç saniyede bir; kalkıştan kaç saniye önce gelir
    off = zlib.crc32((tur + a + b).encode()) % (ara // 60) * 60
    now = time.time()
    k = int((now + 45 - off) // ara) + 1
    def bekler(j):
        """Tren peronda 1, 2 ya da 3 dakika durur; sefere göre değişir, herkeste aynıdır."""
        return once if ucak else 60 * (1 + zlib.crc32(("%s%s%s%d" % (tur, a, b, j)).encode()) % 3)
    return [(off + j * ara - bekler(j), off + j * ara, bool(j % 2)) for j in range(k, k + n)]


def saat(t):
    q = time.localtime(t)
    return "%02d:%02d" % (q.tm_hour, q.tm_min)
