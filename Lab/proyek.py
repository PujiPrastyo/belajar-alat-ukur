"""Proyek terpandu: pekerjaan utuh yang memakai beberapa alat pada satu rangkaian."""

import math

import proyek_lanjut
import rakitan
from kurva import CUKUP
from proyek_dasar import (cek_meter, cek_probe, cek_psu, cek_sfg, e12, ganti,
                          Langkah, periksa, Proyek, semua, _tulis, _vpp)  # noqa: F401


# --- Proyek 1: LED -------------------------------------------------------

def _terima_r(x, m):
    if x < 450:
        return "Terlalu kecil: arusnya melewati 15 mA. Hitung lagi (9 V − 2 V) ÷ 10 mA."
    return "" if x <= 1100 else "Terlalu besar: LED-nya redup. Hitung lagi (9 V − 2 V) ÷ 10 mA."


def _arus(m):
    return m.psu.kanal[1].arus


LED = Proyek(
    "led", "LED aman dari 9 V",
    "Menyalakan LED 10 mA dari catu daya 9 V tanpa merusaknya, lalu membuktikannya dengan ukuran.",
    "GPP-4323 dan multimeter", (("L", "A1 -1", 0),),
    (Langkah("Siapkan catu daya", "Sebelum menyambung apa pun, setel CH1 9 V dengan batas arus 20 mA. "
             "Biarkan keluarannya mati.", "CH1, F1, 9, F1 (V). F2, 2 0, F2 (mA).",
             cek_psu(9, 0.02, nyala=False, atas=0.0099), "psu",
             setelah="Dengan batas 20 mA, salah pasang pun tidak merusak LED-nya."),
     Langkah("Hitung resistornya", "LED merah membutuhkan sekitar 2 V. Sisanya ditahan resistor. "
             "Berapa ohm supaya arusnya 10 mA?", "R = (9 V − 2 V) ÷ 0,01 A.", lambda m: "",
             tanya="Nilai resistornya?", satuan="Ω", jawaban=lambda m: 700.0, terima=_terima_r,
             ubah=ganti("R", "+1 A1", e12), catat="Resistor hitungan",
             setelah="Resistor standar terdekat sudah dipasang di papan, dari rel + ke LED."),
     Langkah("Nyalakan", "Tekan On/Off CH1, lalu baca arusnya di layar.", "On/Off di bawah CH1. Arus "
             "ada di baris kedua, satuannya A. 0,0100 A = 10 mA.",
             lambda m: cek_psu(9, 0.02)(m) or (
                 "Tertulis CC: batas arusnya terlalu kecil untuk LED ini." if m.psu.kanal[1].cc
                 else ""), "psu",
             tanya="Berapa arusnya?", satuan="A", jawaban=_arus, toleransi=0.05, catat="Arus LED",
             setelah="Masih tertulis CV, jadi resistornya yang mengatur arus, bukan catu daya."),
     Langkah("Ukur tegangan LED", "Buktikan anggapan 2 V tadi. Merah di A1, hitam di rel −.",
             "Seret ujung kabel merah ke lubang A1, lalu hitam ke lubang − mana saja. Mode DCV.",
             cek_meter("A1", "-1"), meter=True, tanya="Berapa tegangan LED?", satuan="V",
             jawaban=lambda m: abs(m.r.meter("A1", "-1", "DCV")), catat="Tegangan LED",
             setelah="Tegangan ini hampir tidak berubah walaupun arusnya berubah."),
     Langkah("Periksa daya resistor", "Resistor ¼ W rusak jika dayanya lebih dari 0,25 W.",
             "Tegangan resistor = 9 V − tegangan LED. Kalikan dengan arusnya.", lambda m: "",
             tanya="Berapa daya resistornya?", satuan="W", toleransi=0.12, catat="Daya resistor",
             jawaban=lambda m: (m.psu.kanal[1].volt - m.r.meter("A1", "-1", "DCV")) * _arus(m),
             setelah="Jauh di bawah ¼ W, jadi resistor biasa sudah cukup.")),
    lambda x: [f"LED menyala {_tulis(x['Arus LED'], 'A')} pada {_tulis(x['Tegangan LED'], 'V')}.",
               f"Resistor menerima {_tulis(x['Daya resistor'], 'W')}, aman untuk tipe ¼ W."])


