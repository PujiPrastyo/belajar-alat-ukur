# Rencana versi 1.1.0

Disetujui 27 Desember 2026, dan dirilis 29 Desember 2026.

Versi ini membawa kemajuan lama ke aplikasi yang baru dipasang, dan melatih mencari kerusakan dengan
keempat alat sekaligus.

| Urutan | Pekerjaan | Besarnya | Keadaan |
|---|---|---|---|
| 1 | Menyalin kemajuan saat pertama dibuka | kecil | selesai |
| 2 | Mencari kerusakan di Meja lab | besar | selesai |
| 3 | Merapikan alat kerja: tes dan gambar README | kecil | selesai |
| 4 | Kasus terbuka lebih cepat | kecil | selesai |
| 5 | Petunjuk bertahap di halaman Kasus | kecil | selesai |
| 6 | Beranda mengenalkan halaman Kasus | kecil | selesai |
| 7 | Ringkasan PDF untuk Meja lab | sedang | selesai |

## 1. Menyalin kemajuan saat pertama dibuka

**Masalahnya.** Installer 1.0.0 hanya menawarkan salinan jika dijalankan dari folder yang berisi
kemajuan itu. Jika diunduh dari GitHub ke folder Downloads, tawarannya tidak pernah muncul.

**Yang terjadi sekarang.** Jika kemajuan semua alat masih kosong, Beranda menampilkan "Punya
kemajuan dari sebelumnya?" di tempat kartu kegiatan pekan, dengan tiga pilihan:

- **Pilih folder lama**: folder tempat `BelajarAlatUkur.exe` yang dulu dipakai.
- **Pilih cadangan**: berkas `.zip` dari tombol Simpan di Setelan.
- **Mulai baru**: ajakannya tidak muncul lagi.

Isinya diperiksa dulu seperti pada Pulihkan. Berkas lamanya hanya dibaca, tidak dipindahkan. Jika
folder yang dipilih pernah diatur ulang, pesannya menunjuk ke cadangan di folder itu.

**Selesai jika**

- ajakan muncul pada pemasangan baru, dan tidak muncul lagi setelah salah satu pilihan dipakai;
- ajakan tidak muncul setelah pengguna sendiri memilih "Atur ulang semua";
- folder yang salah atau berkas yang rusak ditolak dengan penjelasan, tanpa mengubah apa pun.

**Kode yang disentuh:** `cadangan.py`, `beranda.py`, dan `jendela.py` di `AlatUkur`.

## 2. Mencari kerusakan di Meja lab

**Yang terjadi sekarang.** Halaman **Kasus** di Meja lab:

1. Aplikasi menampilkan rangkaian yang sudah dirakit dan keluhannya, misalnya "suaranya hilang".
2. Satu komponennya rusak, tetapi gambarnya tetap terlihat biasa.
3. Pengguna mengukur dengan osiloskop dan multimeter, lalu memilih komponen dan kerusakannya, di
   papan atau di daftar. Tombol **Nilai sehat** menampilkan tegangan yang seharusnya.
4. Setelah dijawab, aplikasi menjelaskan buktinya dan mengganti komponennya.

| Rangkaian | Kerusakan yang ditanyakan |
|---|---|
| Adaptor radio | 5 |
| Penguat suara | 12 |
| Penguat op-amp | 5 |
| Lampu kedip IC 555 | 10 |
| Peredup LED | 10 |
| Catu 5 V | 6 |
| **Jumlah** | **48** |

Kerusakan yang gejalanya terlalu samar tidak ditanyakan. Pada tiga pasangan, tegangannya sama
persis. Pengguna perlu mematikan catu daya, lalu mengukur hambatannya.

**Dibuktikan oleh tes** (`Lab/uji_kasus.py`)

- Setiap kerusakan mengubah sesuatu yang bisa diukur, dan tidak ada dua yang hasil ukurnya sama.
  Pasangan yang mirip dibedakan dengan batas Ω pada YX360TRF.
- Keluhannya sesuai dengan yang terjadi di keluaran rangkaiannya.
- Hasilnya tercatat sebagai soal, tanpa mengubah hitungan "dari 9 proyek".

**Kode yang disentuh:** `rusak` dan `komponen` di `Osiloskop/rangkaian.py` memisahkan yang digambar
dari yang dihitung. Kasusnya di `Lab/kasus_lab.py`, halamannya di `Lab/kasus_halaman.py`.

## 3. Merapikan alat kerja

