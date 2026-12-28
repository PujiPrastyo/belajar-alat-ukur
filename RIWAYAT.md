# Riwayat perubahan

## 1.2.0 (29 Desember 2026)

Bahasa Inggris, Beranda baru, dan pelajaran yang menunjuk langsung ke alatnya.

Yang baru:

- Pilihan bahasa Inggris di Setelan, untuk semua pelajaran, soal, kasus, dan PDF. Kemajuan belajar tetap
  sama saat bahasanya diganti.
- Nama tombol dan kenop di pelajaran bisa diklik untuk melihat letaknya di alat.
- Sakelar "Buka semua pelajaran" di Setelan, untuk belajar tanpa berurutan.
- Tiga ukuran tulisan panel: biasa, besar, dan terbesar.
- Enam kasus kerusakan untuk catu daya GPP-4323.
- Tujuh belas lembar kerja untuk kedua multimeter, osiloskop, pembangkit fungsi, dan catu daya asli.
- Logic analyzer membaca 1-Wire dan PWM, dengan satu pelajaran dan dua tugas baru.
- Empat ukuran osiloskop yang ada di manualnya: ROVShoot, FOVShoot, RPREShoot, dan FPREShoot.
- Semua alat bisa dipakai dengan papan ketik: Tab memilih alatnya, panah berpindah, Enter menekan, serta
  + dan − memutar.
- Beranda menunjukkan berapa soal ulangan yang menunggu di setiap alat.
- Halaman Kenali menunjukkan letak bagian yang belum Anda tahu, dan menghitung yang sudah benar.

Yang berubah:

- Beranda dirancang ulang. Satu alat tampil besar di bawah busur skala, dan jarumnya menunjuk pelajaran
  berikutnya. Alat lain berjajar di bawahnya, dan garis skalanya bisa diklik untuk membuka pelajaran.
- Sanwa CD800a dan DER EE DE-5000 digambar ulang mengikuti foto alat aslinya.
- Halaman setiap alat dikelompokkan dengan cara yang sama: Belajar, Latihan, Rangkaian, Alat, dan Alat
  asli.

Yang diperbaiki:

- Tulisan pada rangkaian multimeter yang sulit dibaca di tema gelap.
- Jendelanya muat di layar 1366×768 dengan skala Windows 125%.
- Pencarian sekarang juga menemukan kasus multimeter dan osiloskop, serta semua lembar kerja.
- Kalimat yang janggal, misalnya "0 benar dari 0" sebelum ada yang dikerjakan.

Yang sudah diketahui:

- Terjemahan Inggrisnya belum dibaca penutur asli.
- Pembaca 1-Wire dan berkas .sr belum dicoba dengan rekaman dari alat sungguhan.
- Papan rakit di Meja lab dan kabel logic analyzer masih butuh mouse.
- Installernya belum bertanda tangan digital, jadi Windows bisa menampilkan peringatan.

## 1.1.0 (29 Desember 2026)

Tiga alat baru, latihan mencari kerusakan, dan pencarian materi.

Yang baru:

- Multimeter digital, meniru Sanwa CD800a: 13 pelajaran. Di Meja lab bisa menggantikan YX360TRF.
- LCR meter, meniru DER EE DE-5000: 12 pelajaran, dari memilih frekuensi uji sampai menemukan
  elektrolit yang kering dan lilitan yang korslet.
- Logic analyzer 8 kanal dengan PulseView: 11 pelajaran, dari laju cuplik dan pemicu sampai membaca
  UART, I²C, dan SPI. Rekaman PulseView (.sr) bisa dibuka dan disimpan.
- Halaman Kasus di Meja lab, LCR meter, dan logic analyzer: cari sendiri komponen atau jalur yang
  rusak pada 18 rangkaian dan barang.
- Pencarian materi di semua alat, dengan tombol di Beranda atau Ctrl+K.
- DE-5000 dan logic analyzer memakai rangkaian yang sama dengan papan rakit di Meja lab.
- Delapan lembar kerja baru untuk DE-5000 dan logic analyzer asli, dan ringkasan PDF untuk mencari
  kerusakan.
- Kemajuan dari folder atau cadangan lama bisa disalin saat aplikasinya pertama kali dibuka.

Yang diperbaiki:

- Isi panel tidak lagi terpotong di kanan setelah tema diganti, misalnya di halaman Kasus osiloskop.

Yang sudah diketahui:

- Pembaca berkas .sr dibuat menurut keterangan sigrok, dan belum dicoba dengan rekaman dari alat
  sungguhan.
- Installernya belum bertanda tangan digital, jadi Windows bisa menampilkan peringatan.

## 1.0.0 (27 Desember 2026)

Versi pertama yang memakai installer.

- Lima bagian dalam satu jendela: multimeter YX360TRF, osiloskop GDS-1022, pembangkit fungsi
  SFG-2110, catu daya GPP-4323, dan meja lab.
- Meja lab: papan rakit dengan simulasi rangkaian, sembilan proyek terpandu, kurva tanggapan
  frekuensi, dan YX360TRF dengan semua batas ukurnya.
- Delapan lembar kerja untuk alat sungguhan, bisa dicetak, dan hasilnya dibandingkan dengan
  simulasi.
- Beranda dengan ajakan belajar, gambar alat, dan kegiatan tujuh hari terakhir.
- Setelan: hasil belajar, atur ulang, cadangan, tema terang dan gelap, animasi, dan suara.
- Installer berbahasa Indonesia tanpa hak administrator.

Yang sudah diketahui:

- Salinan kemajuan hanya ditawarkan jika installernya dijalankan dari folder yang berisi kemajuan
  itu.
- Installernya belum bertanda tangan digital, jadi Windows bisa menampilkan peringatan.
