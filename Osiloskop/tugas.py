"""Tugas praktik: menyetel osiloskop sendiri sampai hasilnya benar."""

import random
from dataclasses import dataclass
from typing import Callable

import satuan
import sinyal
from klip import BAIK, RangkaianKlip
from osilo import RATA_RATA, VOLT_DIV, WAKTU_DIV


@dataclass(frozen=True)
class Tugas:
    kunci: str            # disimpan di osiloskop.json, jangan diubah
    judul: str
    uraian: str
    cara: str
    siapkan: Callable     # (o) -> (Sumber, tempat probe CH1, tempat probe CH2)
    cek: Callable         # (o, sumber) -> pesan kekurangan, atau "" jika sudah benar
    larang: tuple = ()
    tanya: str = ""       # pertanyaan angka setelah setelannya benar
    satuan: str = ""
    jawaban: Callable = None  # (sumber) -> nilai yang benar
    toleransi: float = 0.06
    setelah: str = ""     # penjelasan yang muncul setelah tugas selesai
    klip: bool = False    # klip ground bisa dipindahkan sendiri


# --- Pemeriksaan yang sering dipakai -------------------------------------

def _tinggi(o, i):
    """Tinggi gelombang di layar dalam kotak."""
    h = o.ukur(i)
    return h["Vpp"] / o.kanal[i].volt_div if h else 0.0


def _dasar(o, i=0, sedikit=2.0, banyak=8.0):
    """Kekurangan umum pada satu kanal: probe, tinggi, dan trigger."""
    k, nama = o.kanal[i], f"CH{i + 1}"
    if not k.nyala:
        return f"{nama} belum menyala. Tekan tombol {nama.replace('CH', 'CH ')}."
    if k.sambung is None:
        return f"Probe {nama} belum menempel. Seret ujungnya ke titik ukur."
    if k.redam != k.probe:
        return (f"Probe {nama} di ×{k.redam}, tetapi menunya x{k.probe}. Tekan {nama}, lalu F4 "
                "sampai sama.")
    tinggi = _tinggi(o, i)
    if tinggi < sedikit - 0.12:  # kelonggaran untuk derau dan pembulatan 8 bit
        return f"Gelombang {nama} terlalu kecil. Putar VOLTS/DIV ke kanan."
    if tinggi > banyak:
        return f"Gelombang {nama} terlalu tinggi, puncaknya terpotong. Putar VOLTS/DIV ke kiri."
    return ""


def _terpicu(o):
    if o.jalan and o.status != "Trig'd":
        return ("Gambarnya belum diam. Putar trigger LEVEL sampai tanda kecil di kanan berada di "
                "dalam gelombang.")
    return ""


def _gelombang(o, sumber, sedikit=1.5, banyak=5.0, titik=0):
    f = sumber.frekuensi(titik)
    n = 10 * o.waktu_div * f
    if n < sedikit:
        return "Gelombangnya terlalu lebar. Putar TIME/DIV ke kiri."
    if n > banyak:
        return "Gelombangnya terlalu rapat. Putar TIME/DIV ke kanan."
    return ""


def _semua(*pesan):
    return next((x for x in pesan if x), "")


# --- Persiapan -----------------------------------------------------------

def _awal(o, sumber, cocok=True, redam=10):
    """Mengatur ulang alat. cocok=True: probe di menu sudah sesuai dan Autoset."""
    o.awal()
    o.sembunyi, o.ext = False, None
    for k in o.kanal:
        k.redam, k.komp = redam, 0.0
        k.probe = redam if cocok else 1
    return sumber


def _autoset(o, sumber, kanal=(0,)):
    for i in kanal:
        o.kanal[i].nyala = True
        o.kanal[i].sambung = (sumber, i)
    o.autoset()
    o.pesan = ""


def _acak_pembangkit():
    f = random.choice((200, 500, 1000, 2000, 5000, 20000, 100000))
    vpp = random.choice((0.8, 2, 3, 5, 12))
    return sinyal.Pembangkit(sinyal.Gelombang(random.choice(("sinus", "segitiga", "kotak")), f,
                                              vpp),
                             sinyal.Gelombang("sinus", f, vpp))


