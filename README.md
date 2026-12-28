<h1 align="center">Belajar Alat Ukur</h1>

<p align="center">
  <b>Bahasa Indonesia</b> · <a href="README.en.md">English</a>
</p>

<p align="center">
  Simulator gratis untuk Windows, untuk belajar memakai alat ukur elektronik.<br>
  Coba dulu satu soalnya di sini:
</p>

<p align="center">
  <img src="dokumen/tebak.webp" alt="Suaranya hilang. Penguat suara di papan rakit dengan empat titik ukur: B2 1,5 V, A4 4,8 V, C4 0,89 V, dan A6 0 V" width="100%">
</p>

Penguat ini seharusnya memperkuat nada 1 kHz dari **GEN** ke **A6**. Anda sudah mengukur empat titik:

| Titik | Terukur | Seharusnya |
|---|---|---|
| B2, basis transistor | 1,5 V, tanpa sinyal | 1,5 V, dengan sinyal 400 mVpp |
| A4, kolektor | 4,8 V, tanpa sinyal | 4,8 V, dengan sinyal 1,7 Vpp |
| C4, emitor | 0,89 V, tanpa sinyal | 0,89 V, dengan sinyal 390 mVpp |
| A6, keluaran | 0 V, tanpa sinyal | 0 V, dengan sinyal 1,7 Vpp |

<details>
<summary><b>Petunjuk 1</b></summary>

Semua tegangan DC-nya sehat. Jadi, apakah transistornya yang rusak?

</details>

<details>
<summary><b>Petunjuk 2</b></summary>

Sinyalnya ada di GEN, tetapi sudah tidak ada di B2. Apa yang ada di antara keduanya?

</details>

<details>
<summary><b>Jawabannya</b></summary>

**Kapasitor 10 µF di masukan putus.** Titik kerja transistornya tetap benar, karena kapasitor memang tidak
dilewati arus DC. Yang hilang hanya sinyalnya.

</details>

## Itu satu dari 39 kasus

Di aplikasinya, Anda sendiri yang menempelkan probenya, memutar kenopnya, dan mencari sebabnya. Rangkaiannya
benar-benar dihitung: ganti satu resistor, maka gelombang, jarum, dan arus catu dayanya ikut berubah.

> "Lampu 12 V ini terang di aki mobil, tetapi redup di catu daya saya."
>
> "Mikrokontrolernya bilang sensor tidak ditemukan."
>
> "Radio saya kadang berdengung, kadang mati."

<p align="center">
  <a href="https://github.com/PujiPrastyo/belajar-alat-ukur/releases/latest"><img src="dokumen/unduh.webp" alt="Unduh untuk Windows" width="300"></a><br>
  <sub>Windows 10 atau 11, 64-bit · 20 MB · tanpa akun dan tanpa internet · <a href="RIWAYAT.md">yang baru</a></sub>
</p>

<p align="center">
  <img src="dokumen/gerak.webp" alt="Kenop multimeter diputar dan jarumnya naik, pembangkit fungsi mengubah gelombang di osiloskop, lalu LED berkedip di papan rakit" width="720">
</p>

## Belum pernah memegang alatnya?

Mulai dari pelajarannya. Ada 90, dan setiap langkahnya langsung dicoba pada alatnya. Setelah itu ada lima soal
harian, 9 proyek di Meja lab, dan 33 lembar kerja untuk diulang dengan alat asli.

<table>
  <tr>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/multimeter.webp"><img src="dokumen/ubin-multimeter.webp" alt="Multimeter analog, meniru Sanwa YX360TRF"></a><br>
      <b>Multimeter analog</b><br>
      <sub>Sanwa YX360TRF<br>13 pelajaran</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/digital.webp"><img src="dokumen/ubin-digital.webp" alt="Multimeter digital, meniru Sanwa CD800a"></a><br>
      <b>Multimeter digital</b><br>
      <sub>Sanwa CD800a<br>13 pelajaran</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/lcr.webp"><img src="dokumen/ubin-lcr.webp" alt="LCR meter, meniru DER EE DE-5000"></a><br>
      <b>LCR meter</b><br>
      <sub>DER EE DE-5000<br>12 pelajaran</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/osiloskop.webp"><img src="dokumen/ubin-osiloskop.webp" alt="Osiloskop, meniru GW Instek GDS-1022"></a><br>
      <b>Osiloskop</b><br>
      <sub>GW Instek GDS-1022<br>15 pelajaran</sub>
    </td>
  </tr>
  <tr>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/logika.webp"><img src="dokumen/ubin-logika.webp" alt="Logic analyzer, meniru 8 kanal, PulseView"></a><br>
      <b>Logic analyzer</b><br>
      <sub>8 kanal, PulseView<br>12 pelajaran</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/pembangkit.webp"><img src="dokumen/ubin-pembangkit.webp" alt="Pembangkit fungsi, meniru GW Instek SFG-2110"></a><br>
      <b>Pembangkit fungsi</b><br>
      <sub>GW Instek SFG-2110<br>14 pelajaran</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/catudaya.webp"><img src="dokumen/ubin-catudaya.webp" alt="Catu daya, meniru GW Instek GPP-4323"></a><br>
      <b>Catu daya</b><br>
      <sub>GW Instek GPP-4323<br>11 pelajaran</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="dokumen/meja-lab.webp"><img src="dokumen/ubin-lab.webp" alt="Meja lab dengan papan rakit"></a><br>
      <b>Meja lab</b><br>
      <sub>Semua alat sekaligus<br>9 proyek, 6 kasus</sub>
    </td>
  </tr>
