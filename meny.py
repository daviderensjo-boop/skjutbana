"""
Menyn på duken: välj mål genom att skjuta.

En MENY-knapp visas nere till vänster på målet när ingen övning pågår. Ett skott
på den öppnar menyn, och ett skott på en ruta väljer det målet. TILLBAKA stänger
menyn utan att något nollställs. Här finns också topplistan, valet av skytt och
tangentbordet där man skjuter in ett nytt namn.

Samma färgregel som i malen.py: rita aldrig rött, orange, gult, brunt eller lila,
och inga stora ljusa ytor.
"""

import math

from malen import (BAKGRUND, GISSLAN_FARG, KNAPP, KNAPP_TEXT, SENASTE_TRAFF, START_FARG, MALFARG, TEXT, TEXT_SVAG,
                   RINGFARGER, TAVLA_LINJE, rita_traff,
                   TYPSNITT, YTA, figur_kontur, rita_ruta)
from realistiska import rita_papp, rita_stal
from rorliga import PELARE_FARG, rita_anka
from statistik import MAX_AVVIKELSE, MINST_SKOTT, medel
from topplista import GAST, MAX_NAMN

KOLUMNER = 5
IKON = "#74818d"   # ikoner på knapparna
# Val som inte är mål, namn eller bokstäver
TILLBAKA, TOPPLISTA, SKYTT, NY = "<tillbaka>", "<topplista>", "<skytt>", "<ny>"
FORRA, NASTA, RADERA, KLAR = "<förra>", "<nästa>", "<radera>", "<klar>"
VS, RETUR, BYT_SPEL, AVSLUTA = "<vs>", "<retur>", "<byt spel>", "<avsluta>"
ANALYS, STATISTIK, REPRIS = "<analys>", "<statistik>", "<repris>"
TAVLA, TURNERING, LAG, FORTSATT = "<tävla>", "<turnering>", "<lag>", "<fortsätt>"


def meny_knapp(bredd, hojd):
    """Mittpunkt och radie för MENY-knappen."""
    r = hojd * 0.075
    return hojd * 0.03 + r, hojd * 0.84, r


def i_meny_knapp(x, y, bredd, hojd):
    cx, cy, r = meny_knapp(bredd, hojd)
    return math.hypot(x - cx, y - cy) <= r


def rita_meny_knapp(c, bredd, hojd):
    cx, cy, r = meny_knapp(bredd, hojd)
    c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=KNAPP, outline="")
    for i in range(3):   # tre streck
        y = cy - r * (0.5 - 0.2 * i)
        c.create_line(cx - r * 0.35, y, cx + r * 0.35, y, fill=KNAPP_TEXT, width=max(2, int(r / 13)))
    c.create_text(cx, cy + r * 0.32, text="MENY", fill=KNAPP_TEXT,
                  font=(TYPSNITT, -int(r * 0.42), "bold"))


def analys_knapp(bredd, hojd):
    """Mittpunkt och radie för ANALYS-knappen, ovanför MENY."""
    cx, cy, r = meny_knapp(bredd, hojd)
    return cx, cy - 2.25 * r, r


def i_analys_knapp(x, y, bredd, hojd):
    cx, cy, r = analys_knapp(bredd, hojd)
    return math.hypot(x - cx, y - cy) <= r


def rita_analys_knapp(c, bredd, hojd):
    cx, cy, r = analys_knapp(bredd, hojd)
    c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=KNAPP, outline="")
    s = r * 0.3
    c.create_oval(cx - s, cy - r * 0.3 - s, cx + s, cy - r * 0.3 + s, outline=KNAPP_TEXT, width=2)
    for dx, dy in ((1, 0), (0, 1)):
        c.create_line(cx - dx * s * 1.4, cy - r * 0.3 - dy * s * 1.4, cx + dx * s * 1.4,
                      cy - r * 0.3 + dy * s * 1.4, fill=KNAPP_TEXT, width=2)
    c.create_text(cx, cy + r * 0.4, text="ANALYS", fill=KNAPP_TEXT,
                  font=(TYPSNITT, -int(r * 0.34), "bold"))


def topp_knapp(bredd, hojd):
    """Mittpunkt och radie för TOPPLISTA-knappen, ovanför den lilla START-tavlan."""
    r = hojd * 0.08
    return bredd - r - hojd * 0.04, hojd * 0.69, r


def i_topp_knapp(x, y, bredd, hojd):
    cx, cy, r = topp_knapp(bredd, hojd)
    return math.hypot(x - cx, y - cy) <= r


def rita_topp_knapp(c, bredd, hojd, plats=None):
    """`plats` = placeringen för omgången som just avslutades, om den kom med på listan."""
    cx, cy, r = topp_knapp(bredd, hojd)
    c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=KNAPP, outline="")
    if plats:
        c.create_text(cx, cy - r * 0.22, text=f"Plats {plats}", fill=KNAPP_TEXT,
                      font=(TYPSNITT, -int(r * 0.42), "bold"))
    else:
        rita_pall(c, cx, cy - r * 0.25, r * 0.36, IKON)
    c.create_text(cx, cy + r * 0.38, text="TOPPLISTA", fill=KNAPP_TEXT,
                  font=(TYPSNITT, -int(r * 0.27), "bold"))


def rutnat(platser, kolumner, rader, bredd, hojd):
    """Rutor som (val, x0, y0, x1, y1). `platser` = lista med (val, plats i rutnätet)."""
    kant, topp, mellan = hojd * 0.04, hojd * 0.17, hojd * 0.03
    b = (bredd - 2 * kant - (kolumner - 1) * mellan) / kolumner
    h = (hojd - topp - kant - (rader - 1) * mellan) / rader
    lista = []
    for val, plats in platser:
        rad, kolumn = divmod(plats, kolumner)
        x0, y0 = kant + kolumn * (b + mellan), topp + rad * (h + mellan)
        lista.append((val, x0, y0, x0 + b, y0 + h))
    return lista


