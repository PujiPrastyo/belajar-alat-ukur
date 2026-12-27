"""Mencatat galat aplikasi, supaya penyebabnya bisa dicari kemudian.

Galat ditulis ke catatan_galat.txt lengkap dengan apa yang dilakukan sesaat sebelumnya. Isi ketikan
tidak pernah dicatat, hanya bahwa ada tombol yang ditekan.
"""

import faulthandler
import platform
import sys
import tempfile
import time
import traceback
from collections import deque
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import PYQT_VERSION_STR, QEvent, QObject, QTimer, pyqtSignal

from versi import VERSI

BATAS_UKURAN = 200_000                       # huruf; bagian terlama dibuang jika lebih
JEDA_DETAK, MACET = 250, 1500                # milidetik
GARIS = "=" * 70
_TOMBOL = {1: "kiri", 2: "kanan", 4: "tengah"}


class Pencatat(QObject):
    tercatat = pyqtSignal()                  # ada galat baru

    def __init__(self, folder, tempat=lambda: ""):
        """tempat: fungsi yang mengembalikan alat dan halaman yang sedang dibuka."""
        super().__init__()
        self.berkas, self.tempat = Path(folder) / "catatan_galat.txt", tempat
        self.kejadian = deque(maxlen=60)
        self.jumlah = 0                      # galat sejak aplikasi dibuka
        self._layar = None
        self._detak = QTimer(self, interval=JEDA_DETAK)
        self._detak.timeout.connect(self._periksa_macet)
        self._terakhir = time.monotonic()
        self._detak.start()
        self._mati = None

    # --- Yang terjadi ----------------------------------------------------

    def catat(self, isi):
        self.kejadian.append(f"{datetime.now():%H:%M:%S.%f}"[:-3] + f"  {isi}")

    def pantau(self, jendela):
        """Mencatat klik yang benar-benar sampai ke jendela ini."""
        pegangan = jendela.windowHandle()
        if pegangan is not None and self._layar is None:
            self._layar = jendela
            pegangan.installEventFilter(self)

    def eventFilter(self, _, kejadian):
        jenis = kejadian.type()
        if jenis in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease,
                     QEvent.MouseButtonDblClick):
            apa = {QEvent.MouseButtonPress: "tekan", QEvent.MouseButtonRelease: "lepas"}.get(
                jenis, "klik ganda")
            xy = kejadian.pos()
            self.catat(f"{apa} {_TOMBOL.get(int(kejadian.button()), 'lain')} "
                       f"({xy.x()}, {xy.y()}) {self._benda(xy)}")
        elif jenis == QEvent.KeyPress:
            self.catat("tombol papan ketik")
        elif jenis == QEvent.Wheel:
            self.catat(f"roda {kejadian.angleDelta().y():+d}")
        return False

    def _benda(self, xy):
        w = self._layar.childAt(xy)
        if w is None:
            return "jendela"
        tulisan = getattr(w, "text", None)
        isi = tulisan() if callable(tulisan) and hasattr(w, "clicked") else ""
        return f"{type(w).__name__}{f' “{isi}”' if isi else ''} [{self.tempat()}]"

    def _periksa_macet(self):
        kini = time.monotonic()
        jeda, self._terakhir = 1000 * (kini - self._terakhir), kini
        if jeda > MACET:
            self.catat(f"layar diam {jeda / 1000:.1f} detik")

    # --- Galat -----------------------------------------------------------

    def pasang(self):
        """Menangkap galat yang tidak tertangani, termasuk berhenti mendadak."""
        sys.excepthook = self.galat
        mati = Path(tempfile.gettempdir()) / "belajar_alat_ukur_berhenti.txt"
        try:
            lama = mati.read_text("utf-8", "replace") if mati.exists() else ""
            if lama.strip():
                self._tulis("Aplikasi berhenti mendadak pada pemakaian sebelumnya", lama)
            self._mati = open(mati, "w", encoding="utf-8")
            faulthandler.enable(self._mati)
        except OSError:
            self._mati = None

    def lepas(self):
        sys.excepthook = sys.__excepthook__
        self._detak.stop()
        if self._mati:
            faulthandler.disable()
            self._mati.close()
            self._mati = None

    def galat(self, jenis, nilai, jejak):
        if issubclass(jenis, KeyboardInterrupt):
            sys.__excepthook__(jenis, nilai, jejak)
            return
        self._tulis(f"{jenis.__name__}: {nilai}",
                    "".join(traceback.format_exception(jenis, nilai, jejak)))
        self.jumlah += 1
        self.tercatat.emit()

    def _tulis(self, judul, isi):
        teks = "\n".join((
            GARIS, f"{datetime.now():%d-%m-%Y %H:%M:%S}  {judul}", self._keadaan(), "", isi.rstrip(),
            "", "Yang terjadi sebelumnya:", *self.kejadian, "", ""))
        try:
            lama = self.berkas.read_text(encoding="utf-8") if self.berkas.exists() else ""
            self.berkas.write_text((lama + teks)[-BATAS_UKURAN:], encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            pass                             # pencatat tidak boleh menambah galat baru

    def _keadaan(self):
        w = self._layar
        ukuran = (f", jendela {w.width()}x{w.height()}, skala {w.devicePixelRatioF():g}"
                  if w is not None else "")
        try:
            tempat = self.tempat()
        except Exception:                    # noqa: BLE001 - keadaannya mungkin sedang rusak
            tempat = "tidak diketahui"
        return (f"Versi {VERSI}. Dibuka: {tempat}. Windows {platform.version()}, Python "
                f"{platform.python_version()}, PyQt {PYQT_VERSION_STR}{ukuran}")

    # --- Untuk beranda ---------------------------------------------------

    def ringkas(self):
        """(jumlah galat di berkas, waktu yang terakhir atau "")"""
        try:
            blok = self.berkas.read_text(encoding="utf-8").split(GARIS)[1:]
        except (OSError, UnicodeDecodeError):
            return 0, ""
        return len(blok), blok[-1].strip()[:16] if blok else ""

    def simpan(self, berkas):
        """Laporan lengkap: kejadian terakhir, lalu galat yang pernah tercatat."""
        try:
            lama = self.berkas.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            lama = "Belum ada galat yang tercatat.\n"
        Path(berkas).write_text("\n".join((
            f"Catatan masalah Belajar Alat Ukur, {datetime.now():%d-%m-%Y %H:%M:%S}",
            self._keadaan(), "", "Kejadian terakhir:", *(self.kejadian or ("(belum ada)",)), "",
            lama)), encoding="utf-8")
