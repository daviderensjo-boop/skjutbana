"""
Utseendet på kontrollfönstret: färger, typsnitt och egna knappar.

Kontrollfönstret visas på datorns skärm (inte på projektorn), så här går det
bra att använda vilka färger som helst. Måltavlans färger finns i malen.py.
"""

import sys
import tkinter as tk
from tkinter import font as tkfont

# Färger
BG = "#0f1318"          # fönstrets bakgrund
KORT = "#181e25"        # bakgrund för korten (panelerna)
KORT_KANT = "#27303a"
FALT = "#242d37"        # knappar, reglagens spår
FALT_HOVER = "#303b47"
TEXT = "#e8eaed"
TEXT_SVAG = "#8d99a6"
ACCENT = "#22c55e"      # grön
ACCENT_HOVER = "#2fd56b"
ACCENT_MORK = "#0f2a1a"
INFO = "#38bdf8"        # blå
VARNING = "#f59e0b"     # orange
FARA = "#ef4444"        # röd

# Typsnitt: Segoe UI på Windows, DejaVu Sans på Raspberry Pi
if sys.platform.startswith("win"):
    FAMILJ = "Segoe UI"
elif sys.platform == "darwin":
    FAMILJ = "Helvetica Neue"
else:
    FAMILJ = "DejaVu Sans"
MONO = "Consolas" if sys.platform.startswith("win") else "DejaVu Sans Mono"


def typsnitt(storlek, *stil):
    return (FAMILJ, storlek, *stil)


def rundad(c, x0, y0, x1, y1, r, **stil):
    """Rektangel med rundade hörn på en canvas."""
    c.create_polygon(x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0,
                     x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1,
                     x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1,
                     x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0, smooth=True, **stil)


class Knapp(tk.Canvas):
    """Rundad knapp med hover-effekt. Ser likadan ut på Windows och Raspberry Pi."""

    STILAR = {   # bakgrund, bakgrund vid hover, text
        "primar": (ACCENT, ACCENT_HOVER, "#06140b"),
        "vanlig": (FALT, FALT_HOVER, TEXT),
        "vald":   (ACCENT_MORK, ACCENT_MORK, ACCENT),
        "fara":   ("#3a1717", "#4a1c1c", "#fca5a5"),
    }

    def __init__(self, foralder, text, command, stil="vanlig", tangent=None, centrerad=False):
        self.typsnitt = tkfont.Font(font=typsnitt(11, "bold" if stil == "primar" else "normal"))
        self.tangent = tangent
        self.centrerad = centrerad
        bredd = self.typsnitt.measure(text) + 26 + (44 if tangent else 0)
        super().__init__(foralder, cursor="hand2", bg=foralder["bg"], highlightthickness=0, bd=0,
                         width=bredd, height=self.typsnitt.metrics("linespace") + 16)
        self.command = command
        self.text, self.stil, self.over = text, stil, False
        self.bind("<Configure>", lambda e: self.rita())
        self.bind("<Enter>", lambda e: self.hovra(True))
        self.bind("<Leave>", lambda e: self.hovra(False))
        self.bind("<Button-1>", self.klick)

    def klick(self, _=None):
        self.focus_set()   # lämna ett eventuellt textfält, så att tangenterna fungerar igen
        self.command()

    def hovra(self, over):
        self.over = over
        self.rita()

    def satt(self, text=None, stil=None):
        ny = (self.text if text is None else text, stil or self.stil)
        if ny != (self.text, self.stil):
            self.text, self.stil = ny
            self.rita()

    def rita(self):
        self.delete("all")
        b, h = self.winfo_width(), self.winfo_height()
        normal, hover, fg = self.STILAR[self.stil]
        rundad(self, 0, 0, b - 1, h - 1, 8, fill=hover if self.over else normal,
               outline=ACCENT if self.stil == "vald" else "")
        if self.centrerad:
            self.create_text(b / 2, h / 2, text=self.text, fill=fg, font=self.typsnitt)
        else:
            self.create_text(13, h / 2, anchor="w", text=self.text, fill=fg, font=self.typsnitt)
        if self.tangent:
            self.create_text(b - 13, h / 2, anchor="e", text=self.tangent, font=typsnitt(9, "bold"),
                             fill=fg if self.stil == "primar" else TEXT_SVAG)