# --- Proyek 2: adaptor ---------------------------------------------------

def _terima_c(x, m):
    if x < 1.5e-4:
        return "Masih terlalu kecil. Riak berbanding terbalik dengan C: berapa kali harus mengecil?"
    return "" if x <= 1.01e-3 else "Cukup, tetapi terlalu besar. Coba di bawah 1000 µF."


ADAPTOR = Proyek(
    "adaptor", "Adaptor dan riaknya",
    "Mengubah AC 50 Hz menjadi DC dengan satu dioda, lalu memperkecil riaknya.",
    "SFG-2110, GDS-1022, dan multimeter",
    (("D", "GEN B2", 0), ("C", "B2 -2", 1e-5), ("R", "B2 -4", 1000)),
    (Langkah("Siapkan sumber AC", "SFG menggantikan trafo. Buat sinus 50 Hz, 20 Vpp. Jangan pernah "
             "mencoba rangkaian ini langsung dari listrik PLN.", "Ketik 5 0, lalu Hz. Putar AMPL "
             "sampai habis ke kanan.", cek_sfg(50, 17, 20.1), "sfg"),
     Langkah("Lihat masukan dan keluaran", "CH1 di GEN, CH2 di B2, yaitu sesudah dioda. Beban "
             "rangkaian ini resistor 1 kΩ.", "Seret probenya, tekan CH2, lalu Autoset.",
             cek_probe("GEN", "B2"),
             setelah="Bagian negatifnya hilang. Kapasitor mengisi celah di antara puncaknya."),
     Langkah("Ukur riaknya", "Riak adalah naik-turunnya CH2. Kapasitornya sekarang 10 µF.",
             "Tekan Measure dan baca Vpp CH2.", cek_probe("GEN", "B2"),
             tanya="Berapa Vpp di CH2?", satuan="V", jawaban=lambda m: _vpp(m, "B2"),
             toleransi=0.12, catat="Riak dengan 10 µF",
             setelah="Terlalu besar untuk rangkaian elektronik."),
     Langkah("Perkecil riaknya", "Pilih kapasitor supaya riaknya di bawah 0,5 V.",
             "Kapasitor 10 kali lebih besar membuat riaknya kira-kira 10 kali lebih kecil.",
             lambda m: "", tanya="Kapasitor berapa?", satuan="F", jawaban=lambda m: 2.2e-4,
             terima=_terima_c, ubah=ganti("C", "B2 -2", lambda x: x), catat="Kapasitor pilihan",
             setelah="Kapasitornya sudah diganti di papan."),
     Langkah("Buktikan", "Ukur lagi Vpp CH2.", "Riaknya kecil dan menumpang di atas DC. Ubah kopling "
             "CH2 ke AC, lalu kecilkan VOLTS/DIV sampai riaknya terlihat besar.",
             lambda m: cek_probe("GEN", "B2")(m) or _cek_besar(m, 1),
             tanya="Berapa Vpp di CH2 sekarang?", satuan="V", jawaban=lambda m: _vpp(m, "B2"),
             toleransi=0.3, catat="Riak akhir",
             setelah="Kopling AC menghilangkan DC-nya, jadi riak yang kecil bisa diperbesar."),
     Langkah("Ukur DC-nya", "Berapa tegangan yang diterima beban?", "Merah di B2, hitam di rel −, "
             "mode DCV.", cek_meter("B2", "-1"), meter=True, tanya="Berapa volt DC?", satuan="V",
             jawaban=lambda m: m.r.meter("B2", "-1", "DCV"), catat="Tegangan DC",
             setelah="Sedikit di bawah puncak 10 V, karena dioda mengambil sekitar 0,7 V.")),
    lambda x: [f"Riak turun dari {_tulis(x['Riak dengan 10 µF'], 'V')} menjadi "
               f"{_tulis(x['Riak akhir'], 'V')} dengan kapasitor "
               f"{_tulis(x['Kapasitor pilihan'], 'F')}.",
               f"Beban menerima {_tulis(x['Tegangan DC'], 'V')} DC."])


