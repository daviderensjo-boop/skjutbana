"""
Tävlingar för fler än två skyttar: turnering och lagtävling. VS finns i vs.py.

Alla i samma omgång får samma slump (samma frö), så att det blir rättvist. Pistolen
går runt: en skytt i taget skjuter, och NÄSTA-knappen lämnar över.

Maltavla använder samma metoder för alla tävlingar:
    namn, titel, knapp, rubrik()     vem som skjuter och vad som ska visas
    ny_match(mal_nr)                 börjar om med samma skyttar
    starta(mal, nu)                  startar skyttens omgång
    registrera_mal(mal, traffar)     sparar resultatet (gäller det senaste om man kör om)
    vidare()                         nästa skytt: None, eller vyn som ska visas i stället
"""

import random

from vs import starta_med_fro


def nytt_fro():
    return random.randrange(1 << 30)


class Omgang:
    """En del av en turnering: grundomgången, en semifinal eller finalen."""

    def __init__(self, namn, skyttar):
        self.namn = namn
        self.skyttar = list(skyttar)
        self.resultat = {}      # skytt -> (nyckel, text). Högst nyckel är bäst
        self.fro = nytt_fro()

    @property
    def klar(self):
        return len(self.resultat) == len(self.skyttar)

    def placering(self):
        """Skyttarna med bäst först. Vid lika går den som sköt först före."""
        return sorted(self.skyttar, key=lambda s: self.resultat[s][0], reverse=True)


class Turnering:
    MINST, MEST = 3, 8
    resultatvy = "tavling"

    def __init__(self, skyttar):
        self.skyttar = list(skyttar)
        self.match_nr = -1
        self.mal_nr = None
        self.avgjord = False

    @property
    def titel(self):
        return f"Turnering  ·  {len(self.skyttar)} skyttar"

    def ny_match(self, mal_nr):
        self.match_nr += 1
        self.mal_nr = mal_nr
        n = self.match_nr % len(self.skyttar)   # en ny skytt börjar varje gång
        self.grund = Omgang("Grundomgång", self.skyttar[n:] + self.skyttar[:n])
        self.semi = []
        self.final = None
        self.nu = self.grund
        self.tur = 0
        self.avgjord = False

    @property
    def namn(self):
        return self.nu.skyttar[self.tur]

    @property
    def knapp(self):
        return "NÄSTA" if self.tur + 1 < len(self.nu.skyttar) else "TABELL"

    def rubrik(self):
        text = f"{self.nu.namn}  ·  Nu skjuter {self.namn}"
        if self.nu is not self.grund and self.tur == 1:
            forsta = self.nu.skyttar[0]
            text += f"  ·  {forsta} fick {self.nu.resultat[forsta][1]}"
        elif self.nu is self.grund:
            text += f"  ({self.tur + 1} av {len(self.skyttar)})"
        return text

    def starta(self, mal, nu):
        starta_med_fro(self.nu.fro, mal, nu)

    def registrera_mal(self, mal, traffar):
        self.nu.resultat[self.namn] = mal.vs_resultat(traffar)

    def vinnare(self, omgang):
        """Vinnaren i en semifinal eller final. Vid lika vinner den som var bäst i grundomgången."""
        plats = self.grund.placering()
        return max(omgang.skyttar, key=lambda s: (omgang.resultat[s][0], -plats.index(s)))

    def vidare(self):
        if self.tur + 1 < len(self.nu.skyttar):
            self.tur += 1
            return None
        # Den som var sämst i grundomgången börjar, så att den bästa får skjuta sist
        if self.nu is self.grund:
            p = self.grund.placering()
            if len(p) >= 4:
                self.semi = [Omgang("Semifinal 1", (p[3], p[0])), Omgang("Semifinal 2", (p[2], p[1]))]
            else:
                self.final = Omgang("Final", (p[1], p[0]))
            nasta = self.semi[0] if self.semi else self.final
        elif self.semi and self.nu is self.semi[0]:
            nasta = self.semi[1]
        elif self.nu is not self.final:
            p = self.grund.placering()
            a, b = sorted((self.vinnare(s) for s in self.semi), key=p.index)
            nasta = self.final = Omgang("Final", (b, a))
        else:
            self.avgjord = True
            return self.resultatvy
        self.nu = nasta
        self.tur = 0
        return self.resultatvy


class Lagtavling:
    MINST, MEST = 4, 8      # två till fyra i varje lag
    resultatvy = "tavling"
    LAG = ("Lag 1", "Lag 2")

    def __init__(self, lag):
        self.lag = [list(lag[0]), list(lag[1])]
        self.match_nr = -1
        self.mal_nr = None
        self.vinster = {}    # matchens nummer -> 0, 1 eller None (oavgjort)
        self.resultat = {}
        self.ordning = []

    @property
    def titel(self):
        return "Lag 1  mot  Lag 2"

    def ny_match(self, mal_nr):
        self.match_nr += 1
        self.mal_nr = mal_nr
        self.mal = None
        a = self.match_nr % 2    # lagen turas om att börja
        self.ordning = [s for par in zip(self.lag[a], self.lag[1 - a]) for s in par]
        self.resultat = {}       # skytt -> tal
        self.tur = 0
        self.fro = nytt_fro()

    @property
    def namn(self):
        return self.ordning[self.tur]

    @property
    def avgjord(self):
        return bool(self.ordning) and len(self.resultat) == len(self.ordning)

    @property
    def knapp(self):
        return "NÄSTA" if self.tur + 1 < len(self.ordning) else "RESULTAT"

    def summa(self, lag):
        return round(sum(self.resultat.get(s, 0) for s in self.lag[lag]), 2)

    def rubrik(self):
        lag = 0 if self.namn in self.lag[0] else 1
        text = f"{self.LAG[lag]}  ·  Nu skjuter {self.namn}"
        if self.tur:
            text += (f"  ·  Lag 1: {self.mal.lag_text(self.summa(0))}"
                     f"   Lag 2: {self.mal.lag_text(self.summa(1))}")
        return text

    def starta(self, mal, nu):
        starta_med_fro(self.fro, mal, nu)

    def registrera_mal(self, mal, traffar):
        self.mal = mal
        self.resultat[self.namn] = mal.lag_varde(traffar)
        if self.avgjord:
            a, b = self.summa(0), self.summa(1)
            if not mal.hogst_vinner:
                a, b = b, a
            self.vinster[self.match_nr] = None if a == b else (0 if a > b else 1)

    @property
    def vinnare(self):
        return self.vinster.get(self.match_nr)

    def stallning(self):
        alla = list(self.vinster.values())
        return alla.count(0), alla.count(1)

    def vidare(self):
        if self.tur + 1 < len(self.ordning):
            self.tur += 1
            return None
        return self.resultatvy
