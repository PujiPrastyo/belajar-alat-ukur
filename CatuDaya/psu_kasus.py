"""Kasus catu daya: alat yang tidak bekerja, dan sebabnya terlihat di layar GPP-4323.

Setiap kerusakan mengubah setelan catu dayanya, kabelnya, atau bendanya. Semuanya bisa dibedakan
dari angka tegangan, arus, dan tulisan CV, CC, OVP, atau OCP.
"""

import math
from dataclasses import dataclass, field

from psu import Aki, Benda, Lampu, Led, Papan5V, Resistor


class Rusak(Benda):
    """Benda biasa dengan cacat: kabel buruk (hambatan seri), jalur bocor, atau putus."""

    def __init__(self, asli, seri=0.0, bocor=math.inf, putus=False):
        super().__init__()
        self.asli, self.seri, self.bocor, self.putus = asli, seri, bocor, putus
        self.nama, self.uraian, self.pesan_rusak = asli.nama, asli.uraian, asli.pesan_rusak
        self.v_rusak, self.i_rusak, self.v_wajar = asli.v_rusak, asli.i_rusak, asli.v_wajar

    def _di_dalam(self, v):
        """Tegangan yang benar-benar sampai ke bendanya."""
        if not self.seri or self.putus:
            return v
        a, b = sorted((0.0, v))
        for _ in range(50):
            c = (a + b) / 2
            if c + self.asli.tarik(c) * self.seri > v:
                b = c
            else:
                a = c
        return a

    def tarik(self, v):
        dalam = 0.0 if self.putus else self.asli.tarik(self._di_dalam(v))
        return dalam + v / self.bocor

    def periksa(self):
        self.asli.volt, self.asli.arus = self._di_dalam(self.volt), self.arus
        baru = not self.putus and self.asli.periksa()
        self.rusak = self.asli.rusak
        return baru

    @property
    def terang(self):
        self.asli.volt, self.asli.arus = self._di_dalam(self.volt), self.asli.tarik(
            self._di_dalam(self.volt))
        return 0.0 if self.putus else getattr(self.asli, "terang", 0.0)


@dataclass(frozen=True)
class KasusPsu:
    kunci: str                # disimpan di catudaya.json, jangan diubah
    judul: str
    cerita: str
    benda: object = field(hash=False)            # membuat bendanya yang sehat
    setelan: dict = field(hash=False)            # {kanal: (volt, ampere)} yang sehat
    tindakan: dict = field(hash=False)
    bukti: dict = field(hash=False)
    ubah: dict = field(hash=False)               # {kerusakan: yang berbeda dari yang sehat}
    kabel: tuple = ("1+", "1-")
    rangkai: str = ""                            # "SER" untuk CH1 dan CH2 yang diseri

    def siapkan(self, rusak=None):
        """{"benda", "setelan", "kabel", "rangkai", "ovp", "ocp"} untuk satu keadaan."""
        beda = self.ubah.get(rusak, {})
        benda = self.benda()
        if cacat := beda.get("cacat"):
            benda = Rusak(benda, **cacat)
        return {"benda": benda, "setelan": {**self.setelan, **beda.get("setelan", {})},
                "kabel": beda.get("kabel", self.kabel), "rangkai": beda.get("rangkai", self.rangkai),
                "ovp": beda.get("ovp"), "ocp": beda.get("ocp")}


