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

print("Realistiska spel")
from realistiska import DynamisktSkytte, RensaHuset   # noqa: E402

hus = RensaHuset()
hus.starta(0.0)
lista = []
kor_till(hus, 6.0)   # nedräkning 3 s och paus 2,5 s
while hus.fas.typ != "skjut":
    hus.tick(hus.nu + 0.02)
fas = hus.fas
person = fas.data["personer"][0]
rum = hus.RUM[0][1]
kor_till(hus, fas.start + person["start"] + 0.5)
x, topp, langd = hus.position(person, rum[person["plats"]], hus.nu - rorliga.FORDROJNING - fas.start, B, H)
kontroll(person["pose"] == "pistol" and skjut(hus, x, topp + 0.07 * langd, hus.nu, lista) >= 8,
         "rensa huset: snabb huvudträff på en beväpnad ger minst 8")
person = fas.data["personer"][1]
person["pose"] = "hander"
kor_till(hus, fas.start + person["start"] + 0.6)
x, topp, langd = hus.position(person, rum[person["plats"]], hus.nu - rorliga.FORDROJNING - fas.start, B, H)
kontroll(skjut(hus, x, topp + 0.28 * langd, hus.nu, lista) == -10, "rensa huset: träff på en civil ger −10")
person = fas.data["personer"][2]
person.update(plats=2, pose="pistol", start=hus.nu - fas.start, slut=hus.nu - fas.start + 3)
fas.tid = 60
kor_till(hus, hus.nu + 1.0)
kontroll(skjut(hus, rum[2][1] * B, 0.62 * H, hus.nu, lista) == 0, "rensa huset: möbeln stoppar skottet")

for _ in range(hus.skott_kvar):
    skjut(hus, 5, 5, hus.nu, lista)
antal, tomt_vid = len(lista), hus.nu
hus.ljud = None
kor_till(hus, tomt_vid + inst.OMLADDNING_S - 0.1)
kontroll(hus.ljud == "ladda", "magasin: omladdningen hörs utan att man skjuter på något")
kontroll(skjut(hus, 5, 5, hus.nu, lista) == "ignorera" and len(lista) == antal and hus.ljud == "klick",
         f"magasin: tomt efter {inst.MAGASIN_SKOTT} skott, inga skott räknas under bytet")
kor_till(hus, tomt_vid + inst.OMLADDNING_S + 0.1)
kontroll(hus.skott_kvar == inst.MAGASIN_SKOTT, "magasin: fullt av sig självt när man hunnit byta")
skjut(hus, 5, 5, hus.nu, lista)
x0, y0, x1, y1 = hus.ladda_om_ruta(B, H)
skjut(hus, (x0 + x1) / 2, (y0 + y1) / 2, hus.nu, lista)
kontroll(hus.laddar_till is not None, "magasin: skott på LADDA OM laddar om i förtid")
kor_till(hus, hus.nu + inst.OMLADDNING_S + 0.1)
kontroll(hus.skott_kvar == inst.MAGASIN_SKOTT and len(lista) == antal + 1, "magasin: då är det också fullt igen")

dyn = DynamisktSkytte()
dyn.starta(0.0)
lista = []
for bana in range(3):
    while dyn.fas.typ != "skjut":
        dyn.tick(dyn.nu + 0.02)
    fas = dyn.fas
    t = fas.start
    for typ, mx, my, s in dyn.mal(bana, B, H):
        # Papp: A-zonen i huvudet, som aldrig är skymd. Stål: skivan
        for _ in range({"papp": 2, "stal": 1, "inte": 0}[typ]):
            t += 0.5
            dyn.skott_kvar = dyn.MAGASIN
            skjut(dyn, mx, my - (0.42 if typ == "papp" else 0.32) * s, t, lista)
    dyn.tick(t + 0.01)
