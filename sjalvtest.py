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

print("Övningar")
from ovningar import Duell, Reaktionsspel, Snabbserier   # noqa: E402


def kor_till(ovning, t):
    """Låter tiden gå fram till t (sekunder), som om fönstret uppdaterades."""
    while ovning.nu < t:
        ovning.tick(min(t, ovning.nu + 0.02))


def skjut(ovning, x, y, t, lista):
    """Simulerar ett skott som Maltavla gör det. Returnerar poängen eller svaret."""
    svar = ovning.fore_skott(x, y, B, H, t)
    if svar:
        return svar
    p = ovning.poang(x, y, B, H, lista, t)
    lista.append((x / B, y / H, p))
    return p


duell = Duell()
cx, cy, _ = duell.start_knapp(B, H)
kontroll(duell.fore_skott(10, 10, B, H, 0.0) == "ignorera", "övning: skott bredvid START räknas inte")
kontroll(duell.fore_skott(cx, cy, B, H, 0.0) == "starta", "övning: skott på START startar övningen")
duell.starta(0.0)
lista = []
mx, my, _ = duell.tavla(B, H)
kontroll(skjut(duell, mx, my, 1.0, lista) == "ignorera", "duell: skott under nedräkningen räknas inte")
kor_till(duell, 4.0)   # nedräkning 3 s, sedan visas tavlan i 3 s
kontroll(skjut(duell, mx, my, 4.0, lista) == 10, "duell: mitt i prick när tavlan visas ger 10")
kontroll(skjut(duell, mx, my, 4.5, lista) == 0, "duell: andra skottet i samma vändning ger 0")
kor_till(duell, 7.0)
kontroll(skjut(duell, mx, my, 6.1, lista) == 0, "duell: fördröjt skott räknas mot rätt vändning")
kontroll(skjut(duell, mx, my, 8.0, lista) == "ignorera", "duell: skott när tavlan är bortvänd räknas inte")
kor_till(duell, 60.0)
kontroll(duell.lage == "klar", f"duell: klar efter fem vändningar ({duell.sammanfattning(lista)})")

serie = Snabbserier()
serie.starta(0.0)
lista = []
mx, my, _ = serie.tavla(B, H)
kor_till(serie, 3.5)
for i in range(5):
    skjut(serie, mx, my, 3.5 + i * 0.5, lista)
kor_till(serie, 6.0)
kontroll(serie.fas.typ == "paus", "snabbserier: momentet slutar när alla fem skott är skjutna")
kontroll(serie.sammanfattning(lista).startswith("50 av 150"), f"snabbserier: {serie.sammanfattning(lista)}")

spel = Reaktionsspel()
spel.starta(0.0)
lista = []
while not (spel.fas and spel.fas.typ == "skjut"):
    spel.tick(spel.nu + 0.02)
fas = spel.fas
tx, ty = fas.data["u"] * B, fas.data["v"] * H
kontroll(skjut(spel, tx + 200, ty + 200, fas.start + 0.3, lista) == 0, "reaktionsspel: skott bredvid tavlan ger 0")
p = skjut(spel, tx, ty, fas.start + 0.4, lista)
kontroll(1 <= p <= 10, f"reaktionsspel: träff ger {p} poäng (snabbare = fler)")
spel.tick(spel.nu + 0.02)
kontroll(spel.fas.typ == "paus", "reaktionsspel: träffad tavla försvinner direkt")
kor_till(spel, 200.0)
kontroll(spel.lage == "klar", f"reaktionsspel: klart efter 20 tavlor ({spel.sammanfattning(lista)})")

from ovningar import Fallplatar as FallplatarOvning   # noqa: E402

fall = FallplatarOvning()
fall.starta(0.0)
lista = []
kor_till(fall, 1.0)
px, py, _ = fall.plat.platar(B, H)[0]
kontroll(skjut(fall, px, py, 1.0, lista) == "ignorera", "fallplåtar: skott under nedräkningen räknas inte")
kor_till(fall, 3.1)   # pipet kom vid 3,0 s
for i, (px, py, _) in enumerate(fall.plat.platar(B, H)):
    skjut(fall, px, py, 4.0 + i * 0.5, lista)
fall.tick(6.1)
info = fall.sammanfattning(lista)
kontroll(fall.lage == "klar" and info.startswith("Alla nere på 3,00 s"),
         f"fallplåtar: klockan går från pipet till sista plåten ({info.splitlines()[0]})")

print("Gisslan")
from malen import FIGUR_ZONER, Gisslan, gisslan_placering   # noqa: E402
from ovningar import Gisslansituation   # noqa: E402

gm = Gisslan()
cx, cy, sk = gm.placering(B, H)
(bx, by, bs), (gx, gy, gs) = gisslan_placering(cx, cy, sk, 1, 0.17)
huvud_y = FIGUR_ZONER[0][1][0]
kontroll(gm.poang(bx, by + huvud_y * bs, B, H, []) == 5, "gisslan: brottslingens huvud ger 5")
kontroll(gm.poang(gx, gy, B, H, []) == -10, "gisslan: träff på gisslan ger −10")
kontroll(gm.poang(bx - 0.2 * bs, by + 0.3 * bs, B, H, []) == 1, "gisslan: brottslingens synliga kant ger 1")
kontroll(gm.poang(bx - 0.5 * bs, by, B, H, []) == 0, "gisslan: bredvid ger 0")

