"""
Övningar med moment och tidsgränser, och ett reaktionsspel.

Alla börjar med en START-tavla: skjut på den (eller klicka med musen) så sätter
övningen igång. När den är klar visas resultatet och en liten START-tavla nere
till höger för en ny omgång. R avbryter och går tillbaka till START.

En övning byggs av faser som körs i tur och ordning:
    nedrakning  3–2–1 innan första momentet
    paus        mellan moment, med text om vad som kommer
    skjut       målen är aktiva och skott räknas
Skott under paus och nedräkning räknas inte alls.

Vill du ändra en övning räcker det oftast att ändra konstanterna överst i
klassen (antal skott, sekunder, antal tavlor …).

Samma färgregel som i malen.py: rita aldrig rött, orange, gult, brunt eller lila,
och inga stora ljusa ytor.
"""

import math
import random

from malen import Fallplatar as Platgeometri
from malen import (GISSLAN_STRAFF, KNAPP_TEXT, malstorlek, SENASTE_TRAFF, START_FARG, TAVLA_LINJE,
                   MALFARG, TEXT, TEXT_SVAG, TYPSNITT, YTA,
                   avvikelse, berakna_poang, figur_avvikelse, figur_poang, gisslanscen_poang, i_figur, rita_civil, rita_figur,
                   rita_gisslanscen, rita_ringtavla, rita_ruta)

NEDRAKNING_S = 3
EFTERSLAPP_S = 0.15     # skott strax efter att målet försvann räknas ändå, eftersom
                        # projektorn och kameran ligger någon tiondel efter
INAKTIV = "#3a4855"     # mål som visas men inte är aktiva (under paus)


def tid_text(sekunder, decimaler=1):
    return f"{sekunder:.{decimaler}f}".replace(".", ",")


def summa(traffar):
    return sum(p for *_, p in traffar)


class Fas:
    """En del av en övning: nedräkning, paus eller skjutmoment."""

    def __init__(self, typ, tid, text="", max_skott=None, signal=False, visa_tid=False, **data):
        self.typ = typ               # "nedrakning", "paus" eller "skjut"
        self.tid = tid               # längd i sekunder
        self.text = text             # visas överst under fasen
        self.max_skott = max_skott   # skott utöver så här många ger 0 poäng
        self.signal = signal         # pip när fasen börjar
        self.visa_tid = visa_tid     # visa nedräknande tid
        self.data = data             # övningens egna uppgifter (målets plats m.m.)
        self.start = 0.0             # när fasen började
        self.skott = 0               # antal skott i fasen
        self.klar = False            # True = avsluta fasen direkt


