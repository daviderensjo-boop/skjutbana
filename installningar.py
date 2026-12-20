"""
Inställningar för skjutbanan.

Ändra värdena här i stället för i själva koden. Tröskel, ljusstyrka och
spärrtid kan dessutom justeras med reglagen medan programmet körs.
"""

# ---------------------------------------------------------------------------
# Kamera
# ---------------------------------------------------------------------------
KAMERA_INDEX = 0        # 0 = första kameran (laptopens inbyggda eller första USB-kameran)
KAMERA_BREDD = 640      # begärd upplösning. 640x480 räcker gott och går snabbt på en Pi
KAMERA_HOJD = 480
KAMERA_FPS = 30         # fler bilder per sekund = större chans att fånga den korta blixten

# ---------------------------------------------------------------------------
# Träffdetektering (startvärden – kan ändras med reglagen i programmet)
# ---------------------------------------------------------------------------
TROSKEL = 50            # hur mycket "rödare" en pixel måste bli jämfört med bakgrunden (1–255)
MINSTA_LJUS = 120       # pixelns röda kanal måste vara minst så här ljus (0–255)
SPARRTID_MS = 250       # efter ett skott räknas inga nya skott under så här lång tid

MINSTA_PIXLAR = 3       # en blixt måste täcka minst så många pixlar (filtrerar bort brus)
STORSTA_ANDEL = 0.05    # ändras mer än 5 % av bilden på en gång är det t.ex. en lampa, inte ett skott
BAKGRUND_TAKT = 0.05    # hur snabbt bakgrundsbilden anpassar sig (0–1). Högre = snabbare

# ---------------------------------------------------------------------------
# Måltavla / projektor
# ---------------------------------------------------------------------------
MALFONSTER_STORLEK = "1024x576"   # fönstrets storlek innan du växlar till helskärm
STARTA_I_HELSKARM = False         # True = målfönstret startar direkt i helskärm
MUSKLICK_SKJUTER = True           # klick med musen på måltavlan = simulerat skott (bra för test)

# ---------------------------------------------------------------------------
# Kontrollfönstret
# ---------------------------------------------------------------------------
FORHANDSVISNING_MAX_BREDD = 800   # kamerabilden skalas ner om den är bredare än så här
FORHANDSVISNING_MS = 40           # hur ofta fönstren uppdateras (ms). Högre = mindre processorkraft.
                                  # Påverkar inte detekteringen: den tittar alltid på varje kamerabild.

KALIBRERINGSFIL = "kalibrering.json"   # sparas i samma mapp som programmet
