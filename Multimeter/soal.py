"""Membuat soal baca skala, menilai jawaban, dan menjelaskan cara membacanya."""

import random
from dataclasses import dataclass

import meter

# Toleransi dihitung dari jarak di busur, bukan dari angkanya, karena yang
# dilatih adalah ketelitian mata. Satu garis kecil skala volt = 0.02.
TOLERANSI_TEPAT = 0.011
TOLERANSI_HAMPIR = 0.025

# Bagian busur yang dipakai untuk soal. Di luar ini garisnya terlalu rapat atau
# terlalu dekat ke ujung.
BUSUR_SOAL = (0.055, 0.98)

# Jenis kesalahan yang dikenali, dipakai di halaman Kemajuan.
KESALAHAN = {
    "faktor": "Lupa mengalikan angka skala",
    "koma": "Salah letak koma",
    "baris": "Membaca baris angka yang salah",
    "skala": "Tertukar skala Ω dan skala volt",
    "tanda": "Salah tanda plus atau minus",
    "teliti": "Meleset satu garis kecil",
}


@dataclass(frozen=True)
class Soal:
    batas: meter.BatasUkur
    nilai: float  # dalam satuan batas ukurnya


@dataclass(frozen=True)
class Hasil:
    status: str  # "tepat", "hampir", atau "salah"
    pesan: str
    kesalahan: str = ""  # kunci di KESALAHAN, atau kosong


def _pilihan(batas, mudah):
    """Angka-angka skala yang boleh jadi soal untuk sebuah batas ukur."""
    angka = (meter.TERTULIS if mudah else meter.GARIS)[batas.baris]
    return [a for a in angka
            if BUSUR_SOAL[0] < meter.posisi_angka(batas.baris, a) < BUSUR_SOAL[1]
            and (batas.fungsi != "NULL" or a != 0)
            and (not batas.batas_atas or meter.dari_angka(batas, a) < batas.maks)]


def buat_soal(jenis="CAMPUR", mudah=False, acak=random, bobot=None):
    """mudah: jarum tepat di angka tertulis.

    jenis: kunci di meter.BACA, "CAMPUR" (empat fungsi dasar), "LAIN" (di luar yang
    dasar), atau "SEMUA".
    bobot: {fungsi: angka} supaya jenis yang lemah lebih sering muncul saat campuran.
    """
    campuran = {"CAMPUR": meter.DASAR, "SEMUA": tuple(meter.BACA),
                "LAIN": tuple(f for f in meter.BACA if f not in meter.DASAR)}
    if jenis in campuran:
        daftar = campuran[jenis]
        jenis = acak.choices(daftar, [(bobot or {}).get(f, 1) for f in daftar])[0]
    batas = acak.choice(meter.BACA[jenis])
    return Soal(batas, meter.dari_angka(batas, acak.choice(_pilihan(batas, mudah))))


def periksa(soal, jawaban):
    selisih = abs(meter.posisi_jarum(soal.batas, jawaban)
                  - meter.posisi_jarum(soal.batas, soal.nilai))
    if selisih <= TOLERANSI_TEPAT:
        return Hasil("tepat", "Tepat!")
    if selisih <= TOLERANSI_HAMPIR:
        return Hasil("hampir", "Hampir. Skala sudah benar, tetapi meleset sekitar "
                               "satu garis kecil.", "teliti")
    kesalahan, pesan = _tebak_kesalahan(soal, jawaban)
    return Hasil("salah", "Belum tepat. " + pesan, kesalahan)


def _mirip(a, b):
    return abs(a - b) <= 0.03 * abs(b)