class Ovning:
    """Gemensam grund för alla övningar. Varje övning fyller i metoderna längst ner."""

    namn = "Övning"
    beskrivning = ""
    poangregler = ""
    ljud = None               # ljudet för det senaste skottet, None = vanligt skott
    klar_text = "START"       # texten på knappen när övningen är klar (ändras i VS)
    har_nedrakning = True     # 3–2–1 före första fasen
    avsluta_vid_max = False   # True = momentet slutar så fort alla skott är skjutna
    traffar_syns_s = None     # None = träffarna syns; annars bara så här många sekunder
    mater_reaktion = True     # False = tiden till första skottet säger inget om reaktionen
    rorlig = False            # True = målen rör sig: rita om varje gång under skjutfaserna

    def __init__(self):
        self.nollstall()

    def nollstall(self):
        self.lage = "start"       # "start", "igang" eller "klar"
        self.faser = []
        self.fas_nr = 0
        self.forra = None         # (fas, start, slut) för senaste skjutfasen
        self.skott_faser = []     # vilken fas varje registrerat skott hörde till
        self.skott_tider = []
        self.nu = 0.0
        self.visad_text = None
        self.dolj_vid = None
        self.aktuell = None       # fasen som nästa poang()-anrop gäller
        self.overtaligt = False
        self.bildbyte = True      # målbilden ändrades mycket: detektorn vilar en stund
        self.pip = False          # spela en signal

    # ------------------------------------------------------------------
    # Tidsstyrning
    # ------------------------------------------------------------------
    @property
    def fas(self):
        if self.lage == "igang" and self.fas_nr < len(self.faser):
            return self.faser[self.fas_nr]
        return None

    def starta(self, nu):
        self.nollstall()
        faser = self.bygg_faser()
        if self.har_nedrakning:
            text = next((f.text for f in faser if f.text), "")
            faser.insert(0, Fas("nedrakning", NEDRAKNING_S, text))
        self.faser = faser
        self.lage = "igang"
        self.nu = nu
        self.byt_fas(0, nu)

    def byt_fas(self, nr, nu):
        gammal = self.fas
        if gammal is not None and gammal.typ == "skjut":
            self.forra = (gammal, gammal.start, nu)
        self.fas_nr = nr
        self.bildbyte = True
        self.visad_text = None
        if nr >= len(self.faser):
            self.lage = "klar"
            self.pip = True
            return
        self.faser[nr].start = nu
        if self.faser[nr].signal:
            self.pip = True

    def kvar(self):
        f = self.fas
        return max(0.0, f.tid - (self.nu - f.start)) if f else 0.0

    def tidtext(self):
        """Texten för den nedräknande tiden, eller None om ingen tid visas."""
        f = self.fas
        if f is None:
            return None
        if f.typ == "skjut" and f.visa_tid:
            return tid_text(self.kvar())
        if f.typ == "nedrakning" or (f.typ == "paus" and f.visa_tid):
            return str(math.ceil(self.kvar()))
        return None

    def tick(self, nu):
        """Anropas ca 25 gånger per sekund. Returnerar True om målet ska ritas om."""
        self.nu = nu
        rita_om = False
        if self.dolj_vid is not None and nu >= self.dolj_vid:
            self.dolj_vid = None   # en träffmarkering ska försvinna
            rita_om = True
        f = self.fas
        if f is None:
            return rita_om
        if f.klar or nu - f.start >= f.tid:
            self.byt_fas(self.fas_nr + 1, nu)
            return True
        text = self.tidtext()
        if text != self.visad_text:
            self.visad_text = text
            return True
        if self.rorlig and f.typ == "skjut":
            return True
        return rita_om

    def senaste_skjutfas(self):
        f = self.fas
        if f is not None and f.typ == "skjut":
            return f
        return self.forra[0] if self.forra else None

    # ------------------------------------------------------------------
    # Skott
    # ------------------------------------------------------------------
    def start_knapp(self, bredd, hojd):
        """Mittpunkt och radie för START-tavlan."""
        if self.lage == "klar":
            r = hojd * 0.08
            return bredd - r - hojd * 0.04, hojd - r - hojd * 0.04, r
        return bredd / 2, hojd * 0.7, hojd * 0.11

    def fore_skott(self, x, y, bredd, hojd, tid):
        """Anropas före poang(). Svarar "starta", "ignorera" eller None (räkna skottet)."""
        if self.lage in ("start", "klar"):
            cx, cy, r = self.start_knapp(bredd, hojd)
            return "starta" if math.hypot(x - cx, y - cy) <= r else "ignorera"
        f = self.fas
        if f.typ == "skjut" and tid >= f.start:
            fas = f
        elif self.forra and self.forra[1] <= tid <= self.forra[2] + EFTERSLAPP_S:
            fas = self.forra[0]   # skottet kom precis när målet försvann
        else:
            return "ignorera"
        fas.skott += 1
        self.aktuell = fas
        self.overtaligt = fas.max_skott is not None and fas.skott > fas.max_skott
        return None

    def poang(self, x, y, bredd, hojd, traffar, tid=None):
        fas = self.aktuell
        tid = self.nu if tid is None else tid
        p = 0 if self.overtaligt else self.poang_i_fas(fas, x, y, bredd, hojd, tid)
        self.skott_faser.append(fas)
        self.skott_tider.append(tid)
        if self.traffar_syns_s:
            self.dolj_vid = tid + self.traffar_syns_s
        if self.avsluta_vid_max and fas.max_skott and fas.skott >= fas.max_skott:
            fas.klar = True
        return p

    def synliga_traffar(self, traffar):
        """Index för de träffar som ska ritas ut."""
        if self.traffar_syns_s is None:
            return range(len(traffar))
        return [i for i, t in enumerate(self.skott_tider) if self.nu - t <= self.traffar_syns_s]

    def info(self, traffar, tider, bredd, hojd):
        return None   # övningarna skriver sin text själva, överst

    # ------------------------------------------------------------------
    # Ritning
    # ------------------------------------------------------------------
    def rita(self, c, bredd, hojd, traffar):
        if self.lage == "start":
            self.rita_start(c, bredd, hojd)
            return
        f = self.fas
        if f is None or f.typ != "nedrakning":
            self.rita_mal(c, bredd, hojd, traffar)
        self.rita_rubrik(c, bredd, hojd, traffar)
        if self.lage == "klar":
            self.rita_startknapp(c, bredd, hojd)

    def rita_startknapp(self, c, bredd, hojd):
        cx, cy, r = self.start_knapp(bredd, hojd)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=START_FARG, outline="")
        k = r * 0.88
        c.create_oval(cx - k, cy - k, cx + k, cy + k, fill="", outline=KNAPP_TEXT,
                      width=max(1, int(r / 30)))
        text = self.klar_text if self.lage == "klar" else "START"
        c.create_text(cx, cy, text=text, fill=KNAPP_TEXT,
                      font=(TYPSNITT, -int(r * min(0.4, 2.1 / len(text))), "bold"))

    def rita_start(self, c, bredd, hojd):
        mitt = bredd / 2
        c.create_text(mitt, hojd * 0.14, text=self.namn, fill=TEXT,
                      font=(TYPSNITT, -int(hojd / 11), "bold"))
        beskrivning = c.create_text(mitt, hojd * 0.23, anchor="n", text=self.beskrivning,
                                    fill=TEXT_SVAG, justify="center", width=bredd * 0.6,
                                    font=(TYPSNITT, -int(hojd / 30)))
        if self.poangregler:
            nederkant = c.bbox(beskrivning)[3]
            c.create_text(mitt, nederkant + hojd * 0.025, anchor="n", fill=TEXT,
                          text="Poäng: " + self.poangregler, justify="center", width=bredd * 0.6,
                          font=(TYPSNITT, -int(hojd / 32)))
        self.rita_startknapp(c, bredd, hojd)
        _, cy, r = self.start_knapp(bredd, hojd)
        c.create_text(mitt, cy + r + hojd * 0.025, anchor="n", fill=TEXT_SVAG,
                      text="Skjut på START för att börja", font=(TYPSNITT, -int(hojd / 32)))

    def rita_rubrik(self, c, bredd, hojd, traffar):
        mitt = bredd / 2
        liten = (TYPSNITT, -int(hojd / 24))
        stor = (TYPSNITT, -int(hojd / 12), "bold")
        y1, y2 = hojd * 0.03, hojd * 0.08
        if self.lage == "klar":
            c.create_text(mitt, y1, anchor="n", text="Klart!", fill=TEXT_SVAG, font=liten)
            c.create_text(mitt, y2, anchor="n", text=self.sammanfattning(traffar), fill=TEXT,
                          justify="center", font=(TYPSNITT, -int(hojd / 20), "bold"))
            return
        f = self.fas
        if f.text:
            c.create_text(mitt, y1, anchor="n", text=f.text, fill=TEXT_SVAG, font=liten)
        kvar = self.kvar()
        if f.typ == "nedrakning":
            siffra = max(1, math.ceil(kvar))
            cy, r = hojd * 0.55, hojd * 0.24
            bred = max(4, int(hojd * 0.022))
            c.create_oval(mitt - r, cy - r, mitt + r, cy + r, outline=YTA, width=bred)
            c.create_arc(mitt - r, cy - r, mitt + r, cy + r, start=90, style="arc", width=bred,
                         extent=-359.9 * siffra / NEDRAKNING_S, outline=START_FARG)
            c.create_text(mitt, cy, text=str(siffra), fill=TEXT,
                          font=(TYPSNITT, -int(hojd / 4), "bold"))
        elif f.typ == "paus" and f.visa_tid:
            c.create_text(mitt, y2, anchor="n", text=f"börjar om {math.ceil(kvar)} s",
                          fill=TEXT, font=stor)
        elif f.typ == "skjut" and f.visa_tid:
            c.create_text(mitt, y2, anchor="n", text=f"{tid_text(kvar)} s", fill=TEXT, font=stor)
            # Tidsstapel längst upp: krymper mot mitten
            b, h = hojd * 0.35, max(4, hojd * 0.012)
            rita_ruta(c, mitt - b, h, mitt + b, 2 * h, h / 2, fill=YTA, outline="")
            b *= kvar / f.tid
            if b > h:
                rita_ruta(c, mitt - b, h, mitt + b, 2 * h, h / 2, fill=START_FARG, outline="")

    # ------------------------------------------------------------------
    # Fylls i av varje övning
    # ------------------------------------------------------------------
    def bygg_faser(self):
        raise NotImplementedError

    def rita_mal(self, c, bredd, hojd, traffar):
        pass

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        return 0

    def sammanfattning(self, traffar):
        return f"{summa(traffar)} poäng"

    # Till topplistan
    hogst_vinner = True       # False = lägst värde är bäst (t.ex. en tid)

    def resultat(self, traffar):
        """Värdet som hamnar på topplistan, eller None om omgången inte ska sparas."""
        return max(0, summa(traffar)) or None

    def resultat_text(self, varde):
        return f"{varde:.0f} p"

    def vs_resultat(self, traffar):
        """Till VS: (nyckel, text). Högst nyckel vinner."""
        p = summa(traffar)
        return (p,), f"{p} p".replace("-", "−")

    # Till lagtävlingen: ett tal per skytt som läggs ihop för laget
    def lag_varde(self, traffar):
        return summa(traffar)

    def lag_text(self, varde):
        return f"{varde:.0f} p".replace("-", "−")


