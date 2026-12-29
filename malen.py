"""
Måltyperna. Varje mål är en klass med samma tre metoder:

    rita(canvas, bredd, hojd, traffar)        ritar målet
    poang(x, y, bredd, hojd, traffar, tid)    poäng för en träff i pixel (x, y)
    info(traffar, tider, bredd, hojd)         extra text under målet (eller None)

`traffar` är en lista med (u, v, poäng) i normaliserade koordinater (0–1).
Vill du göra ett eget mål: kopiera en klass, ändra den och lägg till den i
listan FASTA_MAL längst ner. Mål med tidtagning och moment finns i ovningar.py.

OBS om färger: kameran ser projektorbilden, och lasern måste synas mot den.
  * Rita aldrig rött, orange, gult, brunt eller lila – då kan detektorn tro att
    det är en laserblixt.
  * Rita inga stora ljusa ytor. Vitt blir överexponerat i kameran, och då kan
    den röda laserpricken inte göra bilden rödare: skottet missas. Klargrönt och
    klarblått döljer också pricken, så håll även de färgerna dämpade.
Självtestet kontrollerar båda reglerna.
"""

import math

from utseende import FAMILJ as TYPSNITT

# Färger (rödfria och dämpade, se ovan). Grå mål på mörk bakgrund.
BAKGRUND = "#1b2630"       # mörk, så att lasern syns även vid bomskott
MALFARG = "#6f7b87"        # själva målen
TAVLA_LINJE = "#1b2630"    # ringlinjer och siffror på målen
TRAFF = "#38709a"          # blå
SENASTE_TRAFF = "#00c060"  # grön
KONTUR = "#ffffff"         # tunn kant runt träffarna
GISSLAN_FARG = "#35589e"   # blå – gisslan och civila (skjut inte!)
GISSLAN_KANT = "#17386c"
TEXT = "#e4ebf1"           # text på den mörka bakgrunden
TEXT_SVAG = "#93a3b2"
YTA = "#2b3946"            # rutor, spår och annat som ligger ovanpå bakgrunden
SKUGGA = "#121a21"         # skugga under tavlorna
START_FARG = "#1e7a4e"     # START-tavlan
KNAPP = "#3f5468"          # övriga knappar
KNAPP_TEXT = "#ffffff"

# ----------------------------------------------------------------------
# Målstorlek
# ----------------------------------------------------------------------
# Alla mål blir större eller mindre med den här faktorn (1.0 = normal storlek).
# Ändras med − och + i kontrollfönstret. I ett kort rum gör mindre mål att det
# känns som att skjuta på längre håll.
_malstorlek = [1.0]


def malstorlek():
    return _malstorlek[0]


def satt_malstorlek(varde):
    _malstorlek[0] = min(1.5, max(0.3, round(varde, 2)))
    return _malstorlek[0]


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


def rita_ruta(c, x0, y0, x1, y1, r, **stil):
    """Rektangel med rundade hörn (radie r)."""
    c.create_polygon(x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0,
                     x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1,
                     x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1,
                     x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0, smooth=True, **stil)


def rita_traff(c, x, y, r, senaste):
    """Markerar en träff. Den senaste är grön med en ring runt."""
    if senaste:
        R = r * 2.4
        c.create_oval(x - R, y - R, x + R, y + R, fill="", outline=SENASTE_TRAFF, width=max(2, r / 3))
        r *= 1.3
    c.create_oval(x - r, y - r, x + r, y + r, fill=START_FARG if senaste else TRAFF,
                  outline=KONTUR, width=2 if senaste else 1)


def avvikelse(x, y, cx, cy, radie):
    """Hur långt från målets mitt skottet hamnade, i målradier (till träffanalysen)."""
    return (x - cx) / radie, (y - cy) / radie


def figur_avvikelse(x, y, cx, cy, skala):
    """Som avvikelse(), räknat från figurens bröst."""
    return avvikelse(x, y, cx, cy + 0.08 * skala, 0.26 * skala)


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


# Ringarna mörknar inåt, från ring 1 till ring 10
RINGFARGER = [f"#{111 - 5 * i:02x}{123 - 5 * i:02x}{135 - 5 * i:02x}" for i in range(10)]


