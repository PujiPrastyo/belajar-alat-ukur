"""Isi jalur belajar dan soal pilihan ganda untuk ujian."""

from dataclasses import dataclass

try:
    from terjemah import asli     # soal yang diulang dikenali dari teks Indonesianya, di bahasa apa pun
except ImportError:
    asli = str                    # dibuka sendiri, tanpa pilihan bahasa


@dataclass(frozen=True)
class Pelajaran:
    kunci: str      # disimpan di kemajuan.json, jangan diubah
    judul: str
    materi: str
    halaman: str    # halaman latihan, lihat tampilan.Aplikasi
    target: int     # jumlah jawaban benar supaya lulus
    pilihan: str = ""  # diteruskan ke halaman latihannya


DAFTAR = [
    Pelajaran(
        "bagian", "Mengenal bagian alat",
        "• Sakelar pemilih menentukan apa yang diukur dan batas ukurnya.\n"
        "• Papan skala punya banyak baris. Baris yang dibaca tergantung posisi sakelar.\n"
        "• Kenop 0Ω ADJ dipakai sebelum mengukur hambatan.\n"
        "• Sekrup kecil di bawah kaca mengatur jarum agar diam tepat di nol.\n"
        "• Probe merah untuk plus, probe hitam untuk minus.\n\n"
        "Latihannya: klik bagian yang disebutkan.",
        "kenali", 6),
    Pelajaran(
        "baca_dcv", "Membaca skala DCV",
        "DCV mengukur tegangan searah, seperti baterai.\n\n"
        "1. Lihat angka di sakelar, misalnya 2,5.\n"
        "2. Pilih baris yang angkanya sejenis: 250, 50, atau 10.\n"
        "3. Kalikan. Di DCV 2,5 baca baris 0–250, lalu kali 0,01.\n\n"
        "Contoh: jarum di 150 pada DCV 2,5 berarti 1,5 V.",
        "baca", 4, "DCV"),
    Pelajaran(
        "ukur_dcv", "Mengukur tegangan baterai",
        "1. Pilih batas ukur yang sedikit lebih besar dari perkiraan. Baterai 9 V: DCV 10.\n"
        "2. Merah ke plus, hitam ke minus.\n"
        "3. Baca jarumnya.\n\n"
        "Jika nilainya tidak diketahui, mulai dari batas terbesar lalu turunkan. Jika jarum "
        "bergerak ke kiri, probe terbalik.",
        "praktik", 3, "DCV"),
    Pelajaran(
        "baca_ohm", "Membaca skala Ω",
        "Skala Ω adalah baris paling atas, dan arahnya terbalik: 0 di kanan, ∞ di kiri.\n\n"
        "Jarak antargarisnya tidak sama. Makin ke kiri makin rapat, jadi hasil paling teliti "
        "ada di sekitar tengah.\n\n"
        "Kalikan angkanya dengan posisi sakelar. Jarum di 22 pada ×100 berarti 2,2 kΩ.",
        "baca", 4, "OHM"),
    Pelajaran(
        "ukur_ohm", "Kalibrasi dan mengukur resistor",
        "Setiap kali memilih batas Ω:\n"
        "1. Satukan kedua ujung probe.\n"
        "2. Putar 0Ω ADJ sampai jarum tepat di 0 Ω.\n"
        "3. Baru ukur resistornya.\n\n"
        "Jangan pernah mengukur Ω pada rangkaian yang masih bertegangan. Pilih pengali yang "
        "membuat jarum berada di sekitar tengah.",
        "praktik", 3, "OHM"),
    Pelajaran(
        "alat", "Memeriksa alat sebelum dipakai",
        "Hasil yang aneh kadang berasal dari alatnya, bukan dari benda yang diukur.\n\n"
        "• Jarum tidak di nol saat OFF: putar sekrup pengatur nol.\n"
        "• Jarum tidak sampai 0 Ω walaupun 0Ω ADJ sudah penuh: baterai dalam alat lemah.\n"
        "• Jarum diam saat ujung probe disatukan di Ω: kabel probe atau sekring putus.",
        "cek", 3),
    Pelajaran(
        "ukur_acv", "Tegangan AC dan keselamatan",
        "ACV mengukur tegangan bolak-balik. Probenya boleh terbalik.\n\n"
        "• ACV 10 punya baris sendiri: garis merah muda AC10V.\n"
        "• ACV 750 dibaca di baris 0–10, lalu dikali 100.\n\n"
        "Di dunia nyata, tegangan AC di atas 33 V sudah berbahaya. Pegang probe di belakang "
        "pelindung jari, jangan mengukur dengan tangan basah, dan jangan bekerja sendirian.",
        "praktik", 3, "ACV"),
    Pelajaran(
        "ukur_dca", "Mengukur arus DC",
        "Arus diukur secara seri: rangkaian diputus, lalu alat disisipkan di celahnya.\n\n"
        "Jangan pernah menempelkan probe langsung ke baterai saat sakelar di DCA. Hambatan "
        "alat sangat kecil, jadi arusnya besar dan sekring putus.\n\n"
        "DCA 25m dibaca di baris 0–250, lalu dikali 0,1.",
        "praktik", 3, "DCA"),
    Pelajaran(
        "komponen", "Menguji komponen",
        "Di posisi Ω, probe hitam justru terhubung ke plus baterai di dalam alat.\n\n"
        "• Dioda baik: bergerak hanya saat hitam di anoda.\n"
        "• Kabel baik: hampir 0 Ω.\n"
        "• Kapasitor baik: jarum berayun lalu kembali.\n"
        "• Transistor NPN baik: hitam di B, bergerak ke E dan ke C.",
        "komponen", 4),
    Pelajaran(
        "skala_lain", "Skala lain di papan",
        "• ±DCV: nol di tengah, jadi tegangan minus langsung terbaca.\n"
        "• C(µF): kapasitas, dibaca dari ayunan terjauh jarum.\n"
        "• LI dan LV: arus dan tegangan komponen saat diukur di Ω.\n"
        "• dB: level sinyal di posisi ACV. Di atas ACV 10 hasilnya ditambah.\n"
        "• hFE: penguatan transistor, memakai probe tambahan HFE-6T.",
        "baca", 5, "LAIN"),
    Pelajaran(
        "rangkaian", "Mencari kerusakan",
        "Taruh probe hitam di ujung minus, lalu geser probe merah dari sumber ke arah beban.\n\n"
        "Kerusakannya ada di antara titik terakhir yang masih bertegangan dan titik pertama "
        "yang sudah tidak bertegangan.\n\n"
        "Cara ini berlaku untuk lampu, adaptor, sampai instalasi rumah.",
        "rangkaian", 3),
    Pelajaran(
        "beban", "Pengaruh alat pada hasil",
        "Alat ikut menjadi bagian dari rangkaian yang diukur. Hambatan dalamnya 20 kΩ untuk "
        "setiap volt batas ukur: di DCV 10 berarti 200 kΩ, di DCV 50 berarti 1 MΩ.\n\n"
        "Jika hambatan rangkaian jauh lebih kecil dari itu, pengaruhnya tidak terasa. Jika "
        "mendekati atau lebih besar, tegangan yang terbaca lebih rendah dari yang "
        "sebenarnya.\n\n"
        "Cara mengeceknya: ukur lagi di batas yang lebih besar. Jika hasilnya naik, alat Anda "
        "memengaruhi rangkaian.",
        "beban", 4),
    Pelajaran(
        "ujian", "Ujian akhir",
        "Sepuluh soal campuran tanpa petunjuk, waktunya 8 menit. Anda lulus dengan nilai 80 "
        "atau lebih.\n\n"
        "Kaca pembesar tetap boleh dipakai: tahan klik di papan skala.",
        "ujian", 1),
]


