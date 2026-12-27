"""Empat proyek lanjutan: penguat op-amp, lampu kedip 555, peredup PWM, dan catu teregulasi."""

from dataclasses import replace

import rakitan
from proyek_dasar import (Langkah, Proyek, _dekat, _tulis, _vpp, cek_meter, cek_probe, cek_psu,
                          cek_sfg, ganti, semua)


def cek_kanal2(volt):
    """CH2 mengisi rel N, terbalik, untuk catu simetris."""
    def cek(m):
        k = m.psu.kanal[2]
        if not _dekat(k.v, volt, 0.02):
            return f"Vset CH2 masih {_tulis(k.v, 'V')}, seharusnya {_tulis(volt, 'V')}."
        return "" if k.keluar else "Keluaran CH2 belum menyala. Tekan On/Off di bawah CH2."
    return cek


def pindah(lama, baru, nilai=None):
    """Kaki komponen dipindah ke lubang lain. nilai: sekaligus diganti nilainya."""
    lama, baru = tuple(lama.split()), tuple(baru.split())

    def ubah(m, _):
        isi = m.r.papan.bagian
        isi[:] = [replace(b, kaki=baru, letak=None, nilai=nilai or b.nilai) if b.kaki == lama else b
                  for b in isi]
    return ubah


def _komponen(m, jenis, *kaki):
    """(nomor, Bagian) komponen berjenis ini yang salah satu kakinya di sana."""
    return next((i, b) for i, b in enumerate(m.r.papan.bagian)
                if b.jenis == jenis and set(kaki) <= set(b.kaki))


def _bagian_atas(m, titik):
    """Bagian waktu saat tegangan di titik ini di atas tengahnya."""
    v = m.r.tegangan(titik)
    tengah = (max(v) + min(v)) / 2
    return m.r._rata_rata([float(x > tengah) for x in v])


def _periode(m):
    return m.r.hasil.waktu[-1]


# --- Penguat op-amp ------------------------------------------------------

def _terima_umpan(x, m):
    if 3600 <= x <= 4400:
        return ""
    return f"Dengan nilai itu penguatannya {1 + x / 1000:.1f} kali. ".replace(".", ",", 1) + (
        "Hitung lagi: 1 + R ÷ 1 kΩ = 5.")


def _cek_mentok(m):
    s = m.sfg
    if s.modus or s.bentuk != "sinus" or not 200 <= s.frek <= 5000:
        return "Kembalikan SFG ke sinus 1 kHz."
    kali = 1 + _komponen(m, "R", "A2", "A4")[1].nilai / 1000
    if _vpp(m, "B4") > 0.95 * kali * _vpp(m, "GEN"):
        return f"Keluarannya {_tulis(_vpp(m, 'B4'), 'V')}pp dan masih utuh. Besarkan lagi AMPL."
    return ""


OPAMP = Proyek(
    "opamp", "Penguat op-amp",
    "Merakit penguat yang besarnya ditentukan dua resistor, mengubahnya, lalu mencari batasnya.",
    "GPP-4323, SFG-2110, dan GDS-1022", rakitan._OPAMP,
    (Langkah("Beri catu simetris", "Op-amp ini memakai +12 V dan −12 V. Setel CH1 dan CH2 masing-"
             "masing 12 V dengan batas arus 50 mA, lalu nyalakan keduanya.",
             "CH1, F1, 1 2, F1 (V). F2, 5 0, F2 (mA). Ulangi untuk CH2, lalu tekan On/Off di bawah "
             "kedua kanal.", semua(cek_psu(12, 0.05), cek_kanal2(12)), "psu",
             setelah="CH2 tersambung terbalik ke rel N, jadi rel itu menjadi −12 V."),
     Langkah("Beri sinyal", "Sinus 1 kHz, 1 Vpp dari SFG masuk ke kaki + op-amp.",
             "Ketik 1, lalu kHz. Putar AMPL sampai layarnya menunjukkan 1 Vpp.",
             cek_sfg(1000, 0.8, 1.2), "sfg"),
     Langkah("Hitung penguatannya", "Umpan baliknya 9 kΩ (A2 ke A4) dan 1 kΩ (A2 ke ground).",
             "Penguatan = 1 + 9 kΩ ÷ 1 kΩ.", lambda m: "", tanya="Berapa kali penguatannya?",
             jawaban=lambda m: 10.0, toleransi=0.02, catat="Penguatan hitungan",
             setelah="Nilai op-amp-nya sendiri tidak ikut di rumus itu."),
     Langkah("Buktikan", "CH1 di GEN, CH2 di B4 (keluaran).", "Seret probenya, tekan CH2, lalu "
             "Autoset. Baca Vpp CH2 dengan Measure.", cek_probe("GEN", "B4"),
             tanya="Berapa Vpp di CH2?", satuan="V", jawaban=lambda m: _vpp(m, "B4"),
             catat="Keluaran pertama",
             setelah="Sekitar 10 kali CH1, dan gelombangnya tidak terbalik."),
     Langkah("Ubah menjadi 5 kali", "Ganti resistor A2–A4 supaya penguatannya 5 kali.",
             "5 = 1 + R ÷ 1 kΩ.", lambda m: "", tanya="Berapa ohm resistornya?", satuan="Ω",
             jawaban=lambda m: 4000.0, terima=_terima_umpan,
             ubah=ganti("R", "A2 A4", lambda x: x), catat="Resistor umpan balik",
             setelah="Resistornya sudah diganti di papan. Lihat CH2 mengecil."),
     Langkah("Cari batasnya", "Besarkan sinyal SFG sampai puncak CH2 terpotong rata.",
             "Lebih dari 4,5 Vpp di masukan. Baca puncak atasnya dari tanda 2▸, atau Vmax di "
             "Measure.", semua(cek_probe("GEN", "B4"), _cek_mentok),
             tanya="Berapa volt puncak tertingginya?", satuan="V",
             jawaban=lambda m: max(m.r.tegangan("B4")), catat="Puncak tertinggi",
             setelah="Keluaran LM358 berhenti sekitar 1,5 V di bawah catu positifnya.")),
    lambda x: [f"Penguatan {x['Penguatan hitungan']:.0f} kali terbukti dari dua resistor saja.",
               f"Dengan catu 12 V, puncaknya paling tinggi "
               f"{_tulis(x['Puncak tertinggi'], 'V')}."])