def rutor(antal, bredd, hojd):
    """Målmenyn: ett nummer per mål, och sist tävlingarna, topplistan, skytten och TILLBAKA."""
    rader = math.ceil((antal + 5) / KOLUMNER)
    sist = rader * KOLUMNER - 1
    platser = [(nr, nr) for nr in range(antal)]
    platser += [(TOPPLISTA, sist - 2), (SKYTT, sist - 1), (TILLBAKA, sist)]
    lista = rutnat(platser + [(TAVLA, sist - 4), (TAVLA, sist - 3)], KOLUMNER, rader, bredd, hojd)
    hoger, vanster = lista.pop(), lista.pop()   # TAVLA är dubbelt så bred
    return lista + [vanster[:3] + hoger[3:]]


def spel_rutor(spel, bredd, hojd):
    """Välj spel till VS. `spel` = målens nummer."""
    return rutnat([(nr, i) for i, nr in enumerate(spel)] + [(TILLBAKA, 14)], 5, 3, bredd, hojd)


def skytt_rutor(skyttar, bredd, hojd, statistik=False):
    """Välj skytt: de senast använda skyttarna, gäst, ny skytt och TILLBAKA.
    `statistik` = visa även rutan som öppnar statistiken."""
    platser = [(namn, i) for i, namn in enumerate(skyttar[:12 if statistik else 13])]
    if statistik:
        platser.append((STATISTIK, 12))
    return rutnat(platser + [(GAST, 13), (NY, 14), (TILLBAKA, 15)], 4, 4, bredd, hojd)


def bokstav_rutor(bredd, hojd):
    """Tangentbordet där man skjuter in ett namn."""
    val = list("ABCDEFGHIJKLMNOPQRSTUVWXYZÅÄÖ") + [RADERA, TILLBAKA, KLAR]
    return rutnat([(v, i) for i, v in enumerate(val)], 8, 4, bredd, hojd)


def topplista_rutor(bredd, hojd):
    return knapprad((FORRA, NASTA, TILLBAKA), bredd, hojd)


def tavla_rutor(bredd, hojd):
    """Välj sorts tävling: tre stora rutor, och TILLBAKA längst ner till höger."""
    rutor_ = [(val, x0, hojd * 0.2, x1, hojd * 0.78)
              for val, x0, _, x1, _ in knapprad((VS, TURNERING, LAG), bredd, hojd)]
    return rutor_ + knapprad((None, None, TILLBAKA), bredd, hojd)[2:]


def tavling_skytt_rutor(skyttar, bredd, hojd):
    """Välj flera skyttar till en turnering eller ett lag."""
    platser = [(namn, i) for i, namn in enumerate(skyttar[:13])]
    return rutnat(platser + [(NY, 13), (KLAR, 14), (TILLBAKA, 15)], 4, 4, bredd, hojd)


def tavling_rutor(klar, bredd, hojd):
    """Knapparna under tabellen."""
    if klar:
        return vs_resultat_rutor(bredd, hojd)
    a, b, sist = knapprad((FORTSATT, None, AVSLUTA), bredd, hojd)
    return [a[:3] + b[3:], sist]


def analys_rutor(bredd, hojd):
    return knapprad((REPRIS, STATISTIK, TILLBAKA), bredd, hojd)


def vs_resultat_rutor(bredd, hojd):
    return knapprad((RETUR, BYT_SPEL, AVSLUTA), bredd, hojd)


def knapprad(val_, bredd, hojd):
    """Tre knappar längst ner."""
    kant, mellan = hojd * 0.04, hojd * 0.03
    b = (bredd - 2 * kant - 2 * mellan) / 3
    return [(val, kant + i * (b + mellan), hojd * 0.84, kant + i * (b + mellan) + b, hojd * 0.96)
            for i, val in enumerate(val_)]


def vilken_ruta(x, y, rutor_):
    """Rutans val, eller None om skottet hamnade mellan rutorna."""
    for val, x0, y0, x1, y1 in rutor_:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return val
    return None


def rita_pall(c, x, y, s, farg=MALFARG):
    """Prispall."""
    for dx, topp in ((-0.68, -0.1), (0, -0.8), (0.68, 0.25)):
        c.create_rectangle(x + (dx - 0.31) * s, y + topp * s, x + (dx + 0.31) * s, y + 0.9 * s,
                           fill=farg, outline="")


def ring(c, x, y, r):
    for andel, farg in ((1, MALFARG), (0.68, YTA), (0.52, MALFARG), (0.2, YTA)):
        k = r * andel
        c.create_oval(x - k, y - k, x + k, y + k, fill=farg, outline="")


def siluett(c, x, y, s, farg=MALFARG):
    (hx, hy, hr), bal = figur_kontur(x, y, 2.4 * s)
    c.create_polygon([k for p in bal for k in p], fill=farg, outline=YTA)
    c.create_oval(hx - hr, hy - hr, hx + hr, hy + hr, fill=farg, outline=YTA)