# ----------------------------------------------------------------------
# Fallplåtar: fäll fem plåtar på tid
# ----------------------------------------------------------------------
class Fallplatar(Ovning):
    namn = "Fallplåtar"
    poangregler = ("Varje plåt som faller ger 1 poäng (max 5). Tiden går från pipet tills sista "
                   "plåten faller – ju snabbare, desto bättre.")
    beskrivning = ("Fem plåtar på rad. Efter nedräkningen piper det och klockan startar. Fäll alla "
                   "plåtar så snabbt du kan – klockan stannar när den sista faller.")
    MAX_S = 60   # klockan stannar här om inte alla plåtar har fallit

    def __init__(self):
        self.plat = Platgeometri()   # plåtarnas placering och utseende finns i malen.py
        self.basta = None            # bästa tiden sedan programmet startade
        super().__init__()

    def bygg_faser(self):
        return [Fas("skjut", self.MAX_S, "Fäll alla plåtar!", signal=True, nere=set(),
                    sluttid=None)]

    def tidtext(self):
        f = self.fas
        if f is not None and f.typ == "skjut":
            return tid_text(self.nu - f.start, 2)   # klockan räknar uppåt
        return super().tidtext()

    def rita(self, c, bredd, hojd, traffar):
        if self.lage == "start":
            self.rita_start(c, bredd, hojd)
            return
        self.plat.rita(c, bredd, hojd, traffar)   # plåtarna syns även under nedräkningen
        if self.lage == "klar":
            self.rita_rubrik(c, bredd, hojd, traffar)
            self.rita_startknapp(c, bredd, hojd)
            return
        f = self.fas
        mitt = bredd / 2
        c.create_text(mitt, hojd * 0.03, anchor="n", text=f.text, fill=TEXT_SVAG,
                      font=(TYPSNITT, -int(hojd / 24)))
        if f.typ == "nedrakning":
            text = str(max(1, math.ceil(self.kvar())))
        else:
            text = f"{tid_text(self.nu - f.start, 2)} s"
        c.create_text(mitt, hojd * 0.08, anchor="n", text=text, fill=TEXT,
                      font=(TYPSNITT, -int(hojd / 9), "bold"))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        i = self.plat.vilken(x, y, bredd, hojd)
        if i is None or i in fas.data["nere"]:
            return 0   # bom, eller plåten låg redan nere
        fas.data["nere"].add(i)
        self.ljud = "stal"
        if len(fas.data["nere"]) == self.plat.ANTAL:
            fas.data["sluttid"] = max(0.0, tid - fas.start)
            fas.klar = True
            if self.basta is None or fas.data["sluttid"] < self.basta:
                self.basta = fas.data["sluttid"]
        return 1

    def sammanfattning(self, traffar):
        fas = next(f for f in self.faser if f.typ == "skjut")
        sluttid = fas.data["sluttid"]
        if sluttid is None:
            return f"{len(fas.data['nere'])} av {self.plat.ANTAL} plåtar på {self.MAX_S} s"
        text = f"Alla nere på {tid_text(sluttid, 2)} s   ·   {len(traffar)} skott"
        if self.basta is not None:
            text += f"\nBästa idag: {tid_text(self.basta, 2)} s"
        return text

    hogst_vinner = False      # snabbaste tiden vinner

    def resultat(self, traffar):
        return next(f for f in self.faser if f.typ == "skjut").data["sluttid"]

    def resultat_text(self, varde):
        return f"{tid_text(varde, 2)} s"

    def vs_resultat(self, traffar):
        """Flest plåtar vinner, och har båda fällt alla vinner kortast tid."""
        fas = next(f for f in self.faser if f.typ == "skjut")
        nere, sluttid = len(fas.data["nere"]), fas.data["sluttid"]
        if sluttid is None:
            return (nere, 0.0), f"{nere} av {self.plat.ANTAL} plåtar"
        return (nere, -sluttid), self.resultat_text(sluttid)

    def lag_varde(self, traffar):
        tid = self.resultat(traffar)
        return self.MAX_S if tid is None else tid   # full tid om inte alla plåtar föll

    def lag_text(self, varde):
        return self.resultat_text(varde)


