"""Membandingkan hasil alat asli dengan nilai acuan, memakai akurasi di buku manual."""

import meter

# Akurasi menurut buku manual. Untuk volt dan arus: bagian dari skala penuh.
# Untuk ohm: bagian dari panjang busur.
_AKURASI = {"DCV": 0.03, "ACV": 0.04, "DCA": 0.03, "NULL": 0.05, "OHM": 0.03}
_KHUSUS = {("DCV", 0.1): 0.05, ("OHM", 100000): 0.05}

FUNGSI = tuple(_AKURASI)


def akurasi(batas):
    return _KHUSUS.get((batas.fungsi, batas.nilai), _AKURASI[batas.fungsi])


def rentang(batas, acuan, toleransi=0.0):
    """Hasil terkecil dan terbesar yang masih wajar.

    acuan: nilai yang seharusnya, dalam satuan batas ukur.
    toleransi: ketidakpastian acuan itu sendiri, misalnya 0.05 untuk resistor 5%.
    """
    sisi = sorted((acuan * (1 - toleransi), acuan * (1 + toleransi)))
    a = akurasi(batas)
    if batas.fungsi != "OHM":
        geser = a * batas.maks
        return sisi[0] - geser, sisi[1] + geser
    kanan = min(meter.posisi_jarum(batas, sisi[0]) + a, 1.0)
    kiri = meter.posisi_jarum(batas, sisi[1]) - a
    atas = meter.nilai_di(batas, kiri) if kiri > 0 else float("inf")
    return meter.nilai_di(batas, kanan), atas


def periksa(batas, acuan, hasil, toleransi=0.0):
    bawah, atas = rentang(batas, acuan, toleransi)
    return bawah - 1e-9 <= hasil <= atas + 1e-9