kontroll(dyn.lage == "klar" and all(p == 5 for *_, p in lista), "dynamiskt: A-zon och stål ger 5, banan slutar själv")
kontroll(abs(dyn.resultat(lista) - 10.0) < 0.01, f"dynamiskt: poäng per sekund ({dyn.sammanfattning(lista).splitlines()[0]})")
dyn = DynamisktSkytte()
dyn.starta(0.0)
while dyn.fas.typ != "skjut":
    dyn.tick(dyn.nu + 0.02)
_, mx, my, s = dyn.mal(0, B, H)[-1]
kontroll(skjut(dyn, mx, my, dyn.nu, []) == -10, "dynamiskt: blå tavla ger −10")
kor_till(dyn, 200.0)
kontroll(dyn.slutresultat([])[0] < 0 and dyn.resultat([]) is None, "dynamiskt: missade mål ger avdrag")

import ljud as ljudmodul   # noqa: E402
import wave   # noqa: E402

effekter = ljudmodul.Ljud()
langder = []
for namn in ("skott", "stal", "klick", "ladda"):
    with wave.open(effekter.fil(namn)) as fil_:
        langder.append(fil_.getnframes())
effekter.stang()
kontroll(all(langder), "ljudeffekterna skapas (de spelas inte upp här)")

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

print("Meny")
import maltavla   # noqa: E402
from maltavla import ALLA_MAL, Maltavla   # noqa: E402
from meny import TILLBAKA, meny_knapp, rutor   # noqa: E402


class LatsasCanvas:
    """Ersätter Tkinters canvas, så att Maltavla kan testas utan fönster."""
    def winfo_width(self):
        return B

    def winfo_height(self):
        return H

    def bbox(self, _):
        return 0, 0, 0, 0

    def __init__(self):
        self.farger = set()
        self.ytor = set()   # fyllda former, alltså inte text och linjer

    def __getattr__(self, namn):
        def anrop(*a, **k):
            self.farger.update(k[n] for n in ("fill", "outline") if k.get(n))
            if namn in ("create_oval", "create_polygon", "create_rectangle") and k.get("fill"):
                self.ytor.add(k["fill"])
            return 0
        return anrop


def skjut_ruta(tavla, val):
    _, x0, y0, x1, y1 = next(r for r in rutor(len(ALLA_MAL), B, H) if r[0] == val)
    return tavla.lagg_till_traff((x0 + x1) / 2 / B, (y0 + y1) / 2 / H, 0.0)


tavla = Maltavla(LatsasCanvas())
mx, my, _ = meny_knapp(B, H)
meny_uv = mx / B, my / H
tavla.lagg_till_traff(0.5, 0.5, 0.0)
kontroll(tavla.lagg_till_traff(*meny_uv, 0.0) is None and tavla.vy == "meny",
         "skott på MENY öppnar menyn och räknas inte")
kontroll(tavla.tick(0.0) and not tavla.tick(0.0), "detektorn vilar en gång när menyn öppnas")
tavla.lagg_till_traff(0.001, 0.5, 0.0)
kontroll(tavla.vy == "meny" and len(tavla.traffar) == 1, "skott mellan rutorna gör ingenting")
skjut_ruta(tavla, TILLBAKA)
kontroll(tavla.vy is None and tavla.summa() == 10, "TILLBAKA stänger menyn och behåller poängen")
ratt = True
for nr in range(len(ALLA_MAL)):
    tavla.lagg_till_traff(*meny_uv, 0.0)
    skjut_ruta(tavla, nr)
    ratt = ratt and tavla.mal_nr == nr and tavla.vy is None and not tavla.traffar
kontroll(ratt, f"alla {len(ALLA_MAL)} mål går att välja genom att skjuta")
tavla.mal.starta(0.0)
tavla.lagg_till_traff(*meny_uv, 0.0)
kontroll(tavla.vy is None, "MENY går inte att träffa medan en övning pågår")
tavla.nollstall()

print("Topplista")
import os   # noqa: E402
import tempfile   # noqa: E402

