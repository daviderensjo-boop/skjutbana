"""
Rörliga mål: löpande tavla, tivoli och gatan.

De bygger på samma grund som övningarna i ovningar.py: START-tavla, faser
och tidtagning. Skillnaden är att målen ritas om ca 25 gånger per sekund
medan de rör sig.

Projektorn och kameran ligger någon tiondel efter verkligheten. När ett skott
kommer räknas det därför mot var målet SYNTES när du sköt, alltså
FORDROJNING_MS tidigare (ställs in i installningar.py).

Samma färgregel som i malen.py: rita aldrig rött, orange, gult, brunt eller lila,
och inga stora ljusa ytor.
"""

import math
import random

from installningar import FORDROJNING_MS
from malen import (BAKGRUND, GISSLAN_STRAFF, malstorlek, SENASTE_TRAFF, SKUGGA, MALFARG, TEXT,
                   TYPSNITT, YTA, avvikelse, berakna_poang, figur_poang, i_figur, rita_civil, rita_figur,
                   rita_ringtavla, rita_traff)
from ovningar import INAKTIV, Fas, Ovning, summa

FORDROJNING = FORDROJNING_MS / 1000
SKENA = "#4a5866"       # skenor och stolpar
PELARE_FARG = "#34434f"
PELARE_KANT = "#1f2a34"
VATTEN = "#1d4668"
VINGE = "#3a4a59"


def rita_poangtext(c, x, y, p, storlek):
    """Skriver t.ex. "+3" eller "−10" vid en träff."""
    c.create_text(x, y, text=f"{p:+d}".replace("-", "−"),
                  fill=SENASTE_TRAFF if p > 0 else TEXT, font=(TYPSNITT, -int(storlek), "bold"))


# ----------------------------------------------------------------------
# Löpande tavla: en ringtavla springer över skärmen
# ----------------------------------------------------------------------
class LopandeTavla(Ovning):
    namn = "Löpande tavla"
    poangregler = "Ringarna ger 1–10. Ett skott per passage – fler ger 0. Max 100."
    beskrivning = ("En ringtavla springer över skärmen tio gånger, växelvis från vänster och "
                   "höger. Ett skott per passage. De fem första är långsamma, de fem sista snabba.")
    PASSAGER = [(4.0, "långsam")] * 5 + [(2.5, "snabb")] * 5   # (sekunder över skärmen, namn)
    PAUS_S = 3
    mater_reaktion = False
    rorlig = True

    def bygg_faser(self):
        faser = []
        for i, (sek, fart) in enumerate(self.PASSAGER):
            text = f"Passage {i + 1} av {len(self.PASSAGER)} · {fart}"
            if i:
                faser.append(Fas("paus", self.PAUS_S, text))
            faser.append(Fas("skjut", sek, text, max_skott=1, riktning=1 if i % 2 == 0 else -1,
                             fart=fart, traff=None))
        return faser

    def position(self, fas, t, bredd, hojd):
        """Tavlans mittpunkt och radie vid tiden t."""
        r = 0.13 * min(bredd, hojd) * malstorlek()
        andel = min(1.0, max(0.0, (t - fas.start) / fas.tid))
        x = -r + (bredd + 2 * r) * andel
        if fas.data["riktning"] < 0:
            x = bredd - x
        return x, hojd * 0.58, r

    def rita_markering(self, c, x, y, r, senaste):
        rita_traff(c, x, y, r, senaste)

    def rita_mal(self, c, bredd, hojd, traffar):
        prick = max(3, min(bredd, hojd) / 90 * max(0.5, malstorlek()))
        f = self.fas
        if f is not None and f.typ == "skjut":
            x, y, r = self.position(f, self.nu, bredd, hojd)
            c.create_line(0, y + r * 1.15, bredd, y + r * 1.15, fill=SKENA, width=3)
            rita_ringtavla(c, x, y, r)
            if f.data["traff"]:   # träffen följer med tavlan
                dx, dy, _ = f.data["traff"]
                self.rita_markering(c, x + dx * r, y + dy * r, prick, True)
            return
        # Paus eller klar: visa träffarna på en stillastående tavla
        if self.lage == "klar":
            visa = [fas for fas in self.faser if fas.typ == "skjut"]
        elif self.forra:
            visa = [self.forra[0]]
        else:
            return
        cx, cy, R = bredd / 2, hojd * 0.58, 0.3 * min(bredd, hojd) * max(0.6, malstorlek())
        rita_ringtavla(c, cx, cy, R, fyllning=MALFARG if self.lage == "klar" else INAKTIV)
        med_traff = [fas for fas in visa if fas.data["traff"]]
        for n, fas in enumerate(med_traff):
            dx, dy, _ = fas.data["traff"]
            self.rita_markering(c, cx + dx * R, cy + dy * R, prick, n == len(med_traff) - 1)

    def synliga_traffar(self, traffar):
        return []   # träffarna ritas på tavlan i rita_mal i stället

    def sikte(self, x, y, bredd, hojd, tid=None):
        return avvikelse(x, y, *self.position(self.aktuell, tid - FORDROJNING, bredd, hojd))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        x0, y0, r = self.position(fas, tid - FORDROJNING, bredd, hojd)
        p = berakna_poang(x, y, x0, y0, r)
        if p:
            fas.data["traff"] = ((x - x0) / r, (y - y0) / r, p)
        return p

    def sammanfattning(self, traffar):
        delsumma = {"långsam": 0, "snabb": 0}
        for (*_, p), fas in zip(traffar, self.skott_faser):
            delsumma[fas.data["fart"]] += p
        return (f"{summa(traffar)} av {10 * len(self.PASSAGER)} poäng   "
                f"(långsamt {delsumma['långsam']} · snabbt {delsumma['snabb']})")


