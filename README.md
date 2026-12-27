# Belajar Alat Ukur

Berlatih memakai multimeter, osiloskop, pembangkit fungsi, dan catu daya di komputer, sebelum
memegang alat aslinya. Panelnya digambar mengikuti alat sungguhan, tombol dan kenopnya bekerja, dan
semuanya berbahasa Indonesia.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="dokumen/beranda-gelap.webp">
  <img src="dokumen/beranda-terang.webp" alt="Beranda dengan ajakan belajar, grafik kegiatan tujuh hari, dan kartu untuk lima bagian">
</picture>

**[Unduh installernya](https://github.com/PujiPrastyo/belajar-alat-ukur/releases/latest)** untuk
Windows 10 atau 11, 64-bit. Setelah terpasang, aplikasinya tidak butuh internet.

## Empat alat

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="dokumen/multimeter.webp" alt="Multimeter mengukur tegangan di antara dua resistor">
      <p><b>Multimeter analog</b>, meniru Sanwa YX360TRF<br>
      13 pelajaran, dari membaca skala sampai mencari resistor yang rusak.</p>
    </td>
    <td width="50%" valign="top">
      <img src="dokumen/osiloskop.webp" alt="Osiloskop menampilkan dua sinyal PWM dari papan kipas">
      <p><b>Osiloskop digital</b>, meniru GW Instek GDS-1022<br>
      15 pelajaran, dari menempelkan probe sampai trigger, kopling, dan FFT.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="dokumen/pembangkit.webp" alt="Pembangkit fungsi mengirim sinyal AM ke osiloskop">
      <p><b>Pembangkit fungsi</b>, meniru GW Instek SFG-2110<br>
      14 pelajaran, dari mengisi frekuensi sampai sweep, AM, dan FM.</p>
    </td>
    <td width="50%" valign="top">
      <img src="dokumen/catudaya.webp" alt="Catu daya menyalakan lampu 12 V dengan keempat kanal menyala">
      <p><b>Catu daya</b>, meniru GW Instek GPP-4323<br>
      11 pelajaran, dari batas arus sampai seri, paralel, dan proteksi.</p>
    </td>
  </tr>
</table>

Belum pernah memakai alat ukur? Mulai dari multimeter, lalu osiloskop. Pelajaran pembangkit fungsi
memakai osiloskop untuk melihat keluarannya.

### Cara belajarnya

| Bagian | Isinya |
|---|---|
| Pelajaran | penjelasan singkat, lalu langsung dicoba pada alatnya |
| Harian | lima soal sehari; soal yang pernah salah muncul lagi beberapa hari kemudian |
| Praktik | tugas mengukur atau menyetel, diperiksa dari keadaan alatnya |
| Kasus | 15 kerusakan untuk dicari sendiri dengan multimeter atau osiloskop |
| Misi | latihan yang dikerjakan pada alat sungguhan |
| Ujian | nilai akhir untuk setiap alat |

## Meja lab

Keempat alat tersambung ke satu papan rakit. Rangkaiannya dihitung, bukan sekadar gambar: ubah satu
resistor, maka gelombang, jarum, dan arus catu dayanya ikut berubah.

![Lampu kedip IC 555 di papan rakit, dengan dua gelombangnya di layar osiloskop](dokumen/meja-lab.webp)

Papannya menerima resistor, kapasitor, induktor, potensiometer, dioda, LED, zener, transistor NPN
dan PNP, MOSFET, op-amp, dan IC 555. Rangkaian bisa dirakit bebas, atau mengikuti sembilan proyek
terpandu yang berakhir dengan laporan PDF:

| Proyek | Yang dikerjakan |
|---|---|
| LED aman dari 9 V | menyalakan LED 10 mA tanpa merusaknya |
| Adaptor dan riaknya | mengubah AC menjadi DC, lalu memperkecil riaknya |
| Memeriksa penguat suara | menelusuri penguat dari catu daya sampai keluarannya |
| Mengukur tapis suara | mencari frekuensi batas tapis RC |
| Radio AM sederhana | menerima nada 400 Hz yang dibawa sinyal 20 kHz |
| Penguat op-amp | mengatur penguatan dengan dua resistor, lalu mencari batasnya |
| Lampu kedip IC 555 | menghitung kecepatan kedip dan membuktikannya |
| Peredup LED (PWM) | meredupkan LED tanpa mengubah tegangannya |
| Catu teregulasi | membuat catu 5 V dari satu zener dan satu transistor |

Di halaman **Kurva**, titik ukur direkam satu per satu dari layar osiloskop, lalu dibandingkan
dengan hitungannya:

![Kurva tanggapan frekuensi tapis RC, titik ukurnya berimpit dengan hitungan](dokumen/kurva.webp)

### Lanjut ke alat sungguhan

Delapan lembar kerja bisa dicetak dan dikerjakan dengan alat asli. Ketik hasilnya di aplikasi, dan
aplikasinya membandingkannya dengan simulasi sambil memperhitungkan toleransi komponen.

> [!WARNING]
> Lulus di simulator bukan berarti siap mengukur listrik PLN. Ikuti buku petunjuk alat Anda, dan
> kerjakan tegangan tinggi bersama orang yang berpengalaman.

## Memasang

1. Buka [halaman rilis](https://github.com/PujiPrastyo/belajar-alat-ukur/releases/latest) dan unduh
   `Pasang-BelajarAlatUkur-<versi>.exe`.
2. Jalankan, lalu ikuti langkahnya. Tidak perlu hak administrator.
3. Jika Windows menampilkan "Windows protected your PC", pilih **More info**, lalu **Run anyway**.
   Peringatan itu muncul karena installernya belum bertanda tangan digital.

Kemajuan belajar tersimpan di `%LOCALAPPDATA%\BelajarAlatUkur`, hanya di komputer Anda. Untuk
mencadangkan atau memindahkannya, pakai **Setelan**, lalu **Simpan** dan **Pulihkan**.

## Untuk pengembang

Ditulis dengan Python dan PyQt5. Perhitungan alat dan rangkaiannya tidak memakai pustaka lain.
Diuji dengan Python 3.15 di Windows 10.

### Menjalankan dari kode

```powershell
pip install -r requirements.txt
```

```powershell
python AlatUkur/main.py
```

Osiloskop dan multimeter juga bisa dibuka sendiri lewat `Osiloskop/main.py` dan
`Multimeter/main.py`. Kemajuan belajarnya disimpan di folder tiap alat dan diabaikan oleh Git.

### Menguji

```powershell
python uji_semua.py
```

Menjalankan tes logika dan uji tampilan, beberapa sekaligus, sekitar empat menit. Tidak ada jendela
yang muncul, dan kemajuan belajar tidak disentuh. Tambahkan `logika`, `tampilan`, atau potongan nama
untuk menjalankan sebagian saja.

### Susunan folder

| Folder | Isi |
|---|---|
| `AlatUkur` | jendela gabungan, beranda, setelan, cadangan, dan installer |
| `Multimeter`, `Osiloskop`, `Pembangkit`, `CatuDaya` | simulasi, gambar, dan pelajaran tiap alat |
| `Lab` | meja lab: rangkaian bersama, proyek, dan lembar kerja |
| `UjiTampilan` | tes yang mengoperasikan jendelanya seperti pengguna |
| `dokumen` | gambar untuk halaman ini |

Dua hal yang perlu diketahui sebelum mengubah kode:

- Beberapa nama modul sama di dua folder, misalnya `gambar.py`. `AlatUkur/pemuat.py` memuatnya
  terpisah untuk tiap alat.
- Berkas `bahasa.py`, `pengaturan.py`, `peralihan.py`, `perbesaran.py`, dan `tema.py` harus sama
  persis di `Osiloskop` dan `Multimeter`.

### Membuat versi baru

1. Naikkan `VERSI` di `AlatUkur/versi.py`, lalu tulis perubahannya di [RIWAYAT.md](RIWAYAT.md).
2. Jalankan `python uji_semua.py`.
3. Pasang alat pembuatnya: `pip install -r requirements-buat.txt`, dan
   [Inno Setup 6](https://jrsoftware.org/isinfo.php).
4. Buat berkasnya:
   - `python AlatUkur/buat_installer.py` menghasilkan `Pasang-BelajarAlatUkur-<versi>.exe`.
   - `python AlatUkur/buat_exe.py` menghasilkan `BelajarAlatUkur.exe`, satu berkas tanpa dipasang.

## Catatan

Ini proyek belajar pribadi, dan tidak berhubungan dengan Sanwa maupun GW Instek. Nama alat dipakai
hanya untuk menjelaskan alat yang ditiru. Angka kemajuan pada gambar di atas adalah contoh.
