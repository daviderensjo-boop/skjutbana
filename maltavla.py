"""
Måltavlan: håller reda på träffarna och ritar målet, träffarna och resultatet
på en Tkinter-canvas (det fönster som projektorn visar).

Själva målen (precisionstavla, figurmål, fallplåtar …) finns i malen.py,
övningarna med moment och reaktionsspelet i ovningar.py och de rörliga målen
i rorliga.py och de realistiska spelen i realistiska.py. Menyn där man väljer mål genom att skjuta finns i meny.py.

Träffar sparas i normaliserade målkoordinater (u, v mellan 0 och 1), så
att de hamnar rätt även om fönstret byter storlek eller går till helskärm.
"""

import time

from installningar import LJUDSIGNAL

from malen import (BAKGRUND, FASTA_MAL, malstorlek, SENASTE_TRAFF, TEXT, TEXT_SVAG,  # noqa: F401
                   TYPSNITT, berakna_poang, rita_traff)
import meny
from ovningar import OVNINGAR
from realistiska import REALISTISKA_MAL
from rorliga import RORLIGA_MAL
from topplista import GAST, MAX_NAMN, Topplista
from statistik import Statistik, analysera, reaktionstid, skottider
from tavling import Lagtavling, Turnering
from vs import VsMatch

# Alla mål i den ordning knappen "Byt mål" går igenom dem
ALLA_MAL = FASTA_MAL + OVNINGAR + RORLIGA_MAL + REALISTISKA_MAL

# Numren på de mål som har en topplista (de som har ett slut)
MED_TOPPLISTA = [nr for nr, mal in enumerate(ALLA_MAL) if hasattr(mal, "resultat")]

# Kalibreringen visas alltid som vit ram på svart, så att hörnen syns tydligt i kameran
KALIB_BAKGRUND = "#000000"
KALIB_RAM = "#ffffff"
KALIB_SVAG = "#9aa0a6"


