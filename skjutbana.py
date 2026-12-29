"""
Digital skjutbana inomhus – huvudprogram.

Starta:
    Windows:       python skjutbana.py
    Raspberry Pi:  python3 skjutbana.py

Två fönster öppnas:
  * "Skjutbana – mål"       Måltavlan. Dra fönstret till projektorn och tryck F11.
  * "Skjutbana – kontroll"  Kamerabild, knappar, reglage och resultat.

Tangenter (fungerar i båda fönstren):
    R    nollställ        K    kalibrera (tryck igen för att avbryta)
    M    byt mål          − / +  mindre / större mål
    T    topplista        V    VS, turnering och lag
    F11  helskärm         Esc  avbryt kalibrering / lämna helskärm

Filer:
    installningar.py  alla inställningar
    kamera.py         läser kameran i en egen tråd
    detektor.py       hittar laserblixtarna
    kalibrering.py    perspektivtransform kamera -> mål
    maltavla.py       håller reda på träffar och ritar resultatet
    malen.py          måltyperna (precisionstavla, figurmål, fallplåtar …)
    ovningar.py       övningar med moment (duell, snabbserier …) och reaktionsspel
    rorliga.py        rörliga mål (löpande tavla, tivoli, gatan)
    meny.py           menyn på duken: välj mål genom att skjuta
    topplista.py      sparar de bästa resultaten och skyttarnas namn
    statistik.py      statistik per skytt och träffanalys
    vs.py             två skyttar mot varandra
    tavling.py        turnering och lagtävling
    realistiska.py    Rensa huset och Dynamiskt skytte (med magasin)
    ljud.py           ljudeffekter
    utseende.py       färger, typsnitt och knappar i kontrollfönstret
"""

import json
import os
import queue
import sys
import time
import tkinter as tk
from tkinter import messagebox

import cv2
from PIL import Image, ImageTk

import installningar as inst
from detektor import Traffdetektor
from kalibrering import HORN_NAMN, Kalibrering, ar_giltiga_horn
from kamera import Kameratrad, forsta_bilden, oppna_kamera
from malen import FASTA_MAL, malstorlek, satt_malstorlek
from maltavla import ALLA_MAL, BAKGRUND, Maltavla
from ljud import Ljud
from ovningar import OVNINGAR
from realistiska import REALISTISKA_MAL
from rorliga import RORLIGA_MAL
from statistik import Statistik
from topplista import MAX_NAMN, Topplista
import utseende as ui

MAPP = os.path.dirname(os.path.abspath(__file__))
KALIBRERINGSFIL = os.path.join(MAPP, inst.KALIBRERINGSFIL)
SPARFIL = os.path.join(MAPP, "sparat.json")   # sådant som ändras i programmet, t.ex. målstorlek

TOPPLISTAFIL = os.path.join(MAPP, "topplista.json")
STATISTIKFIL = os.path.join(MAPP, "statistik.json")