def rita_ringtavla(c, cx, cy, radie, fyllning=MALFARG):
    """Ritar en grå ringtavla med mörka ringlinjer och siffrorna 1–8.
    `fyllning` kan ändras, t.ex. till grått när tavlan inte är aktiv."""
    ringbredd = radie / 10
    typsnitt = (TYPSNITT, -max(8, int(ringbredd * 0.45)), "bold")
    linjebredd = max(1, int(radie / 200))

    s = radie * 0.025
    c.create_oval(cx - radie, cy - radie + s, cx + radie, cy + radie + s * 2, fill=SKUGGA, outline="")

    # Utifrån och in: ring 1 är störst, ring 10 minst
    for ring in range(1, 11):
        r = (11 - ring) * ringbredd
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      fill=RINGFARGER[ring - 1] if fyllning == MALFARG else fyllning,
                      outline=TAVLA_LINJE, width=linjebredd)

        # Siffror i ringarna 1–8 (åt vänster, höger, upp och ner)
        if ring <= 8 and ringbredd >= 12:
            avstand = r - ringbredd / 2
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.create_text(cx + dx * avstand, cy + dy * avstand,
                              text=str(ring), fill=TAVLA_LINJE, font=typsnitt)

    # Litet kryss i mitten
    k = ringbredd * 0.25
    c.create_line(cx - k, cy, cx + k, cy, fill=TAVLA_LINJE, width=linjebredd)
    c.create_line(cx, cy - k, cx, cy + k, fill=TAVLA_LINJE, width=linjebredd)


# ----------------------------------------------------------------------
# 1. Precisionstavla: en stor ringtavla
# ----------------------------------------------------------------------
class Precisionstavla:
    namn = "Precisionstavla"
    poangregler = "Ringarna ger 1–10 poäng: mitten 10, yttersta ringen 1. Utanför tavlan 0."

    def geometri(self, bredd, hojd):
        return bredd / 2, hojd / 2, 0.46 * min(bredd, hojd) * malstorlek()

    def rita(self, c, bredd, hojd, traffar):
        rita_ringtavla(c, *self.geometri(bredd, hojd))

    def sikte(self, x, y, bredd, hojd, tid=None):
        return avvikelse(x, y, *self.geometri(bredd, hojd))

    def poang(self, x, y, bredd, hojd, traffar, tid=None):
        return berakna_poang(x, y, *self.geometri(bredd, hojd))

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# 2. Fyra tavlor: fyra mindre ringtavlor, t.ex. en serie per tavla
# ----------------------------------------------------------------------
class Fyrtavlor:
    namn = "Fyra tavlor"
    poangregler = "Varje tavla har ringarna 1–10. Skottet räknas mot den tavla det träffar. Mellan tavlorna 0."

    def tavlor(self, bredd, hojd):
        """Mittpunkt och radie för de fyra tavlorna (2 x 2)."""
        radie = 0.21 * min(bredd, hojd) * malstorlek()
        dx, dy = radie * 1.15, radie * 1.1
        return [(bredd / 2 + sx * dx, hojd / 2 + sy * dy, radie)
                for sy in (-1, 1) for sx in (-1, 1)]

    def rita(self, c, bredd, hojd, traffar):
        for cx, cy, radie in self.tavlor(bredd, hojd):
            rita_ringtavla(c, cx, cy, radie)

    def sikte(self, x, y, bredd, hojd, tid=None):
        return min((avvikelse(x, y, *t) for t in self.tavlor(bredd, hojd)), key=lambda a: math.hypot(*a))

    def poang(self, x, y, bredd, hojd, traffar, tid=None):
        # Skottet räknas mot den tavla det träffar (bäst poäng)
        return max(berakna_poang(x, y, cx, cy, r) for cx, cy, r in self.tavlor(bredd, hojd))

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# 3. Figurmål: siluett med zonerna 5, 3 och 1
# ----------------------------------------------------------------------
# Figurens form i "figurenheter": figuren är 0,8 enheter hög, (0, 0) mitt på.
# Varje zon = ett huvud (cirkel: mitt-y, radie) och en bål (polygon).
FIGUR_ZONER = [
    # (poäng, huvud, bål)
    (1, (-0.27, 0.11), [(-0.05, -0.19), (0.05, -0.19), (0.075, -0.15), (0.18, -0.12),
                        (0.235, -0.085), (0.26, -0.03), (0.26, 0.39), (0.23, 0.42),
                        (-0.23, 0.42), (-0.26, 0.39), (-0.26, -0.03), (-0.235, -0.085),
                        (-0.18, -0.12), (-0.075, -0.15)]),
    (3, (-0.27, 0.075), [(-0.13, -0.06), (0.13, -0.06), (0.16, -0.03), (0.16, 0.27),
                         (0.13, 0.30), (-0.13, 0.30), (-0.16, 0.27), (-0.16, -0.03)]),
    (5, (-0.27, 0.04), [(-0.06, -0.02), (0.06, -0.02), (0.08, 0.0), (0.08, 0.16),
                        (0.06, 0.18), (-0.06, 0.18), (-0.08, 0.16), (-0.08, 0.0)]),
]
FIGUR_SIFFROR = (("5", 0, 0.08), ("3", 0, 0.24), ("1", 0, 0.37), ("1", 0.21, 0.1))


