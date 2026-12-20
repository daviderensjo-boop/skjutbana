"""
Måltyperna. Varje mål är en klass med samma tre metoder:

    rita(canvas, bredd, hojd, traffar)        ritar målet
    poang(x, y, bredd, hojd, traffar)         poäng för en träff i pixel (x, y)
    info(traffar, tider, bredd, hojd)         extra text under målet (eller None)

`traffar` är en lista med (u, v, poäng) i normaliserade koordinater (0–1).
Vill du göra ett eget mål: kopiera en klass, ändra den och lägg till den i
listan ALLA_MAL längst ner.

OBS om färger: kameran ser projektorbilden. Rita bara i vitt, grått, svart,
grönt eller blått – aldrig rött, orange, gult, brunt eller lila – annars
kan detektorn tro att det är en laserblixt.
"""

import math

# Färger (rödfria, se ovan)
BAKGRUND = "#202020"
TAVLA_LJUS = "#c8c8c8"     # ljusgrå i stället för vit, så att kameran inte överexponeras
TAVLA_SVART = "#101010"
TRAFF = "#00d8ff"          # cyan
SENASTE_TRAFF = "#00ff66"  # grön
TEXT = "#ffffff"
TEXT_SVAG = "#9aa0a6"


# ----------------------------------------------------------------------
# Hjälpfunktioner
# ----------------------------------------------------------------------
def berakna_poang(x, y, cx, cy, radie):
    """
    Poäng för en träff i (x, y) på en ringtavla med mittpunkt (cx, cy) och
    yttre radie `radie`. Tavlan har 10 lika breda ringar: mitten ger 10,
    yttersta ringen 1 och utanför tavlan 0 (bom).
    """
    ringbredd = radie / 10
    avstand = math.hypot(x - cx, y - cy)
    return max(0, 10 - int(avstand / ringbredd))


def punkt_i_polygon(x, y, punkter):
    """True om (x, y) ligger inuti polygonen. Räknar hur många kanter en
    stråle åt höger korsar: udda antal = innanför."""
    innanfor = False
    for i in range(len(punkter)):
        x1, y1 = punkter[i]
        x2, y2 = punkter[i - 1]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            innanfor = not innanfor
    return innanfor


def rita_ringtavla(c, cx, cy, radie, svart_fran_ring=7):
    """Ritar en ringtavla med ringarna 1–10. Ringarna 7–10 är svarta."""
    ringbredd = radie / 10
    typsnitt = ("Helvetica", -max(8, int(ringbredd * 0.45)), "bold")

    # Utifrån och in: ring 1 är störst, ring 10 minst
    for ring in range(1, 11):
        r = (11 - ring) * ringbredd
        svart = ring >= svart_fran_ring
        fyllning = TAVLA_SVART if svart else TAVLA_LJUS
        linje = TAVLA_LJUS if ring > svart_fran_ring else TAVLA_SVART
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      fill=fyllning, outline=linje, width=max(1, int(radie / 250)))

        # Siffror i ringarna 1–8 (åt vänster, höger, upp och ner)
        if ring <= 8 and ringbredd >= 12:
            avstand = r - ringbredd / 2
            farg = TAVLA_LJUS if svart else TAVLA_SVART
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(cx + dx * avstand, cy + dy * avstand,
                              text=str(ring), fill=farg, font=typsnitt)