def _siap_uji(o):
    return _awal(o, sinyal.Pembangkit(), cocok=False), None, None


def _cek_uji(o, sumber):
    k = o.kanal[0]
    if k.sambung is None or not isinstance(k.sambung[0], sinyal.Kompensasi):
        return "Seret ujung probe CH1 ke terminal kuning ≈2V di panel depan."
    return _semua(_dasar(o), _terpicu(o), _gelombang(o, k.sambung[0], 1, 10))


def _siap_komp(o):
    s = _awal(o, sinyal.Pembangkit())
    if o.uji:
        o.uji.atur(1000.0, 0.5)
        _autoset(o, o.uji)
    o.kanal[0].komp = random.choice((-1, 1)) * random.uniform(0.5, 0.9)
    return s, "uji", None


def _cek_komp(o, sumber):
    k = o.kanal[0]
    if k.sambung is None or not isinstance(k.sambung[0], sinyal.Kompensasi):
        return "Probe CH1 harus menempel di terminal sinyal uji."
    if k.redam != 10:
        return "Kompensasi hanya berlaku di ×10. Kembalikan sakelar probe ke ×10."
    if abs(k.komp) > 0.05:
        arah = "melonjak di awal" if k.komp > 0 else "membulat di awal"
        return f"Bagian datarnya masih {arah}. Putar sekrup kompensasi sedikit lagi."
    return _dasar(o)


def _siap_skala(o):
    s = _awal(o, _acak_pembangkit())
    k = o.kanal[0]
    k.i_volt = random.choice((3, 10))
    f = s.frekuensi(0)
    pas = next(j for j, w in enumerate(WAKTU_DIV) if 10 * w * f >= 2)
    o.i_waktu = min(max(pas + random.choice((-4, 5)), 0), len(WAKTU_DIV) - 5)
    return s, 0, None


def _siap_probe(o):
    s = _awal(o, _acak_pembangkit())
    _autoset(o, s)
    o.kanal[0].probe = 1
    o.level /= 10
    return s, 0, None


def _cek_probe(o, sumber):
    k = o.kanal[0]
    if k.redam != k.probe:
        return ("Angka volt/div masih salah. Tekan CH1, lalu F4 (Probe) sampai sama dengan "
                "sakelar di probe.")
    return _dasar(o, 0, 1.0)


def _siap_stabil(o):
    s = _awal(o, _acak_pembangkit())
    _autoset(o, s)
    o.level = random.choice((-1, 1)) * s.g[0].vpp * 0.9
    return s, 0, None


def _cek_lereng(o, sumber):
    if o.picu != "CH1":
        return "Sumber trigger harus CH1."
    if o.naik:
        return "Masih di tepi naik. MENU trigger → F4 Slope/Coupling → F1 Slope."
    return _semua(_dasar(o), _terpicu(o))


def _siap_autoset(kelas, *kanal):
    def siap(o):
        s = _awal(o, kelas())
        _autoset(o, s, kanal)
        return s, 0, 1 if 1 in kanal else None
    return siap


def _siap_tunggal(o):
    s = _awal(o, sinyal.PulsaTunggal())
    o.kanal[0].i_volt = VOLT_DIV.index(0.1)
    o.i_waktu = WAKTU_DIV.index(1e-4)
    return s, 0, None


def _cek_tunggal(o, sumber):
    if o.jalan:
        if not o.tunggal:
            return "Tekan SINGLE dulu, baru kirim pulsanya."
        if not 0.2 < o.level < 3.1:
            return "Level trigger harus di antara 0 dan 3,3 V. Putar LEVEL ke atas."
        return "Alat sedang menunggu. Sekarang tekan KIRIM PULSA di meja."
    h = o.ukur(0)
    if not h or h["Vmax"] < 2.5:
        return "Pulsanya belum tertangkap. Atur LEVEL, tekan SINGLE, lalu kirim pulsa lagi."
    if not h["+Width"] or h["+Width"] < 0.8 * o.waktu_div:
        return "Pulsanya terlalu sempit di layar. Putar TIME/DIV ke kanan."
    return ""