def _tebak_kesalahan(soal, jawaban):
    """Mengenali kesalahan yang umum supaya sarannya lebih berguna."""
    batas = soal.batas
    angka = meter.angka_pada_skala(batas, soal.nilai)
    if batas.tambah and _mirip(jawaban, angka):
        return "faktor", (f"Angka skalanya benar, tetapi di {batas.nama} harus ditambah "
                          f"{meter.tulis_angka(batas.tambah)} dB.")
    if batas.faktor != 1 and _mirip(jawaban, angka):
        return "faktor", "Angka skalanya benar, tetapi belum dikalikan."
    if batas.fungsi == "NULL":
        if _mirip(jawaban, -soal.nilai):
            return "tanda", "Angkanya benar, tetapi plus dan minusnya terbalik."
        kali = 5 if batas.baris == "N5" else 0.2
        if _mirip(jawaban, soal.nilai * kali):
            return "baris", f"Anda membaca angka milik posisi lain. Pakai {batas.nama_baris}."

    if batas.fungsi != "DB":
        for pangkat in (10, 100, 1000):
            if (_mirip(jawaban * pangkat, soal.nilai)
                    or _mirip(jawaban, soal.nilai * pangkat)):
                return "koma", ("Angkanya benar, tetapi letak komanya salah. "
                                "Jangan pakai titik ribuan: tulis 1500 atau 1,5k.")

    posisi = meter.posisi_jarum(batas, soal.nilai)
    if batas.baris == "AC10" and _mirip(jawaban, posisi * 10):
        return "baris", ("Anda membaca garis hitam V·A. Khusus ACV 10, pakai garis "
                         "merah muda AC10V.")
    if batas.baris == "LV" and _mirip(jawaban, 3 - soal.nilai):
        return "baris", "Skala LV terbalik: 0 ada di kanan dan 3 di kiri."
    # Angka yang akan terbaca seandainya mata mengikuti baris lain.
    baris_lain = {"V250": 250 * posisi, "V50": 50 * posisi, "V10": 10 * posisi,
                  "LI": 15 * posisi, "LV": 3 * (1 - posisi)}
    volt = ("V250", "V50", "V10")
    if batas.baris == "OHM":
        for baris in volt:
            if (_mirip(jawaban, baris_lain[baris])
                    or _mirip(jawaban, baris_lain[baris] * batas.faktor)):
                return "skala", "Anda membaca skala volt, padahal sakelar di Ω."
    elif batas.baris in volt + ("AC10",):
        for baris in volt:
            if baris != batas.baris and _mirip(jawaban, baris_lain[baris]):
                return "baris", (f"Anda membaca baris 0–{baris[1:]}, seharusnya "
                                 f"{batas.nama_baris}.")
    else:
        for baris, nilai in baris_lain.items():
            if baris != batas.baris and _mirip(jawaban, nilai):
                nama = f"skala {baris}" if baris in ("LI", "LV") else "skala V·A"
                return "baris", f"Anda membaca {nama}, seharusnya {batas.nama_baris}."
    if batas.baris != "OHM" and _mirip(jawaban, meter.OHM_TENGAH / posisi - meter.OHM_TENGAH):
        return "skala", f"Anda membaca skala Ω, seharusnya {batas.nama_baris}."
    return "", "Lihat cara membacanya di bawah."


def jelaskan(batas, nilai):
    """Langkah membaca jarum untuk sebuah nilai (dalam satuan batas ukurnya)."""
    angka = meter.tulis_angka(meter.bulatkan(meter.angka_pada_skala(batas, nilai)))
    hasil = meter.tulis_nilai(meter.bulatkan(nilai), batas.satuan)
    awal = (f"1. Sakelar di {batas.nama}. Baca {batas.nama_baris}.\n"
            f"2. Jarum menunjuk {angka}.\n")
    if batas.fungsi == "DB":
        tambah = meter.tulis_angka(batas.tambah)
        return awal + (f"3. Di {batas.nama}, tambahkan {tambah} dB.\n"
                       f"4. {angka} + {tambah} = {hasil}")
    if batas.faktor == 1:
        return awal + f"3. Angkanya langsung dipakai, tidak dikalikan.\n4. Hasil = {hasil}"
    kali = meter.tulis_angka(batas.faktor)
    return awal + (f"3. Pengali untuk {batas.nama} adalah {kali}.\n"
                   f"4. {angka} × {kali} = {hasil}")
