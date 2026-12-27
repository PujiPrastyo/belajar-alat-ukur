"""Tulisan bawaan Qt dalam bahasa Indonesia: tombol dialog dan menu klik kanan kolom isian."""

from PyQt5.QtCore import QTranslator

_KATA = {
    "OK": "OK", "Yes": "Ya", "No": "Tidak", "Cancel": "Batal", "Close": "Tutup", "Save": "Simpan",
    "Open": "Buka", "Discard": "Buang", "Apply": "Terapkan", "Reset": "Kembalikan",
    "Help": "Bantuan", "Retry": "Coba lagi", "Ignore": "Abaikan", "Abort": "Hentikan",
    "Undo": "Urungkan", "Redo": "Ulangi", "Cut": "Potong", "Copy": "Salin", "Paste": "Tempel",
    "Delete": "Hapus", "Select All": "Pilih semua",
}


class Penerjemah(QTranslator):
    def translate(self, _konteks, teks, *_):
        """None berarti tulisan aslinya dipakai."""
        return _KATA.get((teks or "").replace("&", ""))

    def isEmpty(self):
        return False


def pasang(app):
    """Dipanggil sekali setelah QApplication dibuat."""
    penerjemah = Penerjemah(app)
    app.installTranslator(penerjemah)
    return penerjemah
