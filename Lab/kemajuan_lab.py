"""Kemajuan meja lab: rakitan sendiri, proyek yang selesai, dan hasil lembar kerja alat asli."""

from kemajuan import Kemajuan


class KemajuanLab(Kemajuan):
    BUATAN = (*Kemajuan.BUATAN, "lembar")    # hasil ukur alat asli tidak ikut diatur ulang

    @staticmethod
    def _kosong():
        return {**Kemajuan._kosong(), "proyek": {}, "lembar": {}}
