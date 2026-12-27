"""Tanggapan frekuensi: titik ukur, penguatan dalam dB, dan frekuensi batasnya."""

import math
from dataclasses import dataclass

TURUN = 20 * math.log10(math.sqrt(0.5))      # -3,01 dB
MIRING = 0.35                                # dB antara dua titik yang belum datar
CUKUP = 6                                    # titik untuk kurva yang layak
SARAN = tuple(x * 10 ** k for k in range(1, 6) for x in (1, 2, 5))


@dataclass(frozen=True)
class Titik:
    f: float
    masuk: float              # Vpp di masukan (CH1)
    keluar: float             # Vpp di keluaran (CH2)

    @property
    def db(self):
        return 20 * math.log10(max(self.keluar / self.masuk, 1e-6))


class Kurva:
    def __init__(self, titik=()):
        self.titik = []
        for t in titik:
            self.tambah(t)

    def tambah(self, t):
        """Frekuensi yang sama (selisih di bawah 1%) menggantikan titik lama."""
        self.titik = sorted([x for x in self.titik if abs(x.f / t.f - 1) > 0.01] + [t],
                            key=lambda x: x.f)

    def hapus(self, t):
        self.titik = [x for x in self.titik if x != t]

    @property
    def puncak(self):
        return max(t.db for t in self.titik)

    def batas(self):
        """[(frekuensi, "bawah" atau "atas")] di -3 dB dari puncak."""
        if len(self.titik) < 2:
            return []
        ambang, hasil = self.puncak + TURUN, []
        for a, b in zip(self.titik, self.titik[1:]):
            if (a.db < ambang) != (b.db < ambang):
                x = (ambang - a.db) / (b.db - a.db)
                f = a.f * (b.f / a.f) ** x
                hasil.append((f, "atas" if a.db > b.db else "bawah"))
        return hasil

    @property
    def jenis(self):
        sisi = {s for _, s in self.batas()}
        return {frozenset(("atas",)): "Lolos rendah", frozenset(("bawah",)): "Lolos tinggi",
                frozenset(("atas", "bawah")): "Lolos pita"}.get(frozenset(sisi), "")

    @property
    def jarang(self):
        """Frekuensi batas yang belum punya titik ukur di dekatnya (15%)."""
        return [f for f, _ in self.batas()
                if all(max(t.f / f, f / t.f) > 1.15 for t in self.titik)]

    def saran(self):
        """Frekuensi yang sebaiknya diukur berikutnya, atau None jika sudah cukup."""
        if self.batas():
            # Puncaknya harus sudah datar, karena batas -3 dB dihitung dari sana.
            a, b, y, z = (*self.titik[:2], *self.titik[-2:])
            if a.db - b.db > MIRING and a.db > self.puncak - 0.05 and a.f > 15:
                return _bulat(a.f / 2)
            if z.db - y.db > MIRING and z.db > self.puncak - 0.05 and z.f < 1e6:
                return _bulat(z.f * 2)
        if self.jarang:
            return _bulat(self.jarang[0])
        if self.batas() and len(self.titik) >= CUKUP:
            return None
        belum = [f for f in SARAN if 100 <= f <= 20000
                 and all(abs(t.f / f - 1) > 0.3 for t in self.titik)]
        return belum[0] if belum else None


def _bulat(f):
    """Dibulatkan ke dua angka, supaya mudah diketik."""
    k = 10 ** (math.floor(math.log10(f)) - 1)
    return round(f / k) * k


def batas_teori(respon, f0, f1):
    """Frekuensi batas dari fungsi respon(f), dicari di antara f0 dan f1."""
    n = 240
    k = Kurva()
    k.titik = [Titik(f, 1.0, max(respon(f), 1e-9))
               for f in (f0 * (f1 / f0) ** (i / n) for i in range(n + 1))]
    return k.batas()


def tulis_csv(berkas, kurva):
    """Titik ukur sebagai CSV yang dibaca Excel berbahasa Indonesia."""
    baris = ["Frekuensi (Hz);CH1 (Vpp);CH2 (Vpp);Penguatan (dB)"]
    baris += [f"{t.f:.1f};{t.masuk:.4f};{t.keluar:.4f};{t.db:.2f}".replace(".", ",")
              for t in kurva.titik]
    with open(berkas, "w", encoding="utf-8-sig", newline="") as f:
        f.write("\r\n".join(baris) + "\r\n")