DAFTAR = (
    KasusPsu(
        "lampu", "Lampu yang redup",
        "“Lampu 12 V ini terang di aki mobil, tetapi redup di catu daya saya.” Lampunya 1,2 A, "
        "tersambung ke CH1.",
        Lampu, {1: (12.0, 1.5)},
        {"batas": "Naikkan batas arusnya", "volt": "Naikkan tegangannya ke 12 V",
         "kabel": "Ganti kabel jepitnya"},
        {"batas": "Tertulis CC, dan arusnya berhenti di 0,5 A. Catu dayanya yang menahan.",
         "volt": "Tertulis CV dan arusnya wajar, tetapi tegangannya hanya 6 V.",
         "kabel": "Layarnya 12 V dan CV, tetapi arusnya jauh di bawah 1,2 A. Sisa tegangannya "
                  "hilang di kabel."},
        {"batas": {"setelan": {1: (12.0, 0.5)}}, "volt": {"setelan": {1: (6.0, 1.5)}},
         "kabel": {"cacat": {"seri": 10.0}}}),
    KasusPsu(
        "papan", "Papan yang tidak mau menyala",
        "“Papan 5 V saya mati total. Lampu tandanya tidak menyala.” Papannya menarik 80 mA, "
        "tersambung ke CH3.",
        Papan5V, {3: (5.0, 0.2)},
        {"putus": "Sambung lagi kabel catu di papannya", "korslet": "Cari jalur yang korslet di papannya",
         "volt": "Naikkan tegangannya ke 5 V", "batas": "Naikkan batas arusnya"},
        {"putus": "Tegangannya 5 V, tetapi arusnya 0 A. Tidak ada yang mengalir ke papannya.",
         "korslet": "Tertulis CC dan tegangannya hampir 0 V. Papannya menarik sebanyak yang diizinkan.",
         "volt": "Tertulis CV, tetapi tegangannya hanya 3,3 V.",
         "batas": "Tertulis CC di 0,03 A, padahal papannya butuh 0,08 A."},
        {"putus": {"cacat": {"putus": True}}, "korslet": {"cacat": {"bocor": 0.5}},
         "volt": {"setelan": {3: (3.3, 0.2)}}, "batas": {"setelan": {3: (5.0, 0.03)}}},
        kabel=("3+", "3-")),
    KasusPsu(
        "putus", "Keluaran yang mati sendiri",
        "“Setiap saya nyalakan, keluarannya langsung mati.” Bebannya resistor 10 Ω di CH1, 12 V.",
        lambda: Resistor(10, 50), {1: (12.0, 1.5)},
        {"ocp": "Naikkan batas OCP", "ovp": "Naikkan batas OVP",
         "hubung": "Cari jalur korslet yang membuat OCP memutus"},
        {"ocp": "OCP merah, dan batasnya 1 A. Bebannya memang butuh 1,2 A.",
         "ovp": "OVP merah. Batasnya 10 V, di bawah tegangan yang disetel.",
         "hubung": "OCP merah, padahal batasnya 1,4 A, di atas kebutuhan 1,2 A. Ada jalan lain "
                   "untuk arusnya."},
        {"ocp": {"ocp": 1.0}, "ovp": {"ovp": 10.0}, "hubung": {"ocp": 1.4, "cacat": {"bocor": 20.0}}}),
    KasusPsu(
        "led", "LED yang tidak menyala",
        "“LED-nya masih baru, tetapi gelap.” Rangkaiannya LED merah dan resistor 330 Ω di CH1, 5 V.",
        lambda: Led(330), {1: (5.0, 0.05)},
        {"balik": "Tukar kabel merah dan hitamnya", "putus": "Ganti LED-nya",
         "volt": "Naikkan tegangannya ke 5 V"},
        {"balik": "Tegangannya 5 V dan arusnya 0 A. Kabel merahnya di terminal −.",
         "putus": "Tegangannya 5 V, kabelnya benar, tetapi arusnya 0 A.",
         "volt": "Tegangannya hanya 1,5 V, di bawah yang dibutuhkan LED merah."},
        {"balik": {"kabel": ("1-", "1+")}, "putus": {"cacat": {"putus": True}},
         "volt": {"setelan": {1: (1.5, 0.05)}}}),
    KasusPsu(
        "seri", "Tegangan 24 V yang tinggal setengah",
        "“Seharusnya 24 V, tetapi yang sampai hanya separuhnya.” Resistor 100 Ω di CH1+ dan CH2−, "
        "memakai mode Series.",
        lambda: Resistor(100, 10), {1: (12.0, 0.5), 2: (12.0, 0.5)},
        {"kabel": "Pindahkan kabel hitam ke CH2−", "volt": "Naikkan Vset CH1 ke 12 V",
         "batas": "Naikkan batas arusnya"},
        {"kabel": "Kabel hitamnya di CH1−, jadi hanya satu kanal yang terpakai.",
         "volt": "Kabelnya benar dan tertulis CV, tetapi Vset CH1 hanya 6 V. CH2 mengikutinya.",
         "batas": "Tertulis CC di 0,12 A. Bebannya butuh 0,24 A."},
        {"kabel": {"kabel": ("1+", "1-")}, "volt": {"setelan": {1: (6.0, 0.5), 2: (6.0, 0.5)}},
         "batas": {"setelan": {1: (12.0, 0.12), 2: (12.0, 0.12)}}},
        kabel=("1+", "2-"), rangkai="SER"),
    KasusPsu(
        "aki", "Aki yang tidak mau terisi",
        "“Semalaman disambung, akinya tetap kosong.” Aki 12 V diisi dari CH1 dengan 13,8 V dan "
        "batas 2 A. Arus pengisiannya seharusnya sampai ke batas itu.",
        Aki, {1: (13.8, 2.0)},
        {"volt": "Naikkan tegangannya ke 13,8 V", "lemah": "Ganti akinya",
         "kabel": "Sambung lagi kabel jepitnya"},
        {"volt": "Vset-nya 12 V, di bawah tegangan akinya sendiri, jadi tidak ada yang mengalir.",
         "lemah": "Tegangannya 13,8 V dan tertulis CV, tetapi arusnya hanya sekitar 0,6 A. Hambatan "
                  "dalam akinya terlalu besar.",
         "kabel": "Tegangannya 13,8 V, di atas tegangan aki, tetapi arusnya tepat 0 A."},
        {"volt": {"setelan": {1: (12.0, 2.0)}}, "lemah": {"cacat": {"seri": 1.85}},
         "kabel": {"cacat": {"putus": True}}}),
)
