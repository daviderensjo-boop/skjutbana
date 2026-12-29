"""
Statistik per skytt, och träffanalys av den senaste omgången.

Varje avslutat spel sparas i statistik.json. Träffanalysen räknar på hur långt från
målets mitt skotten hamnade: avvikelsen (dx, dy) mäts i målradier, och en målradie är
tio ringar. Positivt dx är höger och positivt dy är lågt.
"""

import json
import math
import os
import time

MAX_OMGANGAR = 5000      # äldst försvinner först
MINST_SKOTT = 5          # så många skott krävs för att uttala sig om en dragning
MAX_AVVIKELSE = 1.5      # skott längre bort än så (i målradier) räknas inte som siktade


class Statistik:
    def __init__(self, fil=None):
        """`fil` = None sparar ingenting på disk (används av självtestet)."""
        self.fil = fil
        self.omgangar = []
        if fil:
            self.ladda()

    def ladda(self):
        try:
            with open(self.fil, encoding="utf-8") as f:
                self.omgangar = [
                    {"skytt": str(o["skytt"]), "mal": str(o["mal"]), "varde": float(o["varde"]),
                     "datum": str(o["datum"]), "skott": int(o["skott"]), "traffar": int(o["traffar"]),
                     "reaktion": None if o["reaktion"] is None else float(o["reaktion"]),
                     "storlek": float(o["storlek"])} for o in json.load(f)["omgangar"]]
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError) as fel:
            print(f"Kunde inte läsa {self.fil}: {fel}")
            try:   # lägg undan den trasiga filen i stället för att skriva över den
                os.replace(self.fil, self.fil + ".trasig")
            except OSError:
                pass

    def spara(self):
        if not self.fil:
            return
        try:
            with open(self.fil + ".ny", "w", encoding="utf-8") as f:
                json.dump({"omgangar": self.omgangar}, f, ensure_ascii=False)
            os.replace(self.fil + ".ny", self.fil)
        except OSError as fel:
            print(f"Kunde inte spara {self.fil}: {fel}")

    def lagg_till(self, skytt, mal, traffar, storlek=1.0):
        omgang = {"skytt": skytt, "mal": mal.namn, "varde": mal.lag_varde(traffar),
                  "datum": time.strftime("%Y-%m-%d"), "skott": len(traffar),
                  "traffar": sum(p > 0 for *_, p in traffar), "reaktion": reaktionstid(mal),
                  "storlek": storlek}
        self.omgangar.append(omgang)
        del self.omgangar[:-MAX_OMGANGAR]
        self.spara()
        return omgang

    def for_skytt(self, skytt, mal):
        return [o for o in self.omgangar if o["skytt"] == skytt and o["mal"] == mal.namn]


def medel(tal):
    return sum(tal) / len(tal) if tal else None


def reaktionstid(mal):
    """Medeltiden från att ett moment börjar till första skottet, eller None om det inte säger
    något (t.ex. när målen dyker upp senare under momentet)."""
    if not getattr(mal, "mater_reaktion", False):
        return None
    forsta = {}
    for fas, tid in zip(mal.skott_faser, mal.skott_tider):
        forsta.setdefault(id(fas), max(0.0, tid - fas.start))
    return medel(list(forsta.values()))


def skottider(mal, tider):
    """Tiden från förra skottet till varje skott. None för det första i varje moment."""
    faser = getattr(mal, "skott_faser", None) or [None] * len(tider)
    return [tider[i] - tider[i - 1] if i and faser[i] is faser[i - 1] else None
            for i in range(len(tider))]


def analysera(avvikelser):
    """Räknar ut medelträff, spridning och om skotten drar åt något håll.
    Returnerar None om inga skott gick att mäta."""
    p = [a for a in avvikelser if a and math.hypot(*a) <= MAX_AVVIKELSE]
    if not p:
        return None
    n = len(p)
    mx, my = medel([x for x, _ in p]), medel([y for _, y in p])
    spridning = medel([math.hypot(x - mx, y - my) for x, y in p])
    ord_ = []
    if n >= MINST_SKOTT:
        # En dragning räknas bara om den är tydligt större än vad slumpen ger
        for m, varden, minus, plus in ((my, [y for _, y in p], "högt", "lågt"),
                                       (mx, [x for x, _ in p], "till vänster", "till höger")):
            sd = math.sqrt(sum((v - m) ** 2 for v in varden) / (n - 1))
            if abs(m) > max(0.05, 2.8 * sd / math.sqrt(n)):
                ord_.append(plus if m > 0 else minus)
    return {"antal": n, "mitt": (mx, my), "spridning": spridning, "avstand": math.hypot(mx, my),
            "dragning": " ".join(ord_)}