def rita_figur(c, cx, cy, skala, fyllning=MALFARG):
    """Ritar en figur med mittpunkt (cx, cy). `skala` = pixlar per figurenhet."""
    def till_pixel(px, py):
        return cx + px * skala, cy + py * skala

    for _, (huvud_y, huvud_r), bal in FIGUR_ZONER:
        hx, hy = till_pixel(0, huvud_y)
        r = huvud_r * skala
        c.create_oval(hx - r, hy - r, hx + r, hy + r, fill=fyllning, outline=TAVLA_LINJE, width=2)
        c.create_polygon([till_pixel(*p) for p in bal], fill=fyllning, outline=TAVLA_LINJE, width=2)

    storlek = int(skala * 0.04)
    if storlek >= 9:   # siffrorna bara om de blir läsbara
        typsnitt = (TYPSNITT, -storlek, "bold")
        for text, px, py in FIGUR_SIFFROR:
            c.create_text(*till_pixel(px, py), text=text, fill=TAVLA_LINJE, font=typsnitt)


def figur_poang(x, y, cx, cy, skala):
    """Poäng (5, 3, 1 eller 0) för en träff i (x, y) på en figur med mittpunkt (cx, cy)."""
    for poang, (huvud_y, huvud_r), bal in reversed(FIGUR_ZONER):   # innersta zonen först
        if math.hypot(x - cx, y - (cy + huvud_y * skala)) <= huvud_r * skala:
            return poang
        if punkt_i_polygon(x, y, [(cx + px * skala, cy + py * skala) for px, py in bal]):
            return poang
    return 0


class Figurmal:
    namn = "Figurmål"
    poangregler = "Innersta zonen (bröst och huvud) 5, mellersta 3, yttersta 1. Bredvid figuren 0."

    def placering(self, bredd, hojd):
        """Figurens mittpunkt och skala i pixlar."""
        skala = 1.125 * min(bredd, hojd) * malstorlek()   # 0,8 enheter = 90 % av höjden
        return bredd / 2, hojd / 2 - 0.02 * skala, skala

    def omvandla(self, bredd, hojd):
        """Funktion som räknar om figurenheter till pixlar."""
        cx, cy, skala = self.placering(bredd, hojd)
        return lambda px, py: (cx + px * skala, cy + py * skala), skala

    def rita(self, c, bredd, hojd, traffar):
        rita_figur(c, *self.placering(bredd, hojd))

    def sikte(self, x, y, bredd, hojd, tid=None):
        return figur_avvikelse(x, y, *self.placering(bredd, hojd))

    def poang(self, x, y, bredd, hojd, traffar, tid=None):
        return figur_poang(x, y, *self.placering(bredd, hojd))

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# Gisslan: brottsling (grå) bakom en gisslan (blå)
# ----------------------------------------------------------------------
GISSLAN_STRAFF = -10   # poäng för en träff på gisslan eller en civil


def figur_kontur(cx, cy, skala):
    """Figurens yttre kontur i pixlar: huvud (x, y, radie) och bålens hörn."""
    _, (huvud_y, huvud_r), bal = FIGUR_ZONER[0]
    return ((cx, cy + huvud_y * skala, huvud_r * skala),
            [(cx + px * skala, cy + py * skala) for px, py in bal])


def i_figur(x, y, cx, cy, skala):
    """True om (x, y) ligger någonstans på figuren."""
    (hx, hy, hr), bal = figur_kontur(cx, cy, skala)
    return math.hypot(x - hx, y - hy) <= hr or punkt_i_polygon(x, y, bal)


def rita_civil(c, cx, cy, skala):
    """En blå figur: gisslan eller civil person som inte ska träffas."""
    (hx, hy, hr), bal = figur_kontur(cx, cy, skala)
    c.create_polygon(bal, fill=GISSLAN_FARG, outline=GISSLAN_KANT, width=2)
    c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=GISSLAN_FARG, outline=GISSLAN_KANT,
                  width=2)