import meny   # noqa: E402
from topplista import GAST, Topplista   # noqa: E402

DUELL = next(nr for nr, m in enumerate(ALLA_MAL) if m.namn == "Duell")
PLATAR = next(nr for nr, m in enumerate(ALLA_MAL) if m.namn == "Fallplåtar")


def skjut_val(val, rutor_):
    _, x0, y0, x1, y1 = next(r for r in rutor_ if r[0] == val)
    tavla.lagg_till_traff((x0 + x1) / 2 / B, (y0 + y1) / 2 / H, 0.0)


def spela_duell(traffar):
    """Spelar en hel duell med så många tior."""
    tavla.valj_mal(DUELL)
    tavla.mal.starta(0.0)
    t, skjutna = 0.0, set()
    while tavla.mal.lage != "klar":
        t += 0.1
        tavla.tick(t)
        fas = tavla.mal.fas
        if fas and fas.typ == "skjut" and id(fas) not in skjutna and len(skjutna) < traffar:
            skjutna.add(id(fas))
            x, y, _ = tavla.mal.tavla(B, H)
            tavla.lagg_till_traff(x / B, y / H, t)


tavla.lagg_till_traff(*meny_uv, 0.0)
skjut_ruta(tavla, meny.SKYTT)
skjut_val(meny.NY, meny.skytt_rutor([], B, H))
for bokstav in ("Å", "S", "X", meny.RADERA, "A", meny.KLAR):
    skjut_val(bokstav, meny.bokstav_rutor(B, H))
kontroll(tavla.lista.skytt == "Åsa" and tavla.vy == "meny", "ett nytt namn går att skjuta in")

spela_duell(3)
spela_duell(5)
spela_duell(0)
poster = tavla.lista.poster(ALLA_MAL[DUELL])
kontroll([(p["namn"], p["varde"]) for p in poster] == [("Åsa", 50), ("Åsa", 30)],
         "avslutade spel sparas med bäst först, men inte noll poäng")
tavla.satt_skytt("")
spela_duell(4)
kontroll(tavla.lista.plats(tavla.mal, tavla.senaste_post) == 2, "placeringen räknas ut")
tavla.satt_skytt("Bo")
kontroll(poster[1]["namn"] == "Bo", "väljer man skytt efter spelet får gästens resultat rätt namn")
tx, ty, _ = meny.topp_knapp(B, H)
tavla.lagg_till_traff(tx / B, ty / H, 0.0)
kontroll(tavla.vy == "topplista" and tavla.topp_nr == DUELL, "skott på TOPPLISTA visar spelets lista")
skjut_val(meny.FORRA, meny.topplista_rutor(B, H))
kontroll(tavla.topp_nr == PLATAR, "det går att bläddra mellan listorna")
skjut_val(meny.TILLBAKA, meny.topplista_rutor(B, H))
kontroll(tavla.vy is None and tavla.summa() == 40, "TILLBAKA går till resultatet igen")

print("VS")
from ovningar import Fallplatar as FallplatarVs   # noqa: E402

REAKTION = next(nr for nr, m in enumerate(ALLA_MAL) if m.namn == "Reaktionsspel")


def skjut_start():
    x, y, _ = tavla.mal.start_knapp(B, H)
    tavla.lagg_till_traff(x / B, y / H, 0.0)


def spela_reaktion(antal):
    """Startar med ett skott, träffar så många tavlor och returnerar var tavlorna var."""
    skjut_start()
    mal = tavla.mal
    platser = [(f.data["u"], f.data["v"]) for f in mal.faser if f.typ == "skjut"]
    t, skjutna = mal.nu, 0
    while mal.lage != "klar":
        t += 0.05
        tavla.tick(t)
        f = mal.fas
        if f and f.typ == "skjut" and not f.data["traffad"] and skjutna < antal:
            skjutna += 1
            tavla.lagg_till_traff(f.data["u"], f.data["v"], t)
    return platser


