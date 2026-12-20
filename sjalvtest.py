"""
Självtest utan kamera och utan fönster.

Kontrollerar att kalibrering, träffdetektering och poängräkning fungerar,
med påhittade kamerabilder. Bra för att se att installationen är rätt:

    python sjalvtest.py      (Windows)
    python3 sjalvtest.py     (Raspberry Pi)
"""

import cv2
import numpy as np

import installningar as inst
from detektor import Traffdetektor
from kalibrering import MAL_HORN, Kalibrering, ar_giltiga_horn
from maltavla import berakna_poang

antal_fel = 0


def kontroll(villkor, beskrivning):
    global antal_fel
    print(("  OK   " if villkor else "  FEL  ") + beskrivning)
    if not villkor:
        antal_fel += 1


# Påhittade kamerabilder: grå duk med lite brus, och samma duk med en laserprick
slump = np.random.default_rng(1)
BREDD, HOJD = 640, 480


def bakgrundsbild():
    brus = slump.normal(0, 3, (HOJD, BREDD, 3))
    return np.clip(130 + brus, 0, 255).astype(np.uint8)


def laserbild(x, y):
    bild = bakgrundsbild()
    cv2.circle(bild, (x, y), 6, (70, 70, 255), -1)     # röd ring (BGR-ordning)
    cv2.circle(bild, (x, y), 2, (255, 255, 255), -1)   # överexponerad vit mitt
    return bild


print("Kalibrering")
k = Kalibrering(BREDD, HOJD)
horn = [[100, 80], [560, 60], [600, 420], [60, 440]]   # snett sedd målyta
k.satt_horn(horn)
for (x, y), (u_vantat, v_vantat) in zip(horn, MAL_HORN):
    u, v = k.kamera_till_mal(x, y)
    kontroll(abs(u - u_vantat) < 1e-3 and abs(v - v_vantat) < 1e-3,
             f"hörnet ({x}, {y}) blir ({u:.2f}, {v:.2f})")
u, v = k.kamera_till_mal(330, 250)
kontroll(0.3 < u < 0.7 and 0.3 < v < 0.7, f"en punkt mitt i bilden hamnar mitt på målet ({u:.2f}, {v:.2f})")
kontroll(ar_giltiga_horn(horn), "hörn klickade i rätt ordning godkänns")
kontroll(not ar_giltiga_horn([horn[0], horn[2], horn[1], horn[3]]), "hörn i fel ordning underkänns")
kontroll(not ar_giltiga_horn(horn[::-1]), "hörn klickade moturs underkänns")

print("Träffdetektering")
d = Traffdetektor()
tid = 0.0
steg = 1 / 30   # 30 bilder per sekund


def nasta(bild):
    global tid
    tid += steg
    return d.analysera(bild, tid)


traffar = [nasta(bakgrundsbild()) for _ in range(30)]
kontroll(all(t is None for t in traffar), "ingen träff när bara bakgrunden syns")

punkt = nasta(laserbild(400, 300))
forsta_skottet = tid
kontroll(punkt is not None and abs(punkt[0] - 400) < 1.5 and abs(punkt[1] - 300) < 1.5,
         f"laserblixt vid (400, 300) hittas: {punkt}")
kontroll(nasta(laserbild(400, 300)) is None, "samma blixt i nästa bild räknas inte igen")
for _ in range(2):
    nasta(bakgrundsbild())
kontroll(nasta(laserbild(200, 150)) is None,
         f"ny blixt inom spärrtiden ({inst.SPARRTID_MS} ms) räknas inte")
while tid - forsta_skottet < 0.5:
    nasta(bakgrundsbild())
punkt = nasta(laserbild(200, 150))
kontroll(punkt is not None and abs(punkt[0] - 200) < 1.5, f"nästa skott efter spärrtiden hittas: {punkt}")

for _ in range(15):
    nasta(bakgrundsbild())
helt_rod = bakgrundsbild()
helt_rod[:, :, 2] = 250
kontroll(nasta(helt_rod) is None, "hela bilden blir röd (t.ex. lampa) räknas inte som skott")

for _ in range(15):
    nasta(bakgrundsbild())
d.omrade = k.omrade_mask()
kontroll(nasta(laserbild(20, 20)) is None, "blixt utanför den kalibrerade målytan ignoreras")

print("Poängräkning")
kontroll(berakna_poang(500, 500, 500, 500, 400) == 10, "mitt i prick ger 10")
kontroll(berakna_poang(500 + 60, 500, 500, 500, 400) == 9, "en och en halv ringbredd från mitten ger 9")
kontroll(berakna_poang(500, 500 + 390, 500, 500, 400) == 1, "yttersta ringen ger 1")
kontroll(berakna_poang(500, 500 + 405, 500, 500, 400) == 0, "utanför tavlan ger 0 (bom)")

print("Fler mål")
from malen import Fallplatar, Figurmal, Fyrtavlor   # noqa: E402

B, H = 1280, 720
fyra = Fyrtavlor()
cx, cy, r = fyra.tavlor(B, H)[3]
kontroll(fyra.poang(cx, cy, B, H, []) == 10, "fyra tavlor: mitt i nedre högra tavlan ger 10")
kontroll(fyra.poang(B / 2, H / 2, B, H, []) == 0, "fyra tavlor: mellan tavlorna ger 0")

figur = Figurmal()
till_pixel, _ = figur.omvandla(B, H)
kontroll(figur.poang(*till_pixel(0, 0.08), B, H, []) == 5, "figurmål: mitt i bröstet ger 5")
kontroll(figur.poang(*till_pixel(0, -0.27), B, H, []) == 5, "figurmål: mitt i huvudet ger 5")
kontroll(figur.poang(*till_pixel(0.2, 0.1), B, H, []) == 1, "figurmål: ytterkanten av bålen ger 1")
kontroll(figur.poang(*till_pixel(0.4, -0.3), B, H, []) == 0, "figurmål: bredvid figuren ger 0")

platar = Fallplatar()
traffar = []
for i, (px, py, _) in enumerate(platar.platar(B, H)):
    p = platar.poang(px, py, B, H, traffar)
    traffar.append((px / B, py / H, p))
kontroll([p for *_, p in traffar] == [1] * 5, "fallplåtar: varje plåt ger 1 poäng")
px, py, _ = platar.platar(B, H)[0]
kontroll(platar.poang(px, py, B, H, traffar) == 0, "fallplåtar: en plåt som redan ligger ger 0")
info = platar.info(traffar, [0.0, 0.5, 1.0, 1.5, 2.25], B, H)
kontroll(info.startswith("Alla nere på 2,25 s"), f"fallplåtar: tidtagning ({info})")

print()
print("Allt fungerar!" if antal_fel == 0 else f"{antal_fel} test misslyckades.")
raise SystemExit(1 if antal_fel else 0)