def _siap_riak(o):
    s = _awal(o, sinyal.Adaptor())
    _autoset(o, s)
    return s, 0, None


def _cek_riak(o, sumber):
    k = o.kanal[0]
    if k.sambung and k.sambung[1] == 1:
        return "Probe CH1 harus di titik DC, bukan di AC trafo."
    if k.kopling != "AC":
        return "Kopling masih menampilkan 12 V-nya. Tekan CH1, lalu F1 sampai muncul ~ (AC)."
    return _semua(_dasar(o), _terpicu(o), _gelombang(o, sumber, 1, 8))


def _siap_kursor(o):
    s = _awal(o, _acak_pembangkit())
    _autoset(o, s)
    return s, 0, None


def _cek_kursor(o, sumber):
    if not o.kursor or o.sumbu != "X":
        return "Tekan Cursor, dan pilih cursor waktu (X1 dan X2)."
    a, b = o.waktu_kursor()
    periode = 1 / sumber.frekuensi(0)
    if abs(abs(b - a) - periode) > 0.05 * periode:
        return (f"Jarak kedua cursor {satuan.tulis(abs(b - a), 's')}, belum satu gelombang penuh. "
                "Pilih F2 atau F3, lalu putar VARIABLE.")
    return _terpicu(o)


def _cek_ukur(o, sumber):
    if o.menu != "Measure":
        return "Tekan tombol Measure."
    if o.slot_pilih is not None:
        return "Tekan F5 untuk kembali ke daftar hasil ukur."
    if (0, "+Width") not in o.slot:
        return ("+Width CH1 belum ada di daftar. Tekan salah satu F, pilih jenis Time, lalu putar "
                "VARIABLE.")
    h = o.ukur(0)
    return "" if h and h["+Width"] else "Tampilkan sedikitnya satu pulsa penuh."


def _siap_derau(o):
    s = _awal(o, sinyal.Berderau(), redam=1)
    _autoset(o, s)
    o.kanal[0].i_volt = VOLT_DIV.index(0.02)
    o.i_waktu, o.level = WAKTU_DIV.index(1e-4), 0.0
    return s, 0, None


def _cek_derau(o, sumber):
    if o.akuisisi != "Average":
        return "Tekan Acquire, lalu F2 (Average)."
    if RATA_RATA[o.i_rata] < 16:
        return "Naikkan jumlah rata-ratanya ke 16 atau lebih dengan F2."
    return _semua(_dasar(o), _terpicu(o))


def _cek_glitch(o, sumber):
    if not o.peak:
        return "Tekan Acquire, lalu F3 (Peak-Detect) sampai On."
    if o.waktu_div < 1e-4:
        return "Pakunya jarang. Putar TIME/DIV ke kiri supaya beberapa gelombang terlihat."
    return _dasar(o)


def _siap_dua(o):
    s = _awal(o, sinyal.PenyaringRc(1000, random.choice((577.4, 1000, 1732))))
    _autoset(o, s)
    return s, 0, None


def _cek_dua(o, sumber):
    return _semua(_dasar(o, 0, 1.5), _dasar(o, 1, 1.5), _terpicu(o),
                  _gelombang(o, sumber, 1, 4))


def _cek_xy(o, sumber):
    if not o.kanal[1].nyala:
        return "Nyalakan CH2 dulu."
    if o.mode != "XY":
        return "Tekan MENU mendatar, lalu F5 (XY)."
    for i in (0, 1):
        pesan = _dasar(o, i, 2.5)
        if pesan:
            return pesan
        if abs(o.kanal[i].posisi) > 1:
            return "Bawa gambarnya ke tengah dengan kedua kenop posisi tegak."
    return ""


def _cek_fft(o, sumber):
    if not o.math or o.op != "FFT":
        return "Tekan MATH, lalu F1 sampai Operation menjadi FFT."
    if o.math_sumber != 0:
        return "Sumber FFT harus CH1. Tekan F2."
    if o.fft_div > 2600:
        return "Puncaknya berdempetan di kiri. Putar TIME/DIV ke kiri."
    if o.fft_div < 700:
        return "Sebagian puncak keluar dari layar. Putar TIME/DIV ke kanan."
    return ""


