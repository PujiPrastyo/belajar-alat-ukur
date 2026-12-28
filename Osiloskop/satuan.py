"""Menulis dan membaca angka dengan awalan satuan."""

import re

_AWALAN = ((1e9, "G"), (1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"))
_PIKO = (1e-12, "p")
# Cara menulis jawaban, untuk ditampilkan saat isiannya tidak terbaca.
CONTOH = {"s": "1 ms atau 250 us", "V": "3,2 atau 200 mV", "Hz": "2,5 kHz", "%": "25",
          "A": "0,5 atau 20 mA", "W": "1,5 atau 90 mW", "Ω": "680 atau 4,7k",
          "F": "100 nF atau 220 uF", "H": "470 uH atau 1,5 mH", "": "0,05"}


def layar(x, satuan, angka=3):
    """Gaya layar osiloskop, titik desimal: 0.00025, 's' -> '250us'"""
    if x == 0:
        return f"0.000{satuan}"
    for kali, awalan in _AWALAN:
        if abs(x) >= kali * 0.9999:
            break
    y = x / kali
    desimal = max(0, angka - len(str(int(abs(y) + 1e-9))))
    teks = f"{y:.{desimal}f}"
    return teks + awalan.replace("µ", "u") + satuan


def skala(x, satuan):
    """Untuk volt/div dan time/div: 0.0025 -> '2.5ms', tanpa nol berlebih."""
    teks = layar(x, "", 3)
    cocok = re.fullmatch(r"(-?[\d.]+)(\D*)", teks)
    angka = cocok.group(1)
    if "." in angka:
        angka = angka.rstrip("0").rstrip(".")
    return angka + cocok.group(2) + satuan


def tulis(x, satuan, angka=3):
    """Gaya Indonesia untuk panel kanan: 0.00025, 's' -> '250 µs'"""
    if abs(x) < 1e-12:
        return f"0 {satuan}"
    x = float(f"{x:.{angka}g}")
    for kali, awalan in (*_AWALAN, _PIKO):
        if abs(x) >= kali * 0.9999:
            break
    teks = f"{x / kali:.4f}".rstrip("0").rstrip(".")
    return f"{teks.replace('.', ',').replace('-', '−')} {awalan}{satuan}"


_POLA = re.compile(r"([-−+]?)\s*(\d+(?:[.,]\d*)?|[.,]\d+)\s*([GMkKmuµμnp]?)\s*"
                   r"((?i:vpp|v|hz|s|detik|%|°|derajat|div|kotak|ohm|ω|f|a|w|h))?")
_KALI = {"": 1, "G": 1e9, "M": 1e6, "k": 1e3, "K": 1e3, "m": 1e-3, "u": 1e-6, "µ": 1e-6,
         "μ": 1e-6, "n": 1e-9, "p": 1e-12}
_SATUAN = {"vpp": "V", "v": "V", "hz": "Hz", "s": "s", "detik": "s", "%": "%", "°": "°",
           "derajat": "°", "div": "div", "kotak": "div", "ohm": "Ω", "ω": "Ω", "f": "F", "a": "A", "w": "W",
           "h": "H"}


class SatuanSalah(ValueError):
    pass


def baca(teks, satuan):
    """'2,5 kHz' dengan satuan 'Hz' -> 2500. ValueError jika bukan angka."""
    cocok = _POLA.fullmatch(teks.strip())
    if not cocok:
        raise ValueError(teks)
    tanda, angka, awalan, tertulis = cocok.groups()
    if tertulis and _SATUAN[tertulis.lower()] != satuan:
        raise SatuanSalah(teks)
    nilai = float(angka.replace(",", ".")) * _KALI[awalan]
    return -nilai if tanda in ("-", "−") else nilai
