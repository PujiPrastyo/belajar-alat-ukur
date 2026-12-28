"""Isi jalur belajar CD800a, soal pilihan gandanya, dan misi dengan alat asli."""

from dataclasses import dataclass

from pelajaran import Pelajaran, Teori

DAFTAR = [
    Pelajaran(
        "panel", "Mengenal CD800a",
        "• Sakelar putar menyalakan alat sekaligus memilih kelompok ukurannya.\n"
        "• SELECT memilih di dalam kelompok itu, misalnya DC atau AC di posisi V.\n"
        "• Layarnya menampilkan angka, satuan, dan tanda fungsinya. AUTO berarti batas ukurnya "
        "dipilihkan.\n"
        "• Kabel probenya menyatu dengan alat, jadi tidak ada lubang yang bisa tertukar.\n\n"
        "Latihannya: klik bagian yang disebutkan.",
        "kenali", 6),
    Pelajaran(
        "dcv", "Tegangan DC",
        "Putar ke V. Tanda garis dan titik-titik di layar berarti DC.\n\n"
        "1. Tempelkan hitam ke minus dan merah ke plus.\n"
        "2. Tunggu angkanya tenang, lalu baca bersama satuannya.\n"
        "3. Angka minus berarti probenya terbalik. Alatnya tidak rusak karena itu.\n\n"
        "Batas ukurnya dipilihkan sampai 600 V. Hambatan dalamnya sekitar 10 MΩ, jadi hampir "
        "tidak membebani rangkaian.",
        "praktik", 3, "DCV"),
    Pelajaran(
        "acv", "Tegangan AC",
        "Di posisi V, tekan SELECT sampai muncul tanda gelombang.\n\n"
        "• Yang terbaca adalah tegangan efektif (rms), dan teliti untuk gelombang sinus 40 sampai "
        "400 Hz.\n"
        "• Tanpa masukan, beberapa angka kecil tetap tampil. Itu wajar.\n"
        "• Kalau lupa menekan SELECT, stopkontak terbaca 0 V di DC. Angka nol bukan berarti "
        "aman.\n\n"
        "Pegang probe di belakang pelindung jarinya, dan jangan menyentuh logamnya.",
        "praktik", 2, "ACV"),
    Pelajaran(
        "satuan", "Membaca satuan dan OL",
        "Angka yang sama bisa berarti lain, tergantung satuannya: 4.70 kΩ adalah 4700 Ω, dan "
        "150.0 mV adalah 0,15 V.\n\n"
        "• Selalu baca satuan di kanan bawah layar.\n"
        "• Titik di layar adalah koma: 1.560 V berarti satu koma lima enam volt.\n"
        "• OL berarti melebihi batas ukurnya. Di Ω, OL berarti tidak tersambung.\n\n"
        "Latihannya: ubah isi layar ke satuan yang diminta.",
        "baca", 4, "satuan"),
    Pelajaran(
        "ohm", "Hambatan",
        "Putar ke Ω. Tidak perlu kalibrasi nol seperti pada multimeter analog.\n\n"
        "• Matikan rangkaiannya dan kosongkan kapasitornya dulu. Jangan pernah memberi tegangan "
        "di posisi ini.\n"
        "• Jangan memegang kedua ujung probe: tubuh Anda ikut terukur.\n"
        "• Tegangan ujinya hanya sekitar 0,4 V, jadi dioda di rangkaian tidak ikut menghantar.",
        "praktik", 3, "OHM"),
    Pelajaran(
        "komponen", "Bunyi sambungan dan dioda",
        "Di posisi Ω, SELECT berganti: Ω, dioda, bunyi, lalu kapasitor.\n\n"
        "• Bunyi: berbunyi jika hambatannya kecil. Cocok untuk kabel dan jalur papan. Batasnya di "
        "antara 10 dan 120 Ω, jadi bunyi bukan berarti 0 Ω.\n"
        "• Dioda: merah ke anoda, hitam ke katoda. Dioda silikon baik menampilkan sekitar 0,6 V, dan "
        "OL jika dibalik.\n"
        "• Tegangan ujinya sekitar 1,5 V, jadi LED tetap tampil OL walaupun sehat.\n\n"
        "Di alat digital, probe merah yang positif. Pada YX360TRF justru yang hitam.",
        "komponen", 4),
    Pelajaran(
        "kapasitor", "Kapasitor dan ΔREL",
        "Di posisi Ω, tekan SELECT sampai muncul nF.\n\n"
        "1. Kosongkan dulu kapasitornya.\n"
        "2. Tekan ΔREL sebelum menempelkan probe, supaya kapasitansi kabelnya dianggap nol.\n"
        "3. Tempelkan probe dan tunggu. Kapasitor besar perlu beberapa detik.\n\n"
        "Batasnya 100 µF. Buku petunjuknya menyarankan kapasitor yang bocornya kecil, misalnya "
        "kapasitor film. Elektrolit yang bocor hasilnya meleset.",
        "praktik", 2, "CAP"),
    Pelajaran(
        "arus", "Arus mA",
        "Putar ke mA, lalu pasang alatnya seri dengan beban. Rangkaiannya dipotong, dan arusnya "
        "lewat alat.\n\n"
        "• Paling besar 400 mA. Di atas 0,5 A sekringnya putus.\n"
        "• Jangan pernah menempelkan probe langsung ke baterai atau stopkontak di posisi ini. "
        "Hambatan alatnya hanya sekitar 1 Ω, jadi sama saja dengan korslet.\n"
        "• Selesai mengukur, putar kembali ke V supaya tidak lupa.",
        "praktik", 2, "DCA"),
    Pelajaran(
        "hz", "Frekuensi dan duty cycle",
        "Putar ke Hz %. Tombol Hz/% berganti antara frekuensi dan duty cycle.\n\n"
        "• Frekuensinya terbaca sampai 100 kHz, dan duty cycle antara 20% dan 80%.\n"
        "• Sinyalnya harus sedikitnya 4 Vrms. Yang lebih kecil terbaca nol, jadi pakai "
        "osiloskop.\n"
        "• Tombol Hz/% juga bisa ditekan saat mengukur V atau mA.",
        "praktik", 2, "HZ"),
    Pelajaran(
        "teliti", "Ketelitian, RANGE, dan HOLD",
        "Ketelitian ditulis ±(% bacaan + angka terakhir). Contohnya ±(0,7% + 3) di batas 400 mV:\n"
        "bacaan 100.0 mV → 0,7 mV + 3 × 0,1 mV = ±1,0 mV.\n\n"
        "• RANGE mengunci batas ukurnya. Tahan satu detik untuk kembali ke AUTO.\n"
        "• Batas yang lebih besar mengurangi angka di belakang koma, jadi hasilnya lebih kasar.\n"
        "• HOLD membekukan layar (DH). Lepaskan lagi sebelum mengukur yang lain.",
        "baca", 4, "teliti"),
    Pelajaran(
        "cek", "Memeriksa alat sebelum dipakai",
        "Buku petunjuknya menyuruh memeriksa ini setiap kali:\n\n"
        "1. Tidak ada tanda baterai di layar.\n"
        "2. Badan dan kabelnya utuh.\n"
        "3. Di posisi bunyi, ujung probe yang disatukan harus berbunyi.\n\n"
        "Kalau arus selalu terbaca nol, sekringnya mungkin putus. Kalau layarnya kosong padahal "
        "sakelarnya tidak di OFF, alatnya tidur setelah 30 menit: tekan tombol apa saja.",
        "cek", 4),
    Pelajaran(
        "rangkaian", "Mencari kerusakan",
        "Taruh probe hitam di ground, lalu geser yang merah dari titik ke titik. Kerusakannya ada di "
        "tempat tegangannya hilang.\n\n"
        "Batas ukurnya dipilihkan, tetapi satuannya tetap harus dibaca: 11 mV dan 11 V sama-sama "
        "terlihat sebagai sebelas.",
        "rangkaian", 3),
    Pelajaran(
        "ujian", "Ujian akhir",
        "Sepuluh soal campuran: memilih fungsi, membaca satuan, menghitung ketelitian, dan teori.",
        "ujian", 1),
]