def _cek_besar(m, i):
    """Gelombang kanal ini cukup besar di layar untuk diukur dengan teliti."""
    k, v = m.o.kanal[i], m.r.tegangan(m.r.titik[m.tempat[i]])
    return "" if (max(v) - min(v)) / k.volt_div > 0.9 else (
        f"Riaknya masih terlalu kecil di layar. Kopling CH{i + 1} ke AC, lalu kecilkan VOLTS/DIV.")


# --- Proyek 3: penguat ---------------------------------------------------

def _kali(m):
    return _vpp(m, "A6") / _vpp(m, "GEN")


def _cek_potong(m):
    if m.sfg.modus or m.sfg.bentuk != "sinus" or not 200 <= m.sfg.frek <= 5000:
        return "Kembalikan SFG ke sinus 1 kHz."
    return "" if _kali(m) < 3.55 else (
        f"Keluarannya {_tulis(_vpp(m, 'A6'), 'V')}pp dan masih utuh. Besarkan lagi AMPL.")


PENGUAT = Proyek(
    "penguat", "Memeriksa penguat suara",
    "Memeriksa penguat satu transistor dari catu daya sampai keluarannya, seperti saat mencari "
    "kerusakan.", "GPP-4323, multimeter, SFG-2110, dan GDS-1022", rakitan._BIAS,
    (Langkah("Beri tegangan", "Penguat ini bekerja di 9 V. Setel batas arus 20 mA, nyalakan, lalu baca "
             "arusnya.", "CH1, F1, 9, F1. F2, 2 0, F2 (mA). On/Off CH1.",
             cek_psu(9, 0.0201, atas=0.004), "psu", tanya="Berapa arusnya?", satuan="A",
             jawaban=_arus, catat="Arus tanpa sinyal",
             setelah="Sekitar 1 mA itu wajar. Jika langsung CC, ada yang korslet."),
     Langkah("Periksa titik kerja", "Tanpa sinyal pun kolektor harus berada di tengah, supaya "
             "gelombangnya bisa naik dan turun.", "Merah di A4 (kolektor), hitam di rel −, DCV.",
             cek_meter("A4", "-4"), meter=True, tanya="Berapa tegangan kolektor?", satuan="V",
             jawaban=lambda m: m.r.meter("A4", "-4", "DCV"), catat="Tegangan kolektor",
             setelah="Jauh dari 0 V dan dari 9 V, jadi transistornya siap menguatkan."),
     Langkah("Beri sinyal kecil", "Masukkan sinus 1 kHz sekitar 0,4 Vpp.", "Ketik 1, lalu kHz. Putar "
             "AMPL habis ke kiri.", cek_sfg(1000, 0.25, 0.65), "sfg"),
     Langkah("Ukur penguatannya", "CH1 di GEN, CH2 di A6, yaitu keluarannya.",
             "Autoset, lalu Measure. Bagi Vpp CH2 dengan Vpp CH1.", semua(
                 cek_probe("GEN", "A6"), cek_sfg(1000, 0.25, 0.65)),
             tanya="Berapa kali penguatannya?", jawaban=_kali, catat="Penguatan",
             setelah="Gelombangnya juga terbalik: saat masukan naik, keluaran turun."),
     Langkah("Cari batasnya", "Besarkan AMPL sampai gelombang CH2 mulai terpotong.",
             "Pindah ke SFG-2110 dan putar AMPL sedikit demi sedikit. Lihat CH2 di osiloskop di "
             "atasnya.", _cek_potong, "sfg", tanya="Berapa Vpp CH2 saat terpotong?", satuan="V",
             jawaban=lambda m: _vpp(m, "A6"), toleransi=0.12, catat="Vpp saat terpotong",
             setelah="Puncaknya mendatar karena transistor tidak bisa melewati tegangan catunya."),
     Langkah("Dengarkan bedanya", "Dengarkan CH1, lalu CH2. Yang terpotong terdengar pecah.",
             "Tekan kedua tombol di bawah.",
             lambda m: "" if m.didengar >= {0, 1} else "Dengarkan CH1 dan CH2 dulu.", dengar=True)),
    lambda x: [f"Titik kerja {_tulis(x['Tegangan kolektor'], 'V')} dan arus "
               f"{_tulis(x['Arus tanpa sinyal'], 'A')}: normal.",
               f"Penguatan {x['Penguatan']:.1f} kali. ".replace(".", ",", 1)
               + f"Keluaran terpotong di sekitar {_tulis(x['Vpp saat terpotong'], 'V')}pp."])


