"""Membuka dan menyimpan rekaman PulseView (.sr, bentuk v2 dari sigrok). Tidak bergantung pada Qt.

Berkasnya ZIP berisi "version", "metadata" seperti berkas INI, dan cuplikannya di "logic-1-1",
"logic-1-2", dan seterusnya. Satu cuplikan memakai "unitsize" byte; kanal ke-n ada di bit ke-n.
"""

import re
import zipfile
from dataclasses import dataclass, field

import pembaca
from logika import Kanal, Rekaman

PALING_BYTE = 200_000_000                    # isi yang dibaca, setelah dibuka dari ZIP-nya
PALING_CUPLIK = 20_000_000
PALING_TEPI = 250_000                        # per kanal, supaya tetap lancar digambar
_KALI = {"": 1.0, "k": 1e3, "m": 1e6, "g": 1e9}


class SrSalah(ValueError):
    """Pesannya untuk ditampilkan kepada pengguna."""


@dataclass
class Isi:
    rekaman: Rekaman
    nama: dict                               # {0..7: nama kanalnya di berkas}
    catatan: list = field(default_factory=list)


def _laju(teks):
    """"24 MHz", "200 kHz", atau "1000000" -> hertz"""
    cocok = re.fullmatch(r"\s*([\d.]+)\s*([kKmMgG]?)\s*(?:[hH][zZ])?\s*", teks)
    if not cocok:
        raise SrSalah(f"Laju cupliknya tidak dikenal: {teks.strip()[:30]}.")
    return float(cocok.group(1)) * _KALI[cocok.group(2).lower()]


def _metadata(teks):
    """Isi bagian [device 1] sebagai {kunci: nilai}."""
    hasil, bagian = {}, ""
    for baris in teks.splitlines():
        baris = baris.strip()
        if not baris or baris.startswith("#"):
            continue
        if baris.startswith("["):
            bagian = baris.strip("[]").strip()
        elif "=" in baris and bagian == "device 1":
            kunci, _, nilai = baris.partition("=")
            hasil[kunci.strip()] = nilai.strip()
    return hasil


def _potongan(z, awalan):
    """Nama anggota ZIP yang berisi cuplikannya, urut."""
    ada = set(z.namelist())
    if awalan in ada:                        # bentuk lama: satu berkas besar
        return [awalan]
    hasil = []
    while f"{awalan}-{len(hasil) + 1}" in ada:
        hasil.append(f"{awalan}-{len(hasil) + 1}")
    return hasil


def _kanal(data, bit):
    """(Kanal, cuplikan terakhir yang terbaca) dari satu bit di setiap byte."""
    satu = data.translate(bytes((x >> bit) & 1 for x in range(256)))
    awal, tepi, letak = satu[0], [], 0
    kini = awal
    while len(tepi) < PALING_TEPI:
        letak = satu.find(b"\x00" if kini else b"\x01", letak)
        if letak < 0:
            return Kanal(awal, tepi), len(satu)
        tepi.append(letak)
        kini ^= 1
    return Kanal(awal, tepi), letak


def baca(berkas):
    """Berkas .sr -> Isi. SrSalah jika isinya tidak bisa dipakai."""
    try:
        with zipfile.ZipFile(berkas) as z:
            return _baca(z)
    except (zipfile.BadZipFile, KeyError, EOFError, zipfile.LargeZipFile) as e:
        raise SrSalah("Ini bukan rekaman PulseView, atau berkasnya rusak.") from e
    except (RuntimeError, NotImplementedError) as e:         # berkata sandi, atau dimampatkan lain
        raise SrSalah("Berkasnya dikunci atau dimampatkan dengan cara yang tidak dikenal.") from e


