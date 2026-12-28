# Rencana versi berikutnya

Versi 1.2.0 sudah selesai, dan semua perubahannya ada di [RIWAYAT.md](RIWAYAT.md). Daftar di bawah berisi
hal yang sengaja ditinggalkan saat mengerjakannya. Urutannya menurut manfaatnya bagi yang belajar.

| Nomor | Pekerjaan | Besarnya | Yang dibutuhkan |
|---|---|---|---|
| 1 | Mencoba lembar kerja multimeter dengan alat asli | kecil | hasil ukur dari YX360TRF dan CD800a |
| 2 | Mencocokkan pembaca 1-Wire dan berkas `.sr` | kecil | rekaman PulseView dari alat sungguhan |
| 3 | Merakit di Meja lab dengan papan ketik | sedang | tidak ada |
| 4 | Memeriksa terjemahan Inggris | sedang | penutur asli bahasa Inggris |
| 5 | Tanda tangan digital untuk installer | sedang | sertifikat, yang berbayar |

## 1. Mencoba lembar kerja multimeter dengan alat asli

Batas "wajar" di delapan lembar barunya dihitung dari ketelitian alat dan toleransi komponennya. Batas itu
belum dibandingkan dengan hasil ukur yang sebenarnya.

## 2. Mencocokkan pembaca 1-Wire dan berkas `.sr`

Keduanya dibuat menurut keterangan sigrok dan lembar data DS18B20, lalu diuji dengan sinyal buatan
simulatornya sendiri.

## 3. Merakit di Meja lab dengan papan ketik

Tombol, kenop, dan probe semua alat sudah bisa dipakai tanpa mouse. Memasang komponen di papan rakit dan
menyambungkan kabel logic analyzer belum.

## 4. Memeriksa terjemahan Inggris

Semua teks sudah diterjemahkan, dan kalimat panjangnya sudah dibaca satu per satu. Yang belum: pendapat
orang yang sehari-hari memakai bahasa Inggris.

## 5. Tanda tangan digital untuk installer

Tanpa itu, Windows menampilkan "Windows protected your PC" saat installernya pertama kali dijalankan.

## Langkah merilis

- [ ] `VERSI` di `AlatUkur/versi.py` dinaikkan, dan catatan rilisnya ditulis di `RIWAYAT.md`.
- [ ] README dan gambarnya diperbarui.
- [ ] `python uji_semua.py` lulus semua.
- [ ] Installernya dibuat, lalu dicoba memasang baru dan memperbarui versi sebelumnya.
- [ ] Commit, tag, dan halaman rilisnya dibuat.