class Maltavla:
    def __init__(self, canvas, lista=None, ljud=None, statistik=None):
        self.canvas = canvas
        self.traffar = []             # lista med (u, v, poäng)
        self.tider = []               # tidpunkt för varje träff (för tidtagning)
        self.mal_nr = 0               # vilket mål i ALLA_MAL som visas
        self.kalibrering_steg = None  # None = visa målet, 0–3 = vilket hörn som ska klickas
        self.lista = lista or Topplista()
        self.statistik = statistik or Statistik()
        self.senaste_omgang = None    # posten i statistiken för omgången som just avslutades
        self.avvikelser = []          # avstånd från målets mitt för varje träff, eller None
        self.stat_nr = MED_TOPPLISTA[0]   # vilket måls statistik som visas
        self.fore_statistik = None    # vyn som statistiken öppnades från
        self.repris = None            # antal skott som reprisen visar, None = ingen repris
        self.repris_nasta = 0.0       # när nästa skott i reprisen ska visas
        self.ljud = ljud              # Ljud, eller None = tyst
        self.vy = None                # None = målet, annars menyn som visas (se visa_vy)
        self.fore_topplista = None    # vyn som topplistan öppnades från
        self.topp_nr = MED_TOPPLISTA[0]   # vilket måls topplista som visas
        self.nytt_namn = ""           # namnet som skjuts in
        self.namn_till = "skytt"      # vyn som bad om ett nytt namn: "skytt" eller "vs_skytt"
        self.vs = None                # pågående VsMatch, Turnering eller Lagtavling, annars None
        self.tavling = None           # klassen som skyttar väljs till: Turnering eller Lagtavling
        self.valda = [[], []]         # valda skyttar (lag 1 och 2, turneringen använder bara den första)
        self.vs_skyttar = []          # skyttar som hittills valts till en ny VS
        self.senaste_post = None      # omgången som just avslutades, om den kom med på listan
        self.bildbyte = False         # en meny öppnades/stängdes: detektorn vilar en stund

    @property
    def mal(self):
        return ALLA_MAL[self.mal_nr]

    def storlek(self):
        return self.canvas.winfo_width(), self.canvas.winfo_height()

    # ------------------------------------------------------------------
    # Träffar och poäng
    # ------------------------------------------------------------------
    def lagg_till_traff(self, u, v, tid=None):
        """Registrerar ett skott i målkoordinater (u, v), avfyrat vid `tid`
        (time.monotonic()). Returnerar poängen, eller None om skottet inte räknades
        (t.ex. under en paus, eller ett skott på START-tavlan)."""
        tid = time.monotonic() if tid is None else tid
        bredd, hojd = self.storlek()
        x, y = u * bredd, v * hojd
        if self.skott_i_meny(x, y, bredd, hojd):
            return None
        fore_skott = getattr(self.mal, "fore_skott", None)   # bara övningarna har den
        if fore_skott:
            svar = fore_skott(x, y, bredd, hojd, tid)
            if svar == "starta" and self.vs and self.mal.lage == "klar":
                self.vs_vidare()
                return None
            if svar == "starta":
                self.nollstall()
                if self.vs:
                    self.lista.satt_skytt(self.vs.namn)   # om någon har bytt skytt emellan
                    self.vs.starta(self.mal, time.monotonic())
                else:
                    self.mal.starta(time.monotonic())
                self.rita()
                return None
            if svar == "ignorera":
                if self.mal.ljud:   # omladdning eller tomt magasin
                    self.spela_ljud()
                    self.rita()
                return None
        poang = self.mal.poang(x, y, bredd, hojd, self.traffar, tid)
        self.traffar.append((u, v, poang))
        self.tider.append(tid)
        sikte = getattr(self.mal, "sikte", None)   # bara mål med en tydlig mitt
        self.avvikelser.append(sikte(x, y, bredd, hojd, tid) if sikte else None)
        self.spela_ljud("skott")
        self.rita()
        return poang

    def spela_ljud(self, annars=None):
        """Spelar ljudet som målet valde för skottet, eller `annars`."""
        namn = getattr(self.mal, "ljud", None) or annars
        if hasattr(self.mal, "ljud"):
            self.mal.ljud = None
        if self.ljud and namn:
            self.ljud.spela(namn)

    @property
    def pagar(self):
        """True medan en övning pågår. Då döljs knapparna, så att ingen råkar träffa dem."""
        return getattr(self.mal, "lage", None) == "igang"

    def topp_knapp_syns(self):
        return self.vy is None and not self.pagar and hasattr(self.mal, "resultat")

    def visa_vy(self, vy):
        """Byter vy: None (målet), "meny", "topplista", "skytt", "namn",
        "vs_skytt", "vs_spel", "vs_resultat", "tavla", "tavling_skytt", "tavling",
        "analys" eller "statistik"."""
        self.vy = vy
        self.bildbyte = True
        self.rita()

    def visa_topplista(self):
        """Visar topplistan för målet som är valt, eller det första som har en lista."""
        self.fore_topplista = self.vy
        self.topp_nr = self.mal_nr if self.mal_nr in MED_TOPPLISTA else MED_TOPPLISTA[0]
        self.visa_vy("topplista")

    def satt_skytt(self, namn):
        self.lista.satt_skytt(namn)
        # Valde man skytt först efteråt? Då får gästens nya resultat rätt namn.
        if self.senaste_post and self.senaste_post["namn"] == GAST:
            self.senaste_post["namn"] = self.lista.skytt
            self.lista.spara()
        if self.senaste_omgang and self.senaste_omgang["skytt"] == GAST:
            self.senaste_omgang["skytt"] = self.lista.skytt
            self.statistik.spara()

    # ------------------------------------------------------------------
    # Träffanalys, repris och statistik (se statistik.py)
    # ------------------------------------------------------------------
    def analys_knapp_syns(self):
        return self.vy is None and not self.pagar and bool(self.traffar)

    def visa_statistik(self):
        self.fore_statistik = self.vy
        self.repris = None
        if self.mal_nr in MED_TOPPLISTA:
            self.stat_nr = self.mal_nr
        self.visa_vy("statistik")

    def val_i_analys(self, val):
        self.repris = None
        if val == meny.TILLBAKA:
            self.visa_vy(None)
        elif val == meny.STATISTIK:
            self.visa_statistik()
        else:
            self.repris = 1
            self.repris_nasta = None   # sätts av nästa tick
            self.visa_vy("analys")

    def val_i_statistik(self, val):
        if val == meny.TILLBAKA:
            self.visa_vy(self.fore_statistik)
            return
        i = MED_TOPPLISTA.index(self.stat_nr) + (1 if val == meny.NASTA else -1)
        self.stat_nr = MED_TOPPLISTA[i % len(MED_TOPPLISTA)]
        self.visa_vy("statistik")

    def driv_repris(self, nu):
        """Visar skotten ett i taget, i samma takt som de sköts (men högst 1,5 s emellan)."""
        def vanta():
            if self.repris == len(self.traffar):
                return 3.0   # låt hela bilden synas innan analysen kommer tillbaka
            paus = self.tider[self.repris] - self.tider[self.repris - 1]
            return min(1.5, max(0.35, paus))

        if self.repris_nasta is None:
            self.repris_nasta = nu + vanta()
        elif nu >= self.repris_nasta:
            if self.repris == len(self.traffar):
                self.repris = None
            else:
                self.repris += 1
                self.repris_nasta = nu + vanta()
            self.rita()

    def skott_i_meny(self, x, y, bredd, hojd):
        """Tar hand om skott på menyerna. Returnerar True om skottet inte gäller målet."""
        if self.vy is None:
            if not self.pagar and meny.i_meny_knapp(x, y, bredd, hojd):
                self.visa_vy("meny")
            elif self.topp_knapp_syns() and meny.i_topp_knapp(x, y, bredd, hojd):
                self.visa_topplista()
            elif self.analys_knapp_syns() and meny.i_analys_knapp(x, y, bredd, hojd):
                self.visa_vy("analys")
            else:
                return False
            return True
        rutor = {"meny": lambda: meny.rutor(len(ALLA_MAL), bredd, hojd),
                 "topplista": lambda: meny.topplista_rutor(bredd, hojd),
                 "skytt": lambda: meny.skytt_rutor(self.lista.skyttar, bredd, hojd, statistik=True),
                 "analys": lambda: meny.analys_rutor(bredd, hojd),
                 "statistik": lambda: meny.topplista_rutor(bredd, hojd),
                 "vs_skytt": lambda: meny.skytt_rutor(self.vs_valbara(), bredd, hojd),
                 "vs_spel": lambda: meny.spel_rutor(MED_TOPPLISTA, bredd, hojd),
                 "vs_resultat": lambda: meny.vs_resultat_rutor(bredd, hojd),
                 "tavla": lambda: meny.tavla_rutor(bredd, hojd),
                 "tavling_skytt": lambda: meny.tavling_skytt_rutor(self.tavling_valbara(), bredd, hojd),
                 "tavling": lambda: meny.tavling_rutor(self.vs.avgjord, bredd, hojd),
                 "namn": lambda: meny.bokstav_rutor(bredd, hojd)}[self.vy]()
        val = meny.vilken_ruta(x, y, rutor)
        if val is not None:   # mellan rutorna händer ingenting
            getattr(self, "val_i_" + self.vy)(val)
        return True

    def val_i_meny(self, val):
        if val == meny.TILLBAKA:
            self.visa_vy(None)
        elif val == meny.TOPPLISTA:
            self.visa_topplista()
        elif val == meny.SKYTT:
            self.visa_vy("skytt")
        elif val == meny.TAVLA:
            self.visa_vy("tavla")
        else:
            self.valj_mal(val)
            self.bildbyte = True

    def val_i_topplista(self, val):
        if val == meny.TILLBAKA:
            self.visa_vy(self.fore_topplista)
            return
        i = MED_TOPPLISTA.index(self.topp_nr) + (1 if val == meny.NASTA else -1)
        self.topp_nr = MED_TOPPLISTA[i % len(MED_TOPPLISTA)]
        self.visa_vy("topplista")

    def val_i_skytt(self, val):
        if val == meny.NY:
            self.fraga_namn("skytt")
            return
        if val == meny.STATISTIK:
            self.visa_statistik()
            return
        if val != meny.TILLBAKA:
            self.satt_skytt(val)
        self.visa_vy("meny")

    def fraga_namn(self, till):
        self.nytt_namn = ""
        self.namn_till = till
        self.visa_vy("namn")

    def val_i_namn(self, val):
        if val == meny.TILLBAKA or (val == meny.KLAR and not self.nytt_namn):
            self.visa_vy(self.namn_till)
        elif val == meny.KLAR and self.namn_till == "tavling_skytt":
            namn = self.lista.registrera(self.nytt_namn.capitalize())
            if not any(namn in lag for lag in self.valda):
                self.valj_till_tavling(namn)
            self.visa_vy("tavling_skytt")
        elif val == meny.KLAR and self.namn_till == "vs_skytt":
            self.valj_vs_skytt(self.nytt_namn.capitalize())
        elif val == meny.KLAR:
            self.satt_skytt(self.nytt_namn.capitalize())
            self.visa_vy("meny")
        else:
            self.nytt_namn = (self.nytt_namn[:-1] if val == meny.RADERA
                              else (self.nytt_namn + val)[:MAX_NAMN])
            self.visa_vy("namn")

    # ------------------------------------------------------------------
    # VS: två skyttar mot varandra (se vs.py)
    # ------------------------------------------------------------------
    def val_i_tavla(self, val):
        if val == meny.TILLBAKA:
            self.visa_vy("meny")
        elif val == meny.VS:
            self.borja_vs()
        else:
            self.tavling = Turnering if val == meny.TURNERING else Lagtavling
            self.valda = [[], []]
            self.visa_vy("tavling_skytt")

    def tavling_valbara(self):
        """Skyttarna som får plats i rutorna. De valda är alltid med."""
        valda = self.valda[0] + self.valda[1]
        alla = self.lista.skyttar
        med = (valda + [n for n in alla if n not in valda])[:13]
        return [n for n in alla if n in med]

    def tavling_redo(self):
        a, b = map(len, self.valda)
        return (self.tavling.MINST <= a + b <= self.tavling.MEST
                and (self.tavling is Turnering or a == b))

    def valj_till_tavling(self, namn):
        """Ett skott väljer skytten, ett till tar bort. Lagen fylls på varannan gång."""
        for lag in self.valda:
            if namn in lag:
                lag.remove(namn)
                return
        a, b = self.valda
        if len(a) + len(b) < self.tavling.MEST:
            (a if self.tavling is Turnering or len(a) <= len(b) else b).append(namn)

    def val_i_tavling_skytt(self, val):
        if val == meny.TILLBAKA:
            self.visa_vy("tavla")
        elif val == meny.NY:
            self.fraga_namn("tavling_skytt")
        elif val == meny.KLAR:
            if self.tavling_redo():
                self.vs = (Turnering(self.valda[0]) if self.tavling is Turnering
                           else Lagtavling(self.valda))
                self.visa_vy("vs_spel")
        else:
            self.valj_till_tavling(val)
            self.visa_vy("tavling_skytt")

    def val_i_tavling(self, val):
        if val == meny.FORTSATT:
            self.vs_tur()
        else:
            self.val_i_vs_resultat(val)

    def borja_vs(self):
        """Öppnar valet av skyttar. En pågående VS avslutas först när ett nytt spel väljs."""
        self.vs_skyttar = []
        self.visa_vy("vs_skytt")

    def vs_valbara(self):
        return [n for n in self.lista.skyttar if n not in self.vs_skyttar]

    def valj_vs_skytt(self, namn):
        namn = self.lista.registrera(namn)
        if namn not in self.vs_skyttar:   # man kan inte möta sig själv
            self.vs_skyttar.append(namn)
        if len(self.vs_skyttar) == 2:
            self.vs = VsMatch(self.vs_skyttar)
            self.visa_vy("vs_spel")
        else:
            self.visa_vy("vs_skytt")

    def val_i_vs_skytt(self, val):
        if val == meny.NY:
            self.fraga_namn("vs_skytt")
        elif val != meny.TILLBAKA:
            self.valj_vs_skytt(val)
        elif self.vs_skyttar:
            self.vs_skyttar.pop()
            self.visa_vy("vs_skytt")
        else:
            self.visa_vy("tavla")

    def val_i_vs_spel(self, val):
        if val != meny.TILLBAKA:
            self.starta_vs_match(val)
        elif self.vs.mal_nr is not None:   # kom hit från resultatet
            self.visa_vy(self.vs.resultatvy)
        elif not isinstance(self.vs, VsMatch):
            self.vs = None
            self.visa_vy("tavling_skytt")
        else:
            self.vs = None
            self.vs_skyttar.pop()
            self.visa_vy("vs_skytt")

    def val_i_vs_resultat(self, val):
        if val == meny.RETUR:
            self.starta_vs_match(self.vs.mal_nr)
        elif val == meny.BYT_SPEL:
            self.visa_vy("vs_spel")
        else:
            self.vs = None
            self.nollstall()
            self.visa_vy("meny")

    def starta_vs_match(self, nr):
        self.vs.ny_match(nr)
        self.mal_nr = nr
        self.vs_tur()

    def vs_tur(self):
        """Visar START för den som står på tur."""
        self.nollstall()
        self.lista.satt_skytt(self.vs.namn)
        self.visa_vy(None)

    def vs_vidare(self):
        """NÄSTA-knappen när en omgång är klar."""
        vy = self.vs.vidare()
        if vy:
            self.visa_vy(vy)
        else:
            self.vs_tur()

    def spara_resultat(self):
        """Anropas när en övning just blev klar."""
        if self.vs:
            self.vs.registrera_mal(self.mal, self.traffar)
        self.senaste_omgang = self.statistik.lagg_till(self.lista.skytt, self.mal, self.traffar,
                                                       malstorlek())
        varde = self.mal.resultat(self.traffar)
        if varde is not None:
            self.senaste_post = self.lista.lagg_till(self.mal, varde, malstorlek())

    def nollstall(self):
        self.vy = None
        self.senaste_post = None
        self.senaste_omgang = None
        self.repris = None
        self.avvikelser.clear()
        self.traffar.clear()
        self.tider.clear()
        if hasattr(self.mal, "nollstall"):
            self.mal.nollstall()   # övningarna går tillbaka till START
        self.rita()

    def tick(self, nu):
        """Driver övningarna med tidtagning. Anropas ca 25 gånger per sekund.
        Returnerar True om målbilden just ändrades mycket (t.ex. en tavla dök upp)."""
        mal = self.mal
        menybyte, self.bildbyte = self.bildbyte, False
        if self.repris:
            self.driv_repris(nu)
        if self.vy or not hasattr(mal, "tick"):
            return menybyte
        pagick = self.pagar
        rita_om = mal.tick(nu)
        if pagick and mal.lage == "klar":
            self.spara_resultat()
        if mal.ljud:   # t.ex. omladdning
            self.spela_ljud()
        if rita_om:
            self.rita()
        if mal.pip:
            mal.pip = False
            if LJUDSIGNAL:
                self.canvas.bell()
        byte, mal.bildbyte = mal.bildbyte, False
        return byte or menybyte

    def byt_mal(self):
        """Går till nästa mål och nollställer (poängen räknas olika per mål)."""
        self.valj_mal((self.mal_nr + 1) % len(ALLA_MAL))

    def valj_mal(self, nr):
        """Byter till mål nummer `nr` i ALLA_MAL och nollställer."""
        self.mal_nr = nr % len(ALLA_MAL)
        self.vs = None   # en pågående VS avbryts
        self.nollstall()

    def summa(self):
        return sum(p for _, _, p in self.traffar)

    # ------------------------------------------------------------------
    # Ritning
    # ------------------------------------------------------------------
    def rita(self):
        """Ritar om allt. Anropas när något ändras eller fönstret byter storlek."""
        c = self.canvas
        c.delete("all")
        bredd, hojd = self.storlek()
        if bredd < 20 or hojd < 20:   # fönstret har inte visats än
            return
        if self.kalibrering_steg is not None:
            self.rita_kalibrering(bredd, hojd)
        elif self.vy == "meny":
            meny.rita_meny(c, bredd, hojd, [mal.namn for mal in ALLA_MAL], self.mal_nr,
                           self.lista.skytt)
        elif self.vy == "topplista":
            mal = ALLA_MAL[self.topp_nr]
            meny.rita_topplista(c, bredd, hojd, mal, self.lista.poster(mal), self.senaste_post)
        elif self.vy == "skytt":
            meny.rita_skyttar(c, bredd, hojd, self.lista.skyttar, self.lista.skytt, statistik=True)
        elif self.vy == "analys":
            meny.rita_analys(c, bredd, hojd, self.mal.namn, self.lista.skytt, self.traffar,
                             self.avvikelser, analysera(self.avvikelser),
                             skottider(self.mal, self.tider), reaktionstid(self.mal), self.repris)
        elif self.vy == "statistik":
            mal = ALLA_MAL[self.stat_nr]
            meny.rita_statistik(c, bredd, hojd, mal, self.lista.skytt,
                                self.statistik.for_skytt(self.lista.skytt, mal))
        elif self.vy == "vs_skytt":
            meny.rita_skyttar(c, bredd, hojd, self.vs_valbara(), None,
                              rubrik=f"VS  ·  Skytt {len(self.vs_skyttar) + 1}",
                              hjalp=f"Vem möter {self.vs_skyttar[0]}?" if self.vs_skyttar
                              else "Skjut på ett namn")
        elif self.vy == "vs_spel":
            meny.rita_vs_spel(c, bredd, hojd, [mal.namn for mal in ALLA_MAL], MED_TOPPLISTA,
                              self.vs.titel)
        elif self.vy == "vs_resultat":
            meny.rita_vs_resultat(c, bredd, hojd, self.vs, ALLA_MAL[self.vs.mal_nr].namn)
        elif self.vy == "tavla":
            meny.rita_tavla(c, bredd, hojd)
        elif self.vy == "tavling_skytt":
            meny.rita_tavling_skyttar(c, bredd, hojd, self.tavling_valbara(), self.valda,
                                      self.tavling is Turnering, self.tavling_redo())
        elif self.vy == "tavling":
            rita = meny.rita_turnering if isinstance(self.vs, Turnering) else meny.rita_lagresultat
            rita(c, bredd, hojd, self.vs, ALLA_MAL[self.vs.mal_nr].namn)
        elif self.vy == "namn":
            meny.rita_bokstaver(c, bredd, hojd, self.nytt_namn)
        else:
            if hasattr(self.mal, "klar_text"):
                self.mal.klar_text = self.vs.knapp if self.vs else "START"
            self.mal.rita(c, bredd, hojd, self.traffar)
            if self.vs and self.mal.lage == "start":
                text = self.vs.rubrik()   # krymps så att den inte når poängen i hörnet
                c.create_text(bredd / 2, hojd * 0.045, text=text, fill=SENASTE_TRAFF,
                              font=(TYPSNITT, -int(min(hojd / 24, bredd * 0.78 / (0.58 * len(text)))),
                                    "bold"))
            self.rita_traffar(bredd, hojd)
            self.rita_resultat(bredd, hojd)
            if not self.pagar:
                meny.rita_meny_knapp(c, bredd, hojd)
            if self.analys_knapp_syns():
                meny.rita_analys_knapp(c, bredd, hojd)
            if self.topp_knapp_syns():
                plats = self.senaste_post and self.lista.plats(self.mal, self.senaste_post)
                meny.rita_topp_knapp(c, bredd, hojd, plats)

    def rita_traffar(self, bredd, hojd):
        c = self.canvas
        r = max(3, min(bredd, hojd) / 90 * max(0.5, malstorlek()))   # träffmarkeringens storlek
        urval = getattr(self.mal, "synliga_traffar", None)   # övningar visar ibland bara några
        index = urval(self.traffar) if urval else range(len(self.traffar))
        senaste = len(self.traffar) - 1
        for i in index:
            u, v, _ = self.traffar[i]
            x, y = u * bredd, v * hojd
            rita_traff(c, x, y, r, i == senaste)

    def rita_resultat(self, bredd, hojd):
        c = self.canvas
        marginal = hojd * 0.03
        liten = (TYPSNITT, -int(hojd / 28))
        stor = (TYPSNITT, -int(hojd / 9), "bold")
        antal = len(self.traffar)

        # Vänster hörn: totalsumma, antal skott och senaste poäng
        y = marginal
        c.create_text(marginal, y, anchor="nw", text="TOTALT", fill=TEXT_SVAG, font=liten)
        y += hojd / 22
        c.create_text(marginal, y, anchor="nw", text=str(self.summa()), fill=TEXT, font=stor)
        y += hojd / 7
        c.create_text(marginal, y, anchor="nw", text=f"{antal} skott", fill=TEXT_SVAG, font=liten)
        if antal:
            y += hojd / 20
            c.create_text(marginal, y, anchor="nw", text=f"Senaste {self.traffar[-1][2]}",
                          fill=SENASTE_TRAFF, font=(*liten, "bold"))

        # Höger hörn: poäng per skott (de senaste, så många som får plats)
        max_rader = 10 if bredd / hojd >= 1.5 else 5
        forsta = max(0, antal - max_rader)
        y = marginal
        if antal:
            c.create_text(bredd - marginal, y, anchor="ne", text="SKOTT", fill=TEXT_SVAG, font=liten)
            y += hojd / 18
        for nummer in range(forsta + 1, antal + 1):
            poang = self.traffar[nummer - 1][2]
            farg = SENASTE_TRAFF if nummer == antal else TEXT
            c.create_text(bredd - marginal, y, anchor="ne", text=str(poang), fill=farg,
                          font=(*liten, "bold"))
            c.create_text(bredd - marginal - hojd * 0.08, y, anchor="ne", text=str(nummer),
                          fill=TEXT_SVAG, font=liten)
            y += hojd / 21

        # Nederkant: målets namn till vänster, målets egen info i mitten
        namn = f"{self.mal.namn}  ·  {self.lista.skytt}"
        if malstorlek() != 1.0:
            namn += f"  ·  målstorlek {malstorlek():.0%}"
        c.create_text(marginal, hojd - marginal, anchor="sw", text=namn,
                      fill=TEXT_SVAG, font=liten)
        info = self.mal.info(self.traffar, self.tider, bredd, hojd)
        if info:
            c.create_text(bredd / 2, hojd - marginal, anchor="s", text=info,
                          fill=TEXT, font=(TYPSNITT, -int(hojd / 20), "bold"))

    def rita_kalibrering(self, bredd, hojd):
        """Visar en vit ram längs bildens kant så att hörnen syns i kameran."""
        c = self.canvas
        c.create_rectangle(0, 0, bredd, hojd, fill=KALIB_BAKGRUND, outline="")
        tjocklek = max(4, int(hojd / 60))
        halv = tjocklek / 2
        c.create_rectangle(halv, halv, bredd - halv, hojd - halv, outline=KALIB_RAM, width=tjocklek)

        # Siffror vid hörnen, i den ordning de ska klickas. Nästa hörn markeras.
        horn = [(0, 0), (bredd, 0), (bredd, hojd), (0, hojd)]
        forskjutning = hojd / 10
        for i, (x, y) in enumerate(horn):
            tx = x + forskjutning if x == 0 else x - forskjutning
            ty = y + forskjutning if y == 0 else y - forskjutning
            aktiv = i == self.kalibrering_steg
            c.create_text(tx, ty, text=str(i + 1),
                          fill="#00ff66" if aktiv else KALIB_SVAG,
                          font=(TYPSNITT, -int(hojd / (8 if aktiv else 14)), "bold"))

        c.create_text(bredd / 2, hojd / 2, fill=KALIB_RAM, justify="center",
                      font=(TYPSNITT, -int(hojd / 22)),
                      text="KALIBRERING\n\nKlicka på hörnen i kamerabilden\n"
                           f"(nu: hörn {self.kalibrering_steg + 1})")