def _baca(z):
    if z.read("version").strip() not in (b"1", b"2"):
        raise SrSalah("Versi berkas ini belum dikenal.")
    meta = _metadata(z.read("metadata").decode("utf-8", "replace"))
    if "capturefile" not in meta:
        raise SrSalah("Rekaman ini hanya berisi kanal analog." if meta else
                      "Berkas ini tidak berisi rekaman.")
    laju = _laju(meta.get("samplerate", ""))
    if laju <= 0:
        raise SrSalah("Laju cuplik di berkas ini nol, jadi waktunya tidak bisa dihitung.")
    try:
        jumlah = int(meta.get("total probes", "8"))
        lebar = int(meta.get("unitsize", (jumlah + 7) // 8))
    except ValueError:
        raise SrSalah("Keterangan di berkas ini tidak bisa dibaca.") from None
    if not 0 < lebar <= 8:
        raise SrSalah("Jumlah kanal di berkas ini tidak didukung.")
    probe = {int(k[5:]) - 1: v for k, v in meta.items() if re.fullmatch(r"probe\d+", k)}
    probe = {i: v for i, v in sorted(probe.items()) if 0 <= i < 8 * lebar}
    if not probe:
        raise SrSalah("Tidak ada kanal yang menyala di rekaman ini.")
    data, catatan, batas = bytearray(), [], min(PALING_BYTE, PALING_CUPLIK * lebar)
    for nama in _potongan(z, meta["capturefile"]):
        with z.open(nama) as f:              # dibaca seperlunya, tidak mempercayai ukuran tertulis
            data += f.read(batas - len(data) + 1)
        if len(data) > batas:
            del data[batas:]
            catatan.append("Rekamannya sangat panjang, jadi hanya bagian awalnya yang dibuka.")
            break
    banyak = len(data) // lebar
    if not banyak:
        raise SrSalah("Rekamannya kosong.")
    dipakai = list(probe)[:8]
    if len(probe) > 8:
        catatan.append(f"Ada {len(probe)} kanal. Yang ditampilkan delapan yang pertama.")
    kanal, akhir, baris = {}, banyak, {}
    for ke, i in enumerate(dipakai):
        if i // 8 not in baris:
            baris[i // 8] = bytes(data[i // 8:banyak * lebar:lebar])
        kanal[ke], sampai = _kanal(baris[i // 8], i % 8)
        akhir = min(akhir, sampai)
    if akhir < banyak:                       # sinyal yang sangat rapat: dipotong untuk semua kanal
        catatan.append("Sinyalnya sangat rapat, jadi hanya bagian awalnya yang dibuka.")
        for k in kanal.values():
            k.tepi = [x for x in k.tepi if x < akhir]
    for ke in range(len(dipakai), 8):
        kanal[ke] = Kanal()
    return Isi(Rekaman(laju, akhir, kanal), {ke: probe[i][:8] or f"D{i}" for ke,
                                             i in enumerate(dipakai)},
               catatan)


# --- Menyimpan -----------------------------------------------------------

def _tulis_laju(f):
    for kali, awalan in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if f >= kali:
            return f"{f / kali:g} {awalan}Hz"
    return f"{f:g} Hz"


def tulis(berkas, rekaman, nama):
    """Menyimpan rekaman supaya bisa dibuka PulseView. nama: {0..7: nama kanalnya}"""
    tepi = sorted({0, *(x for k in rekaman.kanal.values() for x in k.tepi)})
    data = bytearray()
    for a, b in zip(tepi, [*tepi[1:], rekaman.banyak]):
        nilai = sum(k.nilai(a) << i for i, k in rekaman.kanal.items())
        data += bytes((nilai,)) * (b - a)
    meta = ["[global]", "sigrok version=0.5.2", "", "[device 1]", "capturefile=logic-1",
            "total probes=8", f"samplerate={_tulis_laju(rekaman.laju)}", "total analog=0",
            *(f"probe{i + 1}={nama[i]}" for i in range(8)), "unitsize=1", ""]
    with zipfile.ZipFile(berkas, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("version", "2")
        z.writestr("metadata", "\n".join(meta))
        for ke, mulai in enumerate(range(0, len(data), 1 << 22), 1):
            z.writestr(f"logic-1-{ke}", bytes(data[mulai:mulai + (1 << 22)]))


# --- Menebak protokolnya -------------------------------------------------

def tebak(rekaman):
    """[(jenis, {kanal}, {pilihan}, seberapa yakin)] UART dan I²C yang cocok, paling yakin dulu."""
    ada = [i for i, k in rekaman.kanal.items() if len(k.tepi) > 5]
    hasil = []
    for i in ada:
        hasil += _tebak_uart(rekaman, i)
    for c in ada:
        for d in ada:
            if c != d:
                hasil += _tebak_i2c(rekaman, c, d)
    hasil.sort(key=lambda x: -x[3])
    dipakai, bersih = set(), []
    for x in hasil:                          # satu kanal hanya untuk satu tebakan
        kanal = {v for v in x[1].values() if v is not None}
        if not kanal & dipakai:
            dipakai |= kanal
            bersih.append(x)
    return bersih


def _tebak_uart(r, i):
    k = r.kanal[i]
    lebar = sorted(b - a for a, b in zip(k.tepi, k.tepi[1:]))
    baud = r.laju / lebar[len(lebar) // 20]              # pulsa tersempit, tanpa derau yang jarang
    dekat = min(pembaca.BAUD, key=lambda x: abs(baud / x - 1))
    if abs(baud / dekat - 1) > 0.06:
        return []
    p = pembaca.Pembaca("uart")
    p.kanal["rx"], p.pilihan["baud"] = i, dekat
    p.baca(r)
    data, salah = p.nilai(), len(p.tanda("salah"))
    if len(data) < 2 or salah > len(data) * 0.05:
        return []
    p.pilihan["format"] = "ascii" if sum(32 <= x < 127 or x in (9, 10, 13) for x in data) > (
        0.8 * len(data)) else "hex"
    yakin = 0.5 + min(len(data), 20) / 100 + (0.2 if p.pilihan["format"] == "ascii" else 0)
    return [("uart", {"rx": i}, {"baud": dekat, "format": p.pilihan["format"]}, yakin)]


def _tebak_i2c(r, c, d):
    p = pembaca.Pembaca("i2c")
    p.kanal.update(scl=c, sda=d)
    p.baca(r)
    mulai, henti = len(p.tanda("start")), len(p.tanda("stop"))
    alamat, jawab = len(p.tanda("alamat")), len(p.tanda("ack", "nack"))
    data = len(p.nilai())
    if not (mulai and alamat and jawab) or alamat < 0.8 * mulai or henti > mulai:
        return []
    # Clock yang benar jauh lebih teratur: hampir semua tepinya terpakai untuk bit.
    pakai = 9 * jawab / max(1, sum(r.kanal[c].nilai(x) for x in r.kanal[c].tepi))
    return [("i2c", {"scl": c, "sda": d}, {}, 0.55 + 0.4 * min(1.0, pakai) + min(data, 10) / 100)] if (
        pakai > 0.6) else []
