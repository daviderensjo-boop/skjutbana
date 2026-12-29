"""
Realistiska spel: Rensa huset och Dynamiskt skytte.

De bygger på Ovning i ovningar.py, men har dessutom ett magasin: när det är tomt
byter man magasin i pistolen, och programmet fyller på av sig självt efter
OMLADDNING_S sekunder. Skott på LADDA OM nere till vänster laddar om i förtid.

Samma färgregel som i malen.py: rita aldrig rött, orange, gult, brunt eller lila,
och inga stora ljusa ytor. Därför har personerna blågrå och gröngrå toner.
"""

import math
import random

from installningar import FORDROJNING_MS, MAGASIN_SKOTT, OMLADDNING_S
from malen import (BAKGRUND, GISSLAN_FARG, GISSLAN_KANT, KNAPP, KNAPP_TEXT, MALFARG, SENASTE_TRAFF,
                   START_FARG, TAVLA_LINJE, TEXT, TEXT_SVAG, TYPSNITT, YTA, malstorlek,
                   punkt_i_polygon, rita_ruta)
from ovningar import INAKTIV, Fas, Ovning, summa, tid_text

FORDROJNING = FORDROJNING_MS / 1000
MORK = "#0d1318"       # vapen, dörröppningar och skuggor
LADDLJUD_S = 0.9       # omladdningsljudet är så långt och slutar när magasinet är fullt


