"""
Ljudeffekter: skott, träff i stål, omladdning och klick från ett tomt magasin.

Ljuden räknas fram här när programmet startar, så inga ljudfiler behövs. De spelas
med winsound på Windows och aplay på Raspberry Pi. Stäng av med LJUDEFFEKTER i
installningar.py.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

TAKT = 22050   # ljudprover per sekund


def _tid(sekunder):
    return np.arange(int(TAKT * sekunder)) / TAKT


def _skott():
    t = _tid(0.5)
    brus = np.random.default_rng(1).normal(0, 1, t.size)
    morkt = np.convolve(brus, np.ones(12) / 12, "same") * 2.5
    return (0.5 * brus * np.exp(-60 * t) + 0.5 * morkt * np.exp(-14 * t)
            + 0.7 * np.sin(2 * np.pi * 75 * t) * np.exp(-16 * t))


def _stal():
    t = _tid(1.0)
    ton = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-d * t)
              for f, a, d in ((1870, 0.5, 6), (3120, 0.3, 8), (4630, 0.2, 11)))
    skott = _skott()
    ton[:skott.size] += 0.6 * skott
    return ton


def _klick(langd=0.08):
    t = _tid(langd)
    return (0.5 * np.random.default_rng(2).normal(0, 1, t.size) * np.exp(-150 * t)
            + 0.4 * np.sin(2 * np.pi * 1400 * t) * np.exp(-90 * t))


def _ladda():
    ljud = np.zeros(int(TAKT * 0.95))
    for start, styrka in ((0.0, 0.6), (0.45, 1.0), (0.75, 0.8), (0.82, 1.0)):
        k = _klick() * styrka
        i = int(start * TAKT)
        ljud[i:i + k.size] += k
    return ljud


class Ljud:
    def __init__(self):
        self.mapp = tempfile.mkdtemp(prefix="skjutbana-ljud-")
        for namn, data in (("skott", _skott()), ("stal", _stal()), ("klick", _klick()),
                           ("ladda", _ladda())):
            data = data / np.abs(data).max() * 0.8
            with wave.open(self.fil(namn), "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(TAKT)
                f.writeframes((data * 32767).astype("<i2").tobytes())

    def fil(self, namn):
        return os.path.join(self.mapp, namn + ".wav")

    def spela(self, namn):
        """Spelar utan att vänta. Saknas ljudkort händer ingenting."""
        try:
            if sys.platform.startswith("win"):
                import winsound
                winsound.PlaySound(self.fil(namn), winsound.SND_FILENAME | winsound.SND_ASYNC
                                   | winsound.SND_NODEFAULT)
            elif shutil.which("aplay"):
                subprocess.Popen(["aplay", "-q", self.fil(namn)], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
        except (OSError, RuntimeError):
            pass

    def stang(self):
        try:
            if sys.platform.startswith("win"):
                import winsound
                winsound.PlaySound(None, 0)   # släpp filen
        except RuntimeError:
            pass
        shutil.rmtree(self.mapp, ignore_errors=True)
