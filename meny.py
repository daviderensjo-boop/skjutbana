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

from malen import (GISSLAN_FARG, KNAPP, KNAPP_TEXT, SENASTE_TRAFF, START_FARG, MALFARG, TEXT, TEXT_SVAG,
                   TYPSNITT, YTA, figur_kontur, rita_ruta)
from rorliga import PELARE_FARG, rita_anka
from topplista import GAST, MAX_NAMN

KOLUMNER = 5
IKON = "#74818d"   # ikoner på knapparna
# Val som inte är mål, namn eller bokstäver
TILLBAKA, TOPPLISTA, SKYTT, NY = "<tillbaka>", "<topplista>", "<skytt>", "<ny>"
FORRA, NASTA, RADERA, KLAR = "<förra>", "<nästa>", "<radera>", "<klar>"
VS, RETUR, BYT_SPEL, AVSLUTA = "<vs>", "<retur>", "<byt spel>", "<avsluta>"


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
    """Målmenyn: ett nummer per mål, och sist VS, topplistan, skytten och TILLBAKA."""
    rader = math.ceil((antal + 5) / KOLUMNER)
    sist = rader * KOLUMNER - 1
    platser = [(nr, nr) for nr in range(antal)]
    platser += [(TOPPLISTA, sist - 2), (SKYTT, sist - 1), (TILLBAKA, sist)]
    lista = rutnat(platser + [(VS, sist - 4), (VS, sist - 3)], KOLUMNER, rader, bredd, hojd)
    hoger, vanster = lista.pop(), lista.pop()   # VS är dubbelt så bred
    return lista + [vanster[:3] + hoger[3:]]


def spel_rutor(spel, bredd, hojd):
    """Välj spel till VS. `spel` = målens nummer."""
    return rutnat([(nr, i) for i, nr in enumerate(spel)] + [(TILLBAKA, 11)], 4, 3, bredd, hojd)


def skytt_rutor(skyttar, bredd, hojd):
    """Välj skytt: de senast använda skyttarna, gäst, ny skytt och TILLBAKA."""
    platser = [(namn, i) for i, namn in enumerate(skyttar[:13])]
    return rutnat(platser + [(GAST, 13), (NY, 14), (TILLBAKA, 15)], 4, 4, bredd, hojd)


def bokstav_rutor(bredd, hojd):
    """Tangentbordet där man skjuter in ett namn."""
    val = list("ABCDEFGHIJKLMNOPQRSTUVWXYZÅÄÖ") + [RADERA, TILLBAKA, KLAR]
    return rutnat([(v, i) for i, v in enumerate(val)], 8, 4, bredd, hojd)


def topplista_rutor(bredd, hojd):
    return knapprad((FORRA, NASTA, TILLBAKA), bredd, hojd)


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
        elif val == VS:
            rita_textruta(c, hojd, ruta, "Starta VS", fyllning=START_FARG, farg=KNAPP_TEXT, ikon=True)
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


def rita_vs_spel(c, bredd, hojd, namn, spel, skyttar):
    rita_rubrik(c, bredd, hojd, "Välj spel", "  mot  ".join(skyttar))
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


def rita_skyttar(c, bredd, hojd, skyttar, vald, rubrik="Vem skjuter?", hjalp="Skjut på ditt namn"):
    rita_rubrik(c, bredd, hojd, rubrik, hjalp)
    for ruta in skytt_rutor(skyttar, bredd, hojd):
        if ruta[0] == TILLBAKA:
            rita_textruta(c, hojd, ruta, "←  Tillbaka", fyllning=KNAPP, farg=KNAPP_TEXT)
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
