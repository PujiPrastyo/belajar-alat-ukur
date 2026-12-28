"""Kemajuan meja lab: rakitan sendiri, proyek yang selesai, dan hasil lembar kerja alat asli."""

from kemajuan import Kemajuan


class KemajuanLab(Kemajuan):
    @staticmethod
    def _kosong():
        return {**Kemajuan._kosong(), "proyek": {}}
