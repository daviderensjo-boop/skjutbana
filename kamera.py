"""
Kameran: öppnar webbkameran och läser bilder i en egen tråd.

Varför en egen tråd? Laserblixten syns bara i 2–3 kamerabilder. Om fönstren
tar tid att rita (det gör de på en Raspberry Pi) får det inte leda till att
kamerabilder hoppas över. Därför läses och analyseras VARJE bild här, medan
fönstren bara visar den senaste bilden när de hinner.
"""

import queue
import sys
import threading
import time

import cv2

import installningar as inst


def oppna_kamera():
    """Öppnar webbkameran och ber om inställd upplösning och bildfrekvens."""
    if sys.platform.startswith("win"):
        # DirectShow startar snabbare på Windows och har en inställningsdialog
        kamera = cv2.VideoCapture(inst.KAMERA_INDEX, cv2.CAP_DSHOW)
    else:
        kamera = cv2.VideoCapture(inst.KAMERA_INDEX)
    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, inst.KAMERA_BREDD)
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, inst.KAMERA_HOJD)
    kamera.set(cv2.CAP_PROP_FPS, inst.KAMERA_FPS)
    return kamera


def forsta_bilden(kamera):
    """Vissa kameror behöver några försök innan första bilden kommer."""
    for _ in range(30):
        ok, bild = kamera.read()
        if ok and bild is not None:
            return bild
        time.sleep(0.1)
    return None


class Kameratrad(threading.Thread):
    def __init__(self, kamera, detektor):
        super().__init__(daemon=True)
        self.kamera = kamera
        self.detektor = detektor
        self.skott = queue.Queue()   # hittade skott: (x, y, tid) i kamerapixlar
        self.detektera = True        # sätts till False under kalibrering
        self.kor = True

        # Läses av fönstren
        self.senaste_bild = None
        self.bildnummer = 0
        self.kamera_ok = True
        self.fps = 0.0               # bilder per sekund som faktiskt analyseras
        self.topp = 0                # högsta röd-signalen de senaste 3 sekunderna
        self.topp_tid = 0.0

    def run(self):
        antal, start = 0, time.monotonic()
        while self.kor:
            ok, bild = self.kamera.read()   # väntar tills nästa bild finns
            if not ok or bild is None:
                self.kamera_ok = False
                time.sleep(0.1)
                continue
            self.kamera_ok = True
            nu = time.monotonic()

            if self.detektera:
                punkt = self.detektor.analysera(bild, nu)
                if punkt is not None:
                    self.skott.put((punkt[0], punkt[1], nu))

            # Statistik för signalmätaren i kontrollfönstret
            signal = self.detektor.signal
            if signal >= self.topp or nu - self.topp_tid > 3:
                self.topp, self.topp_tid = signal, nu
            antal += 1
            if nu - start >= 1.0:
                self.fps = antal / (nu - start)
                antal, start = 0, nu

            self.senaste_bild = bild
            self.bildnummer += 1

    def stoppa(self):
        self.kor = False
        self.join(timeout=1.0)
        self.kamera.release()
