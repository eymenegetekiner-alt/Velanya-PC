# dmgbuild ayarı: solda oyun, sağda Applications, arada ok
import os
files = ["kok/VelanyaCraft.app"]
symlinks = {"Applications": "/Applications"}
icon_locations = {"VelanyaCraft.app": (160, 205), "Applications": (440, 205)}
background = "paket/dmg_arka.png"
window_rect = ((200, 200), (600, 428))
default_view = "icon-view"
show_toolbar = show_sidebar = show_status_bar = show_pathbar = show_tab_view = False
icon_size = 112
text_size = 13
format = "UDZO"
