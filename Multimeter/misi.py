"""Misi dengan alat asli: tugas bertahap untuk Sanwa milik pengguna.

Tidak ada misi dengan listrik PLN. Semuanya memakai baterai dan komponen kecil.
"""

from dataclasses import dataclass

import benda
import catatan
import meter


@dataclass(frozen=True)
class Misi:
    kunci: str       # disimpan di kemajuan.json, jangan diubah
    judul: str
    siapkan: str
    langkah: str
    batas: meter.BatasUkur
    contoh: object   # benda yang ditampilkan di simulator sebagai contoh
    nilai: float     # nilai contoh, dalam satuan batas ukurnya
    # Hasil berupa angka: (dari, sampai, status, pesan), diperiksa berurutan.
    rentang: tuple = ()
    # Hasil berupa pengamatan: (tulisan, status, pesan).
    pilihan: tuple = ()
    # Nilai acuan ditulis pengguna, misalnya dari gelang warna resistor.
    acuan: str = ""
    toleransi: float = 0.05
    balik: bool = False  # contohnya memakai probe yang tertukar

DAFTAR = [
    Misi("nol", "Periksa alat dan kalibrasi 0 Ω",
         "Alat Anda saja.",
         "1. Sakelar OFF: jarum harus tepat di nol kiri. Jika tidak, putar sekrup kecil di "
         "bawah kaca dengan obeng.\n2. Putar ke Ω ×1.\n3. Satukan kedua ujung probe.\n"
         "4. Putar 0Ω ADJ sampai jarum di 0 Ω.",
         meter.OHM[0], None, 0.0,
         pilihan=(("Jarum bisa tepat di 0 Ω", "tepat", "Alat Anda siap dipakai."),
                  ("Jarum tidak sampai 0 Ω", "hampir", "Baterai dalam alat lemah. Ganti dua "
                                                       "baterai AA, lalu ulangi misi ini."),
                  ("Jarum tidak bergerak", "salah", "Periksa kabel probe dan sekring 0,5 A di "
                                                    "dalam alat."))),
    Misi("aa", "Ukur satu baterai AA",
         "Satu baterai AA biasa.",
         "1. Putar sakelar ke DCV 2,5.\n2. Merah ke kutub +, hitam ke kutub −.\n"
         "3. Baca baris 0–250, lalu kali 0,01.",
         meter.DCV[2], benda.Sumber("AA", 1.5), 1.5,
         rentang=((1.5, 1.75, "tepat", "Baterai masih baru."),
                  (1.25, 1.5, "tepat", "Baterai sudah terpakai, tetapi masih baik."),
                  (0.9, 1.25, "hampir", "Baterai lemah. Baterai isi ulang memang sekitar "
                                        "1,2 V."),
                  (0, 0.9, "hampir", "Baterai habis, atau probe kurang menempel."))),
    Misi("seri", "Dua baterai AA disusun seri",
         "Dua baterai AA. Tempelkan + baterai pertama ke − baterai kedua.",
         "1. Putar sakelar ke DCV 10, karena jumlahnya sekitar 3 V.\n2. Merah ke ujung +, hitam "
         "ke ujung −.\n3. Baca baris 0–10.",
         meter.DCV[3], benda.Sumber("CATU", 3.0), 3.0,
         rentang=((2.3, 3.6, "tepat", "Benar: tegangan baterai seri saling menjumlah."),
                  (1.1, 1.8, "hampir", "Itu hanya satu baterai. Periksa susunannya."),
                  (0, 1.1, "hampir", "Terlalu kecil. Mungkin satu baterai terbalik."))),
    Misi("minus", "Tegangan minus di ±DCV",
         "Satu baterai AA.",
         "1. Putar sakelar ke ±5.\n2. Putar 0Ω ADJ sampai jarum tepat di 0 tengah.\n3. Sengaja "
         "balik probe: merah ke −, hitam ke +.\n4. Baca skala merah, angka bawah.",
         meter.NULL[0], benda.Sumber("AA", 1.5), -1.5,
         rentang=((-1.8, -1.0, "tepat", "Benar. Minus berarti probe terbalik."),
                  (1.0, 1.8, "hampir", "Hasilnya plus, jadi probenya belum terbalik.")),
         balik=True),
    Misi("resistor", "Resistor dan gelang warnanya",
         "Satu resistor 100 Ω sampai 47 kΩ. Baca dulu nilainya dari gelang warna.",
         "1. Bagi nilainya dengan pengali supaya hasilnya dekat 20, lalu pilih posisi Ω itu.\n"
         "2. Kalibrasi 0 Ω.\n3. Ukur. Jangan memegang kedua kaki resistor, karena tubuh Anda ikut "
         "terukur.",
         meter.OHM[2], benda.Resistor(2200), 2200.0,
         acuan="Nilai dari gelang warna"),
    Misi("kabel", "Kabel putus atau tidak",
         "Satu kabel yang kedua ujungnya terbuka, tidak terhubung ke apa pun.",
         "1. Putar ke Ω ×1, kalibrasi 0 Ω.\n2. Tempelkan probe ke kedua ujung kabel.\n"
         "3. Gerak-gerakkan kabelnya sambil melihat jarum.",
         meter.OHM[0], benda.Kabel(), 0.2,
         pilihan=(("Jarum di sekitar 0 Ω dan stabil", "tepat", "Kabelnya baik."),
                  ("Jarum meloncat-loncat", "tepat", "Kabelnya hampir putus di dalam. Bagus, "
                                                     "Anda menemukannya."),
                  ("Jarum diam di ∞", "tepat", "Kabelnya putus. Pastikan juga probenya "
                                               "menempel."))),
    Misi("dioda", "Dioda dua arah",
         "Satu dioda, misalnya 1N4007.",
         "1. Putar ke Ω ×10, kalibrasi 0 Ω.\n2. Hitam ke anoda, merah ke katoda (sisi yang "
         "bergelang).\n3. Tukar probenya, lalu bandingkan.",
         meter.OHM[1], benda.Dioda(), 58.0,
         pilihan=(("Bergerak di satu arah saja", "tepat", "Dioda baik. Arah yang bergerak adalah "
                                                          "saat hitam di anoda."),
                  ("Bergerak di kedua arah", "tepat", "Dioda korslet, jangan dipakai."),
                  ("Diam di kedua arah", "tepat", "Dioda putus, atau probe kurang menempel.")),
         balik=True),
    Misi("arus", "Mengukur arus dengan aman",
         "Baterai 9 V dan resistor 1 kΩ. Jangan lakukan tanpa resistor.",
         "1. Sambungkan satu kaki resistor ke kutub + baterai.\n2. Putar sakelar ke DCA 25m.\n"
         "3. Merah ke kaki resistor yang bebas, hitam ke kutub −.\n4. Baca baris 0–250, lalu kali "
         "0,1.",
         meter.DCA[2], benda.Arus(9e-3), 9.0,
         rentang=((7.0, 10.0, "tepat", "Cocok dengan hitungan: 9 V dibagi 1 kΩ sama dengan "
                                       "9 mA."),
                  (0.5, 7.0, "hampir", "Lebih kecil dari hitungan. Baterai mungkin lemah, atau "
                                       "resistornya lebih besar."),
                  (10.0, 25.0, "hampir", "Lebih besar dari hitungan. Periksa nilai "
                                         "resistornya."))),
]


def periksa_angka(misi, hasil, acuan=None, batas=None):
    """(status, pesan) untuk hasil berupa angka."""
    if misi.acuan:
        if catatan.periksa(batas, acuan, hasil, misi.toleransi):
            return "tepat", "Cocok dengan gelang warnanya."
        return "hampir", ("Di luar toleransi. Baca ulang gelang warnanya, ulangi kalibrasi 0 Ω, "
                          "lalu ukur lagi.")
    for dari, sampai, status, pesan in misi.rentang:
        if dari <= hasil <= sampai:
            return status, pesan
    return "salah", "Hasilnya jauh dari yang wajar. Periksa posisi sakelar, baris, dan pengalinya."