# ----------------------------------------------------------------------
# Duell: tavlan vänds fram och bort
# ----------------------------------------------------------------------
class Duell(Ovning):
    namn = "Duell"
    poangregler = "Ringarna ger 1–10. Ett skott per vändning – fler skott ger 0. Max 50."
    beskrivning = ("Tavlan vänds fram i 3 sekunder och bort i 7 sekunder, fem gånger. "
                   "Ett skott varje gång tavlan visas – fler skott ger 0.")
    VISAS_S, BORTA_S, ANTAL = 3, 7, 5

    def bygg_faser(self):
        faser = []
        for i in range(self.ANTAL):
            text = f"Vändning {i + 1} av {self.ANTAL}"
            if i:
                faser.append(Fas("paus", self.BORTA_S, text))
            faser.append(Fas("skjut", self.VISAS_S, text, max_skott=1))
        return faser

    def tavla(self, bredd, hojd):
        return bredd / 2, hojd * 0.58, 0.36 * min(bredd, hojd) * malstorlek()

    def framvand(self):
        f = self.fas
        return self.lage == "klar" or (f is not None and f.typ == "skjut")

    def rita_mal(self, c, bredd, hojd, traffar):
        cx, cy, r = self.tavla(bredd, hojd)
        if self.framvand():
            rita_ringtavla(c, cx, cy, r)
        else:   # bortvänd: tavlan syns från kanten som en smal list
            b = max(3, hojd * 0.008)
            c.create_rectangle(cx - b, cy - r, cx + b, cy + r, fill=MALFARG, outline="")

    def synliga_traffar(self, traffar):
        return range(len(traffar)) if self.framvand() else []

    def sikte(self, x, y, bredd, hojd, tid=None):
        return avvikelse(x, y, *self.tavla(bredd, hojd))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        return berakna_poang(x, y, *self.tavla(bredd, hojd))

    def sammanfattning(self, traffar):
        return f"{summa(traffar)} av {10 * self.ANTAL} poäng"


