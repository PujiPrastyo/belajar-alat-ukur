"""Tema terang dan gelap untuk panel, meja, dan beranda. Warna alat ukurnya tidak berubah."""

import re

aktif = False                      # True selama tema gelap dipakai
skala = 1.0                        # ukuran tulisan panel, diatur aplikasi gabungan
awal = None                        # tema dari aplikasi gabungan; None: memakai setelan sendiri

# Warna gaya terang -> gelap. Latar dan tulisan dipisah karena satu warna bisa dipakai keduanya.
_LATAR = {
    "white": "#2d363e", "#ffffff": "#262e35", "#eef2f5": "#20272d", "#c6d0d7": "#12171b",
    "#cfd8de": "#12171b", "#e9eef2": "#333d46", "#dce4ea": "#3d4852", "#eef4fa": "#34404b",
    "#e6f0fa": "#22384d", "#e0f3e6": "#1f3d2b", "#f4f6f8": "#232a30", "#dbe8f5": "#3a4c5e",
    "#fdf0d5": "#43361a", "#fde4e2": "#47211f", "#e3e9ee": "#3a454e", "#e6ebee": "#3a454e",
    "#b9c4cc": "#55626c", "#0b5cad": "#1b6cc2", "#0d6dcc": "#2a7dd6", "#f1f5f8": "#3a454f",
}
_TULISAN = {
    "#1d2529": "#e7ecef", "#5a666e": "#a5b1ba", "#46525a": "#bcc7cf", "#3f4a52": "#c9d3da",
    "#0b5cad": "#6db4f7", "#8a959d": "#727e87", "#14582a": "#a9e5bd", "#6e4700": "#f4d493",
    "#96201a": "#f6b3ae",
}
_GARIS = {
    "#dfe5ea": "#3a454e", "#a9c6e3": "#40607e", "#d3dbe1": "#434f59", "#e6ebef": "#333d46",
    "#b9c4cc": "#4c5963", "#e9eef2": "#333d46", "#dce4ea": "#3d4852", "#0b5cad": "#4b9ae8",
    "#96201a": "#96201a",
}
# Bagian yang gaya bawaannya selalu terang: daftar pilihan, tabel, dialog, dan petunjuk.
_TAMBAHAN = """
QAbstractItemView { background: #2d363e; color: #e7ecef; border: 1px solid #4c5963;
                    selection-background-color: #1b6cc2; selection-color: white;
                    alternate-background-color: #333d46; gridline-color: #434f59; }
QHeaderView::section { background: #333d46; color: #e7ecef; border: none; padding: 3px; }
QTableCornerButton::section { background: #333d46; border: none; }
QDialog { background: #262e35; }
QDialog QPushButton { background: #333d46; border: 1px solid #4c5963; border-radius: 7px;
                      padding: 6px 16px; }
QDialog QPushButton:hover { background: #3d4852; }
QMenu { background: #2d363e; color: #e7ecef; border: 1px solid #4c5963; padding: 4px; }
QMenu::item { padding: 6px 26px 6px 24px; border-radius: 5px; }
QMenu::item:selected { background: #1b6cc2; }
QMenu::item:disabled { color: #727e87; }
QMenu::separator { height: 1px; background: #434f59; margin: 4px 8px; }
QToolTip { background: #333d46; color: #e7ecef; border: 1px solid #4c5963; }
"""
_WARNA = r"#[0-9a-fA-F]{6}|\bwhite\b"


def gaya(teks, ukuran=None):
    """Lembar gaya Qt sesuai tema dan ukuran tulisan yang dipakai."""
    kali = ukuran or skala
    if kali != 1:
        teks = re.sub(r"font-size:\s*(\d+)px", lambda m: f"font-size: {round(int(m[1]) * kali)}px", teks)
    if not aktif:
        return teks

    def satu(cocok):
        sifat, isi = cocok.groups()
        kamus = (_TULISAN if sifat == "color" else _GARIS if sifat.startswith("border") else
                 _LATAR if sifat.startswith("background") else {})
        return f"{sifat}:" + re.sub(_WARNA, lambda m: kamus.get(m[0].lower(), m[0]), isi)

    return re.sub(r"([\w-]+)\s*:([^;{}]*(?:\{[^}]*\})?[^;{}]*)(?=;)", satu, teks) + _TAMBAHAN


def warna(isi):
    """Warna untuk yang digambar sendiri di panel atau meja."""
    if not aktif:
        return isi
    return _TULISAN.get(isi) or _LATAR.get(isi) or _GARIS.get(isi) or isi


def alas():
    """(warna atas, warna bawah, garis tepi) alas kerja di bawah alat."""
    return ("#3a4e57", "#26363e", "#4d646e") if aktif else ("#d6e1e5", "#b3c3ca", "#a3b5bd")


def kartu():
    """(atas, bawah, tulisan, tulisan redup, alur tombol) untuk kartu kecil di meja."""
    if aktif:
        return "#3d4852", "#2f3942", "#e7ecef", "#a5b1ba", "#232b32"
    return "#ffffff", "#e9edf0", "#1d2529", "#5a666e", "#cfd7dc"
