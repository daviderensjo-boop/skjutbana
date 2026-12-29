"""
Topplistan: de bästa resultaten i varje övning och spel, och vilka som skjuter.

Sparas i topplista.json efter varje avslutat spel. De fasta målen har inget slut
och därför ingen topplista.
"""

import json
import os
import time

MAX_RADER = 10
MAX_NAMN = 12
GAST = "Gäst"   # används när ingen skytt är vald


class Topplista:
    def __init__(self, fil=None):
        """`fil` = None sparar ingenting på disk (används av självtestet)."""
        self.fil = fil
        self.skytt = GAST
        self.skyttar = []     # kända skyttar, senast använda först
        self.resultat = {}    # målets namn -> lista med poster, bäst först
        if fil:
            self.ladda()

    def ladda(self):
        try:
            with open(self.fil, encoding="utf-8") as f:
                data = json.load(f)
            skytt, skyttar = str(data["skytt"]), [str(n) for n in data["skyttar"]]
            resultat = {mal: [{"namn": str(p["namn"]), "varde": float(p["varde"]),
                               "datum": str(p["datum"]), "storlek": float(p["storlek"])}
                              for p in poster]
                        for mal, poster in data["resultat"].items()}
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as fel:
            print(f"Kunde inte läsa {self.fil}: {fel}")
            try:   # lägg undan den trasiga filen i stället för att skriva över den
                os.replace(self.fil, self.fil + ".trasig")
            except OSError:
                pass
            return
        self.skytt, self.skyttar, self.resultat = skytt, skyttar, resultat

    def spara(self):
        if not self.fil:
            return
        data = {"skytt": self.skytt, "skyttar": self.skyttar, "resultat": self.resultat}
        try:   # skriv klart en ny fil först, så att listan inte förstörs vid strömavbrott
            with open(self.fil + ".ny", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(self.fil + ".ny", self.fil)
        except OSError as fel:
            print(f"Kunde inte spara {self.fil}: {fel}")

    def registrera(self, namn):
        """Lägger till en skytt och returnerar namnet som det sparas. Ett namn som
        redan finns återanvänds, tomt namn = gäst."""
        namn = " ".join(namn.split())[:MAX_NAMN].strip() or GAST
        namn = next((n for n in self.skyttar + [GAST] if n.casefold() == namn.casefold()), namn)
        if namn != GAST:
            self.skyttar = [namn] + [n for n in self.skyttar if n != namn]
        self.spara()
        return namn

    def satt_skytt(self, namn):
        """Väljer vem som skjuter."""
        self.skytt = self.registrera(namn)
        self.spara()

    def lagg_till(self, mal, varde, storlek=1.0):
        """Sparar ett resultat. Returnerar posten, eller None om den inte kom med på listan."""
        post = {"namn": self.skytt, "varde": varde, "datum": time.strftime("%Y-%m-%d"),
                "storlek": storlek}
        lista = self.resultat.setdefault(mal.namn, [])
        lista.append(post)   # sist, så att den som var först vinner vid lika resultat
        lista.sort(key=lambda p: p["varde"], reverse=mal.hogst_vinner)
        del lista[MAX_RADER:]
        self.spara()
        return post if self.plats(mal, post) else None

    def poster(self, mal):
        return self.resultat.get(mal.namn, [])

    def plats(self, mal, post):
        """Postens placering (1 = bäst), eller None."""
        return next((i for i, p in enumerate(self.poster(mal), 1) if p is post), None)

    def tom(self, mal):
        self.resultat.pop(mal.namn, None)
        self.spara()
