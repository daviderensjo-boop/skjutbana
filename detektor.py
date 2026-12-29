"""
Träffdetektering: hittar korta, ljusa röda blixtar (laserskott) i kamerabilden.

Princip:
  1. Varje kamerabild görs om till en "rödhetsbild": röd kanal minus
     medelvärdet av grön och blå. Röda saker blir ljusa, allt annat mörkt.
     Vit och grå projektorbild ger nästan ingen rödhet alls.
  2. Programmet håller en långsamt uppdaterad bakgrund (medelvärdet av
     rödheten över tid). Lasern syns som en plötslig ökning jämfört med den.
  3. Pixlar som blivit tillräckligt mycket rödare (tröskeln) OCH är
     tillräckligt ljusa räknas som laser.
  4. Skydd mot dubbelräkning: blixten varar ca 60 ms och syns därför i 2–3
     kamerabilder. Efter ett skott räknas inget nytt förrän blixten har
     slocknat OCH spärrtiden har gått.
"""

import cv2
import numpy as np

import installningar as inst


class Traffdetektor:
    def __init__(self):
        self.troskel = inst.TROSKEL
        self.minsta_ljus = inst.MINSTA_LJUS
        self.sparrtid = inst.SPARRTID_MS / 1000   # i sekunder

        self.omrade = None          # mask för målytan (None = hela bilden)
        self.bakgrund = None        # rödhetens medelvärde över tid (flyttal)
        self.senaste_skott = -1e9   # tidpunkt för senaste skottet
        self.laser_synlig = False   # True så länge en blixt syns i bilden
        self.vila_till = -1.0       # inga skott före den här tiden (se vila())

        # Sparas för visning i kontrollfönstret
        self.signal = 0             # starkaste röd-signalen i senaste bilden
        self.skillnad = None        # hur mycket rödare än bakgrunden varje pixel är
        self.mask = None            # pixlar som klarade både tröskel och ljusstyrka

    def nollstall_bakgrund(self):
        """Gör att bakgrunden lärs in på nytt från nästa bild."""
        self.bakgrund = None

    def vila(self, tid, sekunder):
        """Räkna inga skott på en stund, och lär in bakgrunden från varje bild under
        tiden. Används när målbilden ändras mycket, t.ex. när en tavla dyker upp."""
        self.vila_till = tid + sekunder

    def analysera(self, bild, tid):
        """
        Analyserar en kamerabild (BGR-format från OpenCV).
        Returnerar (x, y) i kamerapixlar om ett NYTT skott hittades, annars None.
        """
        # 1. Rödhetsbild. cv2.subtract stannar på 0 i stället för att slå runt.
        b, g, r = cv2.split(bild)
        gron_bla = cv2.addWeighted(g, 0.5, b, 0.5, 0)
        rodhet = cv2.subtract(r, gron_bla)

        # Lokala variabler, eftersom fönstren (en annan tråd) kan byta ut
        # bakgrund och målyta medan bilden analyseras.
        bakgrund = self.bakgrund
        omrade = self.omrade

        # Första bilden (eller ny bildstorlek): lär in bakgrunden och vänta
        if bakgrund is None or bakgrund.shape != rodhet.shape:
            self.bakgrund = rodhet.astype(np.float32)
            return None

        # Målbilden har nyss ändrats: följ med i den nya bilden och vänta
        if tid < self.vila_till:
            self.bakgrund = rodhet.astype(np.float32)
            self.laser_synlig = False
            self.signal = 0
            return None

        # 2. Hur mycket rödare än bakgrunden är varje pixel?
        skillnad = cv2.subtract(rodhet, cv2.convertScaleAbs(bakgrund))
        if omrade is not None and omrade.shape == skillnad.shape:
            skillnad = cv2.bitwise_and(skillnad, omrade)
        self.skillnad = skillnad
        self.signal = int(skillnad.max())

        # 3. Tröskling: tillräckligt mycket rödare OCH tillräckligt ljus
        _, rodare = cv2.threshold(skillnad, self.troskel, 255, cv2.THRESH_BINARY)
        _, ljus = cv2.threshold(r, self.minsta_ljus, 255, cv2.THRESH_BINARY)
        mask = cv2.bitwise_and(rodare, ljus)
        self.mask = mask
        antal = cv2.countNonZero(mask)

        # Stor förändring över hela bilden (lampa tänds, någon går förbi i röd
        # tröja, kameran ändrar exponering): inget skott, lär om bakgrunden.
        if antal > inst.STORSTA_ANDEL * mask.size:
            self.bakgrund = rodhet.astype(np.float32)
            return None

        # Låt bakgrunden långsamt följa med när bilden ändras. Blixten är så
        # kort att den knappt hinner påverka bakgrunden.
        cv2.accumulateWeighted(rodhet, bakgrund, inst.BAKGRUND_TAKT)

        # 4. Skydd mot dubbelräkning
        if antal < inst.MINSTA_PIXLAR:
            self.laser_synlig = False      # ingen blixt i bilden just nu
            return None
        if self.laser_synlig or tid - self.senaste_skott < self.sparrtid:
            self.laser_synlig = True       # samma blixt som förut, eller för tätt
            return None

        # 5. Nytt skott! Hitta blixtens mittpunkt.
        # Mitten av en överexponerad laserprick blir ofta vit, så bara den röda
        # ringen runt om klarar tröskeln. Vi "sväller" masken så att ringen
        # fylls i och tar sedan mittpunkten av den största fläcken.
        svalld = cv2.dilate(mask, np.ones((5, 5), np.uint8))
        _, _, statistik, mittpunkter = cv2.connectedComponentsWithStats(svalld)
        storsta = 1 + int(np.argmax(statistik[1:, cv2.CC_STAT_AREA]))  # 0 = bakgrund
        x, y = mittpunkter[storsta]

        self.senaste_skott = tid
        self.laser_synlig = True
        return float(x), float(y)