def _siap_serial(o):
    s = _awal(o, sinyal.DataSerial())
    k = o.kanal[0]
    k.i_volt, k.posisi, o.level = VOLT_DIV.index(0.1), -2.0, 1.5
    o.i_waktu, o.naik = WAKTU_DIV.index(1e-3), False
    return s, 0, None


def _cek_serial(o, sumber):
    if o.waktu_div > 3e-4:
        return "Bitnya terlalu rapat. Putar TIME/DIV ke kanan sampai satu bit terlihat jelas."
    return _semua(_dasar(o), _terpicu(o))


def _siap_alias(o):
    f = random.choice((50300, 75200, 99700))
    s = _awal(o, sinyal.Pembangkit(sinyal.Gelombang("sinus", f, 4)))
    k = o.kanal[0]
    k.i_volt, k.sambung = VOLT_DIV.index(0.1), (s, 0)
    o.i_waktu, o.sembunyi = WAKTU_DIV.index(1e-3), True
    return s, 0, None


def _siap_beban(o):
    s = _awal(o, sinyal.HambatanBesar(), redam=1)
    _autoset(o, s)
    return s, 0, None


def _cek_beban(o, sumber):
    k = o.kanal[0]
    if k.sambung is None or k.sambung[1] != 0:
        return "Probe CH1 harus di titik yang lewat 470 kΩ."
    if k.redam == 1:
        return "Probe masih di ×1, hambatannya hanya 1 MΩ. Geser sakelarnya ke ×10."
    return _semua(_dasar(o), _terpicu(o))


def _siap_pita(o):
    s = _awal(o, sinyal.Pembangkit(sinyal.Gelombang("sinus", 25e6, 4)))
    _autoset(o, s)
    return s, 0, None


def _siap_ext(o):
    s = _awal(o, sinyal.Berderau(), redam=1)
    _autoset(o, s)
    o.kanal[0].i_volt = VOLT_DIV.index(0.02)
    o.i_waktu, o.level, o.ext = WAKTU_DIV.index(1e-4), 0.08, s
    return s, 0, None


def _cek_ext(o, sumber):
    if o.picu != "Ext":
        return "Sumber trigger masih kanal. MENU trigger → F2 sampai Ext."
    if o.status != "Trig'd":
        return "Sinyal SYNC-nya 0–5 V. Putar LEVEL ke atas sampai statusnya Trig'd."
    return _dasar(o)


def _siap_klip(jenis):
    def siap(o):
        s = _awal(o, RangkaianKlip(jenis))
        for k in o.kanal:
            k.i_volt = VOLT_DIV.index(0.2)
        o.i_waktu, o.level = WAKTU_DIV.index(2.5e-4), 1.0
        return s, None, None
    return siap


def _cek_klip_baterai(o, sumber):
    if sumber.keadaan != BAIK:
        return sumber.penjelasan()[1]
    k = o.kanal[0]
    if k.sambung is None or k.sambung[1] != 0 or sumber.klip[0] != 1:
        return "Untuk R1: ujung probe CH1 di A, dan klip hitamnya di B."
    return _semua(_dasar(o), _terpicu(o))


def _cek_klip_selisih(o, sumber):
    if sumber.keadaan != BAIK:
        return sumber.penjelasan()[1]
    a, b = o.kanal
    if a.sambung is None or a.sambung[1] != 0 or b.sambung is None or b.sambung[1] != 1:
        return "Taruh ujung probe CH1 di A dan CH2 di B."
    pesan = _semua(_dasar(o, 0, 1), _dasar(o, 1, 0.5))
    if pesan:
        return pesan
    if a.volt_div != b.volt_div:
        return "Samakan VOLTS/DIV CH1 dan CH2 supaya pengurangannya mudah dibaca."
    if not o.math or o.op != "-":
        return "Tekan MATH, lalu F2 sampai CH1-CH2."
    return _terpicu(o)


