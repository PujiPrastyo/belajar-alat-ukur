"""Misi dengan GDS-1022 asli. Hampir semuanya hanya memakai sinyal uji di panelnya.

Tidak ada misi yang menyentuh listrik PLN.
"""

from dataclasses import dataclass
from typing import Callable

import sinyal
from osilo import VOLT_DIV, WAKTU_DIV


@dataclass(frozen=True)
class Misi:
    kunci: str            # disimpan di osiloskop.json, jangan diubah
    judul: str
    siapkan: str
    langkah: str
    contoh: Callable      # (o) -> (Sumber, tempat CH1): contoh di simulator
    pilihan: tuple = ()   # (tulisan, status, pesan)
    rentang: tuple = ()   # (dari, sampai, status, pesan), dalam satuan dasar
    satuan: str = ""
    tanya: str = ""


def _uji(frek=1000.0, duty=0.5, i_waktu=5e-4, komp=0.0):
    """Contoh dengan sinyal uji, 500 mV/kotak."""
    def siap(o):
        o.awal()
        o.uji.atur(frek, duty)
        k = o.kanal[0]
        k.redam = k.probe = 10
        k.komp, k.i_volt, k.posisi = komp, VOLT_DIV.index(0.05), -2.0
        k.sambung = (o.uji, 0)
        o.i_waktu, o.level = WAKTU_DIV.index(i_waktu), 1.0
        return sinyal.Pembangkit(), "uji"
    return siap


def _baterai(o):
    o.awal()
    s = sinyal.Pembangkit(sinyal.Gelombang("sinus", 1000, 1e-6, 1.5))
    k = o.kanal[0]
    k.redam = k.probe = 1
    k.komp, k.i_volt, k.posisi, k.sambung = 0.0, VOLT_DIV.index(0.5), -2.0, (s, 0)
    o.i_waktu = WAKTU_DIV.index(1e-3)
    return s, 0


def _riak(o):
    o.awal()
    s = sinyal.Adaptor()
    k = o.kanal[0]
    k.redam = k.probe = 1
    k.komp, k.kopling, k.i_volt, k.sambung = 0.0, "AC", VOLT_DIV.index(0.1), (s, 0)
    o.i_waktu, o.level = WAKTU_DIV.index(5e-3), 0.0
    return s, 0


_SETENGAH_BAIK = "Angkanya setengah atau dua kali yang seharusnya. Hitung dari satu tepi naik ke " \
                 "tepi naik berikutnya."

