"""
Måltavlan: håller reda på träffarna och ritar målet, träffarna och resultatet
på en Tkinter-canvas (det fönster som projektorn visar).

Själva målen (precisionstavla, figurmål, fallplåtar …) finns i malen.py,
övningarna med moment och reaktionsspelet i ovningar.py och de rörliga målen
i rorliga.py.

Träffar sparas i normaliserade målkoordinater (u, v mellan 0 och 1), så
att de hamnar rätt även om fönstret byter storlek eller går till helskärm.
"""

import time

from installningar import LJUDSIGNAL

from malen import (BAKGRUND, FASTA_MAL, malstorlek, KONTUR, SENASTE_TRAFF, TAVLA_SVART, TEXT,  # noqa: F401
                   TEXT_SVAG, TRAFF, berakna_poang)
from ovningar import OVNINGAR
from rorliga import RORLIGA_MAL

# Alla mål i den ordning knappen "Byt mål" går igenom dem
ALLA_MAL = FASTA_MAL + OVNINGAR + RORLIGA_MAL

# Kalibreringen visas alltid som vit ram på svart, så att hörnen syns tydligt i kameran
KALIB_BAKGRUND = "#000000"
KALIB_RAM = "#ffffff"
KALIB_SVAG = "#9aa0a6"


class Maltavla:
    def __init__(self, canvas):
        self.canvas = canvas
        self.traffar = []             # lista med (u, v, poäng)
        self.tider = []               # tidpunkt för varje träff (för tidtagning)
        self.mal_nr = 0               # vilket mål i ALLA_MAL som visas
        self.kalibrering_steg = None  # None = visa målet, 0–3 = vilket hörn som ska klickas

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
        fore_skott = getattr(self.mal, "fore_skott", None)   # bara övningarna har den
        if fore_skott:
            svar = fore_skott(x, y, bredd, hojd, tid)
            if svar == "starta":
                self.nollstall()
                self.mal.starta(time.monotonic())
                self.rita()
                return None
            if svar == "ignorera":
                return None
        poang = self.mal.poang(x, y, bredd, hojd, self.traffar, tid)
        self.traffar.append((u, v, poang))
        self.tider.append(tid)
        self.rita()
        return poang

    def nollstall(self):
        self.traffar.clear()
        self.tider.clear()
        if hasattr(self.mal, "nollstall"):
            self.mal.nollstall()   # övningarna går tillbaka till START
        self.rita()

    def tick(self, nu):
        """Driver övningarna med tidtagning. Anropas ca 25 gånger per sekund.
        Returnerar True om målbilden just ändrades mycket (t.ex. en tavla dök upp)."""
        mal = self.mal
        if not hasattr(mal, "tick"):
            return False
        if mal.tick(nu):
            self.rita()
        if mal.pip:
            mal.pip = False
            if LJUDSIGNAL:
                self.canvas.bell()
        byte, mal.bildbyte = mal.bildbyte, False
        return byte

    def byt_mal(self):
        """Går till nästa mål och nollställer (poängen räknas olika per mål)."""
        self.valj_mal((self.mal_nr + 1) % len(ALLA_MAL))

    def valj_mal(self, nr):
        """Byter till mål nummer `nr` i ALLA_MAL och nollställer."""
        self.mal_nr = nr % len(ALLA_MAL)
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
        else:
            self.mal.rita(c, bredd, hojd, self.traffar)
            self.rita_traffar(bredd, hojd)
            self.rita_resultat(bredd, hojd)

    def rita_traffar(self, bredd, hojd):
        c = self.canvas
        r = max(3, min(bredd, hojd) / 90 * max(0.5, malstorlek()))   # träffmarkeringens storlek
        urval = getattr(self.mal, "synliga_traffar", None)   # övningar visar ibland bara några
        index = urval(self.traffar) if urval else range(len(self.traffar))
        senaste = len(self.traffar) - 1
        for i in index:
            u, v, _ = self.traffar[i]
            x, y = u * bredd, v * hojd
            if i == senaste:   # senaste träffen: större och grön
                c.create_oval(x - r * 1.4, y - r * 1.4, x + r * 1.4, y + r * 1.4,
                              fill=SENASTE_TRAFF, outline=KONTUR, width=2)
            else:
                c.create_oval(x - r, y - r, x + r, y + r, fill=TRAFF, outline=TAVLA_SVART)

    def rita_resultat(self, bredd, hojd):
        c = self.canvas
        marginal = hojd * 0.03
        liten = ("Helvetica", -int(hojd / 28))
        stor = ("Helvetica", -int(hojd / 9), "bold")
        antal = len(self.traffar)

        # Vänster hörn: totalsumma, antal skott och senaste poäng
        y = marginal
        c.create_text(marginal, y, anchor="nw", text="TOTALT", fill=TEXT_SVAG, font=liten)
        y += hojd / 22
        c.create_text(marginal, y, anchor="nw", text=str(self.summa()), fill=TEXT, font=stor)
        y += hojd / 7
        c.create_text(marginal, y, anchor="nw", text=f"Skott: {antal}", fill=TEXT, font=liten)
        if antal:
            y += hojd / 22
            c.create_text(marginal, y, anchor="nw",
                          text=f"Senaste: {self.traffar[-1][2]}", fill=SENASTE_TRAFF, font=liten)

        # Höger hörn: poäng per skott (de senaste, så många som får plats)
        max_rader = 10 if bredd / hojd >= 1.5 else 5
        forsta = max(0, antal - max_rader)
        y = marginal
        for nummer in range(forsta + 1, antal + 1):
            poang = self.traffar[nummer - 1][2]
            farg = SENASTE_TRAFF if nummer == antal else TEXT
            c.create_text(bredd - marginal, y, anchor="ne",
                          text=f"Skott {nummer}:  {poang:>2}", fill=farg, font=liten)
            y += hojd / 22

        # Nederkant: målets namn till vänster, målets egen info i mitten
        namn = self.mal.namn
        if malstorlek() != 1.0:
            namn += f"  ·  målstorlek {malstorlek():.0%}"
        c.create_text(marginal, hojd - marginal, anchor="sw", text=namn,
                      fill=TEXT_SVAG, font=liten)
        info = self.mal.info(self.traffar, self.tider, bredd, hojd)
        if info:
            c.create_text(bredd / 2, hojd - marginal, anchor="s", text=info,
                          fill=TEXT, font=("Helvetica", -int(hojd / 20), "bold"))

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
                          font=("Helvetica", -int(hojd / (8 if aktiv else 14)), "bold"))

        c.create_text(bredd / 2, hojd / 2, fill=KALIB_RAM, justify="center",
                      font=("Helvetica", -int(hojd / 22)),
                      text="KALIBRERING\n\nKlicka på hörnen i kamerabilden\n"
                           f"(nu: hörn {self.kalibrering_steg + 1})")