# ----------------------------------------------------------------------
# Tivoli: ankor på tre rader
# ----------------------------------------------------------------------
def rita_anka(c, x, y, s, riktning, fyllning=MALFARG):
    """En anka med mittpunkt (x, y), längd s, som tittar åt `riktning` (1 = höger)."""
    d = riktning

    def p(dx, dy):
        return x + d * dx * s, y + dy * s

    c.create_line(x, y + 0.25 * s, x, y + 0.55 * s, fill=SKENA, width=max(2, int(s / 25)))
    c.create_oval(x - 0.5 * s, y - 0.28 * s, x + 0.5 * s, y + 0.28 * s, fill=fyllning, outline="")
    c.create_polygon(*p(-0.42, -0.05), *p(-0.64, -0.3), *p(-0.36, -0.2), fill=fyllning)   # stjärt
    c.create_polygon(*p(0.12, -0.18), *p(0.42, -0.24), *p(0.42, -0.45), *p(0.2, -0.42),
                     fill=fyllning)                                                        # hals
    vx, vy = p(-0.08, -0.02)
    c.create_arc(vx - 0.24 * s, vy - 0.17 * s, vx + 0.24 * s, vy + 0.17 * s, start=180, extent=180,
                 style="arc", outline=VINGE, width=max(1, int(s / 25)))                    # vinge
    hx, hy = p(0.32, -0.42)
    hr = 0.17 * s
    c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=fyllning, outline="")          # huvud
    c.create_polygon(*p(0.44, -0.47), *p(0.68, -0.4), *p(0.44, -0.35), fill=fyllning)     # näbb
    ox, oy = p(0.36, -0.46)
    o = max(1.5, 0.03 * s)
    c.create_oval(ox - o, oy - o, ox + o, oy + o, fill=BAKGRUND, outline="")              # öga


def i_anka(px, py, x, y, s, riktning):
    """True om (px, py) träffar ankan (kropp, hals eller huvud)."""
    if ((px - x) / (0.5 * s)) ** 2 + ((py - y) / (0.28 * s)) ** 2 <= 1:
        return True
    hx, hy = x + riktning * 0.32 * s, y - 0.42 * s
    if math.hypot(px - hx, py - hy) <= 0.19 * s:
        return True
    return math.hypot(px - (x + riktning * 0.28 * s), py - (y - 0.3 * s)) <= 0.14 * s   # hals