</table>

Klik gambarnya untuk melihat alatnya dari dekat.

<details>
<summary><b>Gambar lainnya</b></summary>

Beranda. Setiap garis di busurnya satu pelajaran, dan jarumnya menunjuk yang berikutnya. Angka kemajuannya
contoh.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="dokumen/beranda-gelap.webp">
  <img src="dokumen/beranda-terang.webp" alt="Beranda dengan satu multimeter besar di bawah busur skala, dan delapan alat berjajar di bawahnya">
</picture>

Penguat suara tadi di aplikasinya, dengan kerusakan yang lain:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="dokumen/kasus-gelap.webp">
  <img src="dokumen/kasus.webp" alt="Halaman Kasus di Meja lab: penguat suara diukur dengan multimeter dan osiloskop">
</picture>

Tanggapan frekuensi tapis RC. Titik ukurnya berimpit dengan hitungannya:

![Kurva tanggapan frekuensi tapis RC, titik ukurnya berimpit dengan hitungan](dokumen/kurva.webp)

</details>

> [!WARNING]
> Lulus di simulator bukan berarti siap mengukur listrik PLN. Ikuti buku petunjuk alat Anda, dan
> kerjakan tegangan tinggi bersama orang yang berpengalaman.

## Memasang

1. Unduh `Pasang-BelajarAlatUkur-<versi>.exe` dari [halaman rilis](https://github.com/PujiPrastyo/belajar-alat-ukur/releases/latest).
2. Jalankan, lalu ikuti langkahnya. Tidak perlu hak administrator.

**Jika muncul "Windows protected your PC".** Installernya belum bertanda tangan digital, jadi Windows
tidak mengenali pembuatnya. Untuk memastikan berkasnya asli, jalankan perintah ini di folder unduhan,
lalu cocokkan hasilnya dengan SHA-256 di halaman rilis:

```powershell
Get-FileHash .\Pasang-BelajarAlatUkur-*.exe
```

Jika sama, pilih **More info**, lalu **Run anyway**. Kalau tetap ragu, aplikasinya bisa
[dijalankan langsung dari kodenya](PENGEMBANG.md).

Kemajuan belajar hanya disimpan di komputer Anda, dan bisa dicadangkan lewat **Setelan**.

## Yang perlu Anda ketahui

- Alatnya mengikuti buku petunjuk dan foto aslinya, tetapi hasilnya belum dibandingkan dengan alat asli di
  laboratorium. Jangan dipakai sebagai acuan kalibrasi.
- Pembaca 1-Wire dan berkas `.sr` baru diuji dengan sinyal buatan simulatornya sendiri.
- Papan rakit dan kabel logic analyzer butuh mouse. Bagian lain bisa dipakai dengan papan ketik.

Punya hasil ukur dari YX360TRF atau CD800a, rekaman PulseView, atau menemukan yang salah?
[Beri tahu di sini](https://github.com/PujiPrastyo/belajar-alat-ukur/issues). Cara menjalankan, menguji, dan mengubah kodenya ada di
[PENGEMBANG.md](PENGEMBANG.md).

## Lisensi

Hak cipta © 2026 PujiPrastyo. Boleh dipakai, dipelajari, diubah, dan dibagikan menurut
[GNU General Public License versi 3](LICENSE). Tidak ada jaminan apa pun. Installernya memuat Python (lisensi
PSF), PyQt5 (GPL v3), dan Qt 5 (LGPL v3).

Proyek ini tidak berhubungan dengan Sanwa, GW Instek, DER EE, maupun sigrok, dan tidak didukung oleh mereka.
Nama dan logo alatnya milik pemiliknya masing-masing, dan dipakai hanya untuk menunjukkan alat yang ditiru.
