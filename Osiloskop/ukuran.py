"""Pengukuran otomatis dan FFT dari data yang tampil di layar."""

import cmath
import math

LONJAKAN = ("ROVShoot", "FOVShoot", "RPREShoot", "FPREShoot")
VOLT = ("Vpp", "Vmax", "Vmin", "Vamp", "Vhi", "Vlo", "Vavg", "Vrms", *LONJAKAN)
WAKTU = ("Freq", "Period", "Risetime", "Falltime", "+Width", "-Width", "Duty")
SATUAN = {**{n: "V" for n in VOLT}, "Freq": "Hz", "Duty": "%",
          **{n: "s" for n in ("Period", "Risetime", "Falltime", "+Width", "-Width")}}


def lintasan(v, dt, ambang, histeresis):
    """[(waktu, naik)] saat data melewati ambang. Riak kecil diabaikan."""
    hasil, atas = [], None
    calon = 0
    for i in range(1, len(v)):
        if (v[i - 1] < ambang) != (v[i] < ambang):
            calon = i
        keadaan = True if v[i] > ambang + histeresis else (
            False if v[i] < ambang - histeresis else None)
        if keadaan is None:
            continue
        if atas is not None and keadaan != atas:
            a, b = v[calon - 1], v[calon]
            sisa = (ambang - a) / (b - a) if b != a else 0
            hasil.append(((calon - 1 + min(max(sisa, 0), 1)) * dt, keadaan))
        atas = keadaan
    return hasil


def _puncak_datar(v, lo, hi):
    """Tegangan datar atas dan bawah (Vhi, Vlo) dari sebaran data."""
    if hi - lo <= 0:
        return hi, lo
    kotak = [0] * 50
    for x in v:
        kotak[min(int((x - lo) / (hi - lo) * 50), 49)] += 1
    atas = max(range(30, 50), key=lambda i: (kotak[i], i))
    bawah = max(range(0, 20), key=lambda i: (kotak[i], -i))
    # Sinyal tanpa bagian datar (sinus, segitiga) memakai puncaknya saja.
    n = len(v)
    vhi = lo + (atas + 0.5) / 50 * (hi - lo) if kotak[atas] > 0.12 * n else hi
    vlo = lo + (bawah + 0.5) / 50 * (hi - lo) if kotak[bawah] > 0.12 * n else lo
    return vhi, vlo


def semua(v, dt, lo=None, hi=None):
    """Semua hasil ukur. Nilainya None jika datanya tidak cukup, seperti '?' di alat."""
    lo, hi = min(v) if lo is None else lo, max(v) if hi is None else hi
    vhi, vlo = _puncak_datar(v, lo, hi)
    h = {"Vpp": hi - lo, "Vmax": hi, "Vmin": lo, "Vhi": vhi, "Vlo": vlo, "Vamp": vhi - vlo,
         **{n: None for n in WAKTU + LONJAKAN}}
    tengah = (vhi + vlo) / 2
    lewat = lintasan(v, dt, tengah, 0.12 * (hi - lo)) if hi > lo else []
    naik = [t for t, x in lewat if x]
    turun = [t for t, x in lewat if not x]
    bagian = v
    deret = naik if len(naik) >= len(turun) else turun
    if len(deret) >= 2:
        periode = (deret[-1] - deret[0]) / (len(deret) - 1)
        h["Period"], h["Freq"] = periode, 1 / periode
        bagian = v[round(deret[0] / dt):round(deret[-1] / dt)] or v
    for nama, mulai, selesai in (("+Width", naik, turun), ("-Width", turun, naik)):
        h[nama] = next((x - t for t in mulai for x in selesai if x > t), None)
    if h["Period"] and h["+Width"]:
        h["Duty"] = 100 * h["+Width"] / h["Period"]
    h["Vavg"] = sum(bagian) / len(bagian)
    h["Vrms"] = math.sqrt(sum(x * x for x in bagian) / len(bagian))
    for nama, daftar, arah in (("Risetime", naik, 1), ("Falltime", turun, -1)):
        if daftar:
            h[nama] = _waktu_tepi(v, dt, daftar[0], vlo, vhi, arah)
    h |= _lonjakan(v, dt, lewat, vlo, vhi)
    return h


def _lonjakan(v, dt, lewat, vlo, vhi):
    """Seberapa jauh gelombang melewati bagian datarnya sesudah (OV) dan sebelum (PRE) tiap tepi.

    Di antara dua tepi, paruh pertamanya milik tepi sebelumnya dan paruh keduanya milik tepi
    berikutnya. Yang dicari lonjakan terbesar di layar.
    """
    hasil = {}
    for (a, naik), (b, _) in zip(lewat, lewat[1:]):
        i, j = math.ceil(a / dt), math.floor(b / dt)
        tengah = (i + j) // 2
        for nama, isi in (("ROVShoot" if naik else "FOVShoot", v[i:tengah + 1]),
                          ("FPREShoot" if naik else "RPREShoot", v[tengah:j + 1])):
            if isi:
                beda = max(isi) - vhi if naik else vlo - min(isi)
                hasil[nama] = max(hasil.get(nama, 0.0), beda, 0.0)
    return hasil


def _waktu_tepi(v, dt, saat, vlo, vhi, arah):
    """Waktu dari 10% ke 90% (atau sebaliknya) di sekitar sebuah tepi."""
    a, b = vlo + 0.1 * (vhi - vlo), vlo + 0.9 * (vhi - vlo)
    awal, akhir = (a, b) if arah > 0 else (b, a)
    i = j = min(max(round(saat / dt), 1), len(v) - 2)
    while i > 0 and (v[i] - awal) * arah > 0:
        i -= 1
    while j < len(v) - 1 and (v[j] - akhir) * arah < 0:
        j += 1
    if i == 0 or j == len(v) - 1:
        return None

    def potong(k, batas):
        beda = v[k + 1] - v[k]
        return k + (min(max((batas - v[k]) / beda, 0), 1) if beda else 0)

    return max(potong(j - 1, akhir) - potong(i, awal), 0) * dt


# --- FFT -----------------------------------------------------------------

JENDELA = ("Hanning", "Flattop", "Rectangular", "Blackman")
_KOEFISIEN = {"Hanning": (0.5, 0.5), "Rectangular": (1.0,), "Blackman": (0.42, 0.5, 0.08),
              "Flattop": (0.21558, 0.41663, 0.27726, 0.08358, 0.00695)}


def _fft(x):
    n = len(x)
    if n == 1:
        return x
    genap, ganjil = _fft(x[0::2]), _fft(x[1::2])
    putar = [cmath.exp(-2j * math.pi * k / n) * ganjil[k] for k in range(n // 2)]
    return [genap[k] + putar[k] for k in range(n // 2)] + [
        genap[k] - putar[k] for k in range(n // 2)]


def spektrum(v, jendela="Hanning"):
    """Besar tiap frekuensi dalam dBV rms. Panjang v harus pangkat dua."""
    n, koef = len(v), _KOEFISIEN[jendela]
    w = [sum((-1) ** i * a * math.cos(2 * math.pi * i * k / n) for i, a in enumerate(koef))
         for k in range(n)]
    rata = sum(v) / n
    hasil = _fft([(x - rata) * y for x, y in zip(v, w)])
    kali = 2 / (n * koef[0]) / math.sqrt(2)
    return [20 * math.log10(max(abs(z) * kali, 1e-6)) for z in hasil[:n // 2]]