tavla.valj_mal(0)
tavla.lagg_till_traff(*meny_uv, 0.0)
skjut_ruta(tavla, meny.TAVLA)
skjut_val(meny.VS, meny.tavla_rutor(B, H))
skjut_val("Åsa", meny.skytt_rutor(tavla.vs_valbara(), B, H))
kontroll("Åsa" not in tavla.vs_valbara() and tavla.vy == "vs_skytt", "man kan inte möta sig själv")
skjut_val(meny.NY, meny.skytt_rutor(tavla.vs_valbara(), B, H))
for bokstav in ("E", "V", "A", meny.KLAR):
    skjut_val(bokstav, meny.bokstav_rutor(B, H))
kontroll(tavla.vs and tavla.vs.skyttar == ["Åsa", "Eva"] and tavla.vy == "vs_spel",
         "två skyttar går att välja, även en ny")
skjut_val(REAKTION, meny.spel_rutor(maltavla.MED_TOPPLISTA, B, H))
kontroll(tavla.lista.skytt == "Åsa" and tavla.mal.lage == "start", "första skytten börjar")
platser_1 = spela_reaktion(5)
skjut_start()   # NÄSTA
kontroll(tavla.lista.skytt == "Eva" and tavla.mal.lage == "start", "NÄSTA lämnar över till den andra")
kontroll(spela_reaktion(9) == platser_1, "båda får exakt samma omgång")
skjut_start()   # RESULTAT
kontroll(tavla.vy == "vs_resultat" and tavla.vs.stallning() == (0, 1), "den med bäst resultat vinner")
kontroll({p["namn"] for p in tavla.lista.poster(tavla.mal)} == {"Åsa", "Eva"},
         "båda resultaten hamnar på topplistan med rätt namn")
tavla.rita()
skjut_val(meny.RETUR, meny.vs_resultat_rutor(B, H))
kontroll(tavla.lista.skytt == "Eva", "i returmatchen börjar den andra")
kontroll(spela_reaktion(0) != platser_1, "returmatchen blir en ny omgång")
skjut_start()
spela_reaktion(0)
skjut_start()
kontroll(tavla.vs.vinnare[1] is None and tavla.vs.stallning() == (0, 1), "lika resultat är oavgjort")
tavla.rita()
skjut_val(meny.BYT_SPEL, meny.vs_resultat_rutor(B, H))
tavla.rita()
tavla.valj_mal(0)
kontroll(tavla.vs is None, "väljer man ett vanligt mål avslutas VS")


def plat_resultat(antal, sek):
    ovn = FallplatarVs()
    ovn.starta(0.0)
    kor_till(ovn, 3.1)
    for px_, py_, _ in ovn.plat.platar(B, H)[:antal]:
        skjut(ovn, px_, py_, ovn.fas.start + sek, [])
    return ovn.vs_resultat([])[0]


kontroll(plat_resultat(5, 2.0) > plat_resultat(5, 3.0) > plat_resultat(4, 1.0) > plat_resultat(0, 1.0),
         "fallplåtar: snabbast vinner, men bara om alla plåtar är nere")

print("Turnering och lag")


def oppna_tavling(sort, namn):
    """Går via menyn och väljer skyttar genom att skjuta."""
    tavla.valj_mal(0)
    tavla.lagg_till_traff(*meny_uv, 0.0)
    skjut_ruta(tavla, meny.TAVLA)
    skjut_val(sort, meny.tavla_rutor(B, H))
    for n in namn:
        skjut_val(n, meny.tavling_skytt_rutor(tavla.tavling_valbara(), B, H))


def klar_med_val():
    skjut_val(meny.KLAR, meny.tavling_skytt_rutor(tavla.tavling_valbara(), B, H))


def kor_omgang(formaga):
    """Kör en skytt i taget tills en tabell visas. Returnerar vilka som sköt och tavlornas platser."""
    ordning, banor = [], set()
    while tavla.vy is None:
        namn = tavla.lista.skytt
        ordning.append(namn)
        banor.add(tuple(spela_reaktion(formaga[namn])))
        tavla.rita()
        skjut_start()
        tavla.rita()
    return ordning, banor


