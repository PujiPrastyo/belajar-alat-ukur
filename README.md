# Belajar Alat Ukur

Simulator untuk belajar memakai alat ukur elektronik, berbahasa Indonesia, untuk Windows.

| Alat | Tiruan dari |
|---|---|
| Multimeter analog | Sanwa YX360TRF |
| Osiloskop digital | GW Instek GDS-1022 |
| Pembangkit fungsi | GW Instek SFG-2110 |
| Catu daya | GW Instek GPP-4323 |
| Meja lab | keempatnya pada satu papan rakit |

Setiap alat punya pelajaran bertahap, latihan harian, dan kemajuan yang tersimpan. Meja lab
menambahkan proyek terpandu, papan rakit dengan simulasi rangkaian, dan lembar kerja cetak untuk
alat sungguhan yang hasilnya dibandingkan dengan simulasi.

Aplikasi ini proyek belajar pribadi, dan tidak berhubungan dengan Sanwa maupun GW Instek.

## Menjalankan dari kode

Diuji dengan Python 3.15 di Windows 10. Butuh Windows 10 atau 11.

```powershell
pip install -r requirements.txt
```

```powershell
python AlatUkur/main.py
```

Osiloskop dan multimeter juga bisa dibuka sendiri lewat `Osiloskop/main.py` dan
`Multimeter/main.py`.

## Menguji

```powershell
python uji_semua.py
```

Menjalankan tes logika dan uji tampilan, beberapa sekaligus, sekitar empat menit. Tidak ada jendela yang muncul, dan
kemajuan belajar tidak disentuh. Tambahkan `logika`, `tampilan`, atau potongan nama untuk
menjalankan sebagian saja.

## Membuat versi baru

1. Naikkan `VERSI` di `AlatUkur/versi.py`, lalu tulis perubahannya di `RIWAYAT.md`.
2. Jalankan `python uji_semua.py`.
3. Pasang alat pembuatnya: `pip install -r requirements-buat.txt`, dan
   [Inno Setup 6](https://jrsoftware.org/isinfo.php).
4. Buat berkasnya:
   - `python AlatUkur/buat_installer.py` menghasilkan `Pasang-BelajarAlatUkur-<versi>.exe`.
   - `python AlatUkur/buat_exe.py` menghasilkan `BelajarAlatUkur.exe`, satu berkas tanpa dipasang.

## Susunan folder

| Folder | Isi |
|---|---|
| `AlatUkur` | jendela gabungan, beranda, setelan, cadangan, dan installer |
| `Multimeter`, `Osiloskop`, `Pembangkit`, `CatuDaya` | simulasi, gambar, dan pelajaran tiap alat |
| `Lab` | meja lab: rangkaian bersama, proyek, dan lembar kerja |
| `UjiTampilan` | tes yang mengoperasikan jendelanya seperti pengguna |

Beberapa nama modul sama di dua folder, misalnya `gambar.py`. `AlatUkur/pemuat.py` memuatnya
terpisah untuk tiap alat. Berkas `bahasa.py`, `pengaturan.py`, `peralihan.py`, `perbesaran.py`, dan
`tema.py` harus sama persis di `Osiloskop` dan `Multimeter`.

## Letak kemajuan belajar

- Dipasang dengan installer: `%LOCALAPPDATA%\BelajarAlatUkur`.
- Berkas `.exe` tunggal atau dari kode: di folder yang sama. Berkas ini sengaja tidak disimpan di
  Git.
