"""Letak bagian-bagian panggung beranda. Setiap garis di busur skalanya satu pelajaran.

Ukurannya mengikuti rancangan 1316 x 548, lalu diperbesar atau diperkecil bersama jendelanya.
"""

import math

LEBAR, TINGGI, JARI, SAPUAN = 1316, 548, 440, 52         # sapuan: derajat ke kiri dan ke kanan


class Busur:
    def __init__(self, lebar, tinggi, banyak):
        self.lebar, self.tinggi, self.banyak = lebar, tinggi, max(banyak, 2)
        self.u = min(lebar / LEBAR, tinggi / TINGGI)
        self.x, self.y = lebar * 0.608, tinggi + 64 * self.u             # porosnya
        self.jari = JARI * self.u

    def sudut(self, nomor):
        return -SAPUAN + 2 * SAPUAN * nomor / (self.banyak - 1)

    def titik(self, nomor, jauh=0.0):
        """Titik di garis pelajaran ini, jauh satuan rancangan di luar busurnya."""
        s, r = math.radians(self.sudut(nomor)), self.jari + jauh * self.u
        return self.x + r * math.sin(s), self.y - r * math.cos(s)

    @property
    def kiri(self):
        """Tepi kiri nomor pertama. Tulisan ajakannya harus berhenti di sini."""
        return self.titik(0, 62)[0] - 12 * self.u

    def di(self, x, y):
        """Nomor pelajaran di letak ini, atau None."""
        dx, dy = x - self.x, self.y - y
        if not -4 * self.u <= math.hypot(dx, dy) - self.jari <= 80 * self.u:
            return None
        nomor = round((math.degrees(math.atan2(dx, dy)) + SAPUAN) * (self.banyak - 1) / (2 * SAPUAN))
        return nomor if 0 <= nomor < self.banyak else None

    def kotak_alat(self, rasio):
        """(x, y, lebar, tinggi) alat yang berdiri di tepi bawah dan muat di bawah busurnya.

        rasio: tinggi dibagi lebar gambarnya.
        """
        dasar, batas = self.tinggi + 8 * self.u, self.jari - 14 * self.u
        lebar = min(0.46 * self.lebar, 0.66 * self.tinggi / rasio)
        while math.hypot(lebar / 2, self.y - dasar + lebar * rasio) > batas:
            lebar *= 0.98
        return self.x - lebar / 2, dasar - lebar * rasio, lebar, lebar * rasio