class Tivoli(Ovning):
    namn = "Tivoli"
    poangregler = "Stor anka 1, mellanstor 2, liten och snabb 3. Bom 0. Inget tak – så många du hinner."
    beskrivning = ("Ankor åker förbi på tre rader. Skjut så många du hinner på 40 sekunder! "
                   "Stora ankor ger 1 poäng, mellanstora 2 och de små snabba 3. "
                   "En träffad anka kommer tillbaka nästa varv.")
    SPELTID_S = 40
    # (höjd, ankans längd, sekunder för ett varv, riktning, poäng, antal ankor) – höjd och
    # längd som andel av skärmens höjd
    RADER = [(0.42, 0.11, 8.0, 1, 1, 5),
             (0.64, 0.085, 5.5, -1, 2, 4),
             (0.85, 0.06, 3.5, 1, 3, 2)]
    traffar_syns_s = 0.8
    mater_reaktion = False
    rorlig = True

    def bygg_faser(self):
        return [Fas("skjut", self.SPELTID_S, "Skjut så många ankor du hinner", signal=True,
                    visa_tid=True, nere=set())]

    def ankor(self, fas, t, bredd, hojd):
        """Ankorna som syns vid tiden t: (id, x, y, längd, riktning, poäng)."""
        lista = []
        tid = max(0.0, t - fas.start)
        for rad, (yf, sf, sek, riktning, poang, antal) in enumerate(self.RADER):
            s = sf * hojd * malstorlek()
            marginal = s                      # ankan byter varv osynlig utanför skärmen
            banlangd = bredd + 2 * marginal
            for k in range(antal):
                stracka = k * banlangd / antal + banlangd / sek * tid
                varv = int(stracka // banlangd)
                x = stracka % banlangd - marginal
                if riktning < 0:
                    x = bredd - x
                if (rad, k, varv) not in fas.data["nere"]:
                    lista.append(((rad, k, varv), x, yf * hojd, s, riktning, poang))
        return lista

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        if f is None or f.typ != "skjut":
            return
        for yf, sf, *_ in self.RADER:   # skenorna under raderna
            y = (yf + 0.55 * sf * malstorlek()) * hojd
            vagor = [0, y + hojd * 0.045, 0, y]
            for k in range(1, 32):
                vagor += [bredd * k / 32, y + (hojd * 0.014 if k % 2 else 0)]
            c.create_polygon(vagor + [bredd, y, bredd, y + hojd * 0.045], fill=VATTEN, outline="")
        for _, x, y, s, riktning, _ in self.ankor(f, self.nu, bredd, hojd):
            rita_anka(c, x, y, s, riktning)
        for i in self.synliga_traffar(traffar):
            u, v, p = traffar[i]
            if p:
                rita_poangtext(c, u * bredd, v * hojd - hojd * 0.05, p, hojd / 20)

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        for id_, ax, ay, s, riktning, poang in self.ankor(fas, tid - FORDROJNING, bredd, hojd):
            if i_anka(x, y, ax, ay, s, riktning):
                fas.data["nere"].add(id_)
                return poang
        return 0

    def sammanfattning(self, traffar):
        traffade = sum(1 for *_, p in traffar if p > 0)
        return f"{summa(traffar)} poäng · {traffade} träffar på {len(traffar)} skott"


# ----------------------------------------------------------------------
# Gatan: brottslingar och civila går förbi bakom pelare
# ----------------------------------------------------------------------
class Gatan(Ovning):
    namn = "Gatan"
    poangregler = "Brottslingen: zon 5, 3 eller 1. Civil −10. Skott i en pelare fastnar och ger 0."
    beskrivning = ("Personer går förbi bakom två pelare. Grå med pistol = brottsling: skjut! "
                   "Blå = civil: skjut inte (−10). Brottslingen ger 5/3/1 beroende på var du "
                   "träffar. Skott i pelarna fastnar.")
    ANTAL = 8
    PAUS_S = (1.0, 2.0)
    PELARE = [0.36, 0.64]   # pelarnas mitt, som andel av skärmens bredd
    mater_reaktion = False
    rorlig = True
    traffar_syns_s = 1.0

    def bygg_faser(self):
        faser = []
        for i in range(self.ANTAL):
            if i == 0:
                typer = ["brottsling"]
            elif random.random() < 0.4:
                typer = [random.choice(["brottsling", "brottsling", "civil"])]
            else:
                typer = random.choice([["brottsling", "civil"], ["civil", "brottsling"],
                                       ["brottsling", "brottsling"]])
            riktning = random.choice((-1, 1))
            gangare = []
            for j, typ in enumerate(typer):
                gangare.append({
                    "typ": typ,
                    "riktning": riktning if j == 0 else random.choice((-1, 1)),
                    "sek": max(2.8, random.uniform(3.8, 5.0) - 0.12 * i),   # fortare mot slutet
                    "fordrojning": 0.0 if j == 0 else random.uniform(0.4, 1.4),
                    "traffad": False,
                })
            langd = max(g["fordrojning"] + g["sek"] for g in gangare)
            text = f"Passage {i + 1} av {self.ANTAL}"
            faser.append(Fas("paus", random.uniform(*self.PAUS_S), text))
            faser.append(Fas("skjut", langd, text, gangare=gangare))
        return faser

    def skala(self, bredd, hojd):
        return 0.42 * min(hojd, bredd / 1.4) * malstorlek()

    def position(self, g, fas, t, bredd, hojd):
        """Personens mittpunkt vid tiden t, eller None om den inte syns."""
        sk = self.skala(bredd, hojd)
        andel = (t - fas.start - g["fordrojning"]) / g["sek"]
        if not 0 <= andel <= 1:
            return None
        marginal = 0.3 * sk
        x = -marginal + (bredd + 2 * marginal) * andel
        if g["riktning"] < 0:
            x = bredd - x
        gung = abs(math.sin(andel * math.pi * 6)) * 0.012 * hojd   # gångrörelse
        return x, hojd * 0.62 - gung

    def pelare(self, bredd, hojd):
        """Pelarna som rektanglar. De är lite bredare och högre än en person."""
        sk = self.skala(bredd, hojd)
        y0, y1 = hojd * 0.62 - 0.48 * sk, hojd * 0.62 + 0.5 * sk
        return [(bredd * m - 0.3 * sk, y0, bredd * m + 0.3 * sk, y1) for m in self.PELARE]

    # Husen i bakgrunden: (vänsterkant, högerkant, tak) som andel av skärmens bredd och höjd
    HUS = [(0.0, 0.13, 0.40), (0.13, 0.27, 0.30), (0.27, 0.42, 0.44), (0.42, 0.57, 0.34),
           (0.57, 0.73, 0.42), (0.73, 0.88, 0.29), (0.88, 1.0, 0.38)]

    def rita_gata(self, c, bredd, hojd):
        mark = hojd * 0.62 + 0.42 * self.skala(bredd, hojd)
        for x0, x1, tak in self.HUS:
            c.create_rectangle(x0 * bredd, tak * hojd, x1 * bredd, mark, fill=YTA, outline=BAKGRUND,
                               width=2)
            for rad in range(3):
                for kol in range(3):
                    fx = (x0 + (x1 - x0) * (0.18 + 0.25 * kol)) * bredd
                    fy = (tak + 0.04 + 0.085 * rad) * hojd
                    c.create_rectangle(fx, fy, fx + 0.14 * (x1 - x0) * bredd, fy + 0.045 * hojd,
                                       fill=BAKGRUND, outline="")
        c.create_rectangle(0, mark, bredd, mark + hojd * 0.05, fill=SKUGGA, outline="")

    def rita_pelare(self, c, x0, y0, x1, y1):
        c.create_rectangle(x0, y0, x1, y1, fill=PELARE_FARG, outline=PELARE_KANT, width=2)
        rader = 8   # tegelmönster
        h = (y1 - y0) / rader
        for rad in range(rader):
            y = y0 + rad * h
            c.create_line(x0, y, x1, y, fill=PELARE_KANT)
            for andel in ((0.33, 0.67) if rad % 2 else (0.17, 0.5, 0.83)):
                x = x0 + andel * (x1 - x0)
                c.create_line(x, y, x, y + h, fill=PELARE_KANT)

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        self.rita_gata(c, bredd, hojd)
        if f is not None and f.typ == "skjut":
            sk = self.skala(bredd, hojd)
            for g in f.data["gangare"]:
                pos = self.position(g, f, self.nu, bredd, hojd)
                if pos is None or g["traffad"]:
                    continue
                x, y = pos
                if g["typ"] == "civil":
                    rita_civil(c, x, y, sk)
                else:
                    rita_figur(c, x, y, sk)
                    d = g["riktning"]   # pistolen pekar framåt
                    x0, x1 = x + d * 0.2 * sk, x + d * 0.38 * sk
                    c.create_rectangle(min(x0, x1), y - 0.04 * sk, max(x0, x1), y - 0.01 * sk,
                                       fill=MALFARG, outline="")
        for x0, y0, x1, y1 in self.pelare(bredd, hojd):
            self.rita_pelare(c, x0, y0, x1, y1)
        for i in self.synliga_traffar(traffar):
            u, v, p = traffar[i]
            if p:
                rita_poangtext(c, u * bredd, v * hojd - hojd * 0.05, p, hojd / 20)

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        for x0, y0, x1, y1 in self.pelare(bredd, hojd):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return 0   # skottet fastnade i pelaren
        t = tid - FORDROJNING
        sk = self.skala(bredd, hojd)
        for g in reversed(fas.data["gangare"]):   # den som ritas sist står längst fram
            pos = self.position(g, fas, t, bredd, hojd)
            if pos is None or g["traffad"]:
                continue
            if g["typ"] == "civil":
                if i_figur(x, y, *pos, sk):
                    g["traffad"] = True
                    p = GISSLAN_STRAFF
                    break
            else:
                p = figur_poang(x, y, *pos, sk)
                if p:
                    g["traffad"] = True
                    break
        else:
            return 0   # bom
        if all(g["traffad"] for g in fas.data["gangare"]):
            fas.klar = True
        return p

    def sammanfattning(self, traffar):
        alla = [g for f in self.faser if f.typ == "skjut" for g in f.data["gangare"]]
        brott = [g for g in alla if g["typ"] == "brottsling"]
        civila = sum(g["traffad"] for g in alla if g["typ"] == "civil")
        return (f"{sum(g['traffad'] for g in brott)} av {len(brott)} brottslingar träffade\n"
                f"Civila träffade: {civila}")


RORLIGA_MAL = [LopandeTavla(), Tivoli(), Gatan()]