def rita_ikon(c, namn, x, y, s):
    """Liten bild av målet med mittpunkt (x, y) och ungefär höjden 2 * s."""
    if namn == "Fyra tavlor":
        for dx in (-0.53, 0.53):
            for dy in (-0.53, 0.53):
                ring(c, x + dx * s, y + dy * s, 0.47 * s)
    elif namn == "Figurmål":
        siluett(c, x, y, s)
    elif namn == "Gisslan":
        siluett(c, x - 0.25 * s, y, s)
        siluett(c, x + 0.25 * s, y + 0.1 * s, 0.9 * s, GISSLAN_FARG)
    elif namn == "Fallplåtar":
        for dx in (-1.1, 0, 1.1):
            c.create_line(x + dx * s, y, x + dx * s, y + s, fill=TEXT_SVAG, width=max(2, s / 8))
            c.create_oval(x + (dx - 0.48) * s, y - 0.8 * s, x + (dx + 0.48) * s, y + 0.16 * s,
                          fill=MALFARG, outline="")
    elif namn == "Duell":   # tavlan framvänd och från kanten
        ring(c, x - 0.45 * s, y, 0.9 * s)
        c.create_rectangle(x + 0.95 * s, y - 0.9 * s, x + 1.1 * s, y + 0.9 * s, fill=MALFARG,
                           outline="")
    elif namn == "Snabbserier":   # fem skott
        for i in range(5):
            h = (0.5 + 0.1 * i) * s
            x0 = x + (i - 2) * 0.55 * s
            rita_ruta(c, x0 - 0.17 * s, y - h, x0 + 0.17 * s, y + 0.9 * s, 0.14 * s,
                      fill=MALFARG, outline="")
    elif namn == "Fältstationer":
        for dx in (-1.15, 0, 1.15):
            siluett(c, x + dx * s, y, 0.8 * s)
    elif namn == "Gisslansituation":   # sikte på brottslingen
        siluett(c, x - 0.25 * s, y, s)
        siluett(c, x + 0.3 * s, y + 0.1 * s, 0.9 * s, GISSLAN_FARG)
        hx, hy, r = x - 0.25 * s, y - 0.65 * s, 0.45 * s
        bred = max(2, s / 10)
        c.create_oval(hx - r, hy - r, hx + r, hy + r, fill="", outline=SENASTE_TRAFF, width=bred)
        c.create_line(hx - 1.4 * r, hy, hx - 0.6 * r, hy, fill=SENASTE_TRAFF, width=bred)
        c.create_line(hx + 0.6 * r, hy, hx + 1.4 * r, hy, fill=SENASTE_TRAFF, width=bred)
    elif namn == "Reaktionsspel":   # blixt
        form = [(0.2, -1), (-0.6, 0.15), (-0.05, 0.15), (-0.2, 1), (0.6, -0.2), (0.05, -0.2)]
        c.create_polygon([k for dx, dy in form for k in (x + dx * s, y + dy * s)],
                         fill=MALFARG, outline="")
    elif namn == "Löpande tavla":
        ring(c, x + 0.4 * s, y, 0.9 * s)
        for dy, langd in ((-0.45, 0.6), (0, 0.9), (0.45, 0.6)):
            c.create_line(x - 0.7 * s - langd * s, y + dy * s, x - 0.7 * s, y + dy * s,
                          fill=TEXT_SVAG, width=max(2, s / 8), capstyle="round")
    elif namn == "Tivoli":
        rita_anka(c, x - 0.05 * s, y + 0.25 * s, 1.9 * s, 1)
    elif namn == "Gatan":
        siluett(c, x - 0.25 * s, y, s)
        c.create_rectangle(x + 0.05 * s, y - s, x + 0.9 * s, y + s, fill=PELARE_FARG, outline="")
    elif namn == "Rensa huset":
        c.create_polygon(x - 1.15 * s, y - 0.1 * s, x, y - s, x + 1.15 * s, y - 0.1 * s, fill=MALFARG,
                         outline="")
        c.create_rectangle(x - 0.85 * s, y - 0.12 * s, x + 0.85 * s, y + 0.95 * s, fill=MALFARG, outline="")
        c.create_rectangle(x - 0.25 * s, y + 0.2 * s, x + 0.25 * s, y + 0.95 * s, fill=YTA, outline="")
    elif namn == "Dynamiskt skytte":
        rita_papp(c, x - 0.45 * s, y - 0.2 * s, 1.5 * s, MALFARG)
        rita_stal(c, x + 0.6 * s, y + 0.25 * s, 1.4 * s, MALFARG)
    else:
        ring(c, x, y, s)


def rita_rubrik(c, bredd, hojd, text, hjalp):
    kant = hojd * 0.04
    c.create_text(kant, hojd * 0.085, anchor="w", text=text, fill=TEXT,
                  font=(TYPSNITT, -int(hojd / 12), "bold"))
    c.create_text(bredd - kant, hojd * 0.095, anchor="e", text=hjalp, fill=TEXT_SVAG,
                  font=(TYPSNITT, -int(hojd / 26)))


def rita_textruta(c, hojd, ruta, text, vald=False, fyllning=YTA, farg=TEXT, ikon=False):
    """En ruta med text i mitten, eller längst ner om rutan har en ikon."""
    _, x0, y0, x1, y1 = ruta
    rita_ruta(c, x0, y0, x1, y1, hojd * 0.025, fill=fyllning,
              outline=SENASTE_TRAFF if vald else fyllning, width=max(3, int(hojd / 110)))
    # Texten krymps så att även långa namn får plats i rutan
    storlek = max(8, int(min(hojd / (27 if ikon else 22), (x1 - x0) * 0.92 / (0.68 * len(text)))))
    c.create_text((x0 + x1) / 2, y0 + (0.83 if ikon else 0.5) * (y1 - y0), text=text, fill=farg,
                  font=(TYPSNITT, -storlek, "bold"))


