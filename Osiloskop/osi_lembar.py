"""Lembar kerja untuk GDS-1022 asli. Bentuk datanya di lembar_alat.py."""

from lembar_alat import SERIBU, Isian, Lembar, Ukur, persen

_ALAT = "Osiloskop dan satu probe ×10"
_PROBE = ((10, "Sepuluh kali terlalu besar: probe di ×1, tetapi menunya x10."),
          (0.1, "Sepuluh kali terlalu kecil: probe di ×10, tetapi menunya x1."))
DAFTAR = (
    Lembar("uji", "Sinyal uji dan probe", "Memastikan osiloskop dan probenya bisa dipercaya sebelum "
           "dipakai mengukur yang lain.", (_ALAT, "Obeng plastik kecil"),
           ("Kaitkan probe ×10 ke terminal ≈2V, menu Probe x10, lalu Autoset.",
            "Ratakan sudut gelombangnya dengan sekrup kecil di probe.",
            "Hitung sendiri tinggi dan periodenya dari kotaknya, lalu baca duty di menu Measure."), (),
           (Ukur("vpp", "Vpp sinyal uji", "V", "Kotak dari bawah ke atas × VOLTS/DIV.",
                 persen(lambda x: 2.0, 6), (*_PROBE, (0.5, "Itu dari tengah ke puncak (Vp). Vpp dua "
                                                           "kalinya."), *SERIBU)),
            Ukur("periode", "Periode", "s", "Kotak satu gelombang × TIME/DIV.",
                 persen(lambda x: 1e-3, 5), ((0.5, "Itu setengah gelombang. Hitung sampai tepi yang "
                                                   "sama."), (2, "Itu dua gelombang."), *SERIBU)),
            Ukur("duty", "Duty cycle", "%", "Measure → Duty Cycle.", persen(lambda x: 50, 5))),
           "Alat dan probenya cocok. Hasil ukur berikutnya bisa dipercaya sampai sekitar 3%.",
           "Mengapa sudut gelombang yang membulat membuat semua hasil frekuensi tinggi ikut salah?"),
    Lembar("riak", "Riak sebuah adaptor", "Menilai adaptor dari sisa naik-turun tegangannya.",
           (_ALAT, "Adaptor DC kecil yang tertutup, 5 sampai 24 V"),
           ("Ukur hanya di steker DC-nya: klip hitam ke minus, ujung probe ke plus. Jangan membuka "
            "adaptornya.",
            "Kopling DC: baca tegangannya dari tanda 1▸.",
            "Kopling AC, perbesar dengan VOLTS/DIV, lalu baca Vpp riaknya."),
           (Isian("volt", "Tegangan yang tertulis di adaptor", "V", 12),),
           (Ukur("dc", "Tegangan DC", "V", "Kotak dari tanda 1▸ ke garis × VOLTS/DIV.",
                 lambda x: (x["volt"], x["volt"] * 0.93, x["volt"] * 1.4), _PROBE,
                 "Terlalu rendah. Adaptornya lemah, atau bebannya terlalu berat.",
                 "Terlalu tinggi. Adaptor lama tanpa regulator memang lebih tinggi saat tidak dibebani."),
            Ukur("riak", "Vpp riaknya", "V", "Kopling AC, dari lembah ke puncak.",
                 lambda x: (x["volt"] * 0.01, 0.0, x["volt"] * 0.05),
                 besar="Riaknya lebih dari 5%. Kapasitornya mungkin mulai kering, atau bebannya "
                       "terlalu berat.")),
           "Tegangannya sesuai dan riaknya kecil. Adaptornya sehat.",
           "Mengapa multimeter tidak menunjukkan riak ini?"),
    Lembar("dengung", "Dengung listrik di udara", "Melihat sinyal yang ditangkap probe tanpa "
           "menyentuh apa pun, supaya tidak tertipu olehnya nanti.", (_ALAT,),
           ("Biarkan ujung dan klip probe tidak menyentuh apa pun, menu Probe x10.",
            "Pegang ujung probe yang berplastik, bukan logam yang bertegangan. TIME/DIV 5 ms.",
            "Ukur satu periodenya, lalu hitung frekuensinya."), (),
           (Ukur("frek", "Frekuensi dengungnya", "Hz", "1 ÷ periode.", persen(lambda x: 50, 5),
                 ((2, "Itu 100 Hz: yang dihitung setengah gelombang."), *SERIBU)),),
           "50 Hz, sama dengan listrik PLN. Gelombang seperti ini di layar berarti probenya belum "
           "tersambung, bukan ada sinyal.",
           "Bagaimana membedakan dengung ini dari sinyal 50 Hz yang sungguhan?"),
)