DAFTAR = [
    Tugas("sinyal_uji", "Tampilkan sinyal uji",
          "Tampilkan sinyal uji 2 V dari osiloskop di layar, lewat CH1.",
          "1. Seret probe CH1 ke terminal kuning ≈2V di panel depan.\n2. Tekan CH1, lalu F4 "
          "sampai Probe x10, sama dengan sakelar di probe.\n3. Tekan Autoset.",
          _siap_uji, _cek_uji),
    Tugas("kompensasi", "Kompensasi probe",
          "Probe ini belum cocok dengan alat, jadi gelombang kotaknya cacat. Betulkan.",
          "Putar sekrup kompensasi Probe CH1 di meja sampai bagian atas gelombang rata. Seret, "
          "atau pakai roda mouse.",
          _siap_komp, _cek_komp),
    Tugas("skala", "Atur skala tanpa Autoset",
          "Tampilkan 2 sampai 5 gelombang, dengan tinggi 3 sampai 8 kotak, dan gambarnya diam.",
          "1. VOLTS/DIV CH1 mengatur tinggi.\n2. TIME/DIV mengatur kerapatan.\n3. Trigger LEVEL "
          "membuat gambarnya diam.",
          _siap_skala, lambda o, s: _semua(_dasar(o, 0, 3), _gelombang(o, s), _terpicu(o)),
          ("Autoset",)),
    Tugas("probe10", "Samakan pengaturan probe",
          "Semua tegangan terbaca 10 kali terlalu kecil. Cari penyebabnya.",
          "Sakelar di probe ×10, tetapi menunya x1. Tekan CH1, lalu F4 sampai x10.",
          _siap_probe, _cek_probe, ("Autoset",)),
    Tugas("stabil", "Hentikan gambar yang berlari",
          "Gelombangnya bergerak terus. Buat diam tanpa menekan Run/Stop.",
          "Lihat tanda kecil di tepi kanan layar: itu level trigger. Putar LEVEL sampai tandanya "
          "berada di dalam gelombang.",
          _siap_stabil, lambda o, s: _semua(
              "" if o.jalan else "Alatnya berhenti. Tekan Run/Stop supaya berjalan lagi.",
              _terpicu(o), _dasar(o)), ("Autoset", "Run/Stop")),
    Tugas("lereng", "Trigger di tepi turun",
          "Buat gambar dimulai saat sinyal sedang turun, bukan naik.",
          "1. Tekan MENU di kelompok TRIGGER.\n2. F4 (Slope/Coupling).\n3. F1 sampai panahnya "
          "turun.",
          _siap_kursor, _cek_lereng),
    Tugas("tunggal", "Tangkap satu pulsa",
          "Tombol di meja hanya mengirim satu pulsa. Tangkap pulsanya di layar.",
          "1. Putar LEVEL sampai sekitar 1,5 V.\n2. Tekan SINGLE. Statusnya menjadi Trig?.\n"
          "3. Tekan KIRIM PULSA di meja.",
          _siap_tunggal, _cek_tunggal, ("Autoset",)),
    Tugas("riak", "Lihat riak adaptor",
          "Adaptor ini 12 V DC, tetapi ada riak kecil di atasnya. Perbesar riaknya sampai jelas.",
          "1. Tekan CH1, lalu F1 sampai kopling AC (~). Tegangan 12 V-nya hilang.\n2. Putar "
          "VOLTS/DIV ke kanan.\n3. Atur LEVEL di dalam riaknya.",
          _siap_riak, _cek_riak, tanya="Berapa Vpp riaknya?", satuan="V",
          jawaban=lambda s: s.riak, toleransi=0.15),
    Tugas("cursor", "Ukur periode dengan cursor",
          "Letakkan kedua cursor berjarak tepat satu gelombang.",
          "1. Tekan Cursor.\n2. F2 memilih X1, F3 memilih X2.\n3. Putar VARIABLE untuk "
          "menggesernya. Selisihnya tertulis di samping F4.",
          _siap_kursor, _cek_kursor),
    Tugas("measure", "Tampilkan lebar pulsa",
          "Tampilkan hasil ukur +Width untuk CH1 di menu Measure.",
          "1. Tekan Measure.\n2. Tekan F di baris yang ingin diganti.\n3. F3 sampai Time, putar "
          "VARIABLE sampai +Width.\n4. F5 untuk kembali.",
          _siap_autoset(sinyal.Pwm, 0), _cek_ukur),
    Tugas("derau", "Bersihkan sinyal berderau",
          "Sinyal sensor ini tertutup derau. Bersihkan dengan rata-rata.",
          "Tekan Acquire, lalu F2 (Average) beberapa kali sampai 16 atau lebih.",
          _siap_derau, _cek_derau),
    Tugas("glitch", "Temukan paku yang tersembunyi",
          "Di jam digital ini ada paku yang sangat sempit. Di mode Normal ia hampir selalu "
          "terlewat.",
          "Tekan Acquire, lalu F3 (Peak-Detect) sampai On. Perhatikan bagian bawah gelombang.",
          _siap_autoset(sinyal.Glitch, 0), _cek_glitch),
    Tugas("dua_kanal", "Dua kanal dan beda fase",
          "Tampilkan masukan dan keluaran penyaring RC bersamaan, lalu ukur beda fasenya.",
          "1. Seret probe CH2 ke titik Keluaran.\n2. Tekan CH2, lalu Autoset.\n3. Hitung geseran "
          "kedua gelombang: geseran ÷ satu periode × 360°.",
          _siap_dua, _cek_dua, tanya="Berapa derajat CH2 tertinggal?", satuan="°",
          jawaban=lambda s: s.beda_fase, toleransi=0.2),
    Tugas("xy", "Gambar X-Y",
          "Tampilkan CH1 terhadap CH2. Elips berarti ada beda fase.",
          "1. Tekan MENU di kelompok HORIZONTAL, lalu F5 (XY).\n2. Bawa gambarnya ke tengah "
          "dengan kedua kenop posisi tegak.\n3. Besarkan dengan VOLTS/DIV.",
          _siap_autoset(sinyal.PenyaringRc, 0, 1), _cek_xy),
    Tugas("fft", "Uraikan nada dengan FFT",
          "Sinyal ini campuran tiga nada. Pakai FFT untuk menemukannya.",
          "1. Tekan MATH, lalu F1 sampai FFT.\n2. Putar TIME/DIV sampai tertulis FFT 1kHz di "
          "bawah layar.\n3. Setiap puncak adalah satu nada: hitung kotaknya dari kiri.",
          _siap_autoset(sinyal.Campuran, 0), _cek_fft,
          tanya="Berapa frekuensi puncak kedua dari kiri?", satuan="Hz",
          jawaban=lambda s: s.NADA[1][0], toleransi=0.1),
    Tugas("serial", "Ukur kecepatan data serial",
          "Perbesar data serial ini, lalu ukur lama satu bit.",
          "1. Putar TIME/DIV sampai 100 µs per kotak.\n2. Cari pulsa yang paling sempit: itu satu "
          "bit.\n3. Kecepatannya (baud) = 1 ÷ lama satu bit.",
          _siap_serial, _cek_serial, tanya="Berapa lama satu bit?", satuan="s",
          jawaban=lambda s: 1 / s.BAUD, toleransi=0.12),
    Tugas("alias", "Bongkar gelombang palsu",
          "Layar menampilkan gelombang pelan, tetapi frekuensi aslinya jauh lebih tinggi. Temukan "
          "yang sebenarnya.",
          "Pada 1 ms per kotak, alat hanya mengambil 25 ribu titik per detik. Putar TIME/DIV ke "
          "kanan terus sampai bentuknya tidak berubah-ubah lagi dan 2 sampai 8 gelombang terlihat.",
          _siap_alias, lambda o, s: _semua(_dasar(o), _gelombang(o, s, 1.5, 8), _terpicu(o)),
          ("Autoset",), "Berapa frekuensi sebenarnya?", "Hz",
          lambda s: s.frekuensi(0), 0.08,
          "Gelombang palsu (aliasing) muncul saat titik yang diambil terlalu jarang. Penghitung "
          "frekuensi di bawah layar tetap benar, jadi bandingkan selalu."),
    Tugas("beban", "Probe yang membebani rangkaian",
          "Sinyalnya seharusnya kotak yang tajam, tetapi di layar mengecil dan membulat. Cari "
          "penyebabnya.",
          "Di ×1, hambatan probe hanya 1 MΩ dan kapasitasnya besar. Geser sakelar Probe CH1 ke "
          "×10, samakan menunya, lalu perbesar lagi dengan VOLTS/DIV. Tekan FORCE "
          "supaya level trigger ikut menyesuaikan.",
          _siap_beban, _cek_beban, tanya="Berapa Vpp sekarang?", satuan="V",
          jawaban=lambda s: 4 * 10 / 10.47, toleransi=0.08,
          setelah="Di ×10 hambatan probe menjadi 10 MΩ dan kapasitasnya lebih kecil. Pakai ×10 "
                  "sebagai kebiasaan, dan ×1 hanya untuk sinyal yang sangat kecil."),
    Tugas("pita", "Batas 25 MHz",
          "Pembangkitnya disetel tepat 4 Vpp, tetapi 25 MHz. Berapa yang ditunjukkan alat ini?",
          "Tampilkan beberapa gelombang setinggi mungkin, lalu hitung Vpp-nya di layar.",
          _siap_pita, lambda o, s: _semua(_dasar(o, 0, 2.5), _gelombang(o, s, 1, 6), _terpicu(o)),
          tanya="Berapa Vpp yang terbaca di layar?", satuan="V", jawaban=lambda s: 2.72,
          toleransi=0.09,
          setelah="Di batas frekuensinya, alat hanya menunjukkan sekitar 70% dari tegangan "
                  "sebenarnya. Untuk hasil yang teliti, ukur sinyal sampai sekitar 5 MHz saja."),
    Tugas("ext", "Trigger dari luar",
          "Sinyal kecil ini terlalu berderau untuk dipakai sebagai trigger. Pembangkitnya punya "
          "keluaran SYNC yang bersih, sudah tersambung ke EXT TRIG.",
          "1. Tekan MENU trigger, lalu F2 sampai Source Ext.\n2. Putar LEVEL ke atas sampai "
          "statusnya Trig'd.",
          _siap_ext, _cek_ext, ("Autoset",),
          setelah="EXT TRIG berguna saat sinyal yang dilihat terlalu kecil, berderau, atau "
                  "berubah-ubah."),
    Tugas("klip_baterai", "Ukur R1 dengan memindahkan klip",
          "Rangkaian ini memakai baterai, jadi tidak terhubung ke tanah. Ukur tegangan di R1 saja, "
          "dengan satu probe.",
          "Seret ujung probe CH1 ke A, dan klip hitamnya ke B. Karena rangkaiannya mengambang, B "
          "boleh menjadi 0 V.",
          _siap_klip("baterai"), _cek_klip_baterai, tanya="Berapa Vpp di R1?", satuan="V",
          jawaban=lambda s: 5.0, toleransi=0.08, klip=True),
    Tugas("klip_selisih", "Ukur R1 dengan CH1−CH2",
          "Kali ini C sudah terhubung ke tanah, jadi klip di B akan merusak rangkaian. Ukur R1 "
          "dengan dua probe.",
          "1. Ujung CH1 ke A, ujung CH2 ke B. Klip hitamnya di C, atau tidak dipasang.\n2. Nyalakan "
          "CH2 dan samakan VOLTS/DIV.\n3. Tekan MATH, lalu F2 sampai CH1-CH2.",
          _siap_klip("bumi"), _cek_klip_selisih, tanya="Berapa Vpp di R1 (gelombang merah)?",
          satuan="V", jawaban=lambda s: 5.0, toleransi=0.1, klip=True,
          setelah="Cara ini aman untuk semua rangkaian yang terhubung ke tanah, karena tidak ada "
                  "klip yang menyentuh titik bertegangan."),
]
KUNCI = {t.kunci: t for t in DAFTAR}