def rita_meny(c, bredd, hojd, namn, vald, skytt):
    """Ritar menyn. `namn` är målens namn, `vald` numret på målet som används nu."""
    rita_rubrik(c, bredd, hojd, "Välj mål", "Skjut på en ruta")
    for ruta in rutor(len(namn), bredd, hojd):
        val, x0, y0, x1, y1 = ruta
        x, y, s = (x0 + x1) / 2, y0 + 0.39 * (y1 - y0), 0.27 * (y1 - y0)
        if val == TILLBAKA:
            rita_textruta(c, hojd, ruta, "←  Tillbaka", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif val == TAVLA:
            rita_textruta(c, hojd, ruta, "VS och tävling", fyllning=START_FARG, farg=KNAPP_TEXT, ikon=True)
            siluett(c, x - 1.7 * s, y, s, IKON)
            siluett(c, x + 1.7 * s, y, s, IKON)
            c.create_text(x, y, text="VS", fill=KNAPP_TEXT, font=(TYPSNITT, -int(1.3 * s), "bold"))
        elif val == TOPPLISTA:
            rita_textruta(c, hojd, ruta, "Topplista", fyllning=KNAPP, farg=KNAPP_TEXT, ikon=True)
            rita_pall(c, x, y, s, IKON)
        elif val == SKYTT:
            rita_textruta(c, hojd, ruta, f"Skytt: {skytt}", fyllning=KNAPP, farg=KNAPP_TEXT,
                          ikon=True)
            siluett(c, x, y, s, IKON)
        else:
            rita_textruta(c, hojd, ruta, namn[val], vald=val == vald, ikon=True)
            rita_ikon(c, namn[val], x, y, s)


def rita_tavla(c, bredd, hojd):
    """Val mellan VS, turnering och lag."""
    rita_rubrik(c, bredd, hojd, "VS och tävling", "En pistol räcker, ni turas om")
    for ruta in tavla_rutor(bredd, hojd):
        val, x0, y0, x1, y1 = ruta
        if val == TILLBAKA:
            rita_textruta(c, hojd, ruta, "←  Tillbaka", fyllning=KNAPP, farg=KNAPP_TEXT)
            continue
        namn, rad = {VS: ("VS", "2 skyttar"), TURNERING: ("Turnering", "3–8 skyttar med slutspel"),
                     LAG: ("Lag", "2 mot 2 upp till 4 mot 4")}[val]
        x, y, s = (x0 + x1) / 2, y0 + 0.34 * (y1 - y0), hojd * 0.075
        rita_ruta(c, x0, y0, x1, y1, hojd * 0.03, fill=YTA, outline="")
        if val == TURNERING:
            rita_pall(c, x, y, 1.3 * s)
        else:
            for i in range(1 if val == VS else 2):
                siluett(c, x - (1.0 + 0.8 * i) * s, y - 0.15 * i * s, s)
                siluett(c, x + (1.0 + 0.8 * i) * s, y - 0.15 * i * s, s, GISSLAN_FARG)
        c.create_text(x, y0 + 0.68 * (y1 - y0), text=namn, fill=TEXT,
                      font=(TYPSNITT, -int(hojd / 14), "bold"))
        c.create_text(x, y0 + 0.86 * (y1 - y0), text=rad, fill=TEXT_SVAG,
                      font=(TYPSNITT, -int(min(hojd / 28, (x1 - x0) / (0.6 * len(rad))))))


def rita_tavling_skyttar(c, bredd, hojd, skyttar, lag, turnering, redo):
    """`lag` = valda skyttar: en lista för en turnering, två för lag."""
    if turnering:
        hjalp = f"{len(lag[0])} valda  ·  välj 3–8 skyttar"
    else:
        hjalp = f"Lag 1: {len(lag[0])}   Lag 2: {len(lag[1])}   ·   lika många, minst 2"
    rita_rubrik(c, bredd, hojd, "Turnering" if turnering else "Lag", hjalp)
    for ruta in tavling_skytt_rutor(skyttar, bredd, hojd):
        val, x0, y0, x1, y1 = ruta
        if val == TILLBAKA:
            rita_textruta(c, hojd, ruta, "←  Tillbaka", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif val == NY:
            rita_textruta(c, hojd, ruta, "+  Ny skytt", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif val == KLAR:
            rita_textruta(c, hojd, ruta, "Klar", fyllning=START_FARG if redo else YTA,
                          farg=KNAPP_TEXT if redo else TEXT_SVAG)
        else:
            nr = next((i for i, l in enumerate(lag) if val in l), None)
            rita_textruta(c, hojd, ruta, val, farg=TEXT if nr is None else KNAPP_TEXT,
                          fyllning=YTA if nr is None else (START_FARG, GISSLAN_FARG)[nr])
            if nr is not None:
                c.create_text(x0 + 0.02 * hojd, y0 + 0.015 * hojd, anchor="nw", fill=KNAPP_TEXT,
                              text="✓" if turnering else f"Lag {nr + 1}",
                              font=(TYPSNITT, -int(hojd / 34), "bold"))


def rita_tavling_knappar(c, bredd, hojd, klar, fortsatt):
    for ruta in tavling_rutor(klar, bredd, hojd):
        text = {RETUR: "En gång till", BYT_SPEL: "Byt spel", AVSLUTA: "Avsluta",
                FORTSATT: fortsatt}[ruta[0]]
        rita_textruta(c, hojd, ruta, text, fyllning=START_FARG if ruta[0] in (RETUR, FORTSATT) else KNAPP,
                      farg=KNAPP_TEXT)


def rita_turnering(c, bredd, hojd, t, malnamn):
    """Tabellen från grundomgången till vänster och slutspelet till höger."""
    rita_rubrik(c, bredd, hojd, f"{t.vinnare(t.final)} vann turneringen!" if t.avgjord else "Turnering",
                malnamn)
    kant, mitt, rad = hojd * 0.04, bredd * 0.46, hojd * 0.071
    fet, liten = (TYPSNITT, -int(hojd / 27), "bold"), (TYPSNITT, -int(hojd / 32))
    c.create_text(kant, hojd * 0.19, anchor="w", text="Grundomgång", fill=TEXT_SVAG, font=liten)
    vidare = 4 if len(t.skyttar) >= 4 else 2
    for i, namn in enumerate(t.grund.placering()):
        y = hojd * 0.255 + i * rad
        med = i < vidare
        rita_ruta(c, kant, y - 0.46 * rad, mitt, y + 0.46 * rad, hojd * 0.012,
                  fill=KNAPP if med else YTA, outline="")
        farg = KNAPP_TEXT if med else TEXT_SVAG
        c.create_text(kant + hojd * 0.05, y, anchor="e", text=str(i + 1), fill=farg, font=fet)
        c.create_text(kant + hojd * 0.08, y, anchor="w", text=namn, fill=farg, font=fet)
        c.create_text(mitt - hojd * 0.02, y, anchor="e", text=t.grund.resultat[namn][1], fill=farg,
                      font=fet)
    # Slutspelet: semifinalerna staplade och finalen under
    v, h = bredd * 0.5, bredd - kant
    matcher = t.semi + [t.final] if t.semi else [t.final]
    for i, m in enumerate(matcher):
        y = hojd * (0.19 + 0.21 * i)
        c.create_text(v, y, anchor="w", text=m.namn if m else "Final", fill=TEXT_SVAG, font=liten)
        for j in range(2):
            namn = m.skyttar[1 - j] if m else "?"
            res = m.resultat.get(namn) if m else None
            vann = bool(m and m.klar and t.vinnare(m) == namn)
            yy = y + hojd * 0.062 + j * rad
            rita_ruta(c, v, yy - 0.46 * rad, h, yy + 0.46 * rad, hojd * 0.012,
                      fill=START_FARG if vann else YTA, outline="")
            farg = KNAPP_TEXT if vann else TEXT
            c.create_text(v + hojd * 0.03, yy, anchor="w", text=namn, fill=farg, font=fet)
            if res:
                c.create_text(h - hojd * 0.02, yy, anchor="e", text=res[1], fill=farg, font=fet)
    fortsatt = "" if t.avgjord else f"{t.nu.namn}:  {t.nu.skyttar[1]} mot {t.nu.skyttar[0]}"
    rita_tavling_knappar(c, bredd, hojd, t.avgjord, fortsatt)


def rita_lagresultat(c, bredd, hojd, t, malnamn):
    vinnare = t.vinnare
    rita_rubrik(c, bredd, hojd, "Oavgjort!" if vinnare is None else f"{t.LAG[vinnare]} vann!", malnamn)
    b, y0, y1 = bredd * 0.4, hojd * 0.18, hojd * 0.72
    fet = (TYPSNITT, -int(hojd / 26), "bold")
    for i, mitt in enumerate((hojd * 0.04 + b / 2, bredd - hojd * 0.04 - b / 2)):
        vann = i == vinnare
        farg = KNAPP_TEXT if vann else TEXT
        rita_ruta(c, mitt - b / 2, y0, mitt + b / 2, y1, hojd * 0.03, fill=START_FARG if vann else YTA,
                  outline="")
        c.create_text(mitt, hojd * 0.235, text=t.LAG[i] + ("  ·  VINNARE" if vann else ""), fill=farg,
                      font=fet)
        text = t.mal.lag_text(t.summa(i))
        c.create_text(mitt, hojd * 0.35, text=text, fill=farg,
                      font=(TYPSNITT, -int(min(hojd / 7, b * 0.9 / (0.68 * len(text)))), "bold"))
        for k, namn in enumerate(t.lag[i]):
            y = hojd * (0.48 + 0.062 * k)
            c.create_text(mitt - b * 0.42, y, anchor="w", text=namn, fill=farg, font=fet)
            c.create_text(mitt + b * 0.42, y, anchor="e", text=t.mal.lag_text(t.resultat[namn]),
                          fill=farg, font=fet)
    c.create_text(bredd / 2, hojd * 0.42, text="VS", fill=TEXT_SVAG,
                  font=(TYPSNITT, -int(hojd / 14), "bold"))
    a, b_ = t.stallning()
    c.create_text(bredd / 2, hojd * 0.78, text=f"Ställning:  Lag 1  {a} – {b_}  Lag 2", fill=TEXT, font=fet)
    rita_tavling_knappar(c, bredd, hojd, True, "")


def komma(tal, decimaler=1):
    return f"{tal:.{decimaler}f}".replace(".", ",")


def rita_skottbild(c, bredd, hojd, traffar, avvikelser, analys, antal):
    """Vänstra halvan av analysen: de `antal` första skotten på en tavla, eller på en
    förminskad duk om målet inte har någon mitt att mäta från."""
    if analys:
        # Zooma in så att träffbilden fyller rutan, men visa alltid minst de fyra innersta ringarna
        inom = [a if a and math.hypot(*a) <= MAX_AVVIKELSE else None for a in avvikelser]
        langst = max(max(abs(a[0]), abs(a[1])) for a in inom if a)
        cx, cy, halv = hojd * 0.40, hojd * 0.49, hojd * 0.32
        R = halv / max(0.4, langst * 1.15)   # tavlans radie i pixlar
        yttersta = next((i for i in range(10) if (10 - i) * R / 10 <= halv), 9)
        c.create_rectangle(cx - halv, cy - halv, cx + halv, cy + halv, outline="",
                           fill=RINGFARGER[yttersta - 1] if yttersta else YTA)
        for i in range(yttersta, 10):
            k = (10 - i) * R / 10
            c.create_oval(cx - k, cy - k, cx + k, cy + k, fill=RINGFARGER[i], outline=TAVLA_LINJE)
            if i < 9:
                c.create_text(cx, cy - k + R / 20, text=str(i + 1), fill=TAVLA_LINJE,
                              font=(TYPSNITT, -max(8, int(min(R / 24, hojd / 34))), "bold"))
        punkter = [(cx + a[0] * R, cy + a[1] * R) if a else None for a in inom]
        if antal == len(traffar):   # medelträffen: kryss, med spridningen som ring
            mx, my = cx + analys["mitt"][0] * R, cy + analys["mitt"][1] * R
            s = max(analys["spridning"] * R, hojd * 0.03)
            c.create_oval(mx - s, my - s, mx + s, my + s, fill="", outline=TEXT, width=2, dash=(6, 4))
            c.create_line(mx - s, my, mx + s, my, fill=TEXT, width=2)
            c.create_line(mx, my - s, mx, my + s, fill=TEXT, width=2)
    else:
        b = hojd * 0.74
        h = b * hojd / bredd
        x0, y0 = hojd * 0.04, hojd * 0.49 - h / 2
        c.create_rectangle(x0, y0, x0 + b, y0 + h, fill=YTA, outline="")
        punkter = [(x0 + u * b, y0 + v * h) for u, v, _ in traffar]
    r = hojd / 60
    for i, p in enumerate(punkter[:antal]):
        if p:
            rita_traff(c, *p, r, i == antal - 1)
            c.create_text(*p, text=str(i + 1), fill=KNAPP_TEXT, font=(TYPSNITT, -int(1.25 * r), "bold"))


def rita_analys(c, bredd, hojd, malnamn, skytt, traffar, avvikelser, analys, pauser, reaktion,
                repris=None):
    """`repris` = antal skott som visas just nu, eller None för hela analysen."""
    rita_rubrik(c, bredd, hojd, "Repris" if repris else "Träffanalys", f"{malnamn}  ·  {skytt}")
    n = len(traffar)
    rita_skottbild(c, bredd, hojd, traffar, avvikelser, analys, repris or n)
    v, h = hojd * 0.86, bredd - hojd * 0.04
    fet, liten = (TYPSNITT, -int(hojd / 26), "bold"), (TYPSNITT, -int(hojd / 30))
    if repris:
        _, _, p = traffar[repris - 1]
        c.create_text(v, hojd * 0.20, anchor="nw", text=f"Skott {repris} av {n}", fill=TEXT_SVAG, font=liten)
        c.create_text(v, hojd * 0.24, anchor="nw", text=f"{p} poäng".replace("-", "−"), fill=TEXT,
                      font=(TYPSNITT, -int(hojd / 12), "bold"))
        for rad, i in enumerate(range(max(0, repris - 8), repris)):
            y = hojd * (0.40 + 0.05 * rad)
            farg = SENASTE_TRAFF if i == repris - 1 else TEXT
            c.create_text(v + hojd * 0.04, y, anchor="e", text=str(i + 1), fill=TEXT_SVAG, font=liten)
            c.create_text(v + hojd * 0.12, y, anchor="e", text=str(traffar[i][2]).replace("-", "−"),
                          fill=farg, font=fet)
            tid = "första skottet" if pauser[i] is None else f"+{komma(pauser[i], 2)} s"
            c.create_text(v + hojd * 0.16, y, anchor="w", text=tid, fill=TEXT_SVAG, font=liten)
    else:
        if analys is None:
            text, hjalp = "Så här sköt du", "Målet har ingen mitt att mäta från, så bara platserna visas."
        elif analys["antal"] < MINST_SKOTT:
            text, hjalp = "För få skott", f"Skjut minst {MINST_SKOTT} skott för att se om du drar åt något håll."
        elif analys["dragning"]:
            text = f"Du skjuter {analys['dragning']}"
            hjalp = "Gäller det alla som skjuter? Då är det troligen kalibreringen: tryck K och gör om den."
        else:
            text, hjalp = "Ingen tydlig dragning", "Skotten ligger jämnt runt mitten."
        t = c.create_text(v, hojd * 0.19, anchor="nw", text=text, fill=TEXT, width=h - v,
                          font=(TYPSNITT, -int(hojd / 17), "bold"))
        y = c.bbox(t)[3] + hojd * 0.01
        t = c.create_text(v, y, anchor="nw", text=hjalp, fill=TEXT_SVAG, width=h - v, font=liten)
        y = max(c.bbox(t)[3] + hojd * 0.05, hojd * 0.42)
        traff = sum(p > 0 for *_, p in traffar)
        rader = [("Träffar", f"{traff} av {n}  ({traff / n:.0%})".replace("%", " %"))]
        if analys:
            rader += [("Medelträff från mitten", f"{komma(10 * analys['avstand'])} ringar"),
                      ("Spridning", f"{komma(10 * analys['spridning'])} ringar")]
        if reaktion is not None:
            rader.append(("Tid till första skottet", f"{komma(reaktion, 2)} s"))
        mellan = medel([p for p in pauser if p is not None])
        if mellan is not None:
            rader.append(("Tid mellan skotten", f"{komma(mellan, 2)} s"))
        for etikett, varde in rader:
            c.create_text(v, y, anchor="w", text=etikett, fill=TEXT_SVAG, font=liten)
            c.create_text(h, y, anchor="e", text=varde, fill=TEXT, font=fet)
            c.create_line(v, y + hojd * 0.034, h, y + hojd * 0.034, fill=YTA, width=2)
            y += hojd * 0.07
    for ruta in analys_rutor(bredd, hojd):
        text = {REPRIS: "Repris", STATISTIK: "Statistik", TILLBAKA: "←  Tillbaka"}[ruta[0]]
        rita_textruta(c, hojd, ruta, text, fyllning=START_FARG if ruta[0] == REPRIS else KNAPP,
                      farg=KNAPP_TEXT)


def rita_statistik(c, bredd, hojd, mal, skytt, omgangar):
    """Nyckeltal och en kurva över de 20 senaste omgångarna."""
    rita_rubrik(c, bredd, hojd, f"Statistik  ·  {skytt}", mal.namn)
    kant, mellan = hojd * 0.04, hojd * 0.02
    liten = (TYPSNITT, -int(hojd / 34))
    if not omgangar:
        c.create_text(bredd / 2, hojd * 0.48, text="Inga omgångar än", fill=TEXT_SVAG,
                      font=(TYPSNITT, -int(hojd / 18)))
    else:
        varden = [o["varde"] for o in omgangar]
        basta = max(varden) if mal.hogst_vinner else min(varden)
        snitt, forra = medel(varden[-5:]), medel(varden[-10:-5])
        trend = "senaste 5"
        if len(varden) >= 10 and mal.lag_text(snitt) != mal.lag_text(forra):
            battre = (snitt > forra) == mal.hogst_vinner
            trend = f"{'▲' if battre else '▼'} förut {mal.lag_text(forra)}"
        skott = sum(o["skott"] for o in omgangar)
        reaktion = medel([o["reaktion"] for o in omgangar[-5:] if o["reaktion"] is not None])
        rutor_ = [("Omgångar", str(len(omgangar)), f"{skott} skott"), ("Bästa", mal.lag_text(basta), ""),
                  ("Snitt", mal.lag_text(snitt), trend),
                  ("Träffprocent", f"{sum(o['traffar'] for o in omgangar) / skott:.0%}".replace("%", " %")
                   if skott else "–", "alla omgångar"),
                  ("Till första skott", "–" if reaktion is None else f"{komma(reaktion, 2)} s", "senaste 5")]
        b = (bredd - 2 * kant - 4 * mellan) / 5
        for i, (etikett, varde, under) in enumerate(rutor_):
            x, y = kant + i * (b + mellan), hojd * 0.17
            rita_ruta(c, x, y, x + b, y + hojd * 0.19, hojd * 0.02, fill=YTA, outline="")
            c.create_text(x + hojd * 0.02, y + hojd * 0.035, anchor="w", text=etikett, fill=TEXT_SVAG, font=liten)
            c.create_text(x + hojd * 0.02, y + hojd * 0.095, anchor="w", text=varde, fill=TEXT,
                          font=(TYPSNITT, -int(min(hojd / 16, (b - hojd * 0.04) / (0.62 * len(varde)))), "bold"))
            if under:
                c.create_text(x + hojd * 0.02, y + hojd * 0.155, anchor="w", text=under, fill=TEXT_SVAG,
                              font=(TYPSNITT, -int(min(hojd / 36, (b - hojd * 0.04) / (0.56 * len(under))))))
        rita_kurva(c, bredd, hojd, mal, omgangar[-20:])
    for ruta in topplista_rutor(bredd, hojd):
        text = {FORRA: "←  Förra spelet", NASTA: "Nästa spel  →", TILLBAKA: "Tillbaka"}[ruta[0]]
        tillbaka = ruta[0] == TILLBAKA
        rita_textruta(c, hojd, ruta, text, fyllning=KNAPP if tillbaka else YTA,
                      farg=KNAPP_TEXT if tillbaka else TEXT)


def rita_kurva(c, bredd, hojd, mal, omgangar):
    varden = [o["varde"] for o in omgangar]
    liten = (TYPSNITT, -int(hojd / 34))
    x0, x1, y0, y1 = hojd * 0.18, bredd - hojd * 0.16, hojd * 0.47, hojd * 0.755
    text = "Resultat per omgång" + ("" if mal.hogst_vinner else ", lägre är bättre")
    if any(o["storlek"] != 1.0 for o in omgangar):
        text += "   (ihålig punkt = annan målstorlek än 100 %)"
    c.create_text(hojd * 0.04, hojd * 0.405, anchor="w", text=text, fill=TEXT_SVAG, font=liten)
    lagst, hogst = min(varden), max(varden)
    if hogst - lagst < 1e-6:
        lagst, hogst = lagst - 1, hogst + 1

    def punkt(i):
        andel = i / (len(varden) - 1) if len(varden) > 1 else 0.5
        return x0 + (x1 - x0) * andel, y1 - (y1 - y0) * (varden[i] - lagst) / (hogst - lagst)

    for andel in (0, 0.5, 1):   # tre stödlinjer
        y = y1 - (y1 - y0) * andel
        c.create_line(x0 - hojd * 0.02, y, x1 + hojd * 0.02, y, fill=YTA, width=2)
        c.create_text(x0 - hojd * 0.03, y, anchor="e", text=mal.lag_text(lagst + (hogst - lagst) * andel),
                      fill=TEXT_SVAG, font=liten)
    punkter = [punkt(i) for i in range(len(varden))]
    if len(punkter) > 1:
        c.create_line(*[k for p in punkter for k in p], fill=SENASTE_TRAFF, width=3, joinstyle="round")
    r = hojd / 100
    for (x, y), o in zip(punkter, omgangar):
        c.create_oval(x - r, y - r, x + r, y + r, fill=START_FARG if o["storlek"] == 1.0 else BAKGRUND,
                      outline=SENASTE_TRAFF, width=2)
    x, y = punkter[-1]
    c.create_text(x + 2 * r, y, anchor="w", text=mal.lag_text(varden[-1]), fill=TEXT,
                  font=(TYPSNITT, -int(hojd / 30), "bold"))
    for i, ankare in ((0, "w"), (len(varden) - 1, "e")) if len(varden) > 1 else ((0, "center"),):
        d = omgangar[i]["datum"]
        c.create_text(punkter[i][0], y1 + hojd * 0.04, anchor=ankare, text=f"{int(d[8:10])}/{int(d[5:7])}",
                      fill=TEXT_SVAG, font=liten)


def rita_vs_spel(c, bredd, hojd, namn, spel, titel):
    rita_rubrik(c, bredd, hojd, "Välj spel", titel)
    for ruta in spel_rutor(spel, bredd, hojd):
        val, x0, y0, x1, y1 = ruta
        if val == TILLBAKA:
            rita_textruta(c, hojd, ruta, "←  Tillbaka", fyllning=KNAPP, farg=KNAPP_TEXT)
        else:
            rita_textruta(c, hojd, ruta, namn[val], ikon=True)
            rita_ikon(c, namn[val], (x0 + x1) / 2, y0 + 0.39 * (y1 - y0), 0.27 * (y1 - y0))


def rita_vs_resultat(c, bredd, hojd, vs, malnamn):
    vinnare = vs.vinnare[vs.match_nr]
    rita_rubrik(c, bredd, hojd, "Oavgjort!" if vinnare is None else f"{vs.skyttar[vinnare]} vann!",
                malnamn)
    b, y0, y1 = bredd * 0.4, hojd * 0.2, hojd * 0.68
    for i, mitt in enumerate((hojd * 0.04 + b / 2, bredd - hojd * 0.04 - b / 2)):
        vann = i == vinnare
        rita_ruta(c, mitt - b / 2, y0, mitt + b / 2, y1, hojd * 0.03,
                  fill=START_FARG if vann else YTA, outline="")
        farg = KNAPP_TEXT if vann else TEXT
        text = vs.resultat[i][1]
        for y, rad, storlek in ((0.29, vs.skyttar[i], 1 / 13), (0.47, text, 1 / 6),
                                (0.61, "VINNARE" if vann else "", 1 / 26)):
            if rad:
                storlek = int(min(hojd * storlek, b * 0.92 / (0.68 * len(rad))))
                c.create_text(mitt, hojd * y, text=rad, fill=farg, font=(TYPSNITT, -storlek, "bold"))
    c.create_text(bredd / 2, hojd * 0.44, text="VS", fill=TEXT_SVAG,
                  font=(TYPSNITT, -int(hojd / 14), "bold"))
    a, b_ = vs.stallning()
    c.create_text(bredd / 2, hojd * 0.76, fill=TEXT, font=(TYPSNITT, -int(hojd / 22), "bold"),
                  text=f"Ställning:  {vs.skyttar[0]}  {a} – {b_}  {vs.skyttar[1]}")
    for ruta in vs_resultat_rutor(bredd, hojd):
        text = {RETUR: "Returmatch", BYT_SPEL: "Byt spel", AVSLUTA: "Avsluta"}[ruta[0]]
        rita_textruta(c, hojd, ruta, text, fyllning=START_FARG if ruta[0] == RETUR else KNAPP,
                      farg=KNAPP_TEXT)


def rita_skyttar(c, bredd, hojd, skyttar, vald, rubrik="Vem skjuter?", hjalp="Skjut på ditt namn",
                 statistik=False):
    rita_rubrik(c, bredd, hojd, rubrik, hjalp)
    for ruta in skytt_rutor(skyttar, bredd, hojd, statistik):
        if ruta[0] == TILLBAKA:
            rita_textruta(c, hojd, ruta, "←  Tillbaka", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif ruta[0] == STATISTIK:
            rita_textruta(c, hojd, ruta, "Statistik", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif ruta[0] == NY:
            rita_textruta(c, hojd, ruta, "+  Ny skytt", fyllning=START_FARG, farg=KNAPP_TEXT)
        else:
            rita_textruta(c, hojd, ruta, ruta[0], vald=ruta[0] == vald)


def rita_bokstaver(c, bredd, hojd, namn):
    rita_rubrik(c, bredd, hojd, namn + ("_" if len(namn) < MAX_NAMN else ""), "Skjut in ditt namn")
    for ruta in bokstav_rutor(bredd, hojd):
        val = ruta[0]
        if val == RADERA:
            rita_textruta(c, hojd, ruta, "Radera", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif val == TILLBAKA:
            rita_textruta(c, hojd, ruta, "Avbryt", fyllning=KNAPP, farg=KNAPP_TEXT)
        elif val == KLAR:
            rita_textruta(c, hojd, ruta, "Klar", fyllning=START_FARG, farg=KNAPP_TEXT)
        else:
            rita_textruta(c, hojd, ruta, val)


def rita_topplista(c, bredd, hojd, mal, poster, senaste):
    """`senaste` = posten från omgången som just avslutades. Den markeras med grönt."""
    rita_rubrik(c, bredd, hojd, "Topplista", mal.namn)
    v, h, rad = hojd * 0.04, bredd - hojd * 0.04, hojd * 0.064
    if not poster:
        c.create_text(bredd / 2, hojd * 0.48, text="Inga resultat än – bli först!", fill=TEXT_SVAG,
                      font=(TYPSNITT, -int(hojd / 18)))
    for i, post in enumerate(poster):
        y = hojd * 0.175 + (i + 0.5) * rad
        ny = post is senaste
        if ny or i % 2 == 0:
            rita_ruta(c, v, y - rad * 0.46, h, y + rad * 0.46, hojd * 0.012,
                      fill=START_FARG if ny else YTA, outline="")
        farg, svag = (KNAPP_TEXT, KNAPP_TEXT) if ny else (TEXT, TEXT_SVAG)
        stor, liten = (TYPSNITT, -int(hojd / 24), "bold"), (TYPSNITT, -int(hojd / 32))
        c.create_text(v + hojd * 0.07, y, anchor="e", text=str(i + 1), fill=svag, font=stor)
        c.create_text(v + hojd * 0.11, y, anchor="w", text=post["namn"], fill=farg, font=stor)
        datum = f"{int(post['datum'][8:10])}/{int(post['datum'][5:7])}"
        if post["storlek"] != 1.0:
            datum = f"målstorlek {post['storlek']:.0%}  ·  {datum}"
        c.create_text(h - hojd * 0.24, y, anchor="e", text=datum, fill=svag, font=liten)
        c.create_text(h - hojd * 0.03, y, anchor="e", text=mal.resultat_text(post["varde"]),
                      fill=farg, font=stor)
    for ruta in topplista_rutor(bredd, hojd):
        text = {FORRA: "←  Förra spelet", NASTA: "Nästa spel  →", TILLBAKA: "Tillbaka"}[ruta[0]]
        tillbaka = ruta[0] == TILLBAKA
        rita_textruta(c, hojd, ruta, text, fyllning=KNAPP if tillbaka else YTA,
                      farg=KNAPP_TEXT if tillbaka else TEXT)
