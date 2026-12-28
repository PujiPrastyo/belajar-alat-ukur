"""Lembar kerja untuk YX360TRF asli. Bentuk datanya di lembar_alat.py, milik folder osiloskop.

Semuanya memakai baterai dan komponen kecil, tidak ada yang memakai listrik PLN.
"""

from lembar_alat import SERIBU, Isian, Lembar, Ukur, persen

R_DCV10 = 200e3                                  # 20 kΩ per volt, di batas DCV 10


def sejajar(a, b):
    return a * b / (a + b)


def tengah(volt, r, alat):
    """Tegangan di tengah dua resistor sama besar, sambil dibebani alat ukurnya."""
    bawah = sejajar(r, alat)
    return volt * bawah / (r + bawah)


_ALAT = "YX360TRF dan kedua probenya"
_BARIS = ((10, "Sepuluh kali terlalu besar. Periksa batas ukurnya, lalu baris skala yang dibaca."),
          (0.1, "Sepuluh kali terlalu kecil. Periksa batas ukurnya, lalu baris skala yang dibaca."),
          (2, "Dua kalinya. Mungkin yang dibaca baris 0–50, padahal batasnya memakai 0–250."),
          (0.2, "Seperlimanya. Mungkin yang dibaca baris 0–50, padahal batasnya memakai 0–250."))
_KALI = ((10, "Sepuluh kali terlalu besar: pengalinya satu tingkat terlalu tinggi."),
         (0.1, "Sepuluh kali terlalu kecil. Kalikan angka skalanya dengan ×10, ×100, atau ×1k."),
         (100, "Seratus kali terlalu besar. Periksa pengali di sakelarnya."),
         (0.01, "Seratus kali terlalu kecil. Hasilnya belum dikalikan."), *SERIBU)
DAFTAR = (
    Lembar("baterai", "Baterai dan baris skala", "Membaca tegangan baterai dari baris skala yang "
           "tepat, dan menilai baterainya.", (_ALAT, "Satu baterai AA atau AAA"),
           ("Sakelar di DCV 2,5. Merah ke plus, hitam ke minus.",
            "Baca angkanya di baris 0–250, lalu bagi 100."),
           (Isian("cetak", "Tegangan yang tertulis di baterai", "V", 1.5),),
           (Ukur("baris", "Angka di baris 0–250", "", "Tepat di atas jarum, lurus dari depan.",
                 lambda x: (x["cetak"] * 104, x["cetak"] * 87, x["cetak"] * 112),
                 ((0.2, "Itu baris 0–50. Untuk DCV 2,5 pakai baris 0–250."),
                  (0.04, "Itu baris 0–10. Untuk DCV 2,5 pakai baris 0–250.")),
                 "Jarumnya terlalu rendah. Baterainya hampir habis, atau batasnya bukan 2,5."),
            Ukur("volt", "Tegangan baterainya", "V", "Angka di baris 0–250 ÷ 100.",
                 lambda x: (x["baris"] / 100, x["baris"] * 0.0098, x["baris"] * 0.0102)
                 if "baris" in x else (x["cetak"] * 1.04, x["cetak"] * 0.87, x["cetak"] * 1.12),
                 (*_BARIS, *SERIBU))),
           "Baterainya masih baik, dan Anda memakai baris skala yang benar.",
           "Mengapa DCV 10 membuat hasil baterai ini kurang teliti?"),
    Lembar("resistor", "Resistor di dua pengali", "Melihat bahwa hasil paling teliti didapat saat "
           "jarumnya di tengah.", (_ALAT, "Satu resistor 220 Ω sampai 10 kΩ, lepas dari rangkaian"),
           ("Pilih pengali yang membuat jarum di sekitar tengah. Satukan probe, nolkan dengan 0Ω ADJ, "
            "lalu ukur.",
            "Pindah satu pengali, nolkan lagi, lalu ukur sekali lagi."),
           (Isian("r", "Nilai menurut gelang warnanya", "Ω", 1000),),
           (Ukur("satu", "Hasil dengan jarum di tengah", "Ω", "Angka skala Ω × pengalinya.",
                 persen(lambda x: x["r"], 10), _KALI),
            Ukur("dua", "Hasil di pengali sebelahnya", "Ω", "Nolkan lagi sebelum mengukur.",
                 persen(lambda x: x["r"], 20), _KALI)),
           "Kedua pengali memberi nilai yang sama. Yang jarumnya di tengah lebih bisa dipercaya.",
           "Mengapa 0Ω ADJ harus diulang setiap kali pengalinya diganti?"),
    Lembar("arus", "Arus sebuah LED", "Mengukur arus dengan aman: alatnya disisipkan di dalam "
           "rangkaian.", (_ALAT, "Baterai 9 V, LED merah, dan resistor 1 kΩ"),
           ("Rangkai: plus baterai → resistor → LED → minus baterai. LED-nya harus menyala.",
            "Sakelar di DCA 25m. Lepas satu sambungan, lalu sisipkan alatnya di sana.",
            "Jangan pernah menempelkan probe langsung ke kedua kutub baterai di posisi DCA."),
           (Isian("cetak", "Tegangan baterainya", "V", 9), Isian("r", "Nilai resistornya", "Ω", 1000)),
           (Ukur("arus", "Arus LED-nya", "A", "Baris 0–250 ÷ 10, dalam mA.",
                 persen(lambda x: max(x["cetak"] - 1.9, 0.1) / (x["r"] + 10), 15), (*_BARIS, *SERIBU),
                 "Terlalu kecil. Baterainya lemah, atau LED-nya terbalik.",
                 "Terlalu besar. Periksa nilai resistornya."),),
           "Arusnya cocok dengan (tegangan baterai − 1,9 V) ÷ resistor.",
           "Apa yang terjadi pada sekringnya jika probe langsung menempel ke kutub baterai?"),
    Lembar("beban", "Alat yang ikut membebani", "Membuktikan bahwa multimeter analog mengubah "
           "tegangan yang sedang diukurnya.", (_ALAT, "Baterai 9 V dan dua resistor 100 kΩ"),
           ("Rangkai kedua resistor berurutan di baterai. Sakelar di DCV 10.",
            "Ukur baterainya, lalu ukur salah satu resistornya."),
           (Isian("r", "Nilai setiap resistor", "Ω", 100e3),),
           (Ukur("baterai", "Tegangan baterainya", "V", "Baris 0–10.",
                 lambda x: (9.0, 7.0, 9.9), _BARIS),
            Ukur("tengah", "Tegangan satu resistor", "V", "Baris 0–10, batasnya tetap DCV 10.",
                 persen(lambda x: tengah(x.get("baterai", 9.0), x["r"], R_DCV10), 8), _BARIS,
                 besar="Lebih besar dari dugaan. Kalau tepat setengahnya, resistornya mungkin jauh lebih "
                       "kecil dari 100 kΩ.")),
           "Hasilnya kurang dari setengah tegangan baterai, karena hambatan alatnya hanya 200 kΩ di "
           "DCV 10.",
           "Berapa yang akan ditunjukkan multimeter digital yang hambatannya 10 MΩ?"),
)