# --- Proyek 4: tapis -----------------------------------------------------

def _cek_kurva(m):
    k = m.kurva
    if len(k.titik) < CUKUP:
        return f"Baru {len(k.titik)} titik. Rekam paling sedikit {CUKUP} di tab Kurva."
    if not k.batas():
        return "Kurvanya belum turun 3 dB. Naikkan frekuensinya lebih jauh."
    if k.jarang:
        return f"Titik di sekitar batasnya masih jarang. Tambahkan {_tulis(k.saran(), 'Hz')}."
    return ""


TAPIS = Proyek(
    "tapis", "Mengukur tapis suara",
    "Mengukur frekuensi batas sebuah tapis RC, lalu membandingkannya dengan hitungan.",
    "SFG-2110 dan GDS-1022",
    (("R", "GEN B2", 1590), ("C", "B2 -2", 4.7e-8)),
    (Langkah("Hitung dulu", "R = 1,59 kΩ dan C = 47 nF. Frekuensi batas = 1 ÷ (2π × R × C).",
             "2π × 1590 × 0,000000047 = 0,00047. Lalu 1 dibagi angka itu.", lambda m: "",
             tanya="Berapa frekuensi batasnya?", satuan="Hz", toleransi=0.05,
             jawaban=lambda m: 1 / (2 * math.pi * 1590 * 4.7e-8), catat="Batas menurut hitungan"),
     Langkah("Siapkan sinyal", "Mulai dari 100 Hz, amplitudo antara 4 dan 10 Vpp.",
             "Ketik 1 0 0, lalu Hz. Putar AMPL.", cek_sfg(100, 4, 10), "sfg"),
     Langkah("Pasang probe", "CH1 di GEN sebagai pembanding, CH2 di B2.", "Seret probenya, tekan CH2, "
             "lalu Autoset.", cek_probe("GEN", "B2")),
     Langkah("Rekam kurvanya", "Di tab Kurva, ikuti frekuensi yang disarankan dan rekam paling sedikit "
             "6 titik. Setelah itu kembali ke tab Proyek.", "Setiap kali: setel frekuensi di SFG, "
             "Autoset, lalu “Rekam titik dari layar”.", _cek_kurva, "kurva",
             tanya="Berapa batas menurut kurva Anda?", satuan="Hz",
             jawaban=lambda m: m.kurva.batas()[0][0], toleransi=0.03, catat="Batas hasil ukur",
             setelah="Di frekuensi batas, keluarannya 0,71 kali masukan atau −3 dB.")),
    lambda x: [f"Batas hasil ukur {_tulis(x['Batas hasil ukur'], 'Hz')}, hitungan "
               f"{_tulis(x['Batas menurut hitungan'], 'Hz')}: selisih "
               f"{abs(x['Batas hasil ukur'] / x['Batas menurut hitungan'] - 1) * 100:.0f}%.",
               "Nada rendah lewat, nada tinggi mengecil sekitar 20 dB setiap 10 kali frekuensi."])


# --- Proyek 5: radio -----------------------------------------------------

def _cek_am(m):
    kurang = cek_sfg(20000, 8, 20.1, "am")(m)
    if kurang:
        return kurang
    if m.sfg.ext:
        return "Matikan EXT: SHIFT, lalu 0."
    x = round(100 * m.sfg.am_dalam)
    return "" if 40 <= x <= 85 else (
        f"Kedalaman modulasinya {x}%. Tarik kenop SPAN, lalu putar sampai sekitar 60%.")


