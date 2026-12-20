"""
Utseendet på kontrollfönstret: färger, typsnitt och egna knappar.

Kontrollfönstret visas på datorns skärm (inte på projektorn), så här går det
bra att använda vilka färger som helst. Måltavlans färger finns i malen.py.
"""

import sys
import tkinter as tk

# Färger
BG = "#121417"          # fönstrets bakgrund
KORT = "#1c1f24"        # bakgrund för korten (panelerna)
KORT_KANT = "#2a2e35"
FALT = "#262a31"        # knappar, reglagens spår
FALT_HOVER = "#30353d"
TEXT = "#e8eaed"
TEXT_SVAG = "#8b929b"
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


class Knapp(tk.Label):
    """Platt knapp med hover-effekt. Ser likadan ut på Windows och Raspberry Pi."""

    STILAR = {
        "primar": (ACCENT, ACCENT_HOVER, "#06140b"),
        "vanlig": (FALT, FALT_HOVER, TEXT),
        "vald":   (ACCENT_MORK, ACCENT_MORK, ACCENT),
        "fara":   ("#3a1717", "#4a1c1c", "#fca5a5"),
    }

    def __init__(self, foralder, text, command, stil="vanlig", tangent=None, **kw):
        super().__init__(foralder, cursor="hand2", padx=12, pady=7, anchor="w",
                         font=typsnitt(11, "bold" if stil == "primar" else "normal"), **kw)
        self.command = command
        self.tangent = tangent
        self.satt(text, stil)
        self.bind("<Enter>", lambda e: self.config(bg=self.hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.normal))
        self.bind("<Button-1>", lambda e: self.command())

    def satt(self, text=None, stil=None):
        if stil:
            self.normal, self.hover, fg = self.STILAR[stil]
            self.config(bg=self.normal, fg=fg)
        if text is not None:
            self.config(text=f"{text}   ·  {self.tangent}" if self.tangent else text)


def kort(foralder, rubrik=None, **pack):
    """Skapar ett kort (en panel med ram och rubrik) och returnerar insidan."""
    ram = tk.Frame(foralder, bg=KORT, highlightthickness=1, highlightbackground=KORT_KANT)
    ram.pack(**pack)
    insida = tk.Frame(ram, bg=KORT)
    insida.pack(fill="both", expand=True, padx=12, pady=10)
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
