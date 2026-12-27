"""Kegiatan belajar per hari: tujuh hari terakhir dan lamanya berturut-turut."""

from datetime import date, timedelta

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
         "Oktober", "November", "Desember")


def pekan(semua, hari_ini=None):
    """semua: {alat: {tanggal ISO: jumlah}}. Hasil: tujuh (tanggal, {alat: jumlah}), lama dulu."""
    hari_ini = hari_ini or date.today()
    daftar = []
    for mundur in range(6, -1, -1):
        hari = hari_ini - timedelta(days=mundur)
        rinci = {alat: x[hari.isoformat()] for alat, x in semua.items() if x.get(hari.isoformat())}
        daftar.append((hari, rinci))
    return daftar


def berturut(semua, hari_ini=None):
    """Berapa hari berturut-turut ada kegiatan. Hari ini yang masih kosong belum memutusnya."""
    ada = {tanggal for x in semua.values() for tanggal, jumlah in x.items() if jumlah}
    hari = hari_ini or date.today()
    if hari.isoformat() not in ada:
        hari -= timedelta(days=1)
    lama = 0
    while hari.isoformat() in ada:
        lama += 1
        hari -= timedelta(days=1)
    return lama


def uraian(hari, rinci):
    """Rincian satu hari, untuk ditampilkan saat batangnya disorot."""
    kepala = f"{HARI[hari.weekday()]}, {hari.day} {BULAN[hari.month - 1]}"
    if not rinci:
        return f"{kepala}: tidak ada latihan"
    isi = ", ".join(f"{alat.lower()} {jumlah}" for alat, jumlah in rinci.items())
    return f"{kepala}: {sum(rinci.values())} kegiatan ({isi})"
