"""Oyunun içindeki güncelleme ekranının okuduğu surum.json.  surum_json.py dosya..."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import surum
d = {}
for f in sys.argv[1:]:
    b = open(f, "rb").read()
    d[os.path.basename(f)] = dict(boy=len(b), sha256=hashlib.sha256(b).hexdigest())
print(json.dumps(dict(surum=surum.SURUM, yeni=surum.YENI, dosyalar=d), ensure_ascii=False, indent=1))
