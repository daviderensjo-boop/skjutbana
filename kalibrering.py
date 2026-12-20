"""
Kalibrering: räknar om en punkt i kamerabilden till en punkt på målet.

Kameran ser duken snett, så den projicerade rektangeln ser ut som en
skev fyrhörning i kamerabilden. Man klickar på målytans fyra hörn i
kamerabilden, och sedan räknar vi ut en perspektivtransform (en så kallad
homografi): en 3x3-matris som avbildar fyrhörningen på en rak rektangel.

Målkoordinaterna är "normaliserade":
    (0, 0) = övre vänstra hörnet av den projicerade bilden
    (1, 1) = nedre högra hörnet
Då fungerar kalibreringen oavsett vilken upplösning projektorn har.
"""

import json
import os

import cv2
import numpy as np

# I den här ordningen ska hörnen klickas
HORN_NAMN = ["övre vänstra", "övre högra", "nedre högra", "nedre vänstra"]

# Målytans hörn i normaliserade målkoordinater (samma ordning som ovan)
MAL_HORN = np.float32([[0, 0], [1, 0], [1, 1], [0, 1]])


def ar_giltiga_horn(punkter):
    """
    Kontrollerar att fyra klickade hörn bildar en riktig fyrhörning och är
    klickade medurs (övre vänstra, övre högra, nedre högra, nedre vänstra).
    """
    hornen = np.float32(punkter)
    if not cv2.isContourConvex(hornen.reshape(-1, 1, 2)):
        return False   # korsande sidor, t.ex. två hörn i fel ordning
    # "Skosnöresformeln" ger arean med tecken: positiv när punkterna går medurs
    # på skärmen (y-axeln pekar nedåt i bilder). Liten area = felklick.
    x, y = hornen[:, 0], hornen[:, 1]
    area = 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return area > 100


class Kalibrering:
    def __init__(self, bredd, hojd):
        """bredd och hojd är kamerabildens storlek i pixlar."""
        self.bredd = bredd
        self.hojd = hojd
        self.ar_kalibrerad = False
        # Utan kalibrering räknas hela kamerabilden som målyta (praktiskt vid test)
        self.satt_horn([[0, 0], [bredd - 1, 0], [bredd - 1, hojd - 1], [0, hojd - 1]])

    def satt_horn(self, punkter):
        """Tar fyra (x, y)-punkter i kamerabilden och räknar ut transformen."""
        self.horn = np.float32(punkter)
        # getPerspectiveTransform löser ut den 3x3-matris som flyttar de fyra
        # kamerapunkterna exakt till målets fyra hörn.
        self.matris = cv2.getPerspectiveTransform(self.horn, MAL_HORN)

    def kamera_till_mal(self, x, y):
        """Räknar om en kamerapixel (x, y) till målkoordinater (u, v) mellan 0 och 1."""
        punkt = np.float32([[[x, y]]])
        u, v = cv2.perspectiveTransform(punkt, self.matris)[0, 0]
        return float(u), float(v)

    def omrade_mask(self):
        """Svartvit bild där målytan är vit (255). Träffar letas bara inom den."""
        mask = np.zeros((self.hojd, self.bredd), np.uint8)
        cv2.fillPoly(mask, [self.horn.astype(np.int32)], 255)
        return mask

    def spara(self, filnamn):
        data = {"bredd": self.bredd, "hojd": self.hojd, "horn": self.horn.tolist()}
        with open(filnamn, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def ladda(self, filnamn):
        """Läser en sparad kalibrering. Returnerar True om det gick bra."""
        if not os.path.exists(filnamn):
            return False
        with open(filnamn, encoding="utf-8") as f:
            data = json.load(f)
        # En kalibrering gjord med en annan kameraupplösning stämmer inte
        if data["bredd"] != self.bredd or data["hojd"] != self.hojd:
            print("Sparad kalibrering gäller en annan kameraupplösning – kalibrera om.")
            return False
        self.satt_horn(data["horn"])
        self.ar_kalibrerad = True
        return True