# ----------------------------------------------------------------------
# Snabbserier: fem skott på allt kortare tid
# ----------------------------------------------------------------------
class Snabbserier(Ovning):
    namn = "Snabbserier"
    poangregler = "Ringarna ger 1–10. Fem skott per moment – fler ger 0. Max 150."
    beskrivning = ("Tre moment med fem skott vardera: på 20, 10 och 6 sekunder. "
                   "Det piper när ett moment börjar. Fler än fem skott per moment ger 0.")
    MOMENT = [(5, 20), (5, 10), (5, 6)]   # (skott, sekunder)
    PAUS_S = 6
    avsluta_vid_max = True

    def bygg_faser(self):
        faser = []
        for i, (skott, sek) in enumerate(self.MOMENT):
            text = f"Moment {i + 1} av {len(self.MOMENT)} · {skott} skott på {sek} s"
            if i:
                faser.append(Fas("paus", self.PAUS_S, text, visa_tid=True))
            faser.append(Fas("skjut", sek, text, max_skott=skott, signal=True, visa_tid=True,
                             moment=i))
        return faser

    def tavla(self, bredd, hojd):
        return bredd / 2, hojd * 0.58, 0.36 * min(bredd, hojd) * malstorlek()

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        aktiv = self.lage == "klar" or (f is not None and f.typ == "skjut")
        rita_ringtavla(c, *self.tavla(bredd, hojd), fyllning=MALFARG if aktiv else INAKTIV)

    def synliga_traffar(self, traffar):
        if self.lage == "klar":
            return range(len(traffar))
        senaste = self.senaste_skjutfas()   # visa bara det senaste momentets träffar
        return [i for i, fas in enumerate(self.skott_faser) if fas is senaste]

    def sikte(self, x, y, bredd, hojd, tid=None):
        return avvikelse(x, y, *self.tavla(bredd, hojd))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        return berakna_poang(x, y, *self.tavla(bredd, hojd))

    def sammanfattning(self, traffar):
        summor = [0] * len(self.MOMENT)
        for (*_, p), fas in zip(traffar, self.skott_faser):
            summor[fas.data["moment"]] += p
        maxpoang = 10 * sum(skott for skott, _ in self.MOMENT)
        return f"{sum(summor)} av {maxpoang} poäng   ({' + '.join(map(str, summor))})"