def avstand_till_linje(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def poangtext(c, u, v, p, bredd, hojd):
    c.create_text(u * bredd, v * hojd - hojd * 0.06, text=f"{p:+d}".replace("-", "−"),
                  fill=SENASTE_TRAFF if p > 0 else TEXT, font=(TYPSNITT, -int(hojd / 18), "bold"))


class MedMagasin(Ovning):
    """En övning där skotten tar slut och man måste ladda om."""

    MAGASIN = MAGASIN_SKOTT
    fyll_varje_moment = False   # True = nytt magasin inför varje moment

    def nollstall(self):
        super().nollstall()
        self.skott_kvar = self.MAGASIN
        self.laddar_till = None   # tidpunkt då omladdningen är klar
        self.laddljud = False     # True när omladdningsljudet har spelats

    def borja_ladda(self, tid):
        self.laddar_till = tid + OMLADDNING_S
        self.laddljud = False

    def ladda_om_ruta(self, bredd, hojd):
        return hojd * 0.03, hojd * 0.74, hojd * 0.33, hojd * 0.90

    def byt_fas(self, nr, nu):
        super().byt_fas(nr, nu)
        if self.fyll_varje_moment and self.fas is not None and self.fas.typ == "paus":
            self.skott_kvar = self.MAGASIN
            self.laddar_till = None

    def tick(self, nu):
        rita_om = super().tick(nu)
        if self.laddar_till is not None and not self.laddljud and nu >= self.laddar_till - LADDLJUD_S:
            self.laddljud = True
            self.ljud = "ladda"
        if self.laddar_till is not None and nu >= self.laddar_till:
            self.laddar_till = None
            self.skott_kvar = self.MAGASIN
            rita_om = True
        return rita_om

    def fore_skott(self, x, y, bredd, hojd, tid):
        if self.lage != "igang":
            return super().fore_skott(x, y, bredd, hojd, tid)
        x0, y0, x1, y1 = self.ladda_om_ruta(bredd, hojd)
        if x0 <= x <= x1 and y0 <= y <= y1:
            if self.laddar_till is None and self.skott_kvar < self.MAGASIN:
                self.borja_ladda(tid)
            return "ignorera"
        if self.laddar_till is not None:
            self.ljud = "klick"
            return "ignorera"
        svar = super().fore_skott(x, y, bredd, hojd, tid)
        if svar is None:
            self.skott_kvar -= 1
            if self.skott_kvar == 0:
                self.borja_ladda(tid)   # nu byter skytten magasin för hand
        return svar

    def rita(self, c, bredd, hojd, traffar):
        super().rita(c, bredd, hojd, traffar)
        if self.lage == "igang":
            self.rita_magasin(c, bredd, hojd)

    def rita_magasin(self, c, bredd, hojd):
        x0, y0, x1, y1 = self.ladda_om_ruta(bredd, hojd)
        laddar = self.laddar_till is not None
        rita_ruta(c, x0, y0, x1, y1, hojd * 0.02, fill=START_FARG if laddar else KNAPP, outline="")
        text = "BYT MAGASIN" if laddar else "LADDA OM"
        c.create_text((x0 + x1) / 2, y0 + (y1 - y0) * 0.32, text=text, fill=KNAPP_TEXT,
                      font=(TYPSNITT, -int(hojd / 28), "bold"))
        kvar = self.skott_kvar
        if laddar:   # patronerna fylls på medan man byter
            kvar = int(self.MAGASIN * (1 - (self.laddar_till - self.nu) / OMLADDNING_S))
        steg = (x1 - x0) * 0.86 / self.MAGASIN   # en patron per skott som är kvar
        for i in range(self.MAGASIN):
            x = x0 + (x1 - x0) * 0.07 + (i + 0.5) * steg
            b = min(steg * 0.32, hojd * 0.009)
            c.create_rectangle(x - b, y0 + (y1 - y0) * 0.58, x + b, y0 + (y1 - y0) * 0.86,
                               fill=MALFARG if i < kvar else "", outline=MALFARG)


# ----------------------------------------------------------------------
# Rensa huset: beväpnade och civila i dörrar, fönster och bakom möbler
# ----------------------------------------------------------------------
VAGG = "#26333f"
GOLV = "#19222a"
LIST = "#3b4b59"
NATT = "#10202e"
MOBEL = "#34434f"
MOBEL_LJUS = "#3f505e"
HUD = "#74807f"
MOBIL = "#4f7488"
KLADER = ["#566472", "#4a6470", "#4f6660", "#5c6478"]

# Personens form: x från mitten och y från hjässan, som andel av personens längd
BAL = [(-0.05, 0.145), (0.05, 0.145), (0.13, 0.18), (0.115, 0.36), (0.10, 0.54), (-0.10, 0.54),
       (-0.115, 0.36), (-0.13, 0.18)]
HJARTA = (0.0, 0.28, 0.065)                  # x, y, radie
ARMAR = {                                    # axel, armbåge, hand
    "pistol": [[(-0.115, 0.205), (-0.14, 0.33), (-0.01, 0.31)],
               [(0.115, 0.205), (0.14, 0.33), (0.02, 0.32)]],
    "hander": [[(-0.115, 0.205), (-0.21, 0.23), (-0.18, 0.05)],
               [(0.115, 0.205), (0.21, 0.23), (0.18, 0.05)]],
    "mobil":  [[(-0.115, 0.205), (-0.15, 0.36), (-0.13, 0.50)],
               [(0.115, 0.205), (0.15, 0.34), (0.03, 0.31)]],
}


def rita_person(c, x, topp, langd, pose, klader, ben=True):
    """`topp` = hjässans y. Pose "pistol" är beväpnad, de andra är civila."""
    def p(dx, dy):
        return x + dx * langd, topp + dy * langd

    kant = {"outline": MORK, "width": max(1, langd / 200)}
    if ben:
        for s in (-1, 1):
            c.create_polygon(*p(s * 0.005, 0.52), *p(s * 0.10, 0.52), *p(s * 0.085, 0.97),
                             *p(s * 0.025, 0.97), fill=INAKTIV, **kant)
            c.create_oval(*p(s * 0.06 - 0.045, 0.95), *p(s * 0.06 + 0.045, 1.0), fill=MORK, outline="")
    c.create_rectangle(*p(-0.028, 0.11), *p(0.028, 0.17), fill=HUD, outline="")
    c.create_polygon([k for q in BAL for k in p(*q)], fill=klader, **kant)
    c.create_oval(*p(-0.055, 0.0), *p(0.055, 0.14), fill=HUD, **kant)
    c.create_arc(*p(-0.058, -0.005), *p(0.058, 0.13), start=0, extent=180, style="chord", fill=INAKTIV,
                 outline="")                                                     # hår
    for s in (-1, 1):                                                            # ögon
        c.create_oval(*p(s * 0.022 - 0.007, 0.075), *p(s * 0.022 + 0.007, 0.088), fill=MORK, outline="")
    for arm in ARMAR[pose]:
        punkter = [k for q in arm for k in p(*q)]
        c.create_line(*punkter, fill=MORK, width=0.062 * langd, capstyle="round", joinstyle="round")
        c.create_line(*punkter, fill=klader, width=0.05 * langd, capstyle="round", joinstyle="round")
        hx, hy = arm[2]
        c.create_oval(*p(hx - 0.027, hy - 0.027), *p(hx + 0.027, hy + 0.027), fill=HUD, outline="")
    if pose == "pistol":
        c.create_rectangle(*p(-0.03, 0.262), *p(0.12, 0.297), fill=MORK, outline=MALFARG)
        c.create_polygon(*p(-0.03, 0.29), *p(0.015, 0.29), *p(0.0, 0.365), *p(-0.045, 0.365), fill=MORK,
                         outline=MALFARG)
    elif pose == "mobil":
        c.create_rectangle(*p(0.005, 0.245), *p(0.05, 0.325), fill=MOBIL, outline=MORK)


def person_zon(px, py, x, topp, langd, pose, ben=True):
    """5 = huvud eller hjärta, 3 = bål, 1 = arm eller ben, 0 = bom."""
    dx, dy = (px - x) / langd, (py - topp) / langd
    if (dx / 0.055) ** 2 + ((dy - 0.07) / 0.07) ** 2 <= 1:
        return 5
    if math.hypot(dx - HJARTA[0], dy - HJARTA[1]) <= HJARTA[2]:
        return 5
    if punkt_i_polygon(dx, dy, BAL):
        return 3
    if ben and 0.52 <= dy <= 1.0 and abs(dx) <= 0.10:
        return 1
    for a, b, h in ARMAR[pose]:
        if min(avstand_till_linje(dx, dy, *a, *b), avstand_till_linje(dx, dy, *b, *h)) <= 0.032:
            return 1
    return 0


class RensaHuset(MedMagasin):
    namn = "Rensa huset"
    poangregler = ("Beväpnad: huvud och hjärta 5, bål 3, arm och ben 1, plus fartbonus 0–5. "
                   "Civil −10.")
    beskrivning = ("Gå igenom fem rum. Personer dyker upp i dörrar, i fönster och bakom möbler. "
                   "Skjut bara den som har pistol. Uppsträckta händer eller en mobil betyder civil. "
                   f"Magasinet rymmer {MAGASIN_SKOTT} skott, sedan byter du magasin.")
    # Rum: (namn, platser). En plats är (typ, x som andel av bredden, möbel)
    RUM = [("Hallen", [("dorr", 0.30, None), ("dorr", 0.72, None), ("mobel", 0.51, "byrå")]),
           ("Köket", [("fonster", 0.28, None), ("dorr", 0.74, None), ("mobel", 0.51, "köksö")]),
           ("Vardagsrummet", [("dorr", 0.25, None), ("fonster", 0.74, None), ("mobel", 0.5, "soffa")]),
           ("Sovrummet", [("fonster", 0.74, None), ("dorr", 0.27, None), ("mobel", 0.51, "säng")]),
           ("Kontoret", [("dorr", 0.74, None), ("fonster", 0.27, None), ("mobel", 0.5, "skrivbord")])]
    PAUS_S = 2.5
    BEVAPNAD = 0.62                 # andelen beväpnade
    FORST_S, SIST_S = 2.8, 1.8      # hur länge en person syns, i första och sista rummet
    FRAM_S = 0.25                   # så lång tid tar det att kliva fram
    GOLV_Y = 0.68
    mater_reaktion = False
    rorlig = True
    traffar_syns_s = 1.0

    def bygg_faser(self):
        faser = []
        for i, (rum, platser) in enumerate(self.RUM):
            text = f"Rum {i + 1} av {len(self.RUM)} · {rum}"
            syns = self.FORST_S - (self.FORST_S - self.SIST_S) * i / (len(self.RUM) - 1)
            personer, ledig, start = [], [0.0] * len(platser), 0.0
            for j in range(3 if i < 2 else 4):
                start += random.uniform(0.5, 0.9) if j == 0 else random.uniform(0.9, 1.9)
                val = [k for k, t in enumerate(ledig) if t <= start]
                if not val:
                    start = min(ledig)
                    val = [ledig.index(start)]
                plats = random.choice(val)
                ledig[plats] = start + syns + 0.3
                bevapnad = (i, j) == (0, 0) or random.random() < self.BEVAPNAD
                personer.append({"plats": plats, "start": start, "slut": start + syns,
                                 "pose": "pistol" if bevapnad else random.choice(("hander", "mobil")),
                                 "sida": random.choice((-1, 1)), "klader": random.choice(KLADER),
                                 "traffad": False})
            faser.append(Fas("paus", self.PAUS_S, text, rum=i))
            faser.append(Fas("skjut", max(p["slut"] for p in personer) + 0.3, text, rum=i,
                             personer=personer))
        return faser

    # Allt nedan i pixlar. Personerna blir mindre med målstorleken men aldrig större än
    # normalt, för då får de inte plats i dörrar och bakom möbler.
    def oppning(self, plats, bredd, hojd):
        """Rutan där en person på platsen syns: (x0, y0, x1, y1)."""
        typ, u, _ = plats
        x = u * bredd
        if typ == "dorr":
            return x - 0.11 * hojd, 0.21 * hojd, x + 0.11 * hojd, self.GOLV_Y * hojd
        if typ == "fonster":
            return x - 0.13 * hojd, 0.24 * hojd, x + 0.13 * hojd, 0.46 * hojd
        return x - 0.2 * hojd, 0.0, x + 0.2 * hojd, 0.60 * hojd   # ovanför möbeln

    def position(self, person, plats, t, bredd, hojd):
        """(x, hjässans y, längd) vid tiden t sedan rummet började, eller None."""
        if person["traffad"] or not person["start"] <= t <= person["slut"]:
            return None
        fram = min(1.0, (t - person["start"]) / self.FRAM_S, (person["slut"] - t) / self.FRAM_S)
        langd = {"dorr": 0.44, "fonster": 0.40, "mobel": 0.48}[plats[0]] * hojd * min(1.0, malstorlek())
        x, nederkant = plats[1] * bredd, self.oppning(plats, bredd, hojd)[3]
        if plats[0] == "dorr":
            return x + person["sida"] * 0.21 * hojd * (1 - fram), nederkant - langd, langd
        return x, nederkant - 0.42 * langd * fram, langd

    def rita_personer(self, c, bredd, hojd, platser, typer):
        f = self.fas
        if f is None or f.typ != "skjut":
            return
        for person in f.data["personer"]:
            plats = platser[person["plats"]]
            pos = self.position(person, plats, self.nu - f.start, bredd, hojd)
            if pos and plats[0] in typer:
                rita_person(c, *pos, person["pose"], person["klader"], ben=plats[0] == "dorr")

    def rita_mobel(self, c, sort, x, hojd):
        h = hojd
        y0, y1 = 0.60 * h, 0.87 * h
        b = {"byrå": 0.20, "köksö": 0.30, "soffa": 0.32, "säng": 0.28, "skrivbord": 0.28}[sort] * h
        c.create_rectangle(x - b, y0, x + b, y1, fill=MOBEL, outline=MORK, width=2)
        if sort in ("byrå", "skrivbord"):
            for i in range(3):
                y = y0 + (y1 - y0) * (0.08 + 0.3 * i)
                c.create_rectangle(x - b * 0.92, y, x + b * 0.92, y + (y1 - y0) * 0.26, fill=MOBEL_LJUS,
                                   outline=MORK)
                c.create_line(x - 0.03 * h, y + 0.035 * h, x + 0.03 * h, y + 0.035 * h, fill=TEXT_SVAG,
                              width=3)
        elif sort == "köksö":
            c.create_rectangle(x - b * 1.05, y0, x + b * 1.05, y0 + 0.03 * h, fill=LIST, outline=MORK)
            for i in range(3):
                x0 = x - b + (2 * b) * i / 3
                c.create_rectangle(x0 + 0.01 * h, y0 + 0.05 * h, x0 + 2 * b / 3 - 0.01 * h, y1 - 0.02 * h,
                                   fill=MOBEL_LJUS, outline=MORK)
        elif sort == "soffa":
            for i in range(3):
                x0 = x - b * 0.85 + 1.7 * b * i / 3
                rita_ruta(c, x0, y0 + 0.02 * h, x0 + 1.7 * b / 3 - 2, y0 + 0.17 * h, 0.02 * h,
                          fill=MOBEL_LJUS, outline=MORK)
            for s in (-1, 1):
                rita_ruta(c, x + s * b - 0.045 * h, y0 + 0.06 * h, x + s * b + 0.045 * h, y1, 0.02 * h,
                          fill=MOBEL_LJUS, outline=MORK)
        else:   # säng
            c.create_rectangle(x - b, y0 + 0.10 * h, x + b, y1, fill=MOBEL_LJUS, outline=MORK)
            for s in (-0.5, 0.5):
                rita_ruta(c, x + s * b - 0.1 * h, y0 + 0.07 * h, x + s * b + 0.1 * h, y0 + 0.15 * h,
                          0.02 * h, fill=INAKTIV, outline=MORK)

    def rita_rum(self, c, bredd, hojd, rum):
        h, golv = hojd, self.GOLV_Y * hojd
        platser = self.RUM[rum][1]
        c.create_rectangle(0, 0, bredd, golv, fill=VAGG, outline="")
        c.create_rectangle(0, golv, bredd, hojd, fill=GOLV, outline="")
        for i in range(-8, 9):   # golvplankor i perspektiv
            c.create_line(bredd / 2 + i * 0.13 * h, golv, bredd / 2 + i * 0.30 * h, hojd, fill=VAGG)
        for plats in platser:
            if plats[0] != "mobel":
                c.create_rectangle(*self.oppning(plats, bredd, hojd),
                                   fill=MORK if plats[0] == "dorr" else NATT, outline="")
        self.rita_personer(c, bredd, hojd, platser, ("dorr", "fonster"))
        for plats in platser:   # väggen runt öppningarna döljer den som är på väg fram
            x0, y0, x1, y1 = self.oppning(plats, bredd, hojd)
            if plats[0] == "dorr":
                for a, b in ((x0 - 0.24 * h, x0), (x1, x1 + 0.24 * h)):
                    c.create_rectangle(a, y0, b, golv, fill=VAGG, outline="")
            elif plats[0] == "fonster":
                c.create_rectangle(x0 - 0.02 * h, y1, x1 + 0.02 * h, golv, fill=VAGG, outline="")
                c.create_rectangle(x0 - 0.03 * h, y1, x1 + 0.03 * h, y1 + 0.02 * h, fill=LIST, outline="")
            if plats[0] != "mobel":
                c.create_rectangle(x0, y0, x1, y1, fill="", outline=LIST, width=max(3, int(0.014 * h)))
        c.create_rectangle(0, golv - 0.012 * h, bredd, golv, fill=LIST, outline="")
        for plats in platser:   # dörröppningen går ner till golvet
            if plats[0] == "dorr":
                x0, _, x1, _ = self.oppning(plats, bredd, hojd)
                c.create_rectangle(x0, golv - 0.002 * h, x1, golv + 0.012 * h, fill=LIST, outline="")
        self.rita_personer(c, bredd, hojd, platser, ("mobel",))
        for _, u, sort in platser:
            if sort:
                self.rita_mobel(c, sort, u * bredd, hojd)

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        self.rita_rum(c, bredd, hojd, f.data["rum"] if f else len(self.RUM) - 1)
        for i in self.synliga_traffar(traffar):
            u, v, p = traffar[i]
            if p:
                poangtext(c, u, v, p, bredd, hojd)

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        platser = self.RUM[fas.data["rum"]][1]
        t = tid - FORDROJNING - fas.start
        # Möblerna står längst fram
        for person in sorted(fas.data["personer"], key=lambda q: platser[q["plats"]][0] != "mobel"):
            plats = platser[person["plats"]]
            pos = self.position(person, plats, t, bredd, hojd)
            x0, y0, x1, y1 = self.oppning(plats, bredd, hojd)
            if pos is None or not (x0 <= x <= x1 and y0 <= y <= y1):
                continue   # borta, eller skottet tog i väggen eller möbeln
            zon = person_zon(x, y, *pos, person["pose"], ben=plats[0] == "dorr")
            if not zon:
                continue
            person["traffad"] = True
            if all(p["traffad"] for p in fas.data["personer"]):
                fas.klar = True
            if person["pose"] != "pistol":
                return -10
            syns = person["slut"] - person["start"]
            return zon + round(5 * max(0.0, 1 - max(0.0, t - person["start"]) / syns))
        return 0

    def sammanfattning(self, traffar):
        alla = [p for f in self.faser if f.typ == "skjut" for p in f.data["personer"]]
        bev = [p for p in alla if p["pose"] == "pistol"]
        civila = sum(p["traffad"] for p in alla if p["pose"] != "pistol")
        return (f"{summa(traffar)} poäng · {sum(p['traffad'] for p in bev)} av {len(bev)} beväpnade\n"
                f"Civila träffade: {civila}").replace("-", "−")


# ----------------------------------------------------------------------
# Dynamiskt skytte: papptavlor och stål på tid, poäng per sekund avgör
# ----------------------------------------------------------------------
# Papptavlans form, som andel av höjden. (0, 0) är mitt på tavlan
PAPP = [(-0.08, -0.5), (0.08, -0.5), (0.08, -0.34), (0.15, -0.34), (0.24, -0.2), (0.24, 0.28),
        (0.12, 0.5), (-0.12, 0.5), (-0.24, 0.28), (-0.24, -0.2), (-0.15, -0.34), (-0.08, -0.34)]
PAPP_A = [(-0.08, -0.26, 0.08, 0.10), (-0.045, -0.46, 0.045, -0.39)]   # A-zonerna: bröst och huvud
PAPP_C = (-0.16, -0.30, 0.16, 0.28)


def rita_papp(c, x, y, s, fyllning, linje=TAVLA_LINJE, kryss=False):
    for dx in (-0.1, 0.1):
        c.create_line(x + dx * s, y + 0.4 * s, x + dx * s, y + 0.85 * s, fill=LIST, width=max(2, 0.03 * s))
    c.create_polygon([k for px, py in PAPP for k in (x + px * s, y + py * s)], fill=fyllning,
                     outline=GISSLAN_KANT if kryss else MORK, width=2)
    if kryss:
        for a in (-1, 1):
            c.create_line(x - 0.15 * s, y - a * 0.18 * s, x + 0.15 * s, y + a * 0.18 * s, fill=BAKGRUND,
                          width=max(2, 0.05 * s))
        return
    for x0, y0, x1, y1 in PAPP_A + [PAPP_C]:
        c.create_rectangle(x + x0 * s, y + y0 * s, x + x1 * s, y + y1 * s, fill="", outline=linje)


def papp_poang(px, py, x, y, s):
    """A = 5, C = 3, D = 1, utanför = 0."""
    dx, dy = (px - x) / s, (py - y) / s
    if not punkt_i_polygon(dx, dy, PAPP):
        return 0
    if any(x0 <= dx <= x1 and y0 <= dy <= y1 for x0, y0, x1, y1 in PAPP_A):
        return 5
    x0, y0, x1, y1 = PAPP_C
    return 3 if x0 <= dx <= x1 and y0 <= dy <= y1 else 1


def rita_stal(c, x, y, s, fyllning, nere=False):
    """Stålmål (popper). `nere` = det har fallit."""
    fot = y + 0.5 * s
    if nere:
        c.create_oval(x - 0.3 * s, fot - 0.05 * s, x + 0.3 * s, fot + 0.05 * s, fill=INAKTIV, outline=MORK)
        return
    r = 0.18 * s
    c.create_polygon(x - 0.07 * s, y - 0.2 * s, x + 0.07 * s, y - 0.2 * s, x + 0.13 * s, fot,
                     x - 0.13 * s, fot, fill=fyllning, outline=MORK, width=2)
    c.create_oval(x - r, y - 0.32 * s - r, x + r, y - 0.32 * s + r, fill=fyllning, outline=MORK, width=2)


def i_stal(px, py, x, y, s):
    dx, dy = (px - x) / s, (py - y) / s
    return math.hypot(dx, dy + 0.32) <= 0.18 or (-0.2 <= dy <= 0.5 and abs(dx) <= 0.10)


class DynamisktSkytte(MedMagasin):
    namn = "Dynamiskt skytte"
    poangregler = ("Papptavla: två träffar var, A 5, C 3, D 1. Stål 5. Blå tavla −10. Mål som är kvar "
                   "när tiden är slut: −10 per träff som saknas. Resultatet är poäng per sekund.")
    beskrivning = ("Tre banor. Vänta på pipet och skjut sedan så snabbt och exakt du kan: två skott i "
                   "varje papptavla och ett i varje stålmål. Skjut inte på de blå. Klockan stannar när "
                   f"allt är träffat. Magasinet rymmer {MAGASIN_SKOTT} skott, sedan byter du magasin.")
    MAX_S = 45
    VANTA_S = (3.0, 5.0)   # slumpad väntan före pipet
    har_nedrakning = False
    fyll_varje_moment = True
    # Mål längst bak först: (typ, x som andel av bredden, y och höjd som andel av höjden)
    BANOR = [
        [("papp", 0.36, 0.47, 0.20), ("papp", 0.64, 0.47, 0.20), ("stal", 0.50, 0.53, 0.18),
         ("papp", 0.22, 0.56, 0.28), ("papp", 0.80, 0.56, 0.28), ("inte", 0.70, 0.52, 0.20)],
        [("stal", 0.30, 0.54, 0.15), ("stal", 0.39, 0.54, 0.15), ("stal", 0.48, 0.54, 0.15),
         ("stal", 0.57, 0.54, 0.15), ("papp", 0.72, 0.48, 0.19), ("inte", 0.77, 0.53, 0.20),
         ("papp", 0.19, 0.55, 0.26), ("papp", 0.88, 0.58, 0.28)],
        [("papp", 0.30, 0.50, 0.14), ("papp", 0.42, 0.50, 0.14), ("papp", 0.58, 0.50, 0.14),
         ("stal", 0.50, 0.55, 0.13), ("stal", 0.69, 0.55, 0.13), ("inte", 0.45, 0.53, 0.15),
         ("papp", 0.19, 0.57, 0.27), ("papp", 0.82, 0.57, 0.27)],
    ]

    def bygg_faser(self):
        faser = []
        for i, bana in enumerate(self.BANOR):
            text = f"Bana {i + 1} av {len(self.BANOR)}"
            faser.append(Fas("paus", random.uniform(*self.VANTA_S), text + " · vänta på pipet", bana=i))
            faser.append(Fas("skjut", self.MAX_S, text, signal=True, bana=i, tider=None,
                             traffar=[0] * len(bana)))
        return faser

    def mal(self, bana, bredd, hojd):
        return [(typ, u * bredd, v * hojd, s * hojd * malstorlek()) for typ, u, v, s in self.BANOR[bana]]

    def saknas(self, fas):
        """Antal träffar som saknas på banan."""
        behov = {"papp": 2, "stal": 1, "inte": 0}
        return sum(max(0, behov[typ] - n)
                   for (typ, *_), n in zip(self.BANOR[fas.data["bana"]], fas.data["traffar"]))

    def tidtext(self):
        f = self.fas
        if f is not None and f.typ == "skjut":
            return tid_text(self.nu - f.start)   # klockan räknar uppåt
        return super().tidtext()

    def rita_rubrik(self, c, bredd, hojd, traffar):
        super().rita_rubrik(c, bredd, hojd, traffar)
        if self.fas is not None and self.fas.typ == "skjut":
            c.create_text(bredd / 2, hojd * 0.08, anchor="n", text=f"{self.tidtext()} s", fill=TEXT,
                          font=(TYPSNITT, -int(hojd / 12), "bold"))

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        bana = f.data["bana"] if f else len(self.BANOR) - 1
        # Skjutvall, plank och grus
        c.create_polygon(0, 0.36 * hojd, 0.15 * bredd, 0.29 * hojd, 0.5 * bredd, 0.27 * hojd,
                         0.85 * bredd, 0.29 * hojd, bredd, 0.36 * hojd, bredd, 0.62 * hojd, 0, 0.62 * hojd,
                         fill="#1f3130", outline="")
        c.create_rectangle(0, 0.60 * hojd, bredd, hojd, fill="#222e37", outline="")
        for i in range(12):
            y = (0.60 + 0.4 * (i / 12) ** 1.6) * hojd
            c.create_line(0, y, bredd, y, fill=BAKGRUND)
        for u in (0.06, 0.945):   # tunnor vid sidorna
            x, b = u * bredd, 0.055 * hojd
            c.create_rectangle(x - b, 0.50 * hojd, x + b, 0.70 * hojd, fill=MOBEL, outline=MORK, width=2)
            for v in (0.56, 0.63):
                c.create_line(x - b, v * hojd, x + b, v * hojd, fill=MORK, width=2)
            c.create_oval(x - b, 0.485 * hojd, x + b, 0.515 * hojd, fill=MOBEL_LJUS, outline=MORK, width=2)
        aktiv = f is None or f.typ == "skjut"
        senaste = self.senaste_skjutfas()
        antal = senaste.data["traffar"] if senaste and aktiv else None
        for i, (typ, x, y, s) in enumerate(self.mal(bana, bredd, hojd)):
            fyllning = MALFARG if aktiv else INAKTIV
            if typ == "stal":
                rita_stal(c, x, y, s, fyllning, nere=bool(antal and antal[i]))
            elif typ == "inte":
                rita_papp(c, x, y, s, GISSLAN_FARG if aktiv else YTA, kryss=True)
            else:
                rita_papp(c, x, y, s, fyllning)
                if antal and antal[i] >= 2:   # klar med den här tavlan
                    c.create_text(x, y - 0.62 * s, text="✓", fill=SENASTE_TRAFF,
                                  font=(TYPSNITT, -int(hojd / 22), "bold"))

    def synliga_traffar(self, traffar):
        f = self.fas
        if f is not None and f.typ != "skjut":
            return []
        senaste = self.senaste_skjutfas()
        return [i for i, fas in enumerate(self.skott_faser) if fas is senaste]

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        antal = fas.data["traffar"]
        mal = self.mal(fas.data["bana"], bredd, hojd)
        for i in reversed(range(len(mal))):   # den som ritas sist står längst fram
            typ, mx, my, s = mal[i]
            if typ == "stal":
                if antal[i] or not i_stal(x, y, mx, my, s):
                    continue   # fallet stål är inte i vägen
                p, self.ljud = 5, "stal"
            else:
                p = papp_poang(x, y, mx, my, s)
                if not p:
                    continue
                if typ == "inte":
                    p = -10
                elif antal[i] >= 2:
                    p = 0   # bara två träffar per tavla räknas
            antal[i] += 1
            if not self.saknas(fas) and fas.data["tider"] is None:
                fas.data["tider"] = max(0.1, tid - fas.start)
                fas.klar = True
            return p
        return 0

    def slutresultat(self, traffar):
        """(poäng efter avdrag, sekunder, poäng per sekund)."""
        skjut = [f for f in self.faser if f.typ == "skjut"]
        poang = summa(traffar) - 10 * sum(self.saknas(f) for f in skjut)
        tid = sum(self.MAX_S if f.data["tider"] is None else f.data["tider"] for f in skjut)
        return poang, tid, round(max(0, poang) / tid, 2)

    def sammanfattning(self, traffar):
        poang, tid, per_s = self.slutresultat(traffar)
        return (f"{self.resultat_text(per_s)}\n{poang} poäng efter avdrag på {tid_text(tid)} s"
                ).replace("-", "−")

    def resultat(self, traffar):
        return self.slutresultat(traffar)[2] or None

    def resultat_text(self, varde):
        return f"{tid_text(varde, 2)} p/s"

    def vs_resultat(self, traffar):
        poang, _, per_s = self.slutresultat(traffar)
        return (per_s, poang), self.resultat_text(per_s)

    def lag_varde(self, traffar):
        return self.slutresultat(traffar)[2]

    def lag_text(self, varde):
        return self.resultat_text(varde)


REALISTISKA_MAL = [RensaHuset(), DynamisktSkytte()]
