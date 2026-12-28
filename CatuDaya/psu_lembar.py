"""Lembar kerja untuk GPP-4323 asli. Bentuk datanya di lembar_alat.py."""

from lembar_alat import SERIBU, Isian, Lembar, Ukur, persen

_ALAT = "GPP-4323 dan dua kabel jepit"


def _tepat(volt):
    """Ketelitian multimeter digital biasa: 1% ditambah beberapa angka terakhir."""
    return lambda x: (volt, volt * 0.99 - 0.03, volt * 1.01 + 0.03)


DAFTAR = (
    Lembar("batas", "CV, CC, dan hukum Ohm", "Melihat kapan catu daya menjaga tegangan, dan kapan "
           "menjaga arus.", (_ALAT, "Satu resistor 47 Ω sampai 220 Ω, ½ W atau lebih"),
           ("CH1: 5 V, batas arus 0,5 A. Sambungkan resistornya, nyalakan, lalu baca arusnya.",
            "Turunkan batas arus ke 0,02 A sampai tertulis CC, lalu baca tegangannya."),
           (Isian("r", "Nilai resistornya", "Ω", 100),),
           (Ukur("arus", "Arus saat CV", "A", "Baris arus CH1.", persen(lambda x: 5 / x["r"], 8),
                 SERIBU),
            Ukur("volt", "Tegangan saat CC", "V", "Baris tegangan CH1, batas arus 0,02 A.",
                 persen(lambda x: 0.02 * x["r"], 8),
                 besar="Terlalu besar. Pastikan yang tertulis CC, bukan CV.")),
           "Saat CV arusnya mengikuti beban, saat CC tegangannya yang mengikuti. Keduanya cocok dengan "
           "V = I × R.",
           "Batas arus berapa yang tepat membuat CV berubah menjadi CC untuk resistor Anda di 5 V?"),
    Lembar("teliti", "Memeriksa ketelitiannya", "Membandingkan angka di layar catu daya dengan "
           "multimeter.", (_ALAT, "Multimeter digital"),
           ("Batas arus CH1 0,1 A, tanpa beban. Multimeter di V DC, probe di terminal CH1.",
            "Setel 3,3 V, 5 V, lalu 12 V. Setiap kali, catat angka di multimeter."), (),
           (Ukur("v3", "Multimeter di 3,3 V", "V", "CH1 = 3,300 V.", _tepat(3.3)),
            Ukur("v5", "Multimeter di 5 V", "V", "CH1 = 5,000 V.", _tepat(5.0)),
            Ukur("v12", "Multimeter di 12 V", "V", "CH1 = 12,00 V.", _tepat(12.0))),
           "Kedua alat saling cocok, jadi angka di layarnya bisa dipercaya.",
           "Jika selisihnya sama besar di ketiga tegangan, alat mana yang Anda curigai?"),
    Lembar("dalam", "Hambatan dalam sebuah adaptor", "Menguji adaptor dengan mode Load, bukan hanya "
           "dengan voltmeter.", (_ALAT, "Adaptor DC 5 sampai 24 V, sanggup 0,5 A"),
           ("Keluaran CH1 mati. Sambungkan adaptornya ke CH1: plus ke +, minus ke −.",
            "F6 (Load Mode), CC, Iset 0. Nyalakan CH1, lalu catat tegangannya.",
            "Naikkan Iset ke 0,5 A, lalu catat lagi tegangannya.",
            "Hambatan dalam = selisih kedua tegangan ÷ 0,5 A."),
           (Isian("volt", "Tegangan yang tertulis di adaptor", "V", 12),),
           (Ukur("tanpa", "Tegangan tanpa beban", "V", "Iset 0 A.",
                 lambda x: (x["volt"], x["volt"] * 0.95, x["volt"] * 1.4)),
            Ukur("beban", "Tegangan di 0,5 A", "V", "Iset 0,5 A.",
                 lambda x: (x["volt"], x["volt"] * 0.93, x["volt"] * 1.1),
                 kecil="Turun terlalu banyak. Adaptornya tidak sanggup memberi 0,5 A."),
            Ukur("hambatan", "Hambatan dalam", "Ω", "(tanpa beban − dengan beban) ÷ 0,5 A.",
                 lambda x: None if not {"tanpa", "beban"} <= set(x) else (
                     (x["tanpa"] - x["beban"]) / 0.5, (x["tanpa"] - x["beban"]) / 0.5 * 0.95 - 0.02,
                     (x["tanpa"] - x["beban"]) / 0.5 * 1.05 + 0.02),
                 ((0.25, "Yang benar dibagi 0,5 A, bukan dikali."), *SERIBU))),
           "Tegangannya bertahan saat dibebani, jadi adaptornya sehat.",
           "Mengapa adaptor yang rusak sering masih menunjukkan tegangan yang benar tanpa beban?"),
)