# ----------------------------------------------------------------------
# Fältstationer: flera figurer, kort tid
# ----------------------------------------------------------------------
class Faltstationer(Ovning):
    namn = "Fältstationer"
    poangregler = "Figurens zoner ger 5, 3 eller 1. Skott utöver stationens antal ger 0. Resultatet visar också hur många figurer du träffade."
    beskrivning = ("Tre stationer med figurmål. Du ser figurerna i 5 sekunder, sedan piper det "
                   "och du har kort tid på dig. Försök träffa alla figurer.")
    STATIONER = [(2, 4, 8), (3, 6, 10), (4, 6, 10)]   # (figurer, skott, sekunder)
    FORBEREDELSE_S = 5
    har_nedrakning = False
    avsluta_vid_max = True

    def bygg_faser(self):
        faser = []
        for i, (figurer, skott, sek) in enumerate(self.STATIONER):
            text = (f"Station {i + 1} av {len(self.STATIONER)} · {figurer} figurer · "
                    f"{skott} skott på {sek} s")
            faser.append(Fas("paus", self.FORBEREDELSE_S, text, visa_tid=True, station=i))
            faser.append(Fas("skjut", sek, text, max_skott=skott, signal=True, visa_tid=True,
                             station=i, traffade=set()))
        return faser

    def figurer(self, station, bredd, hojd):
        """Mittpunkt och skala för varje figur på stationen."""
        antal = self.STATIONER[station][0]
        skala = min(0.75 * hojd, 0.9 * bredd / (antal * 0.62)) * malstorlek()
        avstand = 0.62 * skala
        return [(bredd / 2 + (i - (antal - 1) / 2) * avstand, hojd * 0.6, skala)
                for i in range(antal)]

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        station = f.data["station"] if f else len(self.STATIONER) - 1
        aktiv = f is None or f.typ == "skjut"
        for cx, cy, skala in self.figurer(station, bredd, hojd):
            rita_figur(c, cx, cy, skala, MALFARG if aktiv else INAKTIV)

    def synliga_traffar(self, traffar):
        f = self.fas
        if f is not None and f.typ != "skjut":
            return []   # under förberedelsen syns nästa stations figurer, utan träffar
        senaste = self.senaste_skjutfas()
        return [i for i, fas in enumerate(self.skott_faser) if fas is senaste]

    def sikte(self, x, y, bredd, hojd, tid=None):
        figurer = self.figurer(self.aktuell.data["station"], bredd, hojd)
        return min((figur_avvikelse(x, y, *f) for f in figurer), key=lambda a: math.hypot(*a))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        bast, vilken = 0, None
        for i, (cx, cy, skala) in enumerate(self.figurer(fas.data["station"], bredd, hojd)):
            p = figur_poang(x, y, cx, cy, skala)
            if p > bast:
                bast, vilken = p, i
        if vilken is not None:
            fas.data["traffade"].add(vilken)
        return bast

    def sammanfattning(self, traffar):
        traffade = sum(len(f.data["traffade"]) for f in self.faser if f.typ == "skjut")
        totalt = sum(figurer for figurer, _, _ in self.STATIONER)
        return f"{summa(traffar)} poäng · {traffade} av {totalt} figurer träffade"


