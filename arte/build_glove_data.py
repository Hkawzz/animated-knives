# Gera gloves/index.json, rig.json, colors.json e os glove.json.
import glovelib as G
from build_data import w

import os
from rig import ASSETS
w("gloves/index.json", {"gloves": [g for g in ("sport", "moto", "wraps") if os.path.exists(os.path.join(ASSETS, "gloves", g, "model.obj"))]})
w("gloves/rig.json", {"bones": G.BONES, "bind": {"channels": G.CHAN, "joints": {**{"f%da" % k: [a, 0, 0] for k, a in enumerate(G.SPLAY)}, "forearm": [G.WRIST, 0, 0]}}})
C = lambda pt, en, a, b, c, d: {"name": {"pt_BR": pt, "en_US": en}, "primary": a, "secondary": b, "neutral": c, "thread": d}
w("gloves/colors.json", {"red": C("Vermelho", "Red", "#a50f18", "#26262b", "#141417", "#d9d2c8"), "white": C("Branco", "White", "#e6e4df", "#8f9298", "#2b2d32", "#5c5f66"),
                         "black": C("Preto", "Black", "#1b1c1f", "#3a3c41", "#0f1012", "#9a9ca1"), "blue": C("Azul", "Blue", "#1546b8", "#23262e", "#121418", "#cfd6e2")})
for i, pt, en in (("sport", "Luva Esportiva", "Sport Gloves"), ("moto", "Luva de Motociclista", "Moto Gloves"), ("wraps", "Faixas de Mão", "Hand Wraps")):
    w("gloves/%s/glove.json" % i, {"name": {"pt_BR": pt, "en_US": en}, "armShift": 4.7})