def fortsatt(val=meny.FORTSATT):
    skjut_val(val, meny.tavling_rutor(tavla.vs.avgjord, B, H))


formaga = {"Ada": 9, "Bea": 7, "Cia": 5, "Dan": 3, "Eli": 1}
for n in formaga:
    tavla.lista.registrera(n)
oppna_tavling(meny.TURNERING, ["Ada", "Bea"])
klar_med_val()
kontroll(tavla.vy == "tavling_skytt", "turnering: två skyttar är för få")
for n in ("Cia", "Dan", "Eli", "Eli", "Eli"):   # ett skott till tar bort, ett tredje väljer igen
    skjut_val(n, meny.tavling_skytt_rutor(tavla.tavling_valbara(), B, H))
tavla.rita()
klar_med_val()
kontroll(tavla.vy == "vs_spel" and tavla.vs.skyttar == list(formaga), "turnering: skyttarna väljs med skott")
skjut_val(REAKTION, meny.spel_rutor(maltavla.MED_TOPPLISTA, B, H))
ordning, banor = kor_omgang(formaga)
kontroll(ordning == list(formaga) and len(banor) == 1, "turnering: alla kör samma grundomgång")
fortsatt()
semi_1, _ = kor_omgang(formaga)
fortsatt()
semi_2, _ = kor_omgang(formaga)
kontroll((semi_1, semi_2) == (["Dan", "Ada"], ["Cia", "Bea"]), "turnering: semifinaler 1 mot 4 och 2 mot 3")
fortsatt()
final, _ = kor_omgang({"Ada": 0, "Bea": 4})
kontroll(final == ["Bea", "Ada"] and tavla.vs.avgjord and tavla.vs.vinnare(tavla.vs.final) == "Bea",
         "turnering: semifinalvinnarna möts och finalen avgör")
fortsatt(meny.RETUR)
kontroll(tavla.vy is None and tavla.lista.skytt == "Bea" and not tavla.vs.avgjord,
         "turnering: en gång till börjar om med nästa skytt")

oppna_tavling(meny.TURNERING, ["Ada", "Bea", "Cia"])
klar_med_val()
skjut_val(REAKTION, meny.spel_rutor(maltavla.MED_TOPPLISTA, B, H))
kor_omgang(formaga)
fortsatt()
final, _ = kor_omgang({"Ada": 0, "Bea": 0})
kontroll(final == ["Bea", "Ada"] and tavla.vs.vinnare(tavla.vs.final) == "Ada",
         "turnering: tre skyttar går direkt till final, och lika avgörs av grundomgången")

oppna_tavling(meny.LAG, ["Ada", "Bea", "Cia"])
klar_med_val()
kontroll(tavla.vy == "tavling_skytt" and tavla.valda == [["Ada", "Cia"], ["Bea"]],
         "lag: varannan i varje lag, och lagen måste vara lika stora")
skjut_val("Dan", meny.tavling_skytt_rutor(tavla.tavling_valbara(), B, H))
tavla.rita()
klar_med_val()
skjut_val(REAKTION, meny.spel_rutor(maltavla.MED_TOPPLISTA, B, H))
ordning, banor = kor_omgang(formaga)
kontroll(ordning == ["Ada", "Bea", "Cia", "Dan"] and len(banor) == 1, "lag: lagen skjuter växelvis, samma omgång")
r = tavla.vs.resultat
kontroll(tavla.vs.vinnare == 0 and tavla.vs.summa(0) == r["Ada"] + r["Cia"] and tavla.vs.stallning() == (1, 0),
         "lag: poängen läggs ihop och bäst lag vinner")