DAFTAR = [
    Misi("uji", "Tampilkan sinyal uji",
         "Probe di CH1.",
         "1. Geser sakelar probe ke ×10.\n2. Kaitkan ujungnya ke terminal ≈2V di panel depan.\n"
         "3. Tekan CH 1, lalu F4 sampai Probe x10.\n4. Tekan Autoset.",
         _uji(), pilihan=(
             ("Muncul gelombang kotak yang diam", "tepat", "Alat dan probe Anda bekerja."),
             ("Muncul, tetapi bergerak terus", "hampir", "Putar trigger LEVEL sampai tandanya di "
                                                         "dalam gelombang, lalu ulangi."),
             ("Hanya garis lurus", "hampir", "Periksa: CH 1 menyala, koplingnya bukan ground, dan "
                                             "ujung probe benar-benar terkait."))),
    Misi("kompensasi", "Periksa kompensasi probe",
         "Sinyal uji masih tampil.",
         "1. Perbesar sampai satu atau dua gelombang.\n2. Lihat sudut kiri atas gelombang.\n3. Jika "
         "tidak rata, putar sekrup kecil di probe dengan obeng plastik.",
         _uji(i_waktu=2.5e-4, komp=0.5), pilihan=(
             ("Sudutnya sudah rata", "tepat", "Probe cocok dengan alat."),
             ("Tadinya melonjak atau membulat, sekarang rata", "tepat", "Bagus, probenya sudah "
                                                                       "terkompensasi."),
             ("Tidak bisa dibuat rata", "hampir", "Pastikan sakelar probe di ×10. Jika tetap, "
                                                  "probenya mungkin rusak."))),
    Misi("vpp", "Baca tegangan sinyal uji",
         "Sinyal uji masih tampil.",
         "1. Putar VOLTS/DIV sampai 500mV.\n2. Hitung kotak dari bawah ke atas gelombang.\n3. Kotak "
         "× 500 mV.",
         _uji(), satuan="V", tanya="Vpp hasil hitungan Anda",
         rentang=((1.85, 2.15, "tepat", "Cocok. Menurut manual: 2 Vpp ±3%."),
                  (0.18, 0.22, "hampir", "Sepuluh kali terlalu kecil: menu Probe masih x1, padahal "
                                         "probenya ×10."),
                  (18, 22, "hampir", "Sepuluh kali terlalu besar: probe di ×1, tetapi menunya "
                                     "x10."))),
    Misi("periode", "Hitung periode 1 kHz",
         "Sinyal uji 1 kHz.",
         "1. Putar TIME/DIV sampai 250us.\n2. Hitung kotak satu gelombang penuh.\n3. Kotak × 250 µs.",
         _uji(i_waktu=2.5e-4), satuan="s", tanya="Periode hasil hitungan Anda",
         rentang=((0.95e-3, 1.05e-3, "tepat", "Benar: 1 ms, jadi 1 kHz."),
                  (0.45e-3, 0.55e-3, "hampir", _SETENGAH_BAIK),
                  (1.9e-3, 2.1e-3, "hampir", _SETENGAH_BAIK))),
    Misi("tujuh", "Ubah frekuensinya menjadi 7 kHz",
         "Sinyal uji masih terpasang.",
         "1. Tekan Utility, F2 (ProbeComp).\n2. F1 sampai gambarnya gelombang kotak biasa.\n3. F2 "
         "(Frequency), putar VARIABLE sampai 7k.\n4. Atur TIME/DIV sendiri, lalu hitung periodenya.",
         _uji(7000.0, i_waktu=5e-5), satuan="s", tanya="Periode hasil hitungan Anda",
         rentang=((1.33e-4, 1.53e-4, "tepat", "Benar: 1 ÷ 7 kHz = 143 µs."),
                  (0.95e-3, 1.05e-3, "hampir", "Itu masih 1 kHz. Frekuensinya belum berubah."),
                  (0.66e-4, 0.77e-4, "hampir", _SETENGAH_BAIK),
                  (2.7e-4, 3e-4, "hampir", _SETENGAH_BAIK))),
    Misi("duty", "Duty cycle 25%",
         "Sinyal uji, kembalikan ke 1 kHz (F4 Default).",
         "1. Di menu ProbeComp tekan F3 (Duty Cycle), putar VARIABLE sampai 25%.\n2. Ukur lama "
         "bagian atas gelombang dengan Cursor: F2 dan F3 memilih garisnya, VARIABLE menggesernya.",
         _uji(duty=0.25, i_waktu=2.5e-4), satuan="s", tanya="Lama bagian atas gelombang",
         rentang=((2.3e-4, 2.7e-4, "tepat", "Benar: 25% dari 1 ms = 250 µs."),
                  (7.2e-4, 7.8e-4, "hampir", "Itu bagian bawahnya. Ukur bagian atasnya."),
                  (0.95e-3, 1.05e-3, "hampir", "Itu satu periode penuh."))),
    Misi("measure", "Cocokkan dengan Measure",
         "Sinyal uji 1 kHz, duty 25%.",
         "1. Tekan Measure.\n2. Tekan salah satu F, F3 sampai Time, putar VARIABLE sampai Duty "
         "Cycle, lalu F5.\n3. Bandingkan dengan yang Anda atur.",
         _uji(duty=0.25), satuan="%", tanya="Duty Cycle menurut alat",
         rentang=((23, 27, "tepat", "Cocok dengan setelannya."),
                  (73, 77, "hampir", "Sinyalnya terbalik. Periksa Invert di menu CH 1."),
                  (48, 52, "hampir", "Duty-nya masih 50%."))),
    Misi("sentuh", "Tangkap satu sentuhan",
         "Satu baterai AA. Klip hitam ke kutub −, ujung probe belum menyentuh.",
         "1. CH 1 kopling DC, 1 V/kotak, TIME/DIV 1ms.\n2. Putar LEVEL sampai sekitar 0,7 V.\n"
         "3. Tekan SINGLE.\n4. Sentuhkan ujung probe ke kutub +.",
         _baterai, pilihan=(
             ("Tertangkap satu lompatan tegangan", "tepat", "Bagus. Sering terlihat beberapa "
                                                            "getaran di awal: itu pantulan "
                                                            "sentuhannya."),
             ("Tidak terjadi apa-apa", "hampir", "Periksa LEVEL: harus di antara 0 dan 1,5 V."),
             ("Tertangkap sebelum disentuh", "hampir", "LEVEL terlalu dekat ke 0 V. Naikkan "
                                                       "sedikit."))),
    Misi("riak", "Riak adaptor kecil",
         "Adaptor DC kecil yang tertutup, misalnya 5 atau 12 V. Ukur hanya di steker DC-nya. Jangan "
         "membuka adaptornya.",
         "1. Klip hitam ke bagian minus steker DC, ujung probe ke plusnya.\n2. CH 1 kopling AC.\n"
         "3. Putar VOLTS/DIV sampai riaknya terlihat, lalu hitung Vpp-nya.",
         _riak, satuan="V", tanya="Vpp riaknya",
         rentang=((0, 0.15, "tepat", "Riaknya kecil, adaptornya sehat."),
                  (0.15, 0.6, "tepat", "Masih wajar untuk adaptor sederhana, terutama jika sedang "
                                       "dibebani."),
                  (0.6, 5, "hampir", "Riaknya besar. Kapasitornya mungkin mulai kering, atau "
                                     "bebannya terlalu berat."))),
]


def periksa_angka(misi, x):
    for dari, sampai, status, pesan in misi.rentang:
        if dari <= x <= sampai:
            return status, pesan
    return "salah", "Hasilnya jauh dari yang wajar. Hitung ulang kotaknya, dan periksa skalanya."