def logga(foralder, storlek=30):
    """Programmets märke: en liten måltavla."""
    c = tk.Canvas(foralder, width=storlek, height=storlek, bg=foralder["bg"], highlightthickness=0)
    m = storlek / 2
    for andel, farg in ((0.94, ACCENT), (0.7, BG), (0.46, ACCENT), (0.2, BG)):
        r = m * andel
        c.create_oval(m - r, m - r, m + r, m + r, fill=farg, outline="")
    return c


def kort(foralder, rubrik=None, **pack):
    """Skapar ett kort (en panel med ram och rubrik) och returnerar insidan."""
    ram = tk.Frame(foralder, bg=KORT, highlightthickness=1, highlightbackground=KORT_KANT)
    ram.pack(**pack)
    insida = tk.Frame(ram, bg=KORT)
    insida.pack(fill="both", expand=True, padx=14, pady=12)
    if rubrik:
        tk.Label(insida, text=rubrik.upper(), bg=KORT, fg=TEXT_SVAG,
                 font=typsnitt(9, "bold")).pack(anchor="w", pady=(0, 4))
    return insida


class Hjalptext:
    """Visar en liten ruta med förklaring när musen hålls över en eller flera widgetar."""

    def __init__(self, widgetar, text, fordrojning=400):
        self.text = text
        self.fordrojning = fordrojning
        self.ruta = None
        self.vantar = None
        self.forsta = widgetar[0]
        for w in widgetar:
            w.bind("<Enter>", self.planera, add="+")
            w.bind("<Leave>", self.gom, add="+")
            w.bind("<ButtonPress>", self.gom, add="+")

    def planera(self, _=None):
        self.avbryt()
        self.vantar = self.forsta.after(self.fordrojning, self.visa)

    def avbryt(self):
        if self.vantar:
            self.forsta.after_cancel(self.vantar)
            self.vantar = None

    def visa(self):
        self.vantar = None
        if self.ruta:
            return
        x, y = self.forsta.winfo_pointerxy()
        self.ruta = tk.Toplevel(self.forsta)
        self.ruta.wm_overrideredirect(True)   # ingen ram eller titelrad
        self.ruta.attributes("-topmost", True)
        ram = tk.Frame(self.ruta, bg=KORT_KANT)
        ram.pack()
        tk.Label(ram, text=self.text, bg="#2b3038", fg=TEXT, justify="left",
                 wraplength=330, padx=12, pady=9, font=typsnitt(9)).pack(padx=1, pady=1)
        self.ruta.update_idletasks()
        # Håll rutan inom skärmen
        bredd, hojd = self.ruta.winfo_width(), self.ruta.winfo_height()
        x = min(x + 16, self.ruta.winfo_screenwidth() - bredd - 8)
        y = y + 20 if y + 20 + hojd < self.ruta.winfo_screenheight() - 50 else y - hojd - 12
        self.ruta.geometry(f"+{x}+{y}")

    def gom(self, _=None):
        self.avbryt()
        if self.ruta:
            self.ruta.destroy()
            self.ruta = None


def reglage(foralder, text, fran, till, varde, steg=1, hjalp=None):
    """Ett reglage med rubrik till vänster och värdet till höger.
    `hjalp` = förklaring som visas när musen hålls över reglaget."""
    rad = tk.Frame(foralder, bg=KORT)
    rad.pack(fill="x", pady=(6, 0))
    rubrik = tk.Label(rad, text=text + ("  ⓘ" if hjalp else ""), bg=KORT, fg=TEXT,
                      font=typsnitt(10))
    rubrik.pack(side="left")
    varde_text = tk.Label(rad, bg=KORT, fg=INFO, font=typsnitt(10, "bold"))
    varde_text.pack(side="right")
    s = tk.Scale(foralder, from_=fran, to=till, resolution=steg, orient="horizontal",
                 showvalue=False, bg="#6b7480", fg=TEXT, troughcolor=FALT, activebackground=ACCENT,
                 highlightthickness=0, bd=0, sliderrelief="flat", sliderlength=16, width=12,
                 command=lambda v: varde_text.config(text=str(int(float(v)))))
    s.set(varde)
    varde_text.config(text=str(varde))
    s.pack(fill="x")
    if hjalp:
        Hjalptext([rubrik, s], hjalp)
    return s