# ----------------------------------------------------------------------
# 1. Precisionstavla: en stor ringtavla
# ----------------------------------------------------------------------
class Precisionstavla:
    namn = "Precisionstavla"

    def geometri(self, bredd, hojd):
        return bredd / 2, hojd / 2, 0.46 * min(bredd, hojd)

    def rita(self, c, bredd, hojd, traffar):
        rita_ringtavla(c, *self.geometri(bredd, hojd))

    def poang(self, x, y, bredd, hojd, traffar):
        return berakna_poang(x, y, *self.geometri(bredd, hojd))

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# 2. Fyra tavlor: fyra mindre ringtavlor, t.ex. en serie per tavla
# ----------------------------------------------------------------------
class Fyrtavlor:
    namn = "Fyra tavlor"

    def tavlor(self, bredd, hojd):
        """Mittpunkt och radie för de fyra tavlorna (2 x 2)."""
        radie = 0.21 * min(bredd, hojd)
        dx, dy = radie * 1.15, radie * 1.1
        return [(bredd / 2 + sx * dx, hojd / 2 + sy * dy, radie)
                for sy in (-1, 1) for sx in (-1, 1)]

    def rita(self, c, bredd, hojd, traffar):
        for cx, cy, radie in self.tavlor(bredd, hojd):
            rita_ringtavla(c, cx, cy, radie)

    def poang(self, x, y, bredd, hojd, traffar):
        # Skottet räknas mot den tavla det träffar (bäst poäng)
        return max(berakna_poang(x, y, cx, cy, r) for cx, cy, r in self.tavlor(bredd, hojd))

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# 3. Figurmål: siluett med zonerna 5, 3 och 1
# ----------------------------------------------------------------------
class Figurmal:
    namn = "Figurmål"

    # Formerna i "figurenheter": figuren är 0,8 enheter hög, (0, 0) mitt på.
    # Varje zon = ett huvud (cirkel: mitt-y, radie) och en bål (polygon).
    ZONER = [
        # (poäng, huvud, bål)
        (1, (-0.27, 0.11), [(-0.22, -0.12), (0.22, -0.12), (0.26, -0.06),
                            (0.26, 0.42), (-0.26, 0.42), (-0.26, -0.06)]),
        (3, (-0.27, 0.075), [(-0.16, -0.06), (0.16, -0.06), (0.16, 0.30), (-0.16, 0.30)]),
        (5, (-0.27, 0.04), [(-0.08, -0.02), (0.08, -0.02), (0.08, 0.18), (-0.08, 0.18)]),
    ]
    FARGER = {1: "#6f767c", 3: "#858c92", 5: "#a3aab0"}   # olika grå

    def omvandla(self, bredd, hojd):
        """Funktion som räknar om figurenheter till pixlar."""
        skala = 1.125 * min(bredd, hojd)   # 0,8 enheter = 90 % av höjden
        cx, cy = bredd / 2, hojd / 2 - 0.02 * skala
        return lambda px, py: (cx + px * skala, cy + py * skala), skala

    def rita(self, c, bredd, hojd, traffar):
        till_pixel, skala = self.omvandla(bredd, hojd)
        for poang, (huvud_y, huvud_r), bal in self.ZONER:
            farg = self.FARGER[poang]
            hx, hy = till_pixel(0, huvud_y)
            r = huvud_r * skala
            c.create_oval(hx - r, hy - r, hx + r, hy + r, fill=farg, outline=TAVLA_SVART, width=2)
            c.create_polygon([till_pixel(*p) for p in bal], fill=farg, outline=TAVLA_SVART, width=2)

        # Zonernas siffror
        typsnitt = ("Helvetica", -int(skala * 0.04), "bold")
        for text, px, py in (("5", 0, 0.08), ("3", 0, 0.24), ("1", 0, 0.37), ("1", 0.21, 0.1)):
            c.create_text(*till_pixel(px, py), text=text, fill=TAVLA_SVART, font=typsnitt)

    def poang(self, x, y, bredd, hojd, traffar):
        till_pixel, skala = self.omvandla(bredd, hojd)
        # Kolla innersta zonen först
        for poang, (huvud_y, huvud_r), bal in reversed(self.ZONER):
            hx, hy = till_pixel(0, huvud_y)
            if math.hypot(x - hx, y - hy) <= huvud_r * skala:
                return poang
            if punkt_i_polygon(x, y, [till_pixel(*p) for p in bal]):
                return poang
        return 0

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# 4. Fallplåtar: fem plåtar som faller när de träffas, med tidtagning
# ----------------------------------------------------------------------
class Fallplatar:
    namn = "Fallplåtar"
    ANTAL = 5

    def platar(self, bredd, hojd):
        """Mittpunkt och radie för varje plåt, på en rad."""
        r = min(bredd / 14, hojd / 8)
        avstand = min(bredd * 0.9 / self.ANTAL, r * 3)
        mitt = (self.ANTAL - 1) / 2
        return [(bredd / 2 + (i - mitt) * avstand, hojd * 0.5, r) for i in range(self.ANTAL)]

    def vilken(self, x, y, bredd, hojd):
        """Numret på plåten som (x, y) träffar, eller None."""
        for i, (cx, cy, r) in enumerate(self.platar(bredd, hojd)):
            if math.hypot(x - cx, y - cy) <= r:
                return i
        return None

    def nere(self, traffar, bredd, hojd):
        """Mängden plåtar som har fällts (träffar som gav poäng)."""
        return {self.vilken(u * bredd, v * hojd, bredd, hojd)
                for u, v, p in traffar if p > 0}

    def rita(self, c, bredd, hojd, traffar):
        nere = self.nere(traffar, bredd, hojd)
        for i, (cx, cy, r) in enumerate(self.platar(bredd, hojd)):
            # Stolpe under plåten
            c.create_rectangle(cx - r * 0.08, cy, cx + r * 0.08, hojd * 0.85,
                               fill="#555a5e", outline="")
            if i in nere:   # fälld plåt: bara en mörk kontur
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              fill="#2a2a2a", outline="#4a4a4a", width=2)
            else:
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              fill=TAVLA_LJUS, outline=TAVLA_SVART, width=3)

    def poang(self, x, y, bredd, hojd, traffar):
        i = self.vilken(x, y, bredd, hojd)
        if i is None or i in self.nere(traffar, bredd, hojd):
            return 0   # bom, eller plåten låg redan nere
        return 1

    def info(self, traffar, tider, bredd, hojd):
        antal_nere = len(self.nere(traffar, bredd, hojd))
        if antal_nere < self.ANTAL:
            return f"Plåtar nere: {antal_nere} av {self.ANTAL}"
        # Tid från första skottet till skottet som fällde sista plåten
        sista = max(i for i, (_, _, p) in enumerate(traffar) if p > 0)
        tid = f"{tider[sista] - tider[0]:.2f}".replace(".", ",")
        return f"Alla nere på {tid} s – tryck R för ny omgång"


# Målen i den ordning knappen "Byt mål" går igenom dem
ALLA_MAL = [Precisionstavla(), Fyrtavlor(), Figurmal(), Fallplatar()]