gs_ovn = Gisslansituation()
gs_ovn.starta(0.0)
lista = []
while not (gs_ovn.fas and gs_ovn.fas.typ == "skjut"):
    gs_ovn.tick(gs_ovn.nu + 0.02)
fas = gs_ovn.fas
kontroll(not fas.data["civil"], "gisslansituation: första situationen är alltid en brottsling")
cx, cy, sk = gs_ovn.scen(fas, B, H)
(bx, by, bs), (gx, gy, gs) = gisslan_placering(cx, cy, sk, fas.data["sida"], fas.data["tackning"])
p = skjut(gs_ovn, bx, by + huvud_y * bs, fas.start + 0.2, lista)
kontroll(p >= 9, f"gisslansituation: snabb huvudträff ger {p} poäng (5 + fartbonus)")
gs_ovn.tick(gs_ovn.nu + 0.02)
kontroll(gs_ovn.fas.typ == "paus", "gisslansituation: träffad brottsling försvinner direkt")
while not (gs_ovn.fas and gs_ovn.fas.typ == "skjut"):
    gs_ovn.tick(gs_ovn.nu + 0.02)
fas = gs_ovn.fas
cx, cy, sk = gs_ovn.scen(fas, B, H)
if fas.data["civil"]:
    p = skjut(gs_ovn, cx, cy, fas.start + 0.3, lista)
else:
    _, (gx, gy, _) = gisslan_placering(cx, cy, sk, fas.data["sida"], fas.data["tackning"])
    p = skjut(gs_ovn, gx, gy, fas.start + 0.3, lista)
kontroll(p == -10, "gisslansituation: träff på gisslan eller civil ger −10")
kor_till(gs_ovn, 200.0)
kontroll(gs_ovn.lage == "klar", "gisslansituation: klar efter tolv situationer")

print("Rörliga mål")
import rorliga   # noqa: E402
from rorliga import Gatan, LopandeTavla, Tivoli   # noqa: E402

lop = LopandeTavla()
lop.starta(0.0)
lista = []
kor_till(lop, 4.0)
fas = lop.fas
x, y, r = lop.position(fas, 4.0 - rorliga.FORDROJNING, B, H)
kontroll(skjut(lop, x, y, 4.0, lista) == 10, "löpande tavla: mitt i prick där tavlan syntes ger 10")
x2, y2, _ = lop.position(fas, 4.0, B, H)
kontroll(abs(x2 - x) > 5, "löpande tavla: tavlan har hunnit flytta sig medan skottet registrerades")
kontroll(skjut(lop, x, y, 4.1, lista) == 0, "löpande tavla: andra skottet i samma passage ger 0")

tiv = Tivoli()
tiv.starta(0.0)
lista = []
kor_till(tiv, 5.0)
fas = tiv.fas
id_, ax, ay, s_, d_, p_ = tiv.ankor(fas, 5.0 - rorliga.FORDROJNING, B, H)[0]
kontroll(skjut(tiv, ax, ay, 5.0, lista) == p_, f"tivoli: träffad anka ger {p_} poäng")
kontroll(skjut(tiv, ax, ay, 5.0, lista) == 0, "tivoli: en anka som redan fallit ger 0")

gatan = Gatan()
gatan.starta(0.0)
lista = []
while not (gatan.fas and gatan.fas.typ == "skjut"):
    gatan.tick(gatan.nu + 0.02)
fas = gatan.fas
kor_till(gatan, fas.start + 0.15 * fas.data["gangare"][0]["sek"])
x0, y0, x1, y1 = gatan.pelare(B, H)[0]
kontroll(skjut(gatan, (x0 + x1) / 2, (y0 + y1) / 2, gatan.nu, lista) == 0, "gatan: skott i pelaren ger 0")
g = fas.data["gangare"][0]
px, py = gatan.position(g, fas, gatan.nu - rorliga.FORDROJNING, B, H)
kontroll(skjut(gatan, px, py + 0.08 * gatan.skala(B, H), gatan.nu, lista) == 5,
         "gatan: brottsling mitt i bröstet ger 5")

print("Målstorlek")
from malen import Precisionstavla, malstorlek, satt_malstorlek   # noqa: E402

prec = Precisionstavla()
_, _, r_full = prec.geometri(B, H)
satt_malstorlek(0.5)
_, _, r_halv = prec.geometri(B, H)
kontroll(abs(r_halv - r_full / 2) < 1e-6, "målstorlek 50 % ger halva tavlan")
kontroll(prec.poang(B / 2, H / 2 + r_full * 0.75, B, H, []) == 0, "liten tavla: skott utanför den ger 0")
kontroll(satt_malstorlek(0.1) == 0.3 and satt_malstorlek(9) == 1.5, "målstorleken hålls mellan 30 och 150 %")
satt_malstorlek(1.0)

print()
print("Allt fungerar!" if antal_fel == 0 else f"{antal_fel} test misslyckades.")
raise SystemExit(1 if antal_fel else 0)