fortsatt(meny.RETUR)
kontroll(tavla.lista.skytt == "Bea", "lag: i nästa match börjar det andra laget")
skjut_start()
tavla.nollstall()
tavla.rita()
fall = FallplatarVs()
fall.starta(0.0)
kontroll(fall.lag_varde([]) == fall.MAX_S and not fall.hogst_vinner, "lag: fallplåtar utan alla plåtar ger full tid")
tavla.valj_mal(0)

print("Statistik och träffanalys")
from statistik import Statistik, analysera, skottider   # noqa: E402

runt = [(-0.1, 0.0), (0.1, 0.0), (0.0, 0.1), (0.0, -0.1), (0.07, 0.07), (-0.07, -0.07)]
kontroll(analysera(runt)["dragning"] == "", "skott runt mitten ger ingen dragning")
kontroll(analysera([(x - 0.3, y + 0.25) for x, y in runt])["dragning"] == "lågt till vänster",
         "samlade skott nere till vänster ger lågt till vänster")
kontroll(analysera([(x + 0.3, y) for x, y in runt])["dragning"] == "till höger", "enbart höger ger till höger")
kontroll(analysera([(-0.3, 0.3)] * 3)["dragning"] == "", "för få skott ger inget utlåtande")
kontroll(abs(analysera([(0.2, 0.0)] * 5 + [(9, 9)])["avstand"] - 0.2) < 1e-9, "vilda bommar räknas inte med")
slump_ok = sum(analysera(slump.normal(0, 0.3, (10, 2)).tolist())["dragning"] == "" for _ in range(400)) / 400
kontroll(slump_ok > 0.92, f"rent slumpmässiga skott ger sällan falsk dragning ({1 - slump_ok:.0%} av omgångarna)")

tavla.valj_mal(0)
for i in range(6):
    tavla.lagg_till_traff(0.5, 0.6 + 0.01 * (i % 2), 10.0 + i * 0.5)
ax, ay, _ = meny.analys_knapp(B, H)
tavla.lagg_till_traff(ax / B, ay / H, 20.0)
kontroll(tavla.vy == "analys" and len(tavla.traffar) == 6, "skott på ANALYS öppnar analysen")
kontroll(analysera(tavla.avvikelser)["dragning"] == "lågt", "analysen mäter mot tavlans mitt")
kontroll(skottider(tavla.mal, tavla.tider)[1:] == [0.5] * 5, "tiden mellan skotten stämmer")
skjut_val(meny.REPRIS, meny.analys_rutor(B, H))
visade, t = [], 0.0
while tavla.repris and t < 30:
    if not visade or visade[-1] != tavla.repris:
        visade.append(tavla.repris)
    t += 0.04
    tavla.tick(t)
kontroll(visade == [1, 2, 3, 4, 5, 6] and 5 < t < 7, f"reprisen visar skotten i tur och ordning ({t:.1f} s)")
skjut_val(meny.TILLBAKA, meny.analys_rutor(B, H))
kontroll(tavla.vy is None and tavla.summa() > 0, "TILLBAKA behåller resultatet")

tavla.satt_skytt("")
fore = len(tavla.statistik.omgangar)
spela_duell(4)
omgang = tavla.senaste_omgang
kontroll(len(tavla.statistik.omgangar) == fore + 1 and (omgang["skott"], omgang["varde"]) == (4, 40)
         and omgang["reaktion"] is not None, "en avslutad omgång sparas i statistiken")
tavla.satt_skytt("Bea")
kontroll(omgang["skytt"] == "Bea", "väljer man skytt efteråt flyttas gästens omgång dit")
tavla.lagg_till_traff(*meny_uv, 0.0)
skjut_ruta(tavla, meny.SKYTT)
skjut_val(meny.STATISTIK, meny.skytt_rutor(tavla.lista.skyttar, B, H, statistik=True))
kontroll(tavla.vy == "statistik" and tavla.stat_nr == DUELL, "statistiken nås via MENY och Skytt")
tavla.rita()
skjut_val(meny.TILLBAKA, meny.topplista_rutor(B, H))
kontroll(tavla.vy == "skytt", "TILLBAKA går tillbaka till skyttarna")
with tempfile.TemporaryDirectory() as mapp:
    fil = os.path.join(mapp, "statistik.json")
    st = Statistik(fil)
    st.lagg_till("Bea", ALLA_MAL[DUELL], [(0.5, 0.5, 10), (0.5, 0.5, 0)])
    kontroll(Statistik(fil).omgangar == st.omgangar and st.omgangar[0]["traffar"] == 1, "statistiken sparas på disk")
