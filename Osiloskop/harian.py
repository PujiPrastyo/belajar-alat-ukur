"""Latihan harian: soal yang pernah salah diulang dengan jeda yang makin panjang."""

import json
import random
from dataclasses import asdict
from datetime import date, timedelta

import soal

BANYAK = 5
JEDA = (1, 3, 7, 14)  # hari sebelum soal yang sama muncul lagi


def kunci(s):
    """Soal sebagai teks yang bisa disimpan."""
    return json.dumps(asdict(s), sort_keys=True)


def dari_kunci(teks):
    """Kebalikan kunci(). None jika bentuknya tidak dikenal."""
    try:
        s = soal.Soal(**json.loads(teks))
        s.jawaban, s.volt, s.waktu  # memastikan isinya masuk akal
        return s
    except (ValueError, TypeError, KeyError, IndexError, ZeroDivisionError):
        return None


def berikutnya(tahap, hari):
    return (hari + timedelta(days=JEDA[tahap])).isoformat()


def susun(kemajuan, acak=random, hari=None):
    """Lima soal: paling banyak tiga ulangan, sisanya dari jenis yang paling lemah."""
    hari = hari or date.today()
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo(hari)) if s][:3]
    calon = list(soal.JENIS)
    bobot = [2.0 if kemajuan.nilai(j) is None else 1 + 3 * (1 - kemajuan.nilai(j)) for j in calon]
    while len(daftar) < BANYAK:
        s = soal.buat(acak.choices(calon, bobot)[0], acak.random() < 0.4, acak)
        if s not in daftar:
            daftar.append(s)
    return daftar