# --- Lampu kedip 555 -----------------------------------------------------

def _terima_c(x, m):
    if 0.8e-6 <= x <= 1.25e-6:
        return ""
    return f"Dengan nilai itu kedipnya {1 / (0.693 * 146e3 * x):.1f} kali per detik.".replace(
        ".", ",", 1)


KEDIP = Proyek(
    "kedip", "Lampu kedip IC 555",
    "Menghitung kecepatan kedip LED, membuktikannya di osiloskop, lalu mempercepatnya.",
    "GPP-4323 dan GDS-1022", rakitan._KEDIP,
    (Langkah("Nyalakan", "Setel CH1 9 V dengan batas arus 50 mA, lalu nyalakan. LED-nya berkedip.",
             "CH1, F1, 9, F1 (V). F2, 5 0, F2 (mA). Tekan On/Off di bawah CH1.",
             cek_psu(9, 0.05), "psu", setelah="Lihat papannya: LED menyala dan padam sendiri."),
     Langkah("Hitung periodenya", "Kapasitor 10 µF diisi lewat 10 kΩ + 68 kΩ, lalu dikosongkan lewat "
             "68 kΩ saja.", "Periode = 0,693 × (10 kΩ + 2 × 68 kΩ) × 10 µF.", lambda m: "",
             tanya="Berapa detik satu kedipan?", satuan="s",
             jawaban=lambda m: 0.693 * 146e3 * 1e-5, toleransi=0.05, catat="Periode hitungan",
             setelah="Sekarang kita ukur."),
     Langkah("Ukur periodenya", "CH1 di C4 (keluaran 555), CH2 di C2 (kapasitornya).",
             "Seret probenya, tekan CH2. Atur TIME/DIV ke 250 ms, dan kopling kedua kanal ke DC. "
             "Hitung kotak dari tepi naik ke tepi naik berikutnya.", cek_probe("C4", "C2"),
             tanya="Berapa periode CH1?", satuan="s", jawaban=_periode, catat="Periode terukur",
             setelah="Cocok dengan hitungannya."),
     Langkah("Lihat kapasitornya", "CH2 naik dan turun perlahan di antara dua tegangan.",
             "Baca puncak CH2 dari tanda 2▸.", cek_probe("C4", "C2"),
             tanya="Di berapa volt pengisiannya berhenti?", satuan="V",
             jawaban=lambda m: max(m.r.tegangan("C2")), catat="Batas atas",
             setelah="Dua per tiga catu. Di sepertiganya, 3 V, kapasitor mulai diisi lagi."),
     Langkah("Percepat", "Pilih kapasitor supaya LED berkedip 10 kali per detik.",
             "Periodenya harus 10 kali lebih pendek, jadi kapasitornya 10 kali lebih kecil.",
             lambda m: "", tanya="Kapasitor berapa?", satuan="F", jawaban=lambda m: 1e-6,
             terima=_terima_c, ubah=ganti("C", "C2 -1", lambda x: x), catat="Kapasitor baru",
             setelah="Kapasitornya sudah diganti di papan."),
     Langkah("Buktikan", "Ukur lagi CH1.", "Kecilkan TIME/DIV ke 25 ms. Frekuensi = 1 ÷ periode.",
             cek_probe("C4", "C2"), tanya="Berapa frekuensinya sekarang?", satuan="Hz",
             jawaban=lambda m: 1 / _periode(m), catat="Frekuensi akhir",
             setelah="Tegangan kapasitornya tetap antara 3 V dan 6 V; hanya waktunya yang berubah.")),
    lambda x: [f"Periode hitungan {_tulis(x['Periode hitungan'], 's')}, terukur "
               f"{_tulis(x['Periode terukur'], 's')}.",
               f"Dengan {_tulis(x['Kapasitor baru'], 'F')}, LED berkedip "
               f"{_tulis(x['Frekuensi akhir'], 'Hz')}."])