# ----------------------------------------------------------------------
# Gisslansituation: snabbt OCH exakt – träffa brottslingen, inte gisslan
# ----------------------------------------------------------------------
class Gisslansituation(Ovning):
    namn = "Gisslansituation"
    poangregler = "Brottslingen: zon 5, 3 eller 1 plus fartbonus 0–5 (hela bonusen om du träffar direkt, ingen i sista stund). Gisslan eller civil −10. Max 10 per situation."
    beskrivning = ("En brottsling (grå) håller gisslan (blå). Skjut brottslingen så snabbt och "
                   "exakt du kan – huvudet ger mest. Träffar du gisslan blir det −10. Ibland dyker "
                   "en civil (blå) upp ensam: skjut inte!")
    ANTAL = 12
    CIVILA = 3                      # hur många av situationerna som bara är en civil
    FORST_S, SIST_S = 3.0, 1.8      # hur länge scenen syns, första och sista
    PAUS_S = (1.0, 2.0)
    TACKNING = (0.15, 0.22)         # hur mycket av brottslingen gisslan döljer (lägre = svårare)
    FARTBONUS = 5                   # extrapoäng för en träff direkt; minskar med tiden
    traffar_syns_s = 1.2

    def bygg_faser(self):
        civila = set(random.sample(range(1, self.ANTAL), self.CIVILA))   # aldrig den första
        faser = []
        for i in range(self.ANTAL):
            text = f"Situation {i + 1} av {self.ANTAL}"
            visas = self.FORST_S - (self.FORST_S - self.SIST_S) * i / (self.ANTAL - 1)
            faser.append(Fas("paus", random.uniform(*self.PAUS_S), text))
            faser.append(Fas("skjut", visas, text, u=random.uniform(0.3, 0.68),
                             sida=random.choice((-1, 1)), tackning=random.uniform(*self.TACKNING),
                             civil=i in civila, utfall=None))
        return faser

    def scen(self, fas, bredd, hojd):
        """Scenens mittpunkt och skala i pixlar."""
        return fas.data["u"] * bredd, hojd * 0.6, 0.5 * min(hojd, bredd / 1.4) * malstorlek()

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        if f is not None and f.typ == "skjut":
            cx, cy, skala = self.scen(f, bredd, hojd)
            if f.data["civil"]:
                rita_civil(c, cx, cy, 0.95 * skala)
            else:
                rita_gisslanscen(c, cx, cy, skala, f.data["sida"], f.data["tackning"])
        elif f is not None and f.typ == "paus" and self.forra:
            # Hur gick det i förra situationen?
            fas = self.forra[0]
            cx, cy, skala = self.scen(fas, bredd, hojd)
            utfall = fas.data["utfall"]
            if utfall == "gisslan":
                text, farg = "Gisslan träffad!", TEXT
            elif utfall == "civil":
                text, farg = "Civil träffad!", TEXT
            elif utfall is None and fas.data["civil"]:
                text, farg = "Rätt – civil", SENASTE_TRAFF
            elif utfall is None:
                text, farg = "För sent", TEXT_SVAG
            else:
                text = None
            if text:
                c.create_text(cx, cy, text=text, fill=farg,
                              font=(TYPSNITT, -int(hojd / 16), "bold"))
        # Poängen vid nyss gjorda skott
        for i in self.synliga_traffar(traffar):
            u, v, p = traffar[i]
            if p:
                c.create_text(u * bredd, v * hojd - hojd * 0.05, text=f"{p:+d}".replace("-", "−"),
                              fill=SENASTE_TRAFF if p > 0 else TEXT,
                              font=(TYPSNITT, -int(hojd / 20), "bold"))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        if fas.data["utfall"]:
            return 0   # situationen är redan avgjord
        cx, cy, skala = self.scen(fas, bredd, hojd)
        if fas.data["civil"]:
            if i_figur(x, y, cx, cy, 0.95 * skala):
                fas.data["utfall"] = "civil"
                fas.klar = True
                return GISSLAN_STRAFF
            return 0
        p, vad = gisslanscen_poang(x, y, cx, cy, skala, fas.data["sida"], fas.data["tackning"])
        if vad == "gisslan":
            fas.data["utfall"] = "gisslan"
            fas.klar = True
            return p
        if vad == "brottsling":
            reaktion = max(0.0, tid - fas.start)
            fas.data["utfall"] = "neutraliserad"
            fas.klar = True
            return p + round(self.FARTBONUS * max(0.0, 1 - reaktion / fas.tid))
        return 0   # bom

    def sammanfattning(self, traffar):
        skjut = [f for f in self.faser if f.typ == "skjut"]
        brott = [f for f in skjut if not f.data["civil"]]
        neutr = sum(f.data["utfall"] == "neutraliserad" for f in brott)
        gisslan = sum(f.data["utfall"] == "gisslan" for f in brott)
        civila = sum(f.data["utfall"] == "civil" for f in skjut)
        return (f"{neutr} av {len(brott)} brottslingar träffade\n"
                f"Gisslan träffad: {gisslan}   ·   Civila träffade: {civila}")


