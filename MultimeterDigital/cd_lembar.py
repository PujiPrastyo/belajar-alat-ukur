"""Lembar kerja untuk CD800a asli. Bentuk datanya di lembar_alat.py, milik folder osiloskop.

Semuanya memakai baterai dan komponen kecil, tidak ada yang memakai listrik PLN.
"""

from lembar_alat import SERIBU, Isian, Lembar, Ukur, persen
from mm_lembar import tengah

R_DCV = 10e6                                     # hambatan dalam CD800a di batas 40 V
_ALAT = "CD800a dan kedua probenya"
DAFTAR = (
    Lembar("rel", "Dua baterai dengan ΔREL", "Membandingkan dua baterai tanpa menghitung selisihnya "
           "sendiri.", (_ALAT, "Dua baterai AA, satu baru dan satu bekas"),
           ("Sakelar di V, pastikan tandanya ⎓. Ukur baterai pertama, lalu catat.",
            "Probe tetap menempel, tekan ΔREL. Layarnya menjadi nol.",
            "Pindahkan probe ke baterai kedua, lalu catat angkanya beserta tandanya."), (),
           (Ukur("satu", "Baterai pertama", "V", "Sebelum ΔREL ditekan.",
                 lambda x: (1.55, 0.9, 1.75), SERIBU),
            Ukur("beda", "Angka setelah ΔREL", "V", "Boleh bertanda minus.",
                 lambda x: (0.0, -0.8, 0.8)),
            Ukur("dua", "Baterai kedua, diukur langsung", "V", "Tekan ΔREL lagi untuk mematikannya.",
                 lambda x: None if not {"satu", "beda"} <= set(x) else (
                     x["satu"] + x["beda"], x["satu"] + x["beda"] - 0.02,
                     x["satu"] + x["beda"] + 0.02), SERIBU,
                 "Tidak cocok dengan penjumlahannya. Mungkin ΔREL masih menyala.",
                 "Tidak cocok dengan penjumlahannya. Mungkin ΔREL masih menyala.")),
           "Baterai pertama ditambah angka ΔREL tepat sama dengan baterai kedua.",
           "Apa lagi yang bisa dinolkan dengan ΔREL sebelum mengukur hambatan kecil?"),
    Lembar("dioda", "Resistor dan dioda", "Memeriksa toleransi resistor, lalu tegangan maju sebuah "
           "dioda.", (_ALAT, "Satu resistor dan satu dioda 1N4148 atau 1N4007"),
           ("Sakelar di Ω. Ukur resistornya tanpa memegang kedua kakinya sekaligus.",
            "Tekan SELECT sampai lambang dioda muncul. Merah ke anoda, hitam ke sisi bergaris.",
            "Tukar probenya. Layarnya harus menunjukkan OL."),
           (Isian("r", "Nilai menurut gelang warnanya", "Ω", 1000),
            Isian("tol", "Toleransinya", "%", 5)),
           (Ukur("ohm", "Hasil resistornya", "Ω", "Perhatikan k atau M di layarnya.",
                 lambda x: (x["r"], x["r"] * (1 - x["tol"] / 100 - 0.013), x["r"] * (
                     1 + x["tol"] / 100 + 0.013)), SERIBU,
                 "Di bawah toleransinya. Apakah masih ada komponen lain yang tersambung?",
                 "Di atas toleransinya. Resistornya mungkin sudah rusak."),
            Ukur("maju", "Tegangan maju dioda", "V", "Setelah SELECT, probe merah di anoda.",
                 lambda x: (0.6, 0.45, 0.75), SERIBU,
                 "Terlalu kecil. Diodanya bocor, atau jenisnya Schottky.",
                 "Terlalu besar untuk dioda silikon.")),
           "Resistornya masuk toleransi, dan diodanya menghantar di sekitar 0,6 V.",
           "Mengapa layarnya menunjukkan OL saat probenya ditukar?"),
    Lembar("kapasitor", "Kapasitor dan toleransinya", "Mengukur kapasitor kecil setelah menolkan "
           "kapasitas kabelnya.", (_ALAT, "Satu kapasitor film atau keramik, 1 nF sampai 1 µF"),
           ("Kosongkan kapasitornya dulu lewat resistor.",
            "Sakelar di Ω, tekan SELECT sampai lambang kapasitor muncul.",
            "Dengan probe terbuka, tekan ΔREL. Baru setelah itu tempelkan ke kapasitornya."),
           (Isian("c", "Nilai yang tertulis", "F", 100e-9), Isian("tol", "Toleransinya", "%", 10)),
           (Ukur("cap", "Kapasitansinya", "F", "Tunggu sampai angkanya diam.",
                 lambda x: (x["c"], x["c"] * (1 - x["tol"] / 100 - 0.055), x["c"] * (
                     1 + x["tol"] / 100 + 0.055)), SERIBU,
                 "Terlalu kecil. Kapasitornya mulai rusak, atau kode angkanya salah dibaca.",
                 "Terlalu besar. Periksa kode angkanya, dan apakah ΔREL sudah ditekan."),),
           "Kapasitornya sesuai dengan yang tertulis.",
           "Berapa nanofarad kapasitor berkode 473?"),
    Lembar("pembagi", "Alat yang hampir tidak membebani", "Mengulang rangkaian yang sama dengan lembar "
           "4 multimeter analog, lalu membandingkannya.",
           (_ALAT, "Baterai 9 V dan dua resistor 100 kΩ"),
           ("Rangkai kedua resistor berurutan di baterai. Sakelar di V, tandanya ⎓.",
            "Ukur baterainya, lalu ukur salah satu resistornya."),
           (Isian("r", "Nilai setiap resistor", "Ω", 100e3),),
           (Ukur("baterai", "Tegangan baterainya", "V", "Langsung di kedua kutubnya.",
                 lambda x: (9.0, 7.0, 9.9), SERIBU),
            Ukur("tengah", "Tegangan satu resistor", "V", "Kaki resistor yang tersambung ke minus.",
                 persen(lambda x: tengah(x.get("baterai", 9.0), x["r"], R_DCV), 7), SERIBU)),
           "Hampir tepat setengahnya. Hambatan alatnya 10 MΩ, jadi rangkaiannya nyaris tidak "
           "terganggu.",
           "Kapan 10 MΩ pun sudah terlalu kecil?"),
)
