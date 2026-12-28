"""Materi pelajaran yang menunjuk ke alatnya.

Nama tombol dan bagian alat di dalam teks menjadi tautan. Selama mouse di atasnya, bagian itu
dibingkai kuning di alatnya; diklik, bingkainya menetap.
"""

import html
import re

from PyQt5.QtCore import QEvent, Qt

import tema
from widget import Teks

PETUNJUK = "Arahkan mouse ke tulisan biru untuk melihat letaknya di alat."


def tautkan(teks, istilah, warna="#0b5cad"):
    """HTML dari teks. istilah: {tulisan: kunci bagian}. Hanya yang pertama kali disebut."""
    hasil = html.escape(teks, quote=False)
    if istilah:
        # Huruf pertamanya boleh besar, karena bisa di awal kalimat.
        pola = "|".join(f"[{t[0]}{t[0].upper()}]{re.escape(t[1:])}" if t[0].islower() else re.escape(t)
                        for t in sorted(istilah, key=len, reverse=True))
        sudah = set()

        def ganti(m):
            t = m[0] if m[0] in istilah else m[0][0].lower() + m[0][1:]
            if t in sudah:
                return m[0]
            sudah.add(t)
            return f'<a href="{istilah[t]}" style="color: {warna}">{m[0]}</a>'

        hasil = re.sub(rf"(?<![\w/])(?:{pola})(?![\w/])", ganti, hasil)
    return hasil.replace("\n", "<br>")


class Materi(Teks):
    def __init__(self, alat, istilah):
        super().__init__()
        self.alat, self.istilah, self.tetap, self._asli, self._warna = alat, istilah, None, "", ""
        self.setTextFormat(Qt.RichText)
        self.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.linkHovered.connect(lambda k: self._tunjuk(k or self.tetap))
        self.linkActivated.connect(self._klik)

    def tulis(self, teks):
        """True jika ada bagian alat yang bisa ditunjuk."""
        self._asli, self.tetap, self._warna = teks, None, tema.warna("#0b5cad")
        self.setText(tautkan(teks, self.istilah, self._warna))
        self._tunjuk(None)
        return "<a href" in self.text()

    def _klik(self, kunci):
        self.tetap = None if kunci == self.tetap else kunci
        self._tunjuk(self.tetap)

    def _tunjuk(self, kunci):
        self.alat.tunjuk = kunci or None
        self.alat.update()

    def changeEvent(self, kejadian):
        super().changeEvent(kejadian)
        if kejadian.type() == QEvent.StyleChange and self._warna not in ("", tema.warna("#0b5cad")):
            self._warna = tema.warna("#0b5cad")          # temanya baru diganti
            self.setText(tautkan(self._asli, self.istilah, self._warna))