# --- Peredup PWM ---------------------------------------------------------

def cek_duty(dari, sampai):
    """Duty cycle di keluaran 555, diatur dengan potensiometernya."""
    def cek(m):
        d = 100 * _bagian_atas(m, "C4")
        if dari <= d <= sampai:
            return ""
        return (f"Duty cycle-nya sekarang {d:.0f}%. Putar roda mouse di atas potensiometer di papan "
                f"sampai {'di bawah' if dari == 0 else 'di atas'} "
                f"{sampai if dari == 0 else dari}%.")
    return cek


PWM = Proyek(
    "pwm", "Peredup LED (PWM)",
    "Meredupkan LED tanpa mengubah tegangannya, lalu mengukur arusnya dengan amperemeter.",
    "GPP-4323, GDS-1022, dan YX360TRF", rakitan._PWM,
    (Langkah("Nyalakan", "Setel CH1 9 V dengan batas arus 50 mA, lalu nyalakan.",
             "CH1, F1, 9, F1 (V). F2, 5 0, F2 (mA). Tekan On/Off di bawah CH1.",
             cek_psu(9, 0.05), "psu"),
     Langkah("Lihat pulsanya", "CH1 di C4, keluaran 555 yang menggerakkan MOSFET.",
             "Seret probe CH1 ke C4, lalu Autoset.", cek_probe("C4"),
             tanya="Berapa frekuensinya?", satuan="Hz", jawaban=lambda m: 1 / _periode(m),
             catat="Frekuensi PWM",
             setelah="Terlalu cepat untuk mata, jadi LED tampak menyala terus."),
     Langkah("Redupkan", "Putar potensiometer sampai duty cycle CH1 di bawah 20%.",
             "Arahkan mouse ke potensiometer di papan, lalu putar rodanya. Duty cycle ada di menu "
             "Measure.", semua(cek_probe("C4"), cek_duty(0, 20)),
             ubah=pindah("+8 A7", "+8 B7"),
             setelah="Frekuensinya tetap, yang mengecil lamanya menyala. Resistor 330 Ω sekarang "
                     "dipindah ke B7, jadi jalur ke LED terbuka di antara B7 dan A7."),
     Langkah("Sisipkan amperemeter", "Amperemeter dipasang seri: merah di B7, hitam di A7. Pilih DCA "
             "25m.", "Klik batas ukur di multimeter, pilih DCA, lalu DCA 25m. LED menyala lagi "
             "karena arusnya lewat alat ini.",
             semua(cek_duty(0, 20), cek_meter("B7", "A7", "DCA")), meter=True,
             tanya="Berapa arus rata-ratanya?", satuan="A",
             jawaban=lambda m: m.meter_lab.baca(m.r), toleransi=0.15, catat="Arus saat redup",
             setelah="Jarumnya terlalu lambat untuk mengikuti pulsa, jadi yang terbaca "
                     "rata-ratanya."),
     Langkah("Terangkan", "Putar potensiometer sampai duty cycle-nya di atas 80%.",
             "Kabel multimeternya biarkan di tempat.",
             semua(cek_duty(80, 100), cek_meter("B7", "A7", "DCA")), meter=True,
             tanya="Berapa arusnya sekarang?", satuan="A",
             jawaban=lambda m: m.meter_lab.baca(m.r), toleransi=0.1, catat="Arus saat terang",
             setelah="Arus rata-rata mengikuti duty cycle, dan terangnya mengikuti arus itu.")),
    lambda x: [f"Arus LED naik dari {_tulis(x['Arus saat redup'], 'A')} menjadi "
               f"{_tulis(x['Arus saat terang'], 'A')} hanya dengan mengubah duty cycle.",
               "MOSFET-nya hampir tidak panas, karena selalu menyambung penuh atau putus."])


