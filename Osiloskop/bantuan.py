"""Penjelasan singkat setiap bagian panel. Dipakai tombol Help dan latihan mengenal panel."""

BAGIAN = {
    "POWER": ("tombol POWER", "Menyalakan dan mematikan alat. Tertekan berarti menyala. Setelan "
                              "terakhir tetap tersimpan."),
    "layar": ("layar", "Menampilkan gelombang, menu di kanan, dan status di bawah."),
    "F": ("tombol fungsi F1–F5", "Memilih isi menu yang tampil di sebelah kirinya."),
    "var": ("kenop VARIABLE", "Mengubah nilai yang sedang dipilih di menu, misalnya letak "
                              "cursor."),
    "Acquire": ("tombol Acquire", "Cara mengambil data: Normal, Average untuk mengurangi derau, "
                                  "atau Peak-Detect untuk gangguan sempit."),
    "Display": ("tombol Display", "Tampilan garis atau titik, jejak yang menumpuk, dan kisi."),
    "Utility": ("tombol Utility", "Pengaturan umum, termasuk sinyal uji ProbeComp."),
    "Help": ("tombol Help", "Menampilkan penjelasan tombol yang terakhir ditekan."),
    "Autoset": ("tombol Autoset", "Mencari sinyal dan mengatur skala serta trigger sendiri. "
                                  "Butuh sedikitnya 30 mV dan 30 Hz."),
    "Cursor": ("tombol Cursor", "Dua garis bantu untuk mengukur selisih waktu atau tegangan."),
    "Measure": ("tombol Measure", "Lima hasil ukur otomatis, misalnya Vpp dan frekuensi."),
    "Save/Recall": ("tombol Save/Recall", "Default Setup, dan menyimpan gelombang acuan."),
    "Hardcopy": ("tombol Hardcopy", "Menyimpan gambar layar ke kartu SD."),
    "Run/Stop": ("tombol Run/Stop", "Membekukan atau menjalankan lagi gambar."),
    "pos1": ("kenop posisi tegak CH1", "Menggeser gelombang CH1 ke atas atau ke bawah."),
    "pos2": ("kenop posisi tegak CH2", "Menggeser gelombang CH2 ke atas atau ke bawah."),
    "posh": ("kenop posisi mendatar", "Menggeser gelombang ke kiri atau ke kanan."),
    "level": ("kenop trigger LEVEL", "Tegangan yang harus dilewati sinyal supaya gambar "
                                     "dimulai di titik yang sama."),
    "CH1": ("tombol CH1", "Menyalakan kanal 1 dan membuka menunya: kopling, balik, dan probe."),
    "CH2": ("tombol CH2", "Menyalakan kanal 2 dan membuka menunya: kopling, balik, dan probe."),
    "MATH": ("tombol MATH", "CH1+CH2, CH1−CH2, atau FFT untuk melihat isi frekuensi."),
    "H MENU": ("tombol MENU mendatar", "Main, memperbesar sebagian gelombang, Roll, dan X-Y."),
    "T MENU": ("tombol MENU trigger", "Jenis, sumber, arah tepi, dan mode trigger."),
    "SINGLE": ("tombol SINGLE", "Menunggu satu kejadian, menangkapnya, lalu berhenti."),
    "FORCE": ("tombol FORCE", "Membawa level trigger ke tengah sinyal."),
    "volt1": ("kenop VOLTS/DIV CH1", "Tegangan untuk setiap kotak tegak CH1."),
    "volt2": ("kenop VOLTS/DIV CH2", "Tegangan untuk setiap kotak tegak CH2."),
    "waktu": ("kenop TIME/DIV", "Waktu untuk setiap kotak mendatar."),
    "masuk1": ("masukan CH1", "Tempat probe kanal 1. Batasnya 300 V puncak."),
    "masuk2": ("masukan CH2", "Tempat probe kanal 2. Batasnya 300 V puncak."),
    "ext": ("masukan EXT TRIG", "Trigger dari sinyal luar yang tidak ikut digambar."),
    "tanah": ("terminal ground", "Terhubung ke tanah, sama dengan jepit hitam probe."),
    "uji": ("terminal sinyal uji", "Gelombang kotak 2 Vpp untuk memeriksa probe."),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "VERTICAL": "volt1", "HORIZONTAL": "waktu", "TRIGGER": "level", "F1–F5": "F",
    "sinyal uji": "uji", "menu Probe": "CH1", "VOLTS/DIV": "volt1", "TIME/DIV": "waktu",
    "LEVEL": "level", "trigger": "level", "Single": "SINGLE", "Autoset": "Autoset",
    "kopling DC": "CH1", "Cursor": "Cursor", "Measure": "Measure", "Average": "Acquire",
    "Peak-Detect": "Acquire", "X-Y": "H MENU", "FFT": "MATH", "CH1−CH2": "MATH", "EXT TRIG": "ext",
    "terminal ground": "tanah",
}