@dataclass(frozen=True)
class Teori:
    tanya: str
    pilihan: tuple  # yang pertama selalu jawaban benar, nanti diacak
    alasan: str


TEORI = [
    Teori("Tegangan yang akan diukur tidak diketahui besarnya. Mulai dari mana?",
          ("Batas ukur terbesar, lalu diturunkan", "Batas ukur terkecil, lalu dinaikkan",
           "Posisi Ω dulu"),
          "Mulai dari yang terbesar supaya jarum tidak mentok."),
    Teori("Apa yang dilakukan sebelum mengukur resistor?",
          ("Menyatukan ujung probe dan mengatur 0Ω ADJ", "Memutar sekrup di bawah kaca",
           "Menukar probe merah dan hitam"),
          "Kalibrasi 0 Ω diulang setiap kali batas Ω diganti."),
    Teori("Mengapa Ω tidak boleh diukur pada rangkaian yang bertegangan?",
          ("Alat bisa rusak dan sekring putus", "Jarum menjadi terlalu lambat",
           "Hasilnya hanya kurang teliti sedikit"),
          "Tegangan dari luar mendorong arus besar melewati alat."),
    Teori("Bagaimana memasang alat untuk mengukur arus?",
          ("Seri, disisipkan di rangkaian yang diputus", "Paralel dengan beban",
           "Langsung ke kedua kutub baterai"),
          "Buku manual: hubungkan alat secara seri dengan beban."),
    Teori("Di posisi Ω, probe mana yang terhubung ke plus baterai dalam alat?",
          ("Hitam", "Merah", "Bergantian"),
          "Polaritasnya terbalik saat mengukur Ω. Ini penting untuk menguji dioda."),
    Teori("Saat mengukur DCV, jarum bergerak ke kiri melewati nol. Artinya?",
          ("Probe merah dan hitam terbalik", "Baterai dalam alat habis",
           "Batas ukurnya terlalu besar"),
          "Tukar kedua probe, atau pakai posisi ±DCV."),
    Teori("ACV 10 dibaca di baris mana?",
          ("Garis merah muda AC10V", "Garis hitam V·A", "Skala dB saja"),
          "Garis AC10V hanya dipakai untuk batas ACV 10."),
    Teori("Di ACV 750, jarum menunjuk 2,2 pada baris 0–10. Tegangannya?",
          ("220 V", "22 V", "165 V"),
          "ACV 750 dibaca di baris 0–10 lalu dikali 100."),
    Teori("Jarum tidak bisa sampai 0 Ω walaupun 0Ω ADJ sudah diputar penuh. Penyebabnya?",
          ("Baterai di dalam alat lemah", "Resistornya rusak", "Sakelar di posisi OFF"),
          "Ganti dua baterai R6 (AA) di dalam alat."),
    Teori("Apa yang dilakukan sebelum memindahkan sakelar ke fungsi lain?",
          ("Melepaskan probe dari rangkaian", "Menekan probe lebih kuat",
           "Memutar 0Ω ADJ ke nol"),
          "Buku manual meminta probe dilepas dulu setiap mengganti fungsi atau batas."),
    Teori("Sekring alat putus. Penggantinya?",
          ("Sekring 0,5 A / 250 V yang sama", "Kawat tembaga", "Sekring 5 A supaya awet"),
          "Sekring yang lebih besar tidak lagi melindungi alat dan Anda."),
    Teori("Kapasitor diuji di Ω: jarum ke 0 Ω dan tidak kembali. Artinya?",
          ("Kapasitor korslet", "Kapasitor baik", "Kapasitor putus"),
          "Kapasitor yang baik membuat jarum berayun lalu kembali."),
    Teori("Hasil pengukuran Ω paling teliti saat jarum berada di...",
          ("Sekitar tengah skala", "Ujung kiri", "Ujung kanan"),
          "Di ujung kiri garisnya sangat rapat, jadi pilih pengali yang pas."),
    Teori("Mengapa jari harus di belakang pelindung probe?",
          ("Supaya tidak menyentuh bagian bertegangan", "Supaya jarum lebih stabil",
           "Supaya probe tidak kotor"),
          "Ujung logam probe bertegangan sama dengan yang diukur."),
]


