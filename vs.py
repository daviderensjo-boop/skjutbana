"""
VS: två skyttar kör samma spel i tur och ordning, och bäst resultat vinner.

Båda får samma slump (samma frö), så att t.ex. tavlorna i Reaktionsspel dyker upp
på samma ställen för båda. Vem som börjar växlar från match till match.
"""

import random


class VsMatch:
    def __init__(self, skyttar):
        self.skyttar = list(skyttar)
        self.match_nr = -1
        self.mal_nr = None
        self.tur = 0                    # 0 = första skytten i matchen, 1 = andra
        self.resultat = [None, None]    # (nyckel, text) per skytt. Högst nyckel vinner
        self.vinnare = {}               # matchens nummer -> 0, 1 eller None (oavgjort)
        self.fro = 0

    def ny_match(self, mal_nr):
        self.match_nr += 1
        self.mal_nr = mal_nr
        self.tur = 0
        self.resultat = [None, None]
        self.fro = random.randrange(1 << 30)

    @property
    def nu(self):
        """Vilken av skyttarna (0 eller 1) som skjuter nu."""
        return (self.match_nr + self.tur) % 2

    @property
    def namn(self):
        return self.skyttar[self.nu]

    @property
    def avgjord(self):
        return None not in self.resultat

    def registrera(self, nyckel, text):
        """Resultatet för den som skjuter nu. Körs omgången om gäller det senaste."""
        self.resultat[self.nu] = (nyckel, text)
        if self.avgjord:
            a, b = self.resultat[0][0], self.resultat[1][0]
            self.vinnare[self.match_nr] = None if a == b else (0 if a > b else 1)

    def stallning(self):
        alla = list(self.vinnare.values())
        return alla.count(0), alla.count(1)

    def starta(self, mal, nu):
        """Startar spelet med matchens slump, så att båda får samma omgång."""
        random.seed(self.fro)
        try:
            mal.starta(nu)
        finally:
            random.seed()

    def rubrik(self):
        text = f"VS  ·  Nu skjuter {self.namn}"
        andra = 1 - self.nu
        if self.tur == 1 and self.resultat[andra]:
            text += f"  ·  {self.skyttar[andra]} fick {self.resultat[andra][1]}"
        return text