tavla.valj_mal(0)

print("Topplistans fil")
with tempfile.TemporaryDirectory() as mapp:
    fil = os.path.join(mapp, "topplista.json")
    lista = Topplista(fil)
    lista.satt_skytt("Åsa")
    for tid_ in range(12, 0, -1):
        lista.lagg_till(ALLA_MAL[PLATAR], float(tid_))
    igen = Topplista(fil)
    kontroll([p["varde"] for p in igen.poster(ALLA_MAL[PLATAR])] == list(range(1, 11))
             and igen.skytt == "Åsa", "listan sparas, kortaste tiden överst, högst tio rader")
    with open(fil, "w") as f:
        f.write("trasig")
    kontroll(Topplista(fil).skytt == GAST and os.path.exists(fil + ".trasig"),
             "en trasig fil läggs undan i stället för att skrivas över")

print("Färger på duken")
tavla.topp_nr = DUELL
for vy in ("meny", "skytt", "namn", "topplista", "vs_skytt", "tavla", "statistik"):
    tavla.vy = vy
    tavla.rita()
for nr, mal in enumerate(ALLA_MAL):   # rita alla mål i alla lägen, med ett skott då och då
    tavla.valj_mal(nr)
    tavla.lagg_till_traff(0.5, 0.45, 0.0)
    if hasattr(mal, "starta"):
        mal.starta(0.0)
        t = 0.0
        while mal.lage != "klar":
            t += 0.5
            mal.tick(t)
            tavla.lagg_till_traff(0.5, 0.45, t)
            tavla.rita()
    if tavla.traffar:
        tavla.visa_vy("analys")
    tavla.nollstall()


def rodhet(farg):
    r, g, b = (int(farg[i:i + 2], 16) for i in (1, 3, 5))
    return r - (g + b) / 2


roda = sorted(f for f in tavla.canvas.farger if rodhet(f) > 0)
kontroll(len(tavla.canvas.farger) > 10 and not roda,
         f"ingen av de {len(tavla.canvas.farger)} färgerna drar åt rött {' '.join(roda)}")


def laser_syns(farg):
    """Hittar detektorn ett skott på en yta med den här färgen, om kameran är för ljust inställd?"""
    ljus, r = 1.3, np.array([int(farg[i:i + 2], 16) for i in (5, 3, 1)], float)   # BGR
    bild = np.tile(r * ljus, (HOJD, BREDD, 1))
    skott = bild.copy()
    cv2.circle(skott, (300, 200), 5, tuple(r * ljus + (25, 25, 180)), -1)
    det = Traffdetektor()
    det.analysera(np.clip(bild, 0, 255).astype(np.uint8), 0.0)
    return det.analysera(np.clip(skott, 0, 255).astype(np.uint8), 1.0) is not None


from malen import BAKGRUND   # noqa: E402

ytor = tavla.canvas.ytor | {BAKGRUND}
missar = sorted(f for f in ytor if not laser_syns(f))
kontroll(not laser_syns("#e6eaee"), "på en nästan vit yta försvinner laserpricken (därför är duken mörk)")
kontroll(not missar, f"lasern syns på alla {len(ytor)} ytor som ritas {' '.join(missar)}")

print()
print("Allt fungerar!" if antal_fel == 0 else f"{antal_fel} test misslyckades.")
raise SystemExit(1 if antal_fel else 0)
