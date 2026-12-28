"""Suara pendek yang dibuat sendiri, tanpa berkas tambahan. Hanya aktif di Windows."""

import math
import random
import struct
import tempfile
import wave
from pathlib import Path

try:
    import winsound
except ImportError:  # bukan Windows
    winsound = None

LAJU = 22050


def _klik(t, acak):
    """Sakelar berpindah: ketukan pendek."""
    return (0.5 * math.sin(2 * math.pi * 1900 * t) + acak.uniform(-0.6, 0.6)) * math.exp(-t * 260)


def _tempel(t, acak):
    """Ujung probe menyentuh logam."""
    return 0.35 * math.sin(2 * math.pi * 3200 * t) * math.exp(-t * 150)


def _putus(t, acak):
    """Sekring putus: letupan dan desis."""
    return (acak.uniform(-1, 1) * math.exp(-t * 17)
            + 0.6 * math.sin(2 * math.pi * 90 * t) * math.exp(-t * 12))


def _tepat(t, acak):
    """Dua nada naik."""
    nada, u = (660, t) if t < 0.11 else (990, t - 0.11)
    return 0.4 * math.sin(2 * math.pi * nada * u) * math.exp(-u * 11)


def _salah(t, acak):
    """Satu nada rendah."""
    return 0.4 * math.sin(2 * math.pi * 210 * t) * math.exp(-t * 9)


def _bip(t, acak):
    """Bunyi tombol alat digital."""
    return 0.3 * math.sin(2 * math.pi * 2300 * t) * min(1.0, t * 400)


def _bip2(t, acak):
    """Dua bip: tombolnya tidak berfungsi di mode ini."""
    return _bip(t % 0.11, acak) if t % 0.11 < 0.05 else 0.0


_BENTUK = {"bip": (_bip, 0.06), "bip2": (_bip2, 0.17), "klik": (_klik, 0.03),
           "tempel": (_tempel, 0.05), "putus": (_putus, 0.4), "tepat": (_tepat, 0.42),
           "salah": (_salah, 0.35)}


def buat(nama, berkas):
    """Menulis satu suara sebagai berkas WAV."""
    bentuk, lama = _BENTUK[nama]
    acak = random.Random(4)
    isi = b"".join(
        struct.pack("<h", round(26000 * max(-1.0, min(1.0, bentuk(i / LAJU, acak)))))
        for i in range(round(LAJU * lama)))
    with wave.open(str(berkas), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(LAJU)
        w.writeframes(isi)


class Suara:
    def __init__(self, aktif=True):
        self.aktif = aktif
        self._folder = None

    def bunyikan(self, nama):
        if not self.aktif or winsound is None:
            return
        try:
            if self._folder is None:
                self._folder = tempfile.TemporaryDirectory(prefix="multimeter_",
                                                           ignore_cleanup_errors=True)
            berkas = Path(self._folder.name) / f"{nama}.wav"
            if not berkas.exists():
                buat(nama, berkas)
            winsound.PlaySound(str(berkas), winsound.SND_FILENAME | winsound.SND_ASYNC
                               | winsound.SND_NODEFAULT)
        except (OSError, RuntimeError):
            self.aktif = False  # tidak ada perangkat suara; jangan mengganggu latihan
