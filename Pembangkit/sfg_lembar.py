"""Lembar kerja untuk SFG-2110 asli. Bentuk datanya di lembar_alat.py."""

from lembar_alat import SERIBU, Isian, Lembar, Ukur, persen

_ALAT = "SFG-2110, osiloskop, dan kabel BNC"
DAFTAR = (
    Lembar("beban", "Hambatan keluaran 50 Ω", "Membuktikan bahwa pembangkit fungsi punya hambatan "
           "50 Ω di dalamnya.", (_ALAT, "Satu resistor 47 sampai 220 Ω"),
           ("SHIFT 2, lalu 1 kHz. Atur AMPL sampai osiloskop menunjukkan sekitar 5 Vpp. Catat.",
            "Tanpa mengubah AMPL, pasang resistornya di antara OUTPUT dan ground. Ukur lagi."),
           (Isian("r", "Nilai resistornya", "Ω", 100),),
           (Ukur("tanpa", "Vpp tanpa resistor", "V", "Langsung ke osiloskop.",
                 persen(lambda x: 5.0, 15), ((0.1, "−20 dB mungkin masih menyala."), *SERIBU)),
            Ukur("dengan", "Vpp dengan resistor", "V", "AMPL tidak diubah.",
                 lambda x: None if "tanpa" not in x else (
                     x["tanpa"] * x["r"] / (x["r"] + 50), x["tanpa"] * x["r"] / (x["r"] + 50) * 0.92,
                     x["tanpa"] * x["r"] / (x["r"] + 50) * 1.08),
                 besar="Hampir tidak turun. Resistornya mungkin belum benar-benar tersambung.",
                 kecil="Turun terlalu banyak. Baca lagi gelang warna resistornya.")),
           "Tegangannya turun menurut pembagian R ÷ (R + 50 Ω), jadi hambatan dalamnya memang 50 Ω.",
           "Resistor berapa yang membuat tegangannya turun tepat setengah?"),
    Lembar("redam", "Peredam −20 dB", "Memeriksa kedua peredam, satu per satu dan bersama-sama.",
           (_ALAT,),
           ("SHIFT 2, 1 kHz, lalu atur AMPL sampai 5 Vpp.",
            "SHIFT 8, kecilkan VOLTS/DIV, lalu ukur.",
            "Tarik juga kenop AMPL, lalu ukur sekali lagi."), (),
           (Ukur("satu", "Vpp dengan satu peredam", "V", "Setelah SHIFT 8.",
                 persen(lambda x: 0.5, 15), ((10, "Belum teredam. Lampu −20dB harus menyala."),
                                             *SERIBU)),
            Ukur("dua", "Vpp dengan dua peredam", "V", "SHIFT 8, dan kenop AMPL ditarik.",
                 persen(lambda x: 0.05, 25), ((10, "Baru satu peredam yang bekerja."), *SERIBU))),
           "Setiap peredam membagi sepuluh, jadi keduanya membagi seratus.",
           "Kapan lebih baik memakai peredam daripada memutar AMPL ke kiri?"),
    Lembar("ttl", "Keluaran TTL dan CMOS", "Mengetahui tegangan sebenarnya sebelum memberi sinyal ke "
           "rangkaian digital.", (_ALAT,),
           ("Kabel dari TTL/CMOS OUTPUT ke CH1, kopling DC. Kenop TTL/CMOS ditekan, lalu SHIFT 9.",
            "Ukur tingginya. Lalu tarik kenopnya, dan ukur di ujung kiri dan ujung kanan putarannya."),
           (),
           (Ukur("ttl", "Tinggi TTL", "V", "Kenop ditekan.", lambda x: (4.0, 3.0, 5.5)),
            Ukur("kecil", "CMOS paling rendah", "V", "Kenop ditarik, putar penuh ke kiri.",
                 lambda x: (4.0, 3.0, 5.0)),
            Ukur("besar", "CMOS paling tinggi", "V", "Kenop ditarik, putar penuh ke kanan.",
                 lambda x: (15.0, 13.0, 17.0))),
           "TTL aman untuk rangkaian 5 V. CMOS harus disetel dulu, karena bisa sampai 15 V.",
           "Mengapa TTL dari alat ini tidak boleh langsung masuk ke pin mikrokontroler 3,3 V?"),
)
