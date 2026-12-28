"""Lembar kerja untuk DE-5000 asli, dengan komponen milik pengguna sendiri."""

from math import pi

from lembar_alat import SERIBU, Isian, Lembar, Ukur


def _sekitar(kunci, persen="tol"):
    """Nilai tertulis dengan toleransinya."""
    def harap(x):
        t = x[persen] / 100
        return x[kunci], x[kunci] * (1 - t), x[kunci] * (1 + t)
    return harap


def _esr_wajar(x):
    """Batas ESR elektrolit dari D 0,2 di 120 Hz, seperti di kebanyakan lembar data."""
    x120 = 1 / (2 * pi * 120 * x["c"])
    return 0.07 * x120, 0.0, 0.2 * x120 + 0.05


def _q_wajar(x):
    """Q paling besar jika satu-satunya rugi adalah hambatan kawatnya."""
    if not x.get("dcr") or "l10k" not in x:
        return None
    # Induktansi yang sudah turun karena korslet tidak boleh ikut menurunkan patokannya.
    nilai = max(x["l10k"], x["l"] * (1 - x["tol"] / 100))
    paling = 2 * pi * 1e4 * nilai / x["dcr"]
    return 0.6 * paling, 0.12 * paling, 1.1 * paling


_NOL = "Nolkan dulu: tahan CAL dua detik, OPEN dengan jepitan terbuka, SHORT dengan jepitan disatukan."
DAFTAR = (
    Lembar("kabel", "Pengaruh kabel jepit",
           "Melihat sendiri hambatan dan kapasitansi kabel jepit, sebelum dan sesudah dinolkan.",
           ("DE-5000 dengan kabel jepit TL-21", "Tanpa komponen apa pun"),
           ("Nyalakan alatnya dan jangan dinolkan dulu. Jika sudah pernah, lepas lalu pasang lagi "
            "kabelnya.", "Pilih Rs, 1 kHz. Satukan kedua jepitan, lalu catat hambatannya.", _NOL,
            "Ukur lagi hambatannya dengan jepitan disatukan.",
            "Pilih Cp, 100 kHz. Buka jepitannya, lalu catat kapasitansinya."), (),
           (Ukur("sebelum", "Hambatan sebelum dinolkan", "Ω", "Rs, 1 kHz, jepitan disatukan.",
                 lambda x: (0.09, 0.0, 0.5), besar="Terlalu besar. Ujung jepitannya mungkin kotor."),
            Ukur("sesudah", "Hambatan sesudah dinolkan", "Ω", "Rs, 1 kHz, jepitan disatukan.",
                 lambda x: (0.0, -0.02, 0.02),
                 besar="Belum nol. Ulangi SHORT dengan jepitan yang benar-benar rapat."),
            Ukur("buka", "Kapasitansi sesudah dinolkan", "F", "Cp, 100 kHz, jepitan terbuka.",
                 lambda x: (0.0, -5e-13, 5e-13),
                 besar="Belum nol. Jauhkan kedua jepitan dari logam dan tangan saat OPEN.")),
           "Setelah dinolkan, kabelnya tidak lagi mengubah hasil pengukuran yang kecil.",
           "Resistor 0,1 Ω diukur sebelum kabelnya dinolkan. Berapa kira-kira yang tertulis di layar?"),
    Lembar("film", "Kapasitor film atau keramik",
           "Membandingkan kapasitor milik Anda dengan nilai yang tertulis, dan melihat ruginya.",
           ("Kapasitor film atau keramik 1 nF sampai 1 µF yang belum dipasang",
            "DE-5000 yang sudah dinolkan"),
           ("Tulis dulu nilai dan toleransi yang tertulis di kapasitornya. J berarti 5%, K 10%, M 20%.",
            "Jepit, pilih Cs di 1 kHz, lalu catat C dan D-nya.", "Ganti ke 10 kHz, lalu catat C-nya."),
           (Isian("c", "Nilai tertulis", "F", 1e-7), Isian("tol", "Toleransi tertulis", "%", 10.0)),
           (Ukur("c1k", "Kapasitansi di 1 kHz", "F", "Cs, 1 kHz, layar utama.", _sekitar("c"), SERIBU,
                 kecil="Di bawah toleransinya. Keramik kelas Y5V memang bisa jauh lebih kecil.",
                 besar="Di atas toleransinya. Periksa lagi kode yang tertulis."),
            Ukur("d1k", "D di 1 kHz", "", "Cs, 1 kHz, layar atas.", lambda x: (0.003, 0.0, 0.03),
                 besar="Ruginya besar untuk kapasitor film. Wajar hanya untuk keramik kelas Y5V "
                       "atau Z5U."),
            Ukur("c10k", "Kapasitansi di 10 kHz", "F", "Cs, 10 kHz, layar utama.",
                 lambda x: (x.get("c1k", x["c"]), 0.95 * x.get("c1k", x["c"]),
                            1.03 * x.get("c1k", x["c"])), SERIBU,
                 kecil="Turun lebih banyak dari biasanya. Ciri keramik kelas rendah.")),
           "Kapasitornya sesuai tulisannya, ruginya kecil, dan nilainya hampir tidak berubah dengan "
           "frekuensi.",
           "Mengapa kapasitor film lebih disukai daripada keramik Y5V untuk filter audio?"),
    Lembar("elko", "Elektrolit: masih sehat atau tidak",
           "Menilai kapasitor elektrolit dari kapasitansi dan ESR-nya.",
           ("Kapasitor elektrolit 10 µF sampai 1000 µF, baru atau bekas", "Resistor 100 Ω 2 W atau "
                                                                          "lebih",
            "Multimeter", "DE-5000 yang sudah dinolkan"),
           ("Kosongkan kapasitornya lewat resistor, lalu pastikan dengan multimeter: di bawah 1 V.",
            "Jepit, pilih Cs di 120 Hz, lalu catat C dan D-nya.",
            "Ganti ke 1 kHz, tekan D/Q/ESR/θ sampai ESR, lalu catat C dan ESR-nya."),
           (Isian("c", "Nilai tertulis", "F", 1e-4), Isian("tol", "Toleransi tertulis", "%", 20.0)),
           (Ukur("c120", "Kapasitansi di 120 Hz", "F", "Cs, 120 Hz, layar utama.", _sekitar("c"),
                 SERIBU,
                 kecil="Kapasitansinya sudah turun. Bandingkan juga ESR-nya."),
            Ukur("d120", "D di 120 Hz", "", "Cs, 120 Hz, layar atas.", lambda x: (0.08, 0.0, 0.25),
                 besar="Ruginya besar. Kapasitor ini mulai mengering."),
            Ukur("c1k", "Kapasitansi di 1 kHz", "F", "Cs, 1 kHz, layar utama.",
                 lambda x: (0.95 * x.get("c120", x["c"]), 0.72 * x.get("c120", x["c"]),
                            1.02 * x.get("c120", x["c"])), SERIBU,
                 kecil="Turun terlalu banyak saat frekuensinya naik. Ciri kapasitor yang mengering."),
            Ukur("esr", "ESR di 1 kHz", "Ω", "Cs, 1 kHz, tekan D/Q/ESR/θ sampai ESR.", _esr_wajar,
                 besar="ESR-nya tinggi. Kapasitor ini sebaiknya diganti.")),
           "Kapasitansi dan ESR-nya wajar. Kapasitor ini masih bisa dipakai.",
           "Dua kapasitor sama-sama 95 µF, tetapi ESR-nya 0,2 Ω dan 5 Ω. Mana yang dipasang di "
           "catu daya?"),
    Lembar("induktor", "Induktor dan mutunya",
           "Mengukur induktansi, hambatan kawat, dan Q sebuah induktor.",
           ("Induktor 100 µH sampai 10 mH yang belum dipasang", "DE-5000 yang sudah dinolkan"),
           ("Tulis dulu nilai yang tertulis. Kode 102 berarti 1000 µH atau 1 mH.",
            "Pilih Ls di 10 kHz, lalu catat L dan Q-nya.", "Tekan LCR AUTO sampai DCR, lalu catat."),
           (Isian("l", "Nilai tertulis", "H", 1e-3), Isian("tol", "Toleransi tertulis", "%", 20.0)),
           (Ukur("l10k", "Induktansi di 10 kHz", "H", "Ls, 10 kHz, layar utama.", _sekitar("l"), SERIBU,
                 kecil="Terlalu kecil. Bisa karena lilitannya korslet atau intinya retak."),
            Ukur("dcr", "Hambatan DC", "Ω", "LCR AUTO sampai tertulis DCR.", lambda x: None),
            Ukur("q10k", "Q di 10 kHz", "", "Ls, 10 kHz, layar atas.", _q_wajar,
                 kecil="Jauh di bawah yang mungkin dari hambatan kawatnya. Curigai lilitan korslet.",
                 besar="Lebih besar daripada yang mungkin. Periksa lagi DCR dan frekuensinya.")),
           "Induktansinya sesuai, dan Q-nya masuk akal untuk hambatan kawatnya.",
           "Mengapa lilitan yang korslet hampir tidak mengubah DCR, tetapi menjatuhkan Q?"),
)