def _cek_pembungkus(m):
    return cek_probe("GEN")(m) or (
        "" if 2e-4 <= m.o.waktu_div <= 1.1e-3 else
        "Putar TIME/DIV ke 500 µs supaya naik-turunnya terlihat.")


RADIO = Proyek(
    "radio", "Radio AM sederhana",
    "Menerima nada 400 Hz yang dibawa sinyal 20 kHz, seperti radio AM paling sederhana.",
    "SFG-2110 dan GDS-1022",
    (("D", "GEN B2", 0), ("C", "B2 -2", 2.2e-8), ("R", "B2 -4", 1e4)),
    (Langkah("Buat pembawa", "Pemancar AM mengirim gelombang cepat yang disebut pembawa. Buat sinus 20 "
             "kHz, paling sedikit 8 Vpp.", "Ketik 2 0, lalu kHz. Putar AMPL.",
             cek_sfg(20000, 8, 20.1), "sfg"),
     Langkah("Titipkan nadanya", "Nyalakan AM. SFG mengubah tinggi pembawa 400 kali per detik.",
             "SHIFT, lalu titik (.). Tarik kenop SPAN dan putar sampai modulasinya sekitar 60%.",
             _cek_am, "sfg"),
     Langkah("Lihat pembungkusnya", "CH1 di GEN. Pembawanya terlalu rapat untuk dilihat satu per satu, "
             "tetapi tepinya membentuk nada.", "TIME/DIV 500 µs. Hitung waktu satu kali naik-turun, "
             "lalu 1 dibagi waktu itu.", _cek_pembungkus,
             tanya="Berapa frekuensi naik-turunnya?", satuan="Hz", jawaban=lambda m: 400.0,
             catat="Frekuensi nada",
             setelah="Itulah suara yang dikirim. Pembawanya hanya kendaraan."),
     Langkah("Ambil nadanya", "CH2 di B2. Dioda membuang separuh bawah, kapasitor membuang pembawa.",
             "Seret probe CH2 ke B2, nyalakan CH2, lalu ukur Vpp-nya.", cek_probe("GEN", "B2"),
             tanya="Berapa Vpp CH2?", satuan="V", jawaban=lambda m: _vpp(m, "B2"), toleransi=0.15,
             ubah=ganti("C", "B2 -2", 2.2e-6), catat="Nada dengan 22 nF",
             setelah="Kapasitornya sekarang diganti 2,2 µF, 100 kali lebih besar."),
     Langkah("Kapasitor yang salah", "Ukur lagi CH2 dengan kapasitor 2,2 µF.",
             "Kopling CH2 ke AC dan kecilkan VOLTS/DIV.", lambda m: cek_probe("GEN", "B2")(m)
             or _cek_besar(m, 1), tanya="Berapa Vpp CH2 sekarang?", satuan="V",
             jawaban=lambda m: _vpp(m, "B2"), toleransi=0.3,
             ubah=ganti("C", "B2 -2", 2.2e-8), catat="Nada dengan 2,2 µF",
             setelah="Kapasitor sebesar itu ikut membuang nadanya. Yang 22 nF sudah dipasang lagi."),
     Langkah("Dengarkan", "Dengarkan CH2. Nada 400 Hz itu datang dari sinyal 20 kHz.",
             "Pastikan CH2 di B2, lalu tekan “Dengarkan CH2”.",
             lambda m: cek_probe("GEN", "B2")(m) or (
                 "" if 1 in m.didengar else "Tekan “Dengarkan CH2”."), dengar=True)),
    lambda x: [f"Nada {_tulis(x['Frekuensi nada'], 'Hz')} berhasil diambil dari pembawa 20 kHz, "
               f"{_tulis(x['Nada dengan 22 nF'], 'V')}pp.",
               f"Dengan 2,2 µF nadanya tinggal {_tulis(x['Nada dengan 2,2 µF'], 'V')}pp, jadi "
               "kapasitor detektor tidak boleh terlalu besar."])


DAFTAR = [LED, ADAPTOR, PENGUAT, TAPIS, RADIO, *proyek_lanjut.DAFTAR]