TEORI = [
    Teori("Stopkontak terbaca 0.0 mV di posisi V. Apa yang paling mungkin?",
          ("SELECT masih di DC, padahal listriknya AC", "Listriknya pasti mati",
           "Sekring alatnya putus"),
          "Tegangan AC rata-ratanya nol, jadi di DC terbaca nol."),
    Teori("Apa yang terjadi jika probe terbalik saat mengukur DCV?",
          ("Angkanya bertanda minus", "Layarnya menampilkan OL", "Alatnya rusak"),
          "Polaritas ditunjukkan sendiri dengan tanda minus."),
    Teori("Di posisi Ω, layar menampilkan OL. Artinya...",
          ("Tidak tersambung, atau hambatannya melebihi 40 MΩ", "Hambatannya nol",
           "Baterainya habis"),
          "OL di Ω berarti melebihi batas ukur terbesar."),
    Teori("LED yang sehat tampil OL di uji dioda CD800a. Mengapa?",
          ("Tegangan ujinya hanya sekitar 1,5 V, kurang untuk LED", "LED bukan dioda",
           "Probe merahnya negatif"),
          "LED umumnya baru menghantar di atas 1,6 V."),
    Teori("Mengapa ΔREL ditekan sebelum mengukur kapasitor kecil?",
          ("Kapasitansi kabel probenya ikut terbaca", "Supaya kapasitornya kosong",
           "Supaya batas ukurnya naik"),
          "ΔREL menganggap angka yang tampil saat itu sebagai nol."),
    Teori("Kapan alat berbunyi di uji sambungan?",
          ("Saat hambatannya kecil, batasnya di antara 10 dan 120 Ω", "Hanya saat tepat 0 Ω",
           "Saat ada tegangan"),
          "Karena itu, resistor kecil juga bisa berbunyi."),
    Teori("Alat di posisi mA ditempelkan langsung ke baterai 9 V. Akibatnya...",
          ("Sekringnya putus", "Terbaca 9 V", "Tidak terjadi apa-apa"),
          "Hambatannya hanya sekitar 1 Ω, jadi arusnya jauh di atas 0,5 A."),
    Teori("Sinyal 0,5 V 1 kHz dibaca di posisi Hz. Layarnya menampilkan...",
          ("Nol, karena sinyalnya di bawah 4 Vrms", "1.000 kHz", "OL"),
          "Frekuensi butuh sedikitnya 4 Vrms."),
    Teori("Layarnya kosong, padahal sakelar di V sejak tadi. Yang pertama dicoba...",
          ("Menekan tombol apa saja, karena alatnya tidur", "Mengganti sekring",
           "Menukar probe"),
          "Alatnya mati sendiri setelah sekitar 30 menit."),
    Teori("Tanda DH menyala di layar. Artinya...",
          ("Angkanya dibekukan, bukan hasil sekarang", "Dayanya hampir habis",
           "Batas ukurnya manual"),
          "Tekan HOLD lagi untuk melepasnya."),
    Teori("Mana yang lebih sedikit membebani rangkaian berhambatan 1 MΩ?",
          ("CD800a, karena hambatan dalamnya sekitar 10 MΩ", "YX360TRF di DCV 10",
           "Keduanya sama"),
          "YX360TRF di DCV 10 hanya 200 kΩ."),
    Teori("Mengukur 9 V dengan RANGE terkunci di 400 V. Layarnya...",
          ("9.0, satu angka di belakang koma", "9.00, sama seperti AUTO", "OL"),
          "Batas yang lebih besar membuat langkahnya lebih kasar."),
    Teori("Di uji dioda, layar menampilkan 0.000 V di kedua arah. Diodanya...",
          ("Korslet", "Putus", "Sehat"),
          "Dioda sehat menampilkan sekitar 0,6 V di satu arah dan OL di arah lainnya."),
    Teori("Tegangan AC gelombang kotak diukur dengan CD800a. Hasilnya...",
          ("Bisa meleset, karena alatnya hanya teliti untuk sinus", "Selalu tepat",
           "Selalu nol"),
          "Alat ini membaca rata-rata lalu mengubahnya seolah-olah sinus."),
]