def gisslan_placering(cx, cy, skala, sida, tackning):
    """Brottslingens och gisslans (mittpunkt, skala). `sida` = 1 om gisslan står till höger
    om brottslingen, -1 om till vänster. `tackning` = hur långt åt sidan gisslan står,
    i figurenheter: mindre värde = mer av brottslingen är dold = svårare."""
    return (cx, cy, skala), (cx + sida * tackning * skala, cy + 0.05 * skala, 0.95 * skala)


def rita_gisslanscen(c, cx, cy, skala, sida=1, tackning=0.17, fyllning=MALFARG):
    (bx, by, bs), (gx, gy, gs) = gisslan_placering(cx, cy, skala, sida, tackning)
    rita_figur(c, bx, by, bs, fyllning)
    rita_civil(c, gx, gy, gs)
    # Brottslingens pistol mot gisslans huvud
    (hx, hy, hr), _ = figur_kontur(gx, gy, gs)
    x0 = hx + sida * (hr + 0.01 * bs)
    x1 = x0 + sida * 0.10 * bs
    c.create_rectangle(min(x0, x1), hy - 0.03 * bs, max(x0, x1), hy, fill=fyllning, outline="")
    xg = x1 - sida * 0.03 * bs
    c.create_rectangle(min(x1, xg), hy, max(x1, xg), hy + 0.055 * bs, fill=fyllning, outline="")


def gisslanscen_poang(x, y, cx, cy, skala, sida=1, tackning=0.17):
    """Returnerar (poäng, vad som träffades): "gisslan", "brottsling" eller None (bom).
    Gisslan står framför, så den kontrolleras först."""
    (bx, by, bs), (gx, gy, gs) = gisslan_placering(cx, cy, skala, sida, tackning)
    if i_figur(x, y, gx, gy, gs):
        return GISSLAN_STRAFF, "gisslan"
    p = figur_poang(x, y, bx, by, bs)
    return p, ("brottsling" if p else None)


class Gisslan:
    namn = "Gisslan"
    poangregler = "Brottslingen (grå): innersta zonen 5, mellersta 3, yttersta 1. Träff på gisslan (blå) −10."

    def placering(self, bredd, hojd):
        skala = min(1.05 * hojd, 0.8 * bredd) * malstorlek()   # ca 90 % av höjden
        return bredd / 2 - 0.08 * skala, hojd / 2 - 0.035 * skala, skala

    def rita(self, c, bredd, hojd, traffar):
        rita_gisslanscen(c, *self.placering(bredd, hojd))

    def poang(self, x, y, bredd, hojd, traffar, tid=None):
        return gisslanscen_poang(x, y, *self.placering(bredd, hojd))[0]

    def info(self, traffar, tider, bredd, hojd):
        return None


# ----------------------------------------------------------------------
# 4. Fallplåtar: fem plåtar som faller när de träffas, med tidtagning
# ----------------------------------------------------------------------
class Fallplatar:
    namn = "Fallplåtar"
    poangregler = "Varje plåt som faller ger 1 poäng (max 5). Tiden går från första skottet tills sista plåten faller. Tryck R för ny omgång."
    ANTAL = 5

    def platar(self, bredd, hojd):
        """Mittpunkt och radie för varje plåt, på en rad."""
        r = min(bredd / 14, hojd / 8) * malstorlek()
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
                               fill="#4a5866", outline="")
            if i in nere:   # fälld plåt: bara en svag grå kontur
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              fill="", outline="#4f5f6d", width=2, dash=(6, 4))
            else:
                c.create_oval(cx - r, cy - r, cx + r, cy + r,
                              fill=MALFARG, outline=MALFARG, width=3)
                k = r * 0.86   # fasad kant
                c.create_oval(cx - k, cy - k, cx + k, cy + k, fill=RINGFARGER[4], outline="")
        c.create_line(bredd * 0.05, hojd * 0.85, bredd * 0.95, hojd * 0.85, fill="#4a5866",
                      width=max(3, int(hojd / 90)), capstyle="round")

    def poang(self, x, y, bredd, hojd, traffar, tid=None):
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


# De fasta målen. Övningar och spel finns i ovningar.py, och hela listan
# (i den ordning knappen "Byt mål" går igenom dem) i maltavla.py.
FASTA_MAL = [Precisionstavla(), Fyrtavlor(), Figurmal(), Gisslan()]
# (Fallplåtar används som övning med START-tavla, se ovningar.py)