def las_sparat():
    try:
        with open(SPARFIL, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def spara(nyckel, varde):
    data = las_sparat()
    data[nyckel] = varde
    try:
        with open(SPARFIL, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError as fel:
        print(f"Kunde inte spara {SPARFIL}: {fel}")


# Hjälptexter som visas när musen hålls över reglagen
HJALP_TROSKEL = (
    "Hur mycket RÖDARE än vanligt en punkt måste bli för att räknas som skott.\n\n"
    "Programmet minns hur rödaktig varje del av bilden brukar vara. När lasern "
    "blixtrar blir punkten plötsligt mycket rödare – det är röd-signalen i stapeln.\n\n"
    "För lågt: brus, skuggor eller röda kläder ger falska skott.\n"
    "För högt: svaga träffar missas.\n\n"
    "Tips: skjut några skott, titta på Topp under stapeln och ställ tröskeln en bit "
    "under. Topp 140 → tröskel 60–80.")
HJALP_LJUS = (
    "Hur STARK den röda färgen i punkten måste vara (0–255).\n\n"
    "Tröskeln mäter bara hur mycket rödare punkten blev. Den här spärren kräver "
    "dessutom att punkten verkligen lyser, som en laser gör.\n\n"
    "För lågt: svaga röda saker (hud, en röd lampa) kan räknas som skott.\n"
    "För högt: skott missas om kameran är mörkt inställd.\n\n"
    "Oftast kan du lämna den på 120. Sänk den om stapeln blir grön men inget "
    "skott registreras.")
HJALP_SPARR = (
    "Hur länge efter ett skott inga nya skott räknas.\n\n"
    "Laserblixten lyser ca 60 ms och syns därför i 2–3 kamerabilder i rad. "
    "Spärren gör att ett skott inte räknas flera gånger.\n\n"
    "För lågt: ett skott kan ibland räknas dubbelt.\n"
    "För högt: snabba dubbelskott missas. 250 ms = upp till 4 skott per sekund.")
HJALP_DETEKTORBILD = (
    "Visar det programmet \"ser\" i stället för den vanliga kamerabilden.\n\n"
    "Ljusare = punkten har blivit rödare än vanligt.\n"
    "Rött = punkten klarar både tröskel och ljusstyrka och räknas som laser.\n\n"
    "Bra för att se varför skott missas eller varför det blir falska skott.")


class Skjutbana:
    def __init__(self, rot, kamera, bild):
        self.rot = rot
        self.kamera = kamera

        hojd, bredd = bild.shape[:2]
        # Kamerabilden skalas ner så att hela fönstret får plats på skärmen
        ledig_hojd = rot.winfo_screenheight() - 400
        self.skala = min(1.0, inst.FORHANDSVISNING_MAX_BREDD / bredd, max(0.4, ledig_hojd / hojd))

        self.kalibrering = Kalibrering(bredd, hojd)
        self.kalibrering.ladda(KALIBRERINGSFIL)
        satt_malstorlek(las_sparat().get("malstorlek", inst.MALSTORLEK))
        self.detektor = Traffdetektor()
        self.detektor.omrade = self.kalibrering.omrade_mask()

        self.klickade_horn = None   # under kalibrering: lista med klickade hörn
        self.senaste_traff = None   # (x, y, tid) i kamerapixlar, markeras i kamerabilden
        self.helskarm = False
        self.visad_bild = -1        # numret på kamerabilden som visas just nu
        self.kamerafel = False
        self.after_id = None

        self.bygg_kontrollfonster(bredd, hojd)
        self.bygg_malfonster()

        # Tangenter som fungerar i alla fönster
        for tangenter, funktion in (
                (("<Key-r>", "<Key-R>"), self.nollstall),
                (("<Key-k>", "<Key-K>"), self.vaxla_kalibrering),
                (("<Key-plus>", "<KP_Add>"), lambda: self.andra_storlek(+0.1)),
                (("<Key-minus>", "<KP_Subtract>"), lambda: self.andra_storlek(-0.1)),
                (("<Key-m>", "<Key-M>"), self.byt_mal),
                (("<Key-t>", "<Key-T>"), self.vaxla_topplista),
                (("<Key-v>", "<Key-V>"), self.borja_vs)):
            for tangent in tangenter:
                rot.bind_all(tangent, lambda e, funktion=funktion: self.tangent(e, funktion))
        rot.bind_all("<F11>", lambda e: self.vaxla_helskarm())
        rot.bind_all("<Escape>", lambda e: self.escape())

        self.visa_status()
        self.uppdatera_resultat()

        # Starta kameratråden (läser och analyserar varje kamerabild)
        self.kameratrad = Kameratrad(kamera, self.detektor)
        self.kameratrad.start()
        self.uppdatera()

    # ------------------------------------------------------------------
    # Fönster
    # ------------------------------------------------------------------
    def bygg_kontrollfonster(self, bredd, hojd):
        rot = self.rot
        rot.title("Skjutbana – kontroll")
        rot.configure(bg=ui.BG)
        rot.protocol("WM_DELETE_WINDOW", self.avsluta)

        # Överst: titel och statusbricka
        topp = tk.Frame(rot, bg=ui.BG)
        topp.pack(fill="x", padx=16, pady=(14, 4))
        ui.logga(topp).pack(side="left", padx=(0, 10))
        tk.Label(topp, text="Skjutbana", bg=ui.BG, fg=ui.TEXT,
                 font=ui.typsnitt(17, "bold")).pack(side="left")
        self.bricka = tk.Label(topp, font=ui.typsnitt(10, "bold"), padx=12, pady=4)
        self.bricka.pack(side="right")

        innehall = tk.Frame(rot, bg=ui.BG)
        innehall.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Vänster: kamerabild + statustext
        vanster = tk.Frame(innehall, bg=ui.BG)
        vanster.pack(side="left", fill="y", anchor="n")
        kamerakort = ui.kort(vanster, "Kamera", fill="x", padx=6, pady=6)
        vy_bredd, vy_hojd = int(bredd * self.skala), int(hojd * self.skala)
        self.kameravy = tk.Canvas(kamerakort, width=vy_bredd, height=vy_hojd, bg="black",
                                  highlightthickness=0, cursor="crosshair")
        self.kameravy.pack()
        self.kamerabild_id = self.kameravy.create_image(0, 0, anchor="nw")
        self.kameravy.bind("<Button-1>", self.klick_i_kamerabild)
        self.status = tk.Label(kamerakort, anchor="w", justify="left", wraplength=vy_bredd,
                               bg=ui.KORT, fg=ui.TEXT_SVAG, font=ui.typsnitt(10))
        self.status.pack(fill="x", pady=(10, 0))

        # Detektorn: signalmätare och (dolda) reglage
        detkort = ui.kort(vanster, "Laserdetektor", fill="x", padx=6, pady=6)
        self.matare = tk.Canvas(detkort, width=vy_bredd, height=16, bg=ui.FALT,
                                highlightthickness=0)
        self.matare.pack(fill="x")
        self.signalinfo = tk.Label(detkort, anchor="w", bg=ui.KORT, fg=ui.TEXT_SVAG,
                                   font=(ui.MONO, 9))
        self.signalinfo.pack(fill="x", pady=(4, 0))

        lankar = tk.Frame(detkort, bg=ui.KORT)
        lankar.pack(fill="x", pady=(6, 0))
        self.reglage_knapp = tk.Label(lankar, text="⚙  Justera detektorn …", bg=ui.KORT,
                                      fg=ui.INFO, cursor="hand2", font=ui.typsnitt(10))
        self.reglage_knapp.pack(side="left")
        self.reglage_knapp.bind("<Button-1>", lambda e: self.vaxla_reglage())
        kameralank = tk.Label(lankar, text="Kamerainställningar …", bg=ui.KORT,
                              fg=ui.INFO, cursor="hand2", font=ui.typsnitt(10))
        kameralank.pack(side="left", padx=(24, 0))
        kameralank.bind("<Button-1>", lambda e: self.kamerainstallningar())

        # Reglagen ligger i ett eget litet fönster som döljs tills det behövs
        self.reglagefonster = tk.Toplevel(rot, bg=ui.KORT)
        self.reglagefonster.title("Detektorinställningar")
        self.reglagefonster.resizable(False, False)
        self.reglagefonster.withdraw()
        self.reglagefonster.protocol("WM_DELETE_WINDOW", self.vaxla_reglage)
        ram = tk.Frame(self.reglagefonster, bg=ui.KORT, width=340)
        ram.pack(fill="both", expand=True, padx=16, pady=14)
        tk.Label(ram, text="DETEKTORINSTÄLLNINGAR", bg=ui.KORT, fg=ui.TEXT_SVAG,
                 font=ui.typsnitt(9, "bold")).pack(anchor="w")
        self.troskel = ui.reglage(ram, "Tröskel (röd-signal)", 1, 255, inst.TROSKEL,
                                  hjalp=HJALP_TROSKEL)
        self.ljus = ui.reglage(ram, "Minsta ljusstyrka", 0, 255, inst.MINSTA_LJUS,
                               hjalp=HJALP_LJUS)
        self.sparr = ui.reglage(ram, "Spärrtid mot dubbelräkning (ms)", 0, 1000,
                                inst.SPARRTID_MS, steg=10, hjalp=HJALP_SPARR)
        self.visa_detektor = tk.BooleanVar(value=False)
        ruta = tk.Checkbutton(ram, text="Visa detektorbild i kameravyn",
                       variable=self.visa_detektor, bg=ui.KORT, fg=ui.TEXT,
                       activebackground=ui.KORT, activeforeground=ui.TEXT,
                       selectcolor=ui.FALT, highlightthickness=0, bd=0,
                       font=ui.typsnitt(10))
        ruta.pack(anchor="w", pady=(10, 0))
        ui.Hjalptext([ruta], HJALP_DETEKTORBILD)
        tk.Label(ram, text="Håll musen över ett reglage för att se vad det gör.\n"
                           "Startvärdena ändras i installningar.py.",
                 bg=ui.KORT, fg=ui.TEXT_SVAG, justify="left",
                 font=ui.typsnitt(9)).pack(anchor="w", pady=(10, 0))
        ui.Knapp(ram, "Stäng", self.vaxla_reglage).pack(fill="x", pady=(12, 0))

        # Höger: resultat, mål och knappar
        hoger = tk.Frame(innehall, bg=ui.BG, width=320)
        hoger.pack(side="left", fill="both", expand=True, anchor="n")

        res = ui.kort(hoger, "Resultat", fill="x", padx=6, pady=6)
        skyttrad = tk.Frame(res, bg=ui.KORT)
        skyttrad.pack(fill="x", pady=(4, 0))
        tk.Label(skyttrad, text="Skytt", bg=ui.KORT, fg=ui.TEXT_SVAG,
                 font=ui.typsnitt(11)).pack(side="left")
        self.skyttnamn = tk.StringVar()
        self.skyttfalt = tk.Entry(skyttrad, textvariable=self.skyttnamn, width=MAX_NAMN + 4,
                                  bg=ui.FALT, fg=ui.TEXT, insertbackground=ui.TEXT, relief="flat",
                                  highlightthickness=1, highlightbackground=ui.KORT_KANT,
                                  highlightcolor=ui.ACCENT, font=ui.typsnitt(11))
        self.skyttfalt.pack(side="left", padx=(10, 0), ipady=4)
        self.skyttfalt.bind("<Return>", lambda e: self.rot.focus_set())   # sparas av FocusOut
        self.skyttfalt.bind("<FocusOut>", lambda e: self.byt_skytt())
        ui.Hjalptext([self.skyttfalt], "Den som skjuter. Namnet hamnar på topplistan. Det går också "
                                       "att byta skytt på duken: MENY och sedan Skytt.")
        self.resultat = tk.Label(res, bg=ui.KORT, fg=ui.TEXT, font=ui.typsnitt(44, "bold"))
        self.resultat.pack(anchor="w")
        self.skottinfo = tk.Label(res, bg=ui.KORT, fg=ui.TEXT_SVAG, font=ui.typsnitt(11))
        self.skottinfo.pack(anchor="w")
        self.skottrad = tk.Frame(res, bg=ui.KORT)
        self.skottrad.pack(anchor="w", pady=(10, 0))

        malkort = ui.kort(hoger, "Mål  ·  M byter", fill="x", padx=6, pady=6)
        self.malknappar = []
        rutnat = tk.Frame(malkort, bg=ui.KORT)
        rutnat.pack(fill="x")
        rutnat.columnconfigure((0, 1, 2), weight=1, uniform="mal")
        rad = 0
        for rubrik, grupp in (("Fasta mål", FASTA_MAL), ("Övningar", OVNINGAR),
                              ("Rörliga mål", RORLIGA_MAL),
                              ("Realistiska spel", REALISTISKA_MAL)):   # samma ordning som ALLA_MAL
            tk.Label(rutnat, text=rubrik, bg=ui.KORT, fg=ui.TEXT_SVAG, font=ui.typsnitt(9)).grid(
                row=rad, column=0, columnspan=3, sticky="w", padx=2, pady=(6 if rad else 0, 0))
            rad += 1
            for i, mal in enumerate(grupp):
                nr = len(self.malknappar)
                k = ui.Knapp(rutnat, mal.namn, lambda nr=nr: self.valj_mal(nr))
                k.grid(row=rad + i // 3, column=i % 3, sticky="ew", padx=2, pady=2)
                if mal.poangregler:
                    ui.Hjalptext([k], f"{mal.namn}\n\nPoäng: {mal.poangregler}")
                self.malknappar.append(k)
            rad += (len(grupp) + 2) // 3

        styr = ui.kort(hoger, "Styrning", fill="x", padx=6, pady=6)
        rad = tk.Frame(styr, bg=ui.KORT)
        rad.pack(fill="x")
        rad.columnconfigure((0, 1), weight=1, uniform="styr")
        ui.Knapp(rad, "Nollställ", self.nollstall, stil="primar",
                 tangent="R").grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        self.kalibrera_knapp = ui.Knapp(rad, "Kalibrera", self.vaxla_kalibrering, tangent="K")
        self.kalibrera_knapp.grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        ui.Knapp(rad, "Helskärm", self.vaxla_helskarm,
                 tangent="F11").grid(row=1, column=0, sticky="ew", padx=2, pady=2)

        ui.Knapp(rad, "Topplista", self.vaxla_topplista,
                 tangent="T").grid(row=2, column=0, sticky="ew", padx=2, pady=2)
        ui.Knapp(rad, "Töm topplista …",
                 self.tom_topplista).grid(row=2, column=1, sticky="ew", padx=2, pady=2)

        ui.Knapp(rad, "VS, turnering och lag", self.borja_vs,
                 tangent="V").grid(row=3, column=0, columnspan=2, sticky="ew", padx=2, pady=2)

        # Målstorlek: − 100 % +
        storlek = tk.Frame(rad, bg=ui.KORT)
        storlek.grid(row=1, column=1, sticky="nsew", padx=2, pady=2)
        minus = ui.Knapp(storlek, "−", lambda: self.andra_storlek(-0.1), centrerad=True)
        minus.pack(side="left", fill="y")
        plus = ui.Knapp(storlek, "+", lambda: self.andra_storlek(+0.1), centrerad=True)
        plus.pack(side="right", fill="y")
        self.storlek_text = tk.Label(storlek, bg=ui.KORT, fg=ui.TEXT, font=ui.typsnitt(10))
        self.storlek_text.pack(side="left", expand=True)
        ui.Hjalptext([self.storlek_text, minus, plus],
                     "Målstorlek (tangenterna − och +).\n\nGör målen mindre i ett kort rum, så "
                     "känns det som att skjuta på längre håll. Gäller alla mål och sparas till "
                     "nästa gång. Byte av storlek nollställer och går inte att göra under en tävling.")
        self.visa_storlek()

    def visa_storlek(self):
        self.storlek_text.config(text=f"Mål {malstorlek():.0%}")

    def andra_storlek(self, steg):
        if self.klickade_horn is not None or self.tavla.vs:
            return   # inte under kalibrering, och i en tävling ska alla ha lika stora mål
        fore = malstorlek()
        if satt_malstorlek(fore + steg) == fore:
            return
        spara("malstorlek", malstorlek())
        self.visa_storlek()
        self.nollstall()   # gamla träffar stämmer inte med den nya storleken
        self.detektor.vila(time.monotonic(), inst.VILA_VID_BILDBYTE_MS / 1000)

    def vaxla_reglage(self):
        f = self.reglagefonster
        if f.state() == "withdrawn":
            k = self.reglage_knapp
            f.geometry(f"+{k.winfo_rootx()}+{max(0, k.winfo_rooty() - 330)}")
            f.deiconify()
            f.lift()
        else:
            f.withdraw()

    def bygg_malfonster(self):
        self.malfonster = tk.Toplevel(self.rot)
        self.malfonster.title("Skjutbana – mål")
        self.malfonster.geometry(inst.MALFONSTER_STORLEK)
        self.malfonster.configure(bg=BAKGRUND)
        self.malfonster.protocol("WM_DELETE_WINDOW", self.avsluta)

        canvas = tk.Canvas(self.malfonster, bg=BAKGRUND, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        self.tavla = Maltavla(canvas, Topplista(TOPPLISTAFIL),
                              Ljud() if inst.LJUDEFFEKTER else None, Statistik(STATISTIKFIL))
        # Rita om när fönstret ändrar storlek (t.ex. vid helskärm)
        canvas.bind("<Configure>", lambda e: self.tavla.rita())
        if inst.MUSKLICK_SKJUTER:
            canvas.bind("<Button-1>", self.klick_pa_mal)
        if inst.STARTA_I_HELSKARM:
            self.malfonster.after(500, self.vaxla_helskarm)

    # ------------------------------------------------------------------
    # Fönstrens loop: hämtar skott från kameratråden och uppdaterar visningen
    # ------------------------------------------------------------------
    def uppdatera(self):
        nu = time.monotonic()

        # Hämta reglagens värden till detektorn
        d = self.detektor
        d.troskel = self.troskel.get()
        d.minsta_ljus = self.ljus.get()
        d.sparrtid = self.sparr.get() / 1000

        # Skott som kameratråden har hittat sedan förra varvet
        while True:
            try:
                x, y, tid = self.kameratrad.skott.get_nowait()
            except queue.Empty:
                break
            u, v = self.kalibrering.kamera_till_mal(x, y)
            self.senaste_traff = (x, y, tid)
            self.registrera_skott(u, v, tid)

        # Övningar med tidtagning: byt fas, rita om nedräkningen m.m.
        if self.tavla.tick(nu):
            self.detektor.vila(nu, inst.VILA_VID_BILDBYTE_MS / 1000)

        # Kamerabilden (bara om en ny bild har kommit)
        if not self.kameratrad.kamera_ok:
            if not self.kamerafel:
                self.status.config(text="Ingen bild från kameran – är den urkopplad eller "
                                        "upptagen?", fg=ui.FARA)
                self.satt_bricka("KAMERAFEL", ui.FARA)
            self.kamerafel = True
        elif self.kamerafel:
            self.kamerafel = False
            self.visa_status()
        bild = self.kameratrad.senaste_bild
        if bild is not None and self.kameratrad.bildnummer != self.visad_bild:
            self.visad_bild = self.kameratrad.bildnummer
            self.visa_kamerabild(bild, nu)

        self.uppdatera_signalinfo()
        self.after_id = self.rot.after(inst.FORHANDSVISNING_MS, self.uppdatera)

    def registrera_skott(self, u, v, tid=None):
        """Lägger till en träff i målkoordinater (0–1) och uppdaterar resultatet."""
        if not (-0.02 <= u <= 1.02 and -0.02 <= v <= 1.02):
            return   # utanför målytan
        poang = self.tavla.lagg_till_traff(min(max(u, 0), 1), min(max(v, 0), 1), tid)
        if poang is not None:
            print(f"Skott {len(self.tavla.traffar)}: {poang} poäng  (totalt {self.tavla.summa()})")
        self.uppdatera_resultat()

    # ------------------------------------------------------------------
    # Visning i kontrollfönstret
    # ------------------------------------------------------------------
    def visa_kamerabild(self, bild, nu):
        d = self.detektor
        skillnad, mask = d.skillnad, d.mask
        if self.visa_detektor.get() and skillnad is not None and mask is not None:
            # Detektorbild: ljusare = rödare än bakgrunden, rött = räknas som laser
            vy = cv2.cvtColor(cv2.convertScaleAbs(skillnad, alpha=3), cv2.COLOR_GRAY2BGR)
            vy[mask > 0] = (0, 0, 255)
        else:
            vy = bild.copy()

        gul = (0, 255, 255)   # färger anges i BGR-ordning i OpenCV
        if self.klickade_horn is None:
            # Grön kontur = målytan som träffar letas inom
            cv2.polylines(vy, [self.kalibrering.horn.astype("int32")], True, (0, 255, 0), 1)
        else:
            for i, (x, y) in enumerate(self.klickade_horn):
                cv2.circle(vy, (int(x), int(y)), 5, gul, -1)
                cv2.putText(vy, str(i + 1), (int(x) + 8, int(y) - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, gul, 2)

        # Ring runt senaste träffen i en och en halv sekund
        if self.senaste_traff and nu - self.senaste_traff[2] < 1.5:
            x, y, _ = self.senaste_traff
            cv2.circle(vy, (int(x), int(y)), 14, gul, 2)

        if self.skala != 1.0:
            vy = cv2.resize(vy, None, fx=self.skala, fy=self.skala)
        rgb = cv2.cvtColor(vy, cv2.COLOR_BGR2RGB)
        # Referensen måste sparas, annars slänger Python bilden innan den visas
        self.foto = ImageTk.PhotoImage(Image.fromarray(rgb))
        self.kameravy.itemconfig(self.kamerabild_id, image=self.foto)

    def uppdatera_signalinfo(self):
        k, d = self.kameratrad, self.detektor
        m = self.matare
        bredd = max(1, m.winfo_width())
        hojd = int(m["height"])
        m.delete("all")
        signal_x = bredd * min(d.signal, 255) / 255
        farg = ui.ACCENT if d.signal >= d.troskel else ui.INFO
        m.create_rectangle(0, 0, signal_x, hojd, fill=farg, width=0)
        topp_x = bredd * min(k.topp, 255) / 255
        m.create_line(topp_x, 0, topp_x, hojd, fill=ui.VARNING, width=2)
        troskel_x = bredd * d.troskel / 255
        m.create_line(troskel_x, 0, troskel_x, hojd, fill=ui.TEXT, width=2, dash=(3, 2))
        self.signalinfo.config(text=f"Signal {d.signal:3d}   Topp {k.topp:3d}   "
                                    f"Tröskel {d.troskel:3d}   Kamera {k.fps:4.1f} bilder/s")

    def uppdatera_resultat(self):
        traffar = self.tavla.traffar
        senaste = traffar[-1][2] if traffar else "–"
        self.resultat.config(text=str(self.tavla.summa()))
        self.skottinfo.config(text=f"{self.tavla.mal.namn}   ·   {len(traffar)} skott   ·   "
                                   f"senaste {senaste}")
        # De senaste skotten som små brickor
        for barn in self.skottrad.winfo_children():
            barn.destroy()
        visa = traffar[-8:]
        for i, (_, _, poang) in enumerate(visa):
            senast = i == len(visa) - 1
            tk.Label(self.skottrad, text=str(poang), width=3, pady=3,
                     bg=ui.ACCENT if senast else ui.FALT,
                     fg="#06140b" if senast else ui.TEXT,
                     font=ui.typsnitt(10, "bold")).pack(side="left", padx=(0, 4))
        if self.rot.focus_get() is not self.skyttfalt:   # skriv inte över det som skrivs in
            self.skyttnamn.set(self.tavla.lista.skytt)
        for nr, k in enumerate(self.malknappar):
            k.satt(stil="vald" if nr == self.tavla.mal_nr else "vanlig")

    def visa_status(self, extra=""):
        if self.klickade_horn is not None:
            nr = len(self.klickade_horn)
            text = (f"Klicka på målytans {HORN_NAMN[nr]} hörn i kamerabilden "
                    f"({nr + 1} av 4). Målfönstret ska visas i helskärm på projektorn. "
                    "Esc avbryter.")
            self.satt_bricka("KALIBRERAR", ui.VARNING)
            self.kalibrera_knapp.satt("Avbryt", "fara")
        else:
            self.kalibrera_knapp.satt("Kalibrera", "vanlig")
            if self.kalibrering.ar_kalibrerad:
                text = "Kalibrerad. Skjut mot målet!"
                self.satt_bricka("● REDO", ui.ACCENT)
            else:
                text = ("Inte kalibrerad – hela kamerabilden räknas som målyta. "
                        "Tryck Kalibrera när kamera och projektor är på plats.")
                self.satt_bricka("INTE KALIBRERAD", ui.INFO)
        if inst.MUSKLICK_SKJUTER and self.klickade_horn is None:
            text += "  Musklick på måltavlan = testskott."
        self.status.config(text=(extra + "\n" + text) if extra else text,
                           fg=ui.TEXT if extra else ui.TEXT_SVAG)

    def satt_bricka(self, text, farg):
        self.bricka.config(text=text, fg=farg, bg=ui.KORT)

    # ------------------------------------------------------------------
    # Knappar och klick
    # ------------------------------------------------------------------
    def nollstall(self):
        self.tavla.nollstall()
        self.senaste_traff = None
        self.uppdatera_resultat()
        print("Nollställt.")

    def tangent(self, event, funktion):
        """Kortkommandon, men inte medan man skriver i ett textfält."""
        if not isinstance(event.widget, tk.Entry):
            funktion()

    def byt_skytt(self):
        if self.skyttnamn.get().strip() != self.tavla.lista.skytt:
            self.tavla.satt_skytt(self.skyttnamn.get())
            self.tavla.rita()
        self.skyttnamn.set(self.tavla.lista.skytt)

    def vaxla_topplista(self):
        if self.klickade_horn is not None or self.tavla.pagar:
            return   # inte under kalibrering eller mitt i en övning
        if self.tavla.vy == "topplista":
            self.tavla.visa_vy(None)
        else:
            self.tavla.visa_topplista()

    def borja_vs(self):
        if self.klickade_horn is None and not self.tavla.pagar:
            self.tavla.visa_vy("tavla")

    def tom_topplista(self):
        """Tömmer listan som visas på duken, annars listan för det valda målet."""
        t = self.tavla
        mal = ALLA_MAL[t.topp_nr] if t.vy == "topplista" else t.mal
        if not hasattr(mal, "resultat"):
            messagebox.showinfo("Topplista", f"{mal.namn} har ingen topplista. Välj en övning eller "
                                             "ett rörligt mål först.")
        elif messagebox.askyesno("Töm topplista", f"Ta bort alla resultat för {mal.namn}? "
                                                  "Det går inte att ångra."):
            t.lista.tom(mal)
            t.rita()

    def byt_mal(self):
        self.valj_mal((self.tavla.mal_nr + 1) % len(ALLA_MAL))

    def valj_mal(self, nr):
        if self.klickade_horn is not None:
            return   # inte under kalibrering
        self.tavla.valj_mal(nr)
        self.senaste_traff = None
        self.uppdatera_resultat()
        print(f"Mål: {self.tavla.mal.namn}")

    def vaxla_kalibrering(self):
        if self.klickade_horn is None:
            if hasattr(self.tavla.mal, "tick"):
                self.tavla.nollstall()          # en pågående övning avbryts
            self.klickade_horn = []
            self.kameratrad.detektera = False   # inga skott under kalibrering
            self.tavla.kalibrering_steg = 0
            self.tavla.rita()
            self.visa_status()
        else:
            self.avsluta_kalibrering()

    def avsluta_kalibrering(self, extra=""):
        self.klickade_horn = None
        self.tavla.kalibrering_steg = None
        self.tavla.rita()
        self.detektor.nollstall_bakgrund()   # målbilden har ändrats, lär om bakgrunden
        self.kameratrad.detektera = True
        self.visa_status(extra)

    def klick_i_kamerabild(self, event):
        if self.klickade_horn is None:
            return
        # Räkna om från förhandsvisningens pixlar till kamerans pixlar
        self.klickade_horn.append((event.x / self.skala, event.y / self.skala))
        if len(self.klickade_horn) < 4:
            self.tavla.kalibrering_steg = len(self.klickade_horn)
            self.tavla.rita()
            self.visa_status()
            return

        # Alla fyra hörn klickade: kontrollera, räkna ut transformen och spara
        if not ar_giltiga_horn(self.klickade_horn):
            self.klickade_horn = []
            self.tavla.kalibrering_steg = 0
            self.tavla.rita()
            self.visa_status("Hörnen blev fel – klicka i ordningen övre vänstra, övre högra, "
                             "nedre högra, nedre vänstra. Försök igen.")
            return
        self.kalibrering.satt_horn(self.klickade_horn)
        self.kalibrering.ar_kalibrerad = True
        self.kalibrering.spara(KALIBRERINGSFIL)
        self.detektor.omrade = self.kalibrering.omrade_mask()
        self.avsluta_kalibrering("Kalibreringen är sparad.")

    def klick_pa_mal(self, event):
        """Musklick på måltavlan = simulerat skott (för test utan laser)."""
        if self.klickade_horn is not None:
            return
        bredd, hojd = self.tavla.storlek()
        self.registrera_skott(event.x / bredd, event.y / hojd)

    def vaxla_helskarm(self):
        self.helskarm = not self.helskarm
        self.malfonster.attributes("-fullscreen", self.helskarm)

    def escape(self):
        if self.klickade_horn is not None:
            self.avsluta_kalibrering("Kalibreringen avbröts.")
        elif self.helskarm:
            self.vaxla_helskarm()

    def kamerainstallningar(self):
        if sys.platform.startswith("win"):
            # Öppnar Windows egen dialog för kameran (exponering, vitbalans m.m.)
            self.kamera.set(cv2.CAP_PROP_SETTINGS, 1)
        else:
            messagebox.showinfo("Kamerainställningar",
                                "På Raspberry Pi ställer du in exponeringen med v4l2-ctl "
                                "i en terminal. Se avsnittet om kamerainställningar i README.md.")

    def avsluta(self):
        if self.after_id is not None:
            self.rot.after_cancel(self.after_id)
        self.kameratrad.stoppa()
        if self.tavla.ljud:
            self.tavla.ljud.stang()
        self.rot.destroy()


def satt_ikon(rot):
    """Programmets ikon i fönstrens titelrad och i aktivitetsfältet."""
    if sys.platform.startswith("win"):
        try:
            # Annars grupperar Windows fönstren under Pythons egen ikon
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("skjutbana")
        except (AttributeError, OSError):
            pass
    try:
        rot.ikon = tk.PhotoImage(file=os.path.join(MAPP, "ikon.png"))
        rot.iconphoto(True, rot.ikon)   # True = gäller även målfönstret
    except tk.TclError:
        pass   # ingen ikon, inget problem


def main():
    rot = tk.Tk()
    satt_ikon(rot)
    rot.withdraw()   # visas när kameran är igång

    kamera = oppna_kamera()
    bild = forsta_bilden(kamera) if kamera.isOpened() else None
    if bild is None:
        text = (f"Hittade ingen kamera med nummer {inst.KAMERA_INDEX}. Kontrollera att den är "
                "inkopplad och inte används av något annat program, eller ändra KAMERA_INDEX "
                "i installningar.py.")
        print(text)
        messagebox.showerror("Skjutbana", text)
        sys.exit(1)
    print(f"Kameran är igång: {bild.shape[1]}x{bild.shape[0]} pixlar.")

    rot.deiconify()
    Skjutbana(rot, kamera, bild)
    rot.mainloop()


if __name__ == "__main__":
    main()