- **Tes yang kadang gagal.** `uji_semua.py` sekarang menampilkan keterangan kegagalan pertama. Tiga
  penyebabnya sama: tesnya menunggu dengan waktu tetap, yang kurang saat komputer sibuk. Ketiganya
  kini menunggu sampai keadaannya tercapai.
- **Gambar README.** `python dokumen/ambil_gambar.py` membuat ulang semua gambarnya dalam setengah
  menit, dengan kemajuan contoh. Gambar halaman Kasus sudah termasuk, dan dipasang di README saat
  1.1.0 dirilis.

## 4–7. Penyempurnaan di sekitar halaman Kasus

Ditambahkan 28 Desember 2026, setelah versi cobanya dibuat.

- **4. Kasus terbuka lebih cepat.** Rangkaian sehatnya kini dihitung sekali saja, lalu dipakai ulang.
- **5. Petunjuk bertahap.** Tombol **Petunjuk** menunjukkan titik yang perlu diukur, lalu hasil dan
  komponen yang memengaruhinya, sampai tinggal dua kemungkinan. Semuanya disusun dari rangkaiannya.
- **6. Beranda mengenalkan Kasus.** Kartu Meja lab punya tombol **Kasus**, dan kasus disarankan
  setelah semua pelajaran dan proyek selesai.
- **7. Ringkasan PDF.** Satu halaman: urutan mencari kerusakan, arti hasil ukur, dan tegangan sehat
  keenam rangkaian.

## 8–10. Alat ukur baru

Diminta 28 Desember 2026: multimeter digital, LCR meter, dan logic analyzer.

| Urutan | Alat | Tipe | Keadaan |
|---|---|---|---|
| 8 | Multimeter digital | Sanwa CD800a | selesai |
| 9 | LCR meter | DER EE DE-5000 | selesai |
| 10 | Logic analyzer | 8 kanal 24 MHz (fx2lafw) dengan PulseView | selesai |

CD800a punya 13 pelajaran, latihan harian, ujian, kasus, misi, dan ringkasan PDF. Alatnya juga bisa
menggantikan YX360TRF di Meja lab, lewat menu batas ukurnya.

DE-5000 punya 12 pelajaran, 18 tugas dengan 17 komponen, pengukuran acak, latihan harian, ujian, 6
misi, dan ringkasan PDF. Komponennya dijepit dengan kabel TL-21, yang bisa diseret.

Logic analyzer punya 11 pelajaran, 18 tugas dengan 11 papan uji, rekaman acak, latihan harian, ujian,
5 misi, dan ringkasan PDF. PulseView-nya bisa merekam, memicu, mengukur dengan kursor, dan membaca
UART, I²C, dan SPI.

Beranda sekarang memuat delapan alat dalam dua baris.

Data CD800a dari buku petunjuknya:

- Layar 4000 hitungan, sekitar 3 kali per detik. AC dibaca rata-rata, teliti pada 40–400 Hz.
- Sakelar: OFF, V, Ω/dioda/bunyi/kapasitor, Hz %, mA. Tombol: SELECT, RANGE, ΔREL, HOLD, Hz/%.
- Kabel probenya menyatu dengan alat, jadi tidak ada lubang ampere.

| Fungsi | Batas | Ketelitian | Catatan |
|---|---|---|---|
| DCV | 400 mV | 0,7% + 3 | ≥100 MΩ |
| DCV | 4, 40, 400, 600 V | 1,1% + 3 | 11 MΩ di 4 V, lainnya 10 MΩ |
| ACV | 4 V | 1,6% + 9 | 3–9 angka tetap tampil tanpa masukan |
| ACV | 40, 400, 600 V | 1,6% + 5 | |
| Ω | 400 Ω | 1,5% + 5 | tegangan terbuka 0,4 V |
| Ω | 4k, 40k, 400k | 1,2% + 5 | |
| Ω | 4M; 40M | 2% + 3; 4% + 3 | |
| Kapasitor | 50n, 500n, 5µ, 50µ, 100µ | 5% + 10 | otomatis saja, setelah ΔREL |
| Hz | 5 sampai 100 kHz | 0,5% + 3 | minimal 4 Vrms, otomatis saja |
| Duty | 20–80% | 0,5% + 5 | |
| DCmA; ACmA | 40, 400 mA | 2,2% + 5; 2,8% + 5 | sekitar 1 Ω, sekring 0,5 A |
| Bunyi | di bawah 10–120 Ω | | tegangan terbuka 0,4 V |
| Dioda | tegangan maju | | tegangan terbuka 1,5 V, jadi LED tampil OL |

Data DE-5000 dari buku petunjuk dan lembar datanya:

