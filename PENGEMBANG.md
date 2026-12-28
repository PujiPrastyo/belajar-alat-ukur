# Untuk pengembang

Ditulis dengan Python dan PyQt5. Perhitungan alat dan rangkaiannya tidak memakai pustaka lain.
Diuji dengan Python 3.15 di Windows 10.

## Menjalankan dari kode

```powershell
pip install -r requirements.txt
```

```powershell
python AlatUkur/main.py
```

Osiloskop dan multimeter juga bisa dibuka sendiri lewat `Osiloskop/main.py` dan
`Multimeter/main.py`. Kemajuan belajarnya disimpan di folder tiap alat dan diabaikan oleh Git.

## Menguji

```powershell
python uji_semua.py
```

Menjalankan 84 tes logika dan uji tampilan, beberapa sekaligus, sekitar tujuh menit. Tidak ada
jendela yang muncul, dan kemajuan belajar tidak disentuh. Tambahkan `logika`, `tampilan`, atau
potongan nama untuk menjalankan sebagian saja.

## Susunan folder

| Folder | Isi |
|---|---|
| `AlatUkur` | jendela gabungan, beranda, setelan, cadangan, dan installer |
| `Multimeter`, `MultimeterDigital`, `LcrMeter`, `Osiloskop`, `LogicAnalyzer`, `Pembangkit`, `CatuDaya` | simulasi, gambar, dan pelajaran tiap alat |
| `Lab` | meja lab: rangkaian bersama, proyek, kasus, dan lembar kerja |
| `UjiTampilan` | tes yang mengoperasikan jendelanya seperti pengguna |
| `dokumen` | gambar untuk README, dan skrip yang membuatnya |

Dua hal yang perlu diketahui sebelum mengubah kode:

- Beberapa nama modul sama di dua folder, misalnya `gambar.py`. `AlatUkur/pemuat.py` memuatnya
  terpisah untuk tiap alat. Modul yang tidak ada di folder alatnya dipinjam dari folder berikutnya,
  misalnya `papan_ketik.py` dan `halaman_lembar.py` dari `Osiloskop`.
- Berkas `bahasa.py`, `pengaturan.py`, `peralihan.py`, `perbesaran.py`, `tautan.py`, dan `tema.py`
  harus sama persis di `Osiloskop` dan `Multimeter`.

## Bahasa

Teks di kode selalu ditulis dalam bahasa Indonesia. `AlatUkur/terjemah.py` menggantinya saat modulnya
dimuat, dari kamus di `AlatUkur/terjemahan/en`. Setelah menambah atau mengubah teks, jalankan
`python AlatUkur/uji_terjemah.py`. Tes itu menyebutkan teks yang belum ada di kamus dan isi kamus yang
tidak dipakai lagi.

| Kunci di kamus | Berlaku untuk |
|---|---|
| `"teks"` | teks itu di semua modul alatnya. `umum.json` berlaku untuk semua alat |
| `"modul:teks"` | teks itu di satu modul saja |
| `"modul=teks"` | nilai di dalam dict di modul itu saja |
| teks dengan `{}` | f-string. Urutan isinya bisa ditukar dengan `{0}` dan `{1}` |

Nilai `null` berarti teksnya sengaja tidak diterjemahkan. Jangan memakai teks yang tampil di layar
sebagai kunci data yang disimpan: pakai `terjemah.asli(teks)`.

## Membuat versi baru

1. Naikkan `VERSI` di `AlatUkur/versi.py`, lalu tulis perubahannya di [RIWAYAT.md](RIWAYAT.md).
2. Jika tampilannya berubah, buat ulang gambar README. Kemajuan di gambarnya contoh, bukan milik Anda.
   - `python dokumen/ambil_gambar.py` untuk gambar diam, teka-teki, dan ubin alatnya. Tambahkan
     `--bahasa en` untuk gambar README bahasa Inggris.
   - `python dokumen/ambil_animasi.py` untuk animasinya. Butuh Pillow, yang ikut dipasang di langkah 4.
3. Jalankan `python uji_semua.py`.
4. Pasang alat pembuatnya: `pip install -r requirements-buat.txt`, dan
   [Inno Setup 6](https://jrsoftware.org/isinfo.php).
5. Buat berkasnya:
   - `python AlatUkur/buat_installer.py` menghasilkan `Pasang-BelajarAlatUkur-<versi>.exe`.
   - `python AlatUkur/buat_exe.py` menghasilkan `BelajarAlatUkur.exe`, satu berkas tanpa dipasang.