# --- Catu teregulasi -----------------------------------------------------

_REGULATOR = (("R", "+2 B2", 470), ("Z", "-2 B2", 5.6), ("W", "+3 A3", 0), ("Q", "B2 A3 B4", 0),
              ("C", "B4 -4", 1e-5), ("R", "B4 -5", 1000))


def _daya_q(m):
    i, _ = _komponen(m, "Q", "B4")
    return m.r._rata_rata(m.r.arus(i)[1])


REGULATOR = Proyek(
    "regulator", "Catu teregulasi",
    "Membuat catu sekitar 5 V yang tidak ikut naik-turun, dari satu zener dan satu transistor.",
    "GPP-4323 dan YX360TRF", _REGULATOR,
    (Langkah("Beri masukan", "Setel CH1 12 V dengan batas arus 200 mA, lalu nyalakan.",
             "CH1, F1, 1 2, F1 (V). F2, 2 0 0, F2 (mA). Tekan On/Off di bawah CH1.",
             cek_psu(12, 0.2, atas=0.15), "psu"),
     Langkah("Ukur acuannya", "Zener 5,6 V menahan tegangan basis. Merah di B2, hitam di rel −.",
             "Batas ukurnya boleh DCV otomatis atau DCV 10.", cek_meter("B2", "-2"), meter=True,
             tanya="Berapa tegangan zenernya?", satuan="V",
             jawaban=lambda m: m.r.meter("B2", "-2", "DCV"), toleransi=0.05,
             catat="Tegangan zener", setelah="Ini acuannya. Arusnya kecil saja."),
     Langkah("Ukur keluarannya", "Pindahkan kabel merah ke B4, emitor transistornya.",
             "Hitam tetap di rel −.", cek_meter("B4", "-2"), meter=True,
             tanya="Berapa tegangan keluarannya?", satuan="V",
             jawaban=lambda m: m.r.meter("B4", "-2", "DCV"), toleransi=0.05,
             catat="Keluaran di 12 V",
             setelah="Sekitar 0,7 V di bawah basisnya: tegangan basis-emitor transistor."),
     Langkah("Guncang masukannya", "Naikkan CH1 menjadi 15 V, lalu ukur B4 lagi.",
             "Di tampilan GPP-4323: CH1, F1, 1 5, F1 (V). Kembali ke papan lewat tombol di atas.",
             semua(cek_psu(15, 0.2, atas=0.15), cek_meter("B4", "-2")), meter=True,
             tanya="Berapa keluarannya sekarang?", satuan="V",
             jawaban=lambda m: m.r.meter("B4", "-2", "DCV"), toleransi=0.05,
             ubah=pindah("B4 -5", "B5 -5", 100.0), catat="Keluaran di 15 V",
             setelah="Masukan naik 3 V, keluarannya hampir diam. Bebannya kini diganti 100 Ω di B5, "
                     "dan jalurnya terbuka di antara B4 dan B5."),
     Langkah("Ukur arus beban", "Sisipkan amperemeter: merah di B4, hitam di B5.",
             "Mulai dari batas terbesar, DCA 0,25. Kalau dimulai dari yang kecil, jarumnya bisa "
             "mentok.", cek_meter("B4", "B5", "DCA"), meter=True,
             tanya="Berapa arus bebannya?", satuan="A", jawaban=lambda m: m.meter_lab.baca(m.r),
             catat="Arus beban",
             setelah="Zener saja tidak sanggup memberi arus sebesar ini. Transistorlah yang "
                     "memikulnya."),
     Langkah("Hitung panasnya", "Sisa tegangan antara 15 V dan keluarannya menjadi panas di "
             "transistor.", "Daya = (15 V − tegangan keluaran) × arus beban.",
             semua(cek_psu(15, 0.2, atas=0.15), cek_meter("B4", "B5", "DCA")), meter=True,
             tanya="Berapa watt?", satuan="W", jawaban=_daya_q, toleransi=0.12,
             catat="Daya transistor",
             setelah="Transistor kecil seperti 2N3904 hanya kuat sekitar 0,6 W, jadi beban yang "
                     "lebih besar butuh transistor daya dan pendingin.")),
    lambda x: [f"Saat masukan naik dari 12 V ke 15 V, keluarannya "
               f"{_tulis(x['Keluaran di 12 V'], 'V')} menjadi {_tulis(x['Keluaran di 15 V'], 'V')}.",
               f"Harganya: {_tulis(x['Daya transistor'], 'W')} terbuang menjadi panas."])

DAFTAR = [OPAMP, KEDIP, PWM, REGULATOR]
