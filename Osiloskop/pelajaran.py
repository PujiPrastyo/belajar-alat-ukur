"""Isi jalur belajar osiloskop."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Pelajaran:
    kunci: str           # disimpan di osiloskop.json, jangan diubah
    judul: str
    materi: str
    halaman: str         # "kenali", "baca", atau "praktik"
    pilihan: tuple = ()  # jenis soal, atau daftar kunci tugas
    target: int = 4      # jawaban benar; untuk praktik: semua tugas di pilihan


DAFTAR = [
    Pelajaran("panel", "Mengenal panel",
              "Osiloskop menggambar tegangan terhadap waktu.\n\n"
              "• VERTICAL: tinggi dan letak gelombang tiap kanal.\n"
              "• HORIZONTAL: waktu per kotak.\n"
              "• TRIGGER: membuat gambarnya diam.\n"
              "• F1–F5: memilih isi menu di layar.\n\n"
              "Latihannya: klik bagian yang disebutkan.", "kenali", target=8),
    Pelajaran("uji", "Sinyal uji dan kompensasi probe",
              "Alat ini punya sinyal uji sendiri: gelombang kotak 2 Vpp, 1 kHz.\n\n"
              "Probe ×10 mengecilkan sinyal 10 kali supaya rangkaian tidak terbebani. Karena itu "
              "menu Probe harus x10 juga.\n\n"
              "Kompensasi mencocokkan probe dengan alat. Jika salah, sudut gelombang kotak "
              "melonjak atau membulat, dan semua hasil frekuensi tinggi ikut salah.",
              "praktik", ("sinyal_uji", "kompensasi")),
    Pelajaran("tegangan", "Membaca tegangan",
              "Tegangan = jumlah kotak tegak × VOLTS/DIV.\n\n"
              "Skalanya tertulis di kiri bawah layar. Satu kotak dibagi 5 garis kecil, jadi satu "
              "garis = 0,2 kotak.\n\n"
              "Vpp diukur dari puncak bawah ke puncak atas.", "baca", ("vpp",), 5),
    Pelajaran("waktu", "Membaca periode dan frekuensi",
              "Periode = jumlah kotak mendatar satu gelombang × TIME/DIV.\n"
              "Frekuensi = 1 ÷ periode.\n\n"
              "Hitung dari satu titik ke titik yang sama berikutnya, misalnya dari puncak ke "
              "puncak.\n\nContoh: 4 kotak × 250 µs = 1 ms, jadi 1 kHz.",
              "baca", ("periode", "frek"), 6),
    Pelajaran("skala", "Mengatur skala sendiri",
              "Autoset cepat, tetapi tidak selalu memberi gambar yang Anda butuhkan.\n\n"
              "Aturan praktis: gelombang setinggi 3 sampai 7 kotak, dan 2 sampai 5 gelombang di "
              "layar. Makin besar gambarnya, makin teliti hasilnya.",
              "praktik", ("skala", "probe10")),
    Pelajaran("trigger", "Trigger",
              "Trigger memulai gambar setiap kali sinyal melewati LEVEL ke arah tertentu. Tanpa "
              "itu, gelombangnya terlihat berlari.\n\n"
              "• Auto: tetap menggambar walaupun tidak ada trigger.\n"
              "• Normal: hanya menggambar saat ada trigger.\n"
              "• Single: menangkap satu kejadian, lalu berhenti.",
              "praktik", ("stabil", "lereng", "tunggal")),
    Pelajaran("dc", "Tegangan DC dan kopling",
              "Kopling DC menampilkan semuanya. Kopling AC membuang bagian DC, sehingga riak "
              "kecil di atas tegangan besar bisa diperbesar. Kopling GND menunjukkan letak "
              "0 V.\n\nTanda 1▸ di kiri layar adalah 0 V milik CH1.",
              "baca", ("dc",), 4),
    Pelajaran("riak", "Mencari riak adaptor",
              "Riak adalah sisa naik-turun setelah tegangan AC disearahkan. Kapasitor yang mulai "
              "kering membuat riaknya membesar.\n\n"
              "Multimeter hanya menunjukkan 12 V. Osiloskop menunjukkan riaknya.",
              "praktik", ("riak",)),
    Pelajaran("ukur", "Cursor, Measure, dan duty cycle",
              "Cursor: Anda menentukan sendiri dua titiknya.\n"
              "Measure: alat menghitung sendiri dari yang terlihat di layar. Jika gelombangnya "
              "tidak utuh, hasilnya '?'.\n\n"
              "Duty cycle = lama bagian atas ÷ satu periode.",
              "praktik", ("cursor", "measure", "serial")),
    Pelajaran("ambil", "Average dan Peak-Detect",
              "• Average merata-ratakan beberapa tangkapan. Derau acak hilang, sinyalnya tetap. "
              "Butuh trigger yang diam.\n"
              "• Peak-Detect mencatat nilai terkecil dan terbesar di antara titik gambar, sehingga "
              "paku yang sempit tidak terlewat.",
              "praktik", ("derau", "glitch")),
    Pelajaran("fase", "Dua kanal dan beda fase",
              "Dua gelombang berfrekuensi sama bisa saling terlambat.\n\n"
              "Beda fase = geseran ÷ satu periode × 360°.\n\n"
              "Tegangan CH1 dan CH2 selalu diukur terhadap ground yang sama. Kedua jepit hitam "
              "terhubung di dalam alat, jadi jangan menjepitkannya ke dua titik yang berbeda.",
              "baca", ("fase",), 4),
    Pelajaran("lanjut", "Dua kanal, X-Y, dan FFT",
              "X-Y menggambar CH2 terhadap CH1. Garis lurus berarti sefase, lingkaran berarti "
              "90°.\n\nFFT menguraikan sinyal menjadi frekuensi penyusunnya. Mendatar menjadi "
              "frekuensi, tegak menjadi dB.",
              "praktik", ("dua_kanal", "xy", "fft")),
    Pelajaran("klip", "Klip ground",
              "Klip hitam probe terhubung ke tanah lewat kabel listrik osiloskop. Klip CH1 dan CH2 "
              "juga saling terhubung di dalam alat.\n\n"
              "• Rangkaian baterai: satu klip boleh di titik mana pun.\n"
              "• Rangkaian yang sudah terhubung ke tanah: klip hanya boleh di ground-nya.\n"
              "• Rangkaian PLN: jangan pernah.\n\n"
              "Untuk mengukur di antara dua titik, pakai CH1−CH2.",
              "praktik", ("klip_baterai", "klip_selisih")),
    Pelajaran("jebakan", "Kapan layar tidak bisa dipercaya",
              "• Gelombang palsu: TIME/DIV terlalu lambat untuk sinyal yang cepat.\n"
              "• Beban probe: di ×1, probe bisa mengubah rangkaian yang diukur.\n"
              "• Batas 25 MHz: sinyal yang lebih cepat terlihat mengecil.\n"
              "• Trigger dari sinyal berderau: pakai EXT TRIG.",
              "praktik", ("alias", "beban", "pita", "ext")),
    Pelajaran("akhir", "Ujian akhir",
              "Baca sepuluh layar campuran dengan benar. Kali ini jarak kotaknya tidak selalu "
              "bulat, jadi hitung juga garis kecilnya.\n\n"
              "Tahan klik di layar untuk memperbesarnya.", "baca", ("campur",), 10),
]
