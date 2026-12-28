"""Kasus perbaikan: keluhan pemakai, tanpa petunjuk harus mengukur di mana."""

from dataclasses import dataclass

import benda


@dataclass(frozen=True)
class Kasus:
    judul: str
    cerita: str
    kelas: type        # rangkaian di benda.py
    tindakan: dict     # kerusakan -> perbaikan yang benar
    wajar: int         # jumlah pengukuran yang wajar untuk teknisi

    @property
    def kunci(self):
        """Setiap kasus memakai rangkaian yang berbeda."""
        return self.kelas.kunci


DAFTAR = [
    Kasus("Adaptor router mati",
          "“Router saya tiba-tiba mati. Stopkontaknya normal, charger ponsel di situ masih "
          "bisa.” Seharusnya adaptor ini mengeluarkan sekitar 11 V DC.",
          benda.Adaptor,
          {"kabel": "Ganti kabel listrik ke trafo", "trafo": "Ganti trafo",
           "dioda": "Ganti dioda penyearah", "kapasitor": "Ganti kapasitor perata"}, 3),
    Kasus("Lampu kamar tidak menyala",
          "“Lampunya mati sejak pagi. Bohlam sudah saya kencangkan, tetap tidak menyala.” "
          "Ini hanya simulasi. Di rumah, serahkan ke teknisi listrik.",
          benda.Rumah,
          {"mcb": "Periksa dan ganti MCB", "saklar": "Ganti saklar dinding",
           "kabel": "Perbaiki kabel dari saklar ke lampu", "lampu": "Ganti bohlam",
           "netral": "Perbaiki sambungan kabel netral"}, 4),
    Kasus("Lampu belajar bertenaga baterai",
          "“Lampu ini tidak mau terang, padahal baterainya baru saya beli minggu lalu.”",
          benda.Rangkaian,
          {"baterai": "Ganti baterai", "sakelar": "Ganti sakelar",
           "resistor": "Ganti resistor", "lampu": "Ganti lampu",
           "kabel": "Sambung kabel dari lampu ke baterai"}, 4),
    Kasus("Lampu hias mati sebelah",
          "“Lampu hias saya ada dua. Yang satu mati, yang lain masih menyala.”",
          benda.Paralel,
          {"lampu1": "Ganti lampu L1", "lampu2": "Ganti lampu L2",
           "kabel1": "Sambung kabel cabang L1", "kabel2": "Sambung kabel cabang L2"}, 2),
    Kasus("Sensor membaca angka aneh",
          "“Sensor ini butuh 6 V dari dua resistor yang sama besar, tetapi angkanya kacau.”",
          benda.Pembagi,
          {"catu": "Perbaiki catu daya", "r1": "Ganti R1 yang putus",
           "r2": "Ganti R2 yang putus", "r1_naik": "Ganti R1 yang nilainya berubah"}, 2),
]