- Layar ganda 20.000 dan 2.000 hitungan, sinyal uji 0,5 Vrms, sekitar 1,2 bacaan per detik.
- Frekuensi: 1 kHz saat dinyalakan, lalu FREQ berganti ke 10 k, 100 k, 100, dan 120 Hz.
- LCR AUTO: LCR otomatis, L, C, R, lalu DCR. Otomatisnya memilih R jika |Q| di bawah 0,2, L jika Q
  positif, dan C jika Q negatif.
- D/Q/ESR/θ dan SER/PAL hanya berlaku di mode yang dipilih sendiri. SORTING dan REL% juga.
- CAL ditahan dua detik: OPEn, hitung mundur, PASS, Srt, hitung mundur, PASS.
- Mati sendiri setelah 5 menit. Kapasitor harus dikosongkan sebelum diukur.

Data logic analyzer: masukan −0,5 sampai 5,25 V, tinggi mulai 2,0 V, rendah sampai 0,8 V, paling
cepat 24 MHz, tanpa memori (dialirkan lewat USB), dan pemicunya di program. PulseView menyarankan
laju cuplik 4–5 kali lipat perubahan tercepatnya. Nama pilihan dan tulisan pembacanya mengikuti
decoder sigrok.

Yang disederhanakan: hitung mundur CAL dipercepat, SETUP pada SORTING tidak menggeser titik desimal,
DE-5000 tidak mati sendiri, dan PulseView tidak menyimpan atau membuka berkas.

## 11–15. Memperdalam dua alat baru

Diminta 28 Desember 2026.

| Urutan | Pekerjaan | Keadaan |
|---|---|---|
| 11 | Pencarian materi, dari Beranda atau dengan Ctrl+K | selesai |
| 12 | Halaman Kasus untuk DE-5000 dan logic analyzer | selesai |
| 13 | Membuka dan menyimpan rekaman PulseView (.sr) | selesai |
| 14 | Lembar kerja untuk DE-5000 dan logic analyzer asli | selesai |
| 15 | DE-5000 dan logic analyzer di Meja lab | selesai |

- **Pencarian** memuat pelajaran, tugas, bagian panel, kasus, proyek, dan lembar kerja. Sebutan lain
  seperti "kondensator" dan salah ketik ikut dimengerti.
- **Kasus** DE-5000 berisi 6 barang dengan 25 kerusakan, logic analyzer 6 barang dengan 22 kerusakan.
- **Berkas .sr** dibaca menurut keterangan sigrok dan kode libsigrok. Belum dicoba dengan rekaman
  dari alat sungguhan.
- **Lembar kerja**: 4 untuk DE-5000, dan 4 untuk logic analyzer dengan program Arduino-nya.
- **Meja lab**: DE-5000 mengukur komponen yang dilepas dari papan, dan hanya mau jika catunya mati.
  Logic analyzer merekam titik papan, dan menolak yang di luar −0,5 sampai 5,25 V.

## Belum masuk versi ini

- **Pemberitahuan versi baru.** Repositorinya privat, jadi aplikasi tidak bisa membaca halaman
  rilisnya. Baru berguna jika aplikasinya dibagikan.
- **Tanda tangan digital.** Perlu biaya, dan hanya sepadan jika dibagikan ke banyak orang.

## Yang dibutuhkan dari pengguna

- [ ] Catatan selama memakai 1.0.0: yang membingungkan, salah, atau terasa lambat.
- [ ] Hasil ukur dengan alat asli lewat tab Lembar. Batas wajarnya baru berdasarkan hitungan.
- [ ] Izin memasang PyInstaller dan Inno Setup di komputer ini. Tanpa keduanya, installer 1.1.0
      tidak bisa dibuat.
- [ ] Keputusan: hanya untuk sendiri, atau akan dibagikan?

Catatan rilisnya ada di [RIWAYAT.md](RIWAYAT.md).

## Langkah merilis

- [x] Pekerjaan 1 sampai 15 selesai diuji.
- [x] `VERSI` menjadi `1.1.0`, dan catatan rilisnya dipindahkan ke `RIWAYAT.md`.
- [x] README diperbarui: halaman Kasus, tiga alat baru, dan semua gambarnya diambil ulang.
- [x] `python uji_semua.py` lulus semua.
- [x] Installernya dibuat, lalu dicoba dua kali: pada pemasangan baru, dan di atas 1.0.0 dengan
      kemajuan yang harus tetap utuh.
- [x] Tag `v1.1.0` dan rilis di GitHub.