DIGITAL = [
    Teori("Anda ingin melihat tegangan yang naik-turun perlahan. Mana yang lebih enak dilihat?",
          ("Analog, karena gerak jarumnya terlihat", "Digital, karena angkanya banyak",
           "Keduanya sama saja"),
          "Angka digital berganti-ganti terus, sedangkan jarum menunjukkan arah geraknya."),
    Teori("Anda butuh membedakan 12,34 V dan 12,41 V. Pakai yang mana?",
          ("Digital", "Analog", "Keduanya sama saja"),
          "Selisih itu jauh lebih kecil dari satu garis di DCV 50."),
    Teori("Rangkaian berhambatan 1 MΩ. Mana yang hasilnya lebih mendekati sebenarnya?",
          ("Digital, karena hambatan dalamnya sekitar 10 MΩ", "Analog di DCV 10",
           "Keduanya sama saja"),
          "Alat analog 20 kΩ/V hanya 200 kΩ di DCV 10, jadi menarik tegangannya turun."),
    Teori("Probe terpasang terbalik. Apa yang terjadi pada alat digital?",
          ("Muncul tanda minus", "Jarumnya mentok ke kiri", "Sekringnya putus"),
          "Pada alat analog, jarum mentok ke kiri kecuali Anda memakai ±DCV."),
    Teori("Baterai di dalam alat habis. Alat mana yang masih bisa mengukur tegangan?",
          ("Analog", "Digital", "Tidak ada"),
          "Pada alat analog, jarum digerakkan oleh tegangan yang diukur. Baterainya hanya untuk Ω."),
    Teori("Di posisi Ω, probe mana yang positif?",
          ("Analog: hitam, digital: merah", "Keduanya merah", "Keduanya hitam"),
          "Karena itu, arah saat menguji dioda berlawanan di kedua alat."),
]
