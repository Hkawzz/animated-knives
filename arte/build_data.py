# Gera o esqueleto do braco e os indices/nomes das skins.
import json, os
A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mod", "src", "main", "resources", "assets", "butterflyknife")

def w(path, o, lines=False):
    p = os.path.join(A, *path.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
    s = "{\n  \"joints\": [\n    " + ",\n    ".join(json.dumps(j) for j in o["joints"]) + "\n  ]\n}" if lines else json.dumps(o, ensure_ascii=False)
    open(p, "w", encoding="utf-8").write(s + "\n")

aim = {"pivot": [1.7, 0.0, 4.7], "aim": [29, -25, 1], "aimBack": [34, -22, -34], "aimTwist": 0.55}
J = [{"name": "hand", "mesh": ""}, {"name": "palm", "parent": "hand"}, dict(name="forearm", parent="hand", **aim), dict(name="sleeve", parent="hand", **aim)]
for k, (n, y, l) in enumerate((("index", 3.02, 1.0), ("middle", 1.02, 1.08), ("ring", -.98, 1.02), ("pinky", -2.92, .84))):
    f = "f%d" % k
    J += [{"name": f + "a", "parent": "hand", "pivot": [1.95, y, -2.55], "axis": [0, 1, 0], "channel": n, "gain": 86},
          {"name": f + "b", "parent": f + "a", "pivot": [0, 0, round(-3.2 * l, 3)], "axis": [0, 1, 0], "channel": n, "gain": 88},
          {"name": f + "c", "parent": f + "b", "pivot": [0, 0, round(-2.25 * l, 3)], "axis": [0, 1, 0], "channel": n, "gain": 58}]
J += [{"name": "thumb0", "mesh": "", "parent": "hand", "pivot": [0.75, 2.75, 3.1], "rest": [2, 20, 0], "axis": [1, 0, 0], "channel": "thumb_up", "gain": 60},
      {"name": "ta", "parent": "thumb0", "axis": [0, 1, 0], "channel": "thumb", "gain": 30},
      {"name": "tb", "parent": "ta", "pivot": [0, 0, -3.1], "axis": [0, 1, 0], "channel": "thumb", "gain": -46}]
w("arm/arm.json", {"joints": J}, True)
w("knives/index.json", {"knives": ["butterfly", "bayonet", "karambit", "eclipse"]})
S = {"steel": ("Aço Padrão", "Standard Steel"), "fade": ("Degradê", "Gradient"), "damascus": ("Aço Damasco", "Damascus Steel"),
     "matte_black": ("Preto Fosco", "Matte Black"), "red_metallic": ("Vermelho Metálico", "Metallic Red")}
for k in ("butterfly", "bayonet", "karambit"):
    w("knives/%s/skins.json" % k, {"skins": list(S) + ["deep_blue", "emerald", "galaxy", "gold", "tempered", "marble", "smoke_pink", "widow"]})      # 6 a 13: build_skins.py
    for s, (pt, en) in S.items(): w("knives/%s/skins/%s/skin.json" % (k, s), {"name": {"pt_BR": pt, "en_US": en}, "shade": "detail"})
w("knives/eclipse/skins.json", {"skins": ["eclipse"]})
w("knives/eclipse/skins/eclipse/skin.json", {"name": {"pt_BR": "Eclipse", "en_US": "Eclipse"}})