# ----------------------------------------------------------------------
# Reaktionsspel: tavlor dyker upp en kort stund på olika ställen
# ----------------------------------------------------------------------
class Reaktionsspel(Ovning):
    namn = "Reaktionsspel"
    poangregler = "Träff ger 1–10 efter hur snabbt du är: 10 om du träffar direkt, 1 precis innan tavlan försvinner. Bom 0. Max 200."
    beskrivning = ("20 tavlor dyker upp en i taget, på olika ställen och allt kortare tid. "
                   "Skjut dem innan de försvinner – ju snabbare, desto fler poäng (max 10).")
    ANTAL = 20
    FORST_S, SIST_S = 1.6, 0.9      # hur länge tavlan syns, första och sista
    PAUS_S = (0.5, 1.4)             # slumpad paus mellan tavlorna
    traffar_syns_s = 1.0

    def bygg_faser(self):
        faser = []
        u, v = 0.5, 0.55
        for i in range(self.ANTAL):
            # Ny slumpad plats, en bit ifrån den förra
            for _ in range(50):
                ny_u, ny_v = random.uniform(0.22, 0.78), random.uniform(0.32, 0.86)
                if math.hypot((ny_u - u) * 1.6, ny_v - v) > 0.3:
                    break
            u, v = ny_u, ny_v
            text = f"Tavla {i + 1} av {self.ANTAL}"
            visas = self.FORST_S - (self.FORST_S - self.SIST_S) * i / (self.ANTAL - 1)
            faser.append(Fas("paus", random.uniform(*self.PAUS_S), text))
            faser.append(Fas("skjut", visas, text, u=u, v=v, traffad=False, reaktion=None))
        return faser

    def radie(self, bredd, hojd):
        return 0.075 * min(bredd, hojd) * malstorlek()

    def rita_mal(self, c, bredd, hojd, traffar):
        f = self.fas
        r = self.radie(bredd, hojd)
        if f is not None and f.typ == "skjut":
            x, y = f.data["u"] * bredd, f.data["v"] * hojd
            c.create_oval(x - r, y - r, x + r, y + r, fill=MALFARG, outline="")
            for andel in (0.66, 0.33):
                c.create_oval(x - r * andel, y - r * andel, x + r * andel, y + r * andel,
                              outline=TAVLA_LINJE, width=max(1, int(r / 40)))
        elif f is not None and f.typ == "paus" and self.forra:
            fas = self.forra[0]
            if not fas.data["traffad"]:   # missad tavla: streckad ring där den var
                x, y = fas.data["u"] * bredd, fas.data["v"] * hojd
                c.create_oval(x - r, y - r, x + r, y + r, outline="#5c6b79", width=2,
                              dash=(6, 4))
        # Poängen vid nyss träffade tavlor
        for i in self.synliga_traffar(traffar):
            u, v, p = traffar[i]
            if p > 0:
                c.create_text(u * bredd, v * hojd - r * 0.9, text=f"+{p}", fill=SENASTE_TRAFF,
                              font=(TYPSNITT, -int(r * 0.6), "bold"))

    def sikte(self, x, y, bredd, hojd, tid=None):
        d = self.aktuell.data
        return avvikelse(x, y, d["u"] * bredd, d["v"] * hojd, self.radie(bredd, hojd))

    def poang_i_fas(self, fas, x, y, bredd, hojd, tid):
        if fas.data["traffad"]:
            return 0
        if math.hypot(x - fas.data["u"] * bredd, y - fas.data["v"] * hojd) > self.radie(bredd, hojd):
            return 0
        reaktion = max(0.0, tid - fas.start)
        fas.data["traffad"] = True
        fas.data["reaktion"] = reaktion
        fas.klar = True   # tavlan försvinner direkt och nästa kommer
        return max(1, round(10 * (1 - reaktion / fas.tid)))

    def sammanfattning(self, traffar):
        tider = [f.data["reaktion"] for f in self.faser if f.typ == "skjut" and f.data["traffad"]]
        text = f"{len(tider)} av {self.ANTAL} träffar"
        if tider:
            text += f" · snitt {tid_text(sum(tider) / len(tider), 2)} s"
        return text


OVNINGAR = [Fallplatar(), Duell(), Snabbserier(), Faltstationer(), Gisslansituation(), Reaktionsspel()]