@dataclass(frozen=True)
class Misi:
    kunci: str
    judul: str
    siapkan: str
    langkah: str
    tanya: str
    pilihan: tuple            # yang pertama jawaban yang wajar, nanti diacak
    alasan: str


# Tidak ada misi dengan listrik PLN.
MISI = [
    Misi("cek", "Periksa alat", "CD800a saja.",
         "1. Putar ke Ω, tekan SELECT sampai tanda bunyi.\n2. Satukan kedua ujung probe.",
         "Apa yang terjadi?", ("Berbunyi, dan angkanya di bawah 1 Ω", "Tidak berbunyi, tampil OL",
                               "Layarnya kosong"),
         "Kalau tidak berbunyi, jangan dipakai sebelum kabel dan sekringnya diperiksa."),
    Misi("aa", "Ukur baterai AA", "Satu baterai AA.",
         "1. Putar ke V, pastikan tandanya DC.\n2. Merah ke plus, hitam ke minus.\n3. Tukar "
         "probenya.",
         "Setelah probenya ditukar, angkanya...", ("Sama, tetapi bertanda minus", "Menjadi nol",
                                                   "Menjadi OL"),
         "Baterai baru sekitar 1,6 V, dan di bawah 1,2 V sudah lemah."),
    Misi("range", "Bandingkan batas ukur", "Baterai 9 V atau AA.",
         "1. Ukur di AUTO.\n2. Tekan RANGE beberapa kali sambil tetap mengukur.\n3. Tahan RANGE satu "
         "detik.",
         "Di batas yang lebih besar, angka di belakang koma...",
         ("Berkurang", "Bertambah", "Tetap sama"),
         "Karena itu AUTO biasanya pilihan terbaik."),
    Misi("resistor", "Ukur resistor", "Beberapa resistor lepas.",
         "1. Putar ke Ω.\n2. Ukur tanpa memegang kedua ujungnya.\n3. Ukur lagi sambil memegang kedua "
         "ujungnya.",
         "Untuk resistor besar, misalnya 1 MΩ, hasil saat dipegang...",
         ("Lebih kecil, karena tubuh ikut terukur", "Lebih besar", "Sama saja"),
         "Hambatan tubuh terpasang paralel dengan resistornya."),
    Misi("dioda", "Uji dioda dan LED", "Satu dioda silikon dan satu LED.",
         "1. Putar ke Ω, SELECT sampai tanda dioda.\n2. Uji keduanya di dua arah.",
         "LED yang masih menyala normal menampilkan...",
         ("OL di kedua arah", "Sekitar 0,6 V", "0.000 V"),
         "Tegangan uji alat ini tidak cukup untuk LED."),
    Misi("rel", "Nolkan kabelnya", "Satu kapasitor film, misalnya 10 nF.",
         "1. Putar ke Ω, SELECT sampai nF.\n2. Lihat angkanya sebelum menempelkan apa pun.\n3. Tekan "
         "ΔREL, lalu ukur kapasitornya.",
         "Sebelum ΔREL ditekan, layarnya...",
         ("Tidak tepat nol", "Selalu 0.00", "OL"),
         "Itu kapasitansi kabel probenya sendiri."),
]
