"""Materi SFG-2110: jalur pelajaran, tugas terpandu, bagian panel, dan misi alat asli."""

import math
import random
from dataclasses import dataclass
from typing import Callable

import satuan
from misi import Misi, periksa_angka  # noqa: F401  (dipakai halaman misi)
from osilo import VOLT_DIV, WAKTU_DIV
from pelajaran import Pelajaran
from rangkaian import Bagian, Papan
from sfg import KotakRangkaian, SinyalLuar


# --- Bagian panel --------------------------------------------------------

BAGIAN = {
    "layar": ("layar angka", "Menampilkan frekuensi atau duty cycle. Tegangannya tidak ditampilkan."),
    "WAVE": ("tombol WAVE", "Memilih sinus, kotak, atau segitiga."),
    "SHIFT": ("tombol SHIFT", "Ditekan sebelum tombol lain untuk memakai fungsi bertulisan biru."),
    "7": ("tombol 7, DUTY", "Dengan SHIFT: mengatur duty cycle gelombang kotak."),
    "8": ("tombol 8, −20dB", "Dengan SHIFT: tegangan keluaran menjadi sepersepuluhnya."),
    "9": ("tombol 9, TTL", "Dengan SHIFT: menyalakan keluaran TTL/CMOS."),
    "6": ("tombol 6, STORE", "Dengan SHIFT: menyimpan setelan ke memori 0 sampai 9."),
    "3": ("tombol 3, RECALL", "Dengan SHIFT: memanggil setelan dari memori."),
    "2": ("tombol 2, DEFAULT", "Dengan SHIFT: kembali ke sinus 10 kHz."),
    "MHz": ("tombol MHz", "Mengakhiri angka dalam megahertz. Dengan SHIFT: menghapus satu angka."),
    "kHz": ("tombol kHz", "Mengakhiri angka dalam kilohertz."),
    "Hz": ("tombol Hz/%", "Mengakhiri angka dalam hertz, atau persen saat mengatur duty."),
    "edit": ("kenop besar", "Mengubah angka yang ditunjuk kursor."),
    "5": ("tombol 5, SWEEP", "Dengan SHIFT: frekuensi menyapu sendiri dari awal sampai akhir."),
    ".": ("tombol titik, AM", "Dengan SHIFT: tinggi gelombang naik-turun mengikuti pemodulasi."),
    "4": ("tombol 4, FM", "Dengan SHIFT: frekuensi naik-turun mengikuti pemodulasi."),
    "0": ("tombol 0, EXT MOD", "Dengan SHIFT: pemodulasinya diambil dari colokan di panel "
                               "belakang."),
    "1": ("tombol 1, COUNTER", "Dengan SHIFT: mengukur frekuensi sinyal di COUNTER INPUT."),
    "kursor": ("tombol kursor", "Memindahkan angka yang akan diubah kenop besar."),
    "ampl": ("kenop AMPL", "Mengatur tegangan. Ditarik: 10 kali lebih kecil."),
    "offset": ("kenop OFFSET", "Ditarik lalu diputar: menggeser gelombang ke atas atau ke bawah."),
    "cmos": ("kenop TTL/CMOS", "Ditekan: TTL. Ditarik: CMOS, tingginya bisa diatur 4 sampai 15 V."),
    "span": ("kenop SWEEP SPAN", "Lebar sweep, 1 sampai 100 kali. Saat FM: simpangannya. Ditarik "
                                 "saat AM: kedalamannya."),
    "waktu": ("kenop SWEEP TIME", "Lama satu sapuan, 1 sampai 30 detik. Ditekan: LIN. Ditarik: "
                                  "LOG."),
    "counter": ("COUNTER INPUT", "Masukan penghitung frekuensi, paling besar 30 V rms."),
    "keluar": ("OUTPUT 50Ω", "Keluaran utama untuk sinus, kotak, dan segitiga."),
    "keluar_ttl": ("TTL/CMOS OUTPUT", "Gelombang kotak untuk rangkaian digital."),
    "POWER": ("tombol POWER", "Menyalakan dan mematikan alat."),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "SHIFT": "SHIFT", "MHz": "MHz", "kHz": "kHz", "Hz/%": "Hz", "tombol kursor": "kursor",
    "kenop besar": "edit", "AMPL": "ampl", "SHIFT 8": "8", "WAVE": "WAVE", "duty cycle": "7",
    "offset": "offset", "TTL/CMOS OUTPUT": "keluar_ttl", "OUTPUT": "keluar", "SHIFT 6": "6",
    "SHIFT 3": "3", "SHIFT 5": "5", "SWEEP SPAN": "span", "SWEEP TIME": "waktu", "SHIFT 1": "1",
    "COUNTER INPUT": "counter", "AM": ".", "FM": "4",
}


# --- Pelajaran -----------------------------------------------------------

DAFTAR = [
    Pelajaran("panel", "Mengenal panel SFG-2110",
              "Pembangkit fungsi membuat sinyal, lalu osiloskop memperlihatkannya.\n\nTulisan biru "
              "di atas tombol dipakai dengan menekan SHIFT lebih dulu. Contoh: SHIFT lalu 7 untuk "
              "duty cycle.\n\nLima kenop kecil punya dua letak: ditekan "
              "dan ditarik. Tulisan jingga berlaku saat ditarik, tulisan gelap saat ditekan. Di "
              "simulator, klik untuk menarik, seret untuk memutar.\n\nSFG-2010 tidak punya SWEEP, AM, "
              "FM, dan COUNTER. Pelajaran lainnya berlaku untuk keduanya.",
              "kenali", target=10),
    Pelajaran("frek", "Mengisi frekuensi",
              "Ketik angkanya, lalu akhiri dengan MHz, kHz, atau Hz/%.\n\n1 . 5 kHz = 1500 Hz\n\n"
              "Salah ketik? SHIFT lalu MHz menghapus satu angka.\n\nUntuk mengubah sedikit, pilih "
              "angkanya dengan tombol kursor, lalu putar kenop besar.", "praktik",
              ("awal", "ketik", "kenop")),
    Pelajaran("tegangan", "Mengatur tegangan",
              "Layar SFG tidak menampilkan tegangan. Putar AMPL sambil melihat osiloskop.\n\nUntuk "
              "sinyal kecil, pakai −20 dB: tegangannya menjadi sepersepuluh. Ada dua: SHIFT 8, dan "
              "menarik kenop AMPL. Keduanya bersama membuat seperseratus.", "praktik",
              ("ampl", "redam", "redam2")),
    Pelajaran("bentuk", "Bentuk gelombang dan duty",
              "WAVE berganti sinus, kotak, segitiga.\n\nDuty cycle hanya untuk gelombang kotak, 20 "
              "sampai 80%, dari 2 Hz sampai 1 MHz. Di luar itu muncul duty-Err.\n\nSegitiga paling "
              "tinggi 1 MHz. Lebih dari itu muncul FrEq-Err2.", "praktik",
              ("kotak", "duty", "segitiga")),
    Pelajaran("offset", "Offset dan puncak terpotong",
              "Offset menggeser seluruh gelombang. Tarik kenopnya dulu, baru putar.\n\nTegangan "
              "keluaran, termasuk offsetnya, dibatasi ±10 V tanpa beban. Jika lebih, puncaknya "
              "terpotong rata.", "praktik", ("offset", "potong")),
    Pelajaran("beban", "Kenapa tegangannya turun setengah",
              "Hambatan keluaran SFG adalah 50 Ω. Beban 50 Ω membagi tegangannya menjadi dua.\n\n"
              "Osiloskop punya hambatan 1 MΩ, jadi hampir tidak membebani. Karena itu maksimumnya "
              "20 Vpp di osiloskop saja, tetapi 10 Vpp dengan beban 50 Ω.", "praktik",
              ("beban",)),
    Pelajaran("ttl", "Keluaran TTL dan CMOS",
              "Rangkaian digital membutuhkan gelombang kotak dari 0 V ke atas. Ambil dari TTL/CMOS "
              "OUTPUT, bukan dari OUTPUT.\n\nKenopnya ditekan: TTL, tingginya tetap. Ditarik: CMOS, "
              "bisa diatur 4 sampai 15 V. Periksa tegangan yang dibutuhkan rangkaiannya dulu.",
              "praktik", ("ttl", "cmos")),
    Pelajaran("memori", "Menyimpan setelan",
              "SHIFT 6 lalu angka 0–9 menyimpan. SHIFT 3 lalu angkanya memanggil lagi.\n\nYang "
              "tersimpan hanya yang diatur lewat tombol. Letak kenop AMPL dan OFFSET tidak bisa "
              "berubah sendiri.", "praktik", ("memori",)),
    Pelajaran("sweep", "Sweep: frekuensi yang bergerak",
              "SHIFT 5 membuat frekuensi naik sendiri, lalu mengulang dari awal.\n\nAwalnya "
              "frekuensi yang tertulis di layar. SWEEP SPAN mengatur berapa kali lipat akhirnya (1 "
              "sampai 100), SWEEP TIME mengatur lamanya (1 sampai 30 detik).\n\nLIN naik sama "
              "banyak tiap detik. LOG naik sama kali lipat tiap detik, cocok untuk menguji tapis.",
              "praktik", ("sweep_lin", "sweep_log", "sweep_tapis")),
    Pelajaran("modulasi", "AM dan FM",
              "Modulasi menitipkan sinyal lambat (400 Hz) pada sinyal cepat. Begitulah radio "
              "bekerja.\n\nAM mengubah tingginya. Kedalamannya diatur SWEEP SPAN yang ditarik.\n\n"
              "FM mengubah frekuensinya. Simpangannya diatur SWEEP SPAN yang ditekan, paling besar "
              "±50 kHz. Frekuensi tengahnya harus 300 kHz sampai 9,7 MHz.\n\nSweep, AM, dan FM "
              "tidak bisa menyala bersamaan.", "praktik", ("am", "fm")),
    Pelajaran("counter", "Mengukur frekuensi dari luar",
              "SHIFT 1 mengubah SFG menjadi penghitung frekuensi untuk sinyal di COUNTER INPUT.\n\n"
              "Kenop besar mengatur gate time. Makin lama menghitung, makin banyak angkanya: 0,01 "
              "sampai 10 detik.\n\nPaling besar 30 V rms. Jangan pernah menyambungkannya ke listrik "
              "PLN.", "praktik", ("counter", "gerbang")),
    Pelajaran("setel", "Menyetel dari permintaan",
              "Urutan yang aman: bentuk, frekuensi, duty, lalu tegangan dan offset sambil melihat "
              "osiloskop.\n\nTekan Autoset setelah sinyalnya banyak berubah.", "setel",
              ("campur",), 5),
    Pelajaran("misteri", "Menguji rangkaian misterius",
              "Masukkan sinyal yang Anda tahu, lalu bandingkan keluarannya.\n\nCH1 di masukan, CH2 "
              "di keluaran. Ubah frekuensinya perlahan dan lihat kapan CH2 mengecil.\n\nPenguat: "
              "pakai sinyal kecil dulu, supaya puncaknya tidak terpotong.", "misteri", target=3),
    Pelajaran("akhir", "Ujian akhir",
              "Sepuluh permintaan campuran. Semuanya sudah pernah Anda latih.", "setel",
              ("campur",), 10),
]


# --- Tugas terpandu ------------------------------------------------------

@dataclass(frozen=True)
class Tugas:
    kunci: str            # disimpan di pembangkit.json, jangan diubah
    judul: str
    uraian: str
    cara: str
    siapkan: Callable     # (o) -> (Sumber, tempat CH1, tempat CH2)
    cek: Callable         # (o, Meja) -> kekurangannya, atau ""
    tanya: str = ""
    satuan: str = ""
    jawaban: Callable = None
    toleransi: float = 0.08
    setelah: str = ""
    larang: tuple = ()


def _siap(bentuk="sinus", f=1e4, vpp=4.0, duty=50, volt=1.0, waktu=2.5e-5, beban=False, dua=None,
          posisi=0.0):
    """Meja awal: SFG dengan setelan ini, CH1 di OUTPUT."""
    def siap(o):
        m, g = o.meja, o.meja.sfg
        g.nyala = True
        g.awal()
        g.bentuk, g.f, g.duty = bentuk, round(f * 10), duty
        g.ampl_tarik = g.offset_tarik = g.cmos_tarik = g.span_tarik = g.waktu_tarik = False
        g.am_dalam, g.gerbang = 0.0, 1
        g.atur("span", 0.0)
        g.atur("waktu", 0.5)
        g.atur("offset", 0.0)
        g.atur("cmos", 0.0)
        g.atur("ampl", (vpp / 20 - 0.02) / 0.98)
        g.detak(g.kini + 10)
        m.beban, m.kotak = beban, None
        m.ganti_luar(None)
        o.awal()
        for i, k in enumerate(o.kanal):
            k.redam, k.probe, k.komp = 1, 1, 0.0
            k.nyala = i == 0 or dua is not None
            k.i_volt = VOLT_DIV.index(volt)
        o.kanal[0].posisi = posisi if dua is None else 1.0
        o.kanal[1].posisi = -3.0
        o.i_waktu = WAKTU_DIV.index(waktu)
        return m, 0, dua
    return siap


def _f(g, hertz):
    return abs(g.frek - hertz) <= max(0.1, 0.002 * hertz)


def _volt(m, sasaran, toleransi=0.08):
    x = m.sfg.vpp * m.bagian
    if abs(x - sasaran) <= toleransi * sasaran:
        return ""
    return f"Tegangannya masih {'terlalu besar' if x > sasaran else 'terlalu kecil'}."


def _cek_awal(o, m):
    g = m.sfg
    return "" if (g.bentuk, g.f, g.redam, g.ttl) == ("sinus", 100_000, False, False) else (
        "Belum kembali ke setelan awal. Tekan SHIFT, lalu 2.")


def _cek_ketik(o, m):
    if _f(m.sfg, 2500):
        return ""
    return ("Satuannya keliru." if _f(m.sfg, 2.5) or _f(m.sfg, 2.5e6) else
            "Frekuensinya belum 2,5 kHz.")


def _cek_kenop(o, m):
    g = m.sfg
    return "" if g.f == 53_000 else f"Sekarang {g.frek:g} Hz, seharusnya 5300 Hz."


def _cek_redam2(o, m):
    g = m.sfg
    if not (g.redam and g.ampl_tarik):
        return "Pakai kedua peredamnya: SHIFT 8, dan klik kenop AMPL untuk menariknya."
    return _volt(m, 0.05, 0.12)


def _cek_kotak(o, m):
    g = m.sfg
    return "Pilih gelombang kotak dengan WAVE." if g.bentuk != "kotak" else (
        "" if _f(g, 1000) else "Frekuensinya belum 1 kHz.")


def _cek_duty(o, m):
    g = m.sfg
    if g.bentuk != "kotak" or not _f(g, 1000):
        return "Mulai dari gelombang kotak 1 kHz."
    return "" if g.duty == 25 else f"Duty-nya {g.duty}%, seharusnya 25%."


def _cek_segitiga(o, m):
    g = m.sfg
    if g.bentuk != "segitiga":
        return "Pilih segitiga dengan WAVE."
    return "" if g.f == 10_000_000 else "Coba ketik 3 MHz dan lihat apa yang terjadi."


def _cek_offset(o, m):
    g = m.sfg
    if not g.offset_tarik:
        return "Klik kenop OFFSET untuk menariknya."
    if abs(g.offset_volt - 3) > 0.25:
        return "Titik tengah gelombangnya belum di +3 V."
    return _volt(m, 4.0) or ("" if o.kanal[0].kopling == "DC" else
                             "Kopling osiloskopnya harus DC.")


def _cek_potong(o, m):
    if not m.sfg.offset_tarik:
        return "Tarik kenop OFFSET dulu."
    return "" if m.sfg.terpotong else "Belum terpotong. Besarkan AMPL atau offsetnya."


def _cek_beban(o, m):
    return "" if m.beban else "Pasang beban 50 Ω di sebelah kanan."


def _cek_ttl(o, m):
    g = m.sfg
    if not g.ttl_hidup:
        return "Keluaran TTL belum menyala. Tekan SHIFT, lalu 9."
    if o.kanal[1].sambung is None or o.kanal[1].sambung[1] != 1:
        return "Seret kabel CH2 ke TTL/CMOS OUTPUT."
    return "Kenop TTL/CMOS masih ditarik. Klik untuk menekannya." if g.cmos_tarik else ""


def _cek_cmos(o, m):
    g = m.sfg
    if not g.cmos_tarik:
        return "Tarik kenop TTL/CMOS supaya menjadi CMOS."
    if not g.ttl_hidup:
        return "Keluaran TTL/CMOS belum menyala. Tekan SHIFT, lalu 9."
    if abs(g.cmos_volt - 12) > 0.5:
        return f"Tingginya masih {g.cmos_volt:.1f} V, seharusnya 12 V.".replace(".", ",", 1)
    return ""


def _cek_memori(o, m):
    g = m.sfg
    isi = g.memori.get("5")
    if not isi or isi[0] != "kotak" or abs(isi[1] - 7500) > 15 or isi[2] != 40:
        return "Buat kotak 750 Hz, duty 40%, lalu simpan ke nomor 5."
    if (g.bentuk, g.f) == ("kotak", isi[1]) and g.duty == 40 and o.meja_kembali:
        return ""
    o.meja_kembali = o.meja_kembali or (g.bentuk, g.f) == ("sinus", 100_000)
    return ("Sudah tersimpan. Sekarang SHIFT 2 untuk mengosongkan, lalu tekan Periksa."
            if not o.meja_kembali else "Sekarang panggil lagi: SHIFT 3, lalu 5.")


def _siap_memori(o):
    o.meja_kembali = False
    o.meja.sfg.memori.pop("5", None)
    return _siap()(o)


def _tinggi_ttl(m):
    return m.sfg.cmos_volt


def _cek_sweep_lin(o, m):
    g = m.sfg
    if g.modus != "sweep":
        return "SWEEP belum menyala. Tekan SHIFT, lalu 5."
    if g.waktu_tarik:
        return "Kenop SWEEP TIME masih ditarik (LOG). Klik untuk menekannya."
    if not 8 <= g.rasio <= 12.5:
        return (f"Sapuannya sampai {satuan.tulis(g.f_akhir, 'Hz', 2)}. Putar SWEEP SPAN sampai "
                "sekitar 10 kHz.")
    return ""


def _cek_sweep_log(o, m):
    g = m.sfg
    if g.modus != "sweep":
        return "SWEEP belum menyala. Tekan SHIFT, lalu 5."
    if not g.waktu_tarik:
        return "Tarik kenop SWEEP TIME supaya menjadi LOG."
    if g.rasio < 80:
        return "Putar SWEEP SPAN sampai MAX."
    return "" if g.lama_sweep >= 9 else "Sapuannya terlalu cepat. Putar SWEEP TIME ke arah SLOW."


def _siap_tapis(o):
    """Tapis lolos rendah 1,5 kHz di antara OUTPUT dan CH2."""
    hasil = _siap(f=200, vpp=4.0, volt=1.0, waktu=5e-4, dua=2)(o)
    r, c = 1010.0, 1e-7
    o.meja.kotak = KotakRangkaian(
        Papan([Bagian("R", ("GEN", "B2"), r), Bagian("C", ("B2", "-2"), c)]),
        respon=lambda f: 1 / (1 + 2j * math.pi * f * c * (r + 50)))
    return hasil


def _cek_tapis(o, m):
    g = m.sfg
    if g.modus != "sweep":
        return "SWEEP belum menyala. Tekan SHIFT, lalu 5."
    if g.f_akhir < 5000:
        return (f"Sapuannya baru sampai {satuan.tulis(g.f_akhir, 'Hz', 2)}. Lebarkan sampai "
                "sedikitnya 5 kHz.")
    return ""


def _cek_am(o, m):
    g = m.sfg
    if g.modus != "am":
        return "AM belum menyala. Tekan SHIFT, lalu titik."
    if not g.span_tarik:
        return "Tarik kenop SWEEP SPAN. Dalam keadaan ditekan, kenop itu mengatur FM."
    if not 0.42 <= g.am_dalam <= 0.58:
        return f"Kedalamannya {100 * g.am_dalam:.0f}%, seharusnya sekitar 50%."
    return ""


def _cek_fm(o, m):
    g = m.sfg
    if g.modus != "fm":
        return ("FM hanya bisa di 300 kHz sampai 9,7 MHz. Isi 1 MHz dulu, baru SHIFT 4."
                if g.f < 3_000_000 else "FM belum menyala. Tekan SHIFT, lalu 4.")
    if not _f(g, 1e6):
        return "Frekuensi tengahnya belum 1 MHz."
    if g.span_tarik:
        return "Tekan kenop SWEEP SPAN. Dalam keadaan ditarik, kenop itu mengatur AM."
    return "" if g.fm_simpang >= 0.9 else "Putar SWEEP SPAN sampai MAX, supaya simpangannya ±50 kHz."


def _siap_counter(o):
    hasil = _siap()(o)
    o.meja.ganti_luar(SinyalLuar(random.choice((4837.0, 31738.6, 128450.0, 2.4576e6)), True))
    return hasil


def _cek_counter(o, m):
    g = m.sfg
    if m.luar is None or m.luar.tujuan != "counter":
        return "Klik COUNTER di kotak Sinyal luar, supaya kabelnya masuk ke COUNTER INPUT."
    return "" if g.hitung else "Counter belum menyala. Tekan SHIFT, lalu 1."


def _siap_gerbang(o):
    hasil = _siap_counter(o)
    o.meja.luar.rahasia = False
    o.meja.sambung_luar("counter")
    o.meja.sfg.hitung = True
    o.meja.sfg.gerbang = 0
    return hasil


def _cek_gerbang(o, m):
    if not m.sfg.hitung:
        return "Counter harus tetap menyala. Tekan SHIFT, lalu 1."
    return "" if m.sfg.gerbang >= 2 else "Putar kenop besar ke kanan sampai gate time 1 detik."


TUGAS = [
    Tugas("awal", "Kembali ke setelan awal",
          "SFG ini terakhir dipakai orang lain. Kembalikan ke setelan awalnya.",
          "Tekan SHIFT, lalu 2 (DEFAULT). Layar menampilkan “done”, lalu 10.0000 kHz.",
          _siap("segitiga", 43210, 6.0, waktu=1e-5), _cek_awal,
          setelah="Mulailah selalu dari sini, supaya tidak ada −20 dB atau TTL yang tertinggal."),
    Tugas("ketik", "Ketik 2,5 kHz", "Buat frekuensinya 2,5 kHz.",
          "Tekan 2 . 5 kHz. Jika salah ketik, SHIFT lalu MHz menghapus satu angka.",
          _siap(waktu=1e-4), _cek_ketik, "Berapa periodenya di osiloskop?", "s",
          lambda m: 1 / m.sfg.frek,
          setelah="Periode = 1 ÷ frekuensi = 400 µs."),
    Tugas("kenop", "Geser sedikit dengan kenop",
          "Ubah 5000 Hz menjadi 5300 Hz tanpa mengetik angka baru.",
          "Tekan kursor kiri sampai angka ratusan berkedip, lalu putar kenop besar tiga langkah ke "
          "kanan.", _siap(f=5000, waktu=1e-4), _cek_kenop,
          setelah="Cara ini berguna saat mencari frekuensi potong atau resonansi."),
    Tugas("ampl", "Buat 6 Vpp", "Atur tegangannya menjadi 6 Vpp.",
          "Seret kenop AMPL sambil melihat osiloskop. Pada 1 V/div, 6 Vpp tingginya 6 kotak. Roda "
          "mouse mengubahnya sedikit demi sedikit.", _siap(vpp=2.0),
          lambda o, m: _volt(m, 6.0),
          setelah="SFG tidak menampilkan tegangan, jadi osiloskop yang menjadi acuan."),
    Tugas("redam", "Sinyal 200 mV", "Kecilkan sinyal 2 Vpp ini menjadi 200 mVpp dengan satu cara.",
          "Tekan SHIFT, lalu 8. Lampu −20dB menyala. Perbesar gambarnya dengan VOLTS/DIV.",
          _siap(vpp=2.0, volt=0.5), lambda o, m: _volt(m, 0.2, 0.1),
          "Berapa Vpp yang terbaca sekarang?", "V", lambda m: m.sfg.vpp * m.bagian,
          setelah="−20 dB berarti dibagi 10."),
    Tugas("redam2", "Sinyal 50 mV", "Buat 50 mVpp, memakai kedua peredamnya.",
          "SHIFT 8, lalu klik kenop AMPL untuk menariknya. Atur AMPL sampai 50 mVpp.",
          _siap(vpp=4.0), _cek_redam2,
          setelah="Dua kali −20 dB = −40 dB, yaitu dibagi 100."),
    Tugas("kotak", "Gelombang kotak 1 kHz", "Buat gelombang kotak 1 kHz.",
          "WAVE sampai lambang kotak menyala, lalu 1 kHz.", _siap(waktu=2.5e-4), _cek_kotak),
    Tugas("duty", "Duty cycle 25%", "Buat gelombang kotak 1 kHz yang tinggi hanya 25% waktunya.",
          "SHIFT 7, lalu 2 5 Hz/%. Lampu DUTY padam sendiri setelah 5 detik.",
          _siap("kotak", 1000, waktu=2.5e-4), _cek_duty, "Berapa lama bagian tingginya?", "s",
          lambda m: m.sfg.duty / 100 / m.sfg.frek, setelah="25% dari 1 ms = 250 µs."),
    Tugas("segitiga", "Batas segitiga", "Coba buat segitiga 3 MHz.",
          "WAVE sampai segitiga menyala, lalu 3 MHz. Baca pesan di layarnya.", _siap(waktu=2.5e-7),
          _cek_segitiga,
          setelah="FrEq-Err2 berarti segitiga paling tinggi 1 MHz, dan frekuensinya dipaksa ke "
                  "sana."),
    Tugas("offset", "Naikkan 3 V", "Buat sinus 4 Vpp yang titik tengahnya di +3 V.",
          "Klik kenop OFFSET untuk menariknya, lalu putar ke kanan sampai gelombangnya naik 3 kotak.",
          _siap(vpp=4.0, volt=1.0, posisi=-3.0), _cek_offset, setelah="Sinyalnya sekarang +1 sampai +5 V, "
          "cocok untuk masukan yang tidak boleh negatif."),
    Tugas("potong", "Puncak yang terpotong",
          "Naikkan AMPL dan OFFSET sampai puncak gelombangnya terpotong rata.",
          "Tarik OFFSET, putar jauh ke kanan, lalu besarkan AMPL. Atur VOLTS/DIV supaya semuanya "
          "terlihat.", _siap(vpp=10.0, volt=5.0), _cek_potong,
          "Di berapa volt puncaknya terpotong?", "V", lambda m: 10.0 * m.bagian,
          setelah="Batasnya ±10 V tanpa beban, dan ±5 V dengan beban 50 Ω."),
    Tugas("beban", "Pasang beban 50 Ω", "Sekarang 8 Vpp. Pasang bebannya dan lihat perubahannya.",
          "Klik Pasang di kotak Beban 50 Ω.", _siap(vpp=8.0, volt=2.0), _cek_beban,
          "Berapa Vpp yang terbaca sekarang?", "V", lambda m: m.sfg.vpp * m.bagian,
          setelah="50 Ω di dalam SFG dan 50 Ω beban membagi tegangannya sama besar."),
    Tugas("ttl", "Sinyal untuk rangkaian digital",
          "Nyalakan keluaran TTL dan lihat di CH2, sementara OUTPUT tetap sinus.",
          "SHIFT 9, lalu seret kabel CH2 ke TTL/CMOS OUTPUT. Tekan CH2 di osiloskop jika "
          "gambarnya belum muncul.", _siap(f=1000, waktu=2.5e-4, volt=2.0), _cek_ttl,
          "Berapa tinggi gelombang TTL-nya?", "V", _tinggi_ttl, 0.12,
          "Tinggi TTL sedikitnya 3 V dan tidak ikut berubah saat AMPL diputar."),
    Tugas("cmos", "CMOS 12 V", "Rangkaian digital ini bekerja di 12 V. Siapkan sinyalnya.",
          "Klik kenop TTL/CMOS untuk menariknya, lalu putar sampai CH2 setinggi 12 V.",
          _siap("kotak", 1000, waktu=2.5e-4, volt=5.0, dua=1), _cek_cmos,
          setelah="Jangan memberi 12 V ke rangkaian 5 V. Periksa dulu di osiloskop."),
    Tugas("memori", "Simpan dan panggil lagi",
          "Buat kotak 750 Hz dengan duty 40%, simpan ke nomor 5, kosongkan, lalu panggil lagi.",
          "WAVE ke kotak, 7 5 0 Hz/%, SHIFT 7, 4 0 Hz/%. Simpan: SHIFT 6, 5. Kosongkan: SHIFT 2, "
          "lalu Periksa. Panggil: SHIFT 3, 5.", _siap_memori, _cek_memori),
    Tugas("sweep_lin", "Sapu 1 kHz sampai 10 kHz",
          "Buat frekuensinya naik sendiri dari 1 kHz sampai sekitar 10 kHz.",
          "Tekan SHIFT, lalu 5. Seret kenop SWEEP SPAN ke tengah. Penghitung frekuensi di kanan "
          "bawah layar osiloskop menunjukkan frekuensi sesaatnya.",
          _siap(f=1000, waktu=2.5e-4), _cek_sweep_lin,
          "Berapa frekuensi tertinggi yang Anda lihat?", "Hz", lambda m: m.sfg.f_akhir, 0.12,
          "Layar SFG tetap menunjukkan frekuensi awalnya. Akhirnya = awal × SWEEP SPAN."),
    Tugas("sweep_log", "Sapuan LOG yang lebar",
          "Sapu 100 Hz sampai 10 kHz secara LOG, sedikitnya 9 detik sekali sapuan.",
          "SHIFT 5. Klik SWEEP TIME untuk menariknya (LOG), putar ke arah SLOW, lalu putar SWEEP "
          "SPAN sampai MAX.", _siap(f=100, waktu=2.5e-3), _cek_sweep_log,
          setelah="Pada LOG, 100 Hz ke 1 kHz memakan waktu sama lama dengan 1 kHz ke 10 kHz. Pada "
                  "LIN, bagian rendahnya lewat terlalu cepat."),
    Tugas("sweep_tapis", "Lihat tapis bekerja",
          "Di antara SFG dan CH2 ada tapis lolos rendah. Sapu frekuensinya dari 200 Hz dan lihat "
          "CH2 mengecil.",
          "SHIFT 5, lalu lebarkan SWEEP SPAN sampai lewat 5 kHz. Bandingkan tinggi CH1 dan CH2.",
          _siap_tapis, _cek_tapis,
          setelah="CH1 tetap tinggi, CH2 mengecil di frekuensi tinggi. Tanggapan seluruh tapis "
                  "terlihat tanpa mengubah frekuensi satu per satu."),
    Tugas("am", "AM 50%", "Buat tinggi sinus 20 kHz naik-turun dengan kedalaman 50%.",
          "SHIFT, lalu titik. Klik SWEEP SPAN untuk menariknya, lalu putar ke tengah. Naikkan "
          "trigger LEVEL mendekati puncak supaya gambarnya diam.",
          _siap(f=20000, vpp=8.0, volt=2.0, waktu=5e-4), _cek_am,
          "Berapa lama satu gelombang pembungkusnya?", "s", lambda m: 1 / 400, 0.12,
          "1 ÷ 400 Hz = 2,5 ms. Kedalaman = (paling tinggi − paling rendah) ÷ jumlah keduanya."),
    Tugas("fm", "FM ±50 kHz", "Buat frekuensi 1 MHz bergeser ±50 kHz.",
          "Coba SHIFT 4 dulu di 100 kHz dan baca pesannya. Lalu isi 1 MHz, SHIFT 4, dan putar SWEEP "
          "SPAN (ditekan) sampai MAX.", _siap(f=1e5, waktu=2.5e-7), _cek_fm,
          setelah="Makin jauh dari titik trigger, gelombangnya makin goyang karena periodenya "
                  "terus berubah."),
    Tugas("counter", "Frekuensi yang tidak diketahui",
          "Ukur frekuensi sinyal luar dengan counter.",
          "Klik COUNTER di kotak Sinyal luar, lalu SHIFT 1. Lampu GATE berkedip selama menghitung.",
          _siap_counter, _cek_counter, "Berapa frekuensinya?", "Hz", lambda m: m.luar.frek, 0.002,
          "Selama counter menyala, layar tidak lagi menunjukkan frekuensi keluaran SFG."),
    Tugas("gerbang", "Lebih banyak angka", "Counter sekarang memakai gate time 0,01 detik. Buat "
          "hasilnya lebih teliti dengan gate time sedikitnya 1 detik.",
          "Putar kenop besar ke kanan, dua langkah. Angkanya bertambah satu setiap langkah.",
          _siap_gerbang, _cek_gerbang,
          setelah="Gate time 10 kali lebih lama memberi satu angka lebih banyak, tetapi layarnya "
                  "lebih jarang diperbarui."),
]


class ModulTugas:
    """Pengganti modul tugas untuk halaman Praktik."""
    DAFTAR = TUGAS
    KUNCI = {t.kunci: t for t in TUGAS}


# --- Misi dengan alat asli -----------------------------------------------

def _contoh(*arg, **kw):
    siap = _siap(*arg, **kw)
    return lambda o: siap(o)[:2]


def _contoh_offset(o):
    m, _, _ = _siap(vpp=4.0, volt=1.0)(o)
    m.sfg.offset_tarik = True
    m.sfg.atur("offset", 0.2)
    return m, 0


MISI = [
    Misi("nyala", "Nyalakan dengan aman", "SFG-2110 dan kabel listriknya.",
         "1. Lihat sakelar tegangan di panel belakang. Untuk listrik 220 V harus di 230V.\n2. Baru "
         "sambungkan kabelnya dan tekan POWER.\n3. Tekan SHIFT, lalu 2.",
         _contoh(), (("Layar menunjukkan 10.0000 kHz", "tepat", "Itu setelan awalnya. Siap dipakai."),
                     ("Layar menunjukkan angka lain", "salah", "Ulangi SHIFT lalu 2. Lampu SHIFT "
                                                               "harus menyala dulu."),
                     ("Layar tetap gelap", "salah", "Cabut kabelnya. Periksa sakelar 115/230V. "
                                                   "Jika tetap mati, sekeringnya mungkin putus."))),
    Misi("frek", "Bandingkan frekuensinya", "Kabel BNC dari OUTPUT ke CH1, menu Probe di x1.",
         "1. Ketik 3 . 7 kHz.\n2. Tekan Autoset di osiloskop.\n3. Baca penghitung frekuensi di "
         "kanan bawah layar osiloskop.", _contoh(f=3700, waktu=1e-4), (),
         ((3680, 3720, "tepat", "Cocok. Kedua alat menunjukkan frekuensi yang sama."),
          (3500, 3900, "hampir", "Agak jauh. Pastikan gambarnya diam (Trig'd), lalu baca lagi.")),
         "Hz", "Frekuensi yang terbaca"),
    Misi("maks", "Tegangan paling besar", "Sama seperti sebelumnya.",
         "1. Tekan kenop AMPL dan OFFSET ke dalam.\n2. Putar AMPL penuh ke kanan.\n3. Ukur Vpp-nya "
         "di osiloskop.", _contoh(vpp=20.0, volt=5.0), (),
         ((18, 24, "tepat", "Sesuai manual: sekitar 20 Vpp tanpa beban."),
          (8, 12, "hampir", "Hanya setengahnya. Mungkin ada beban 50 Ω, atau menu Probe keliru."),
          (1.5, 2.6, "hampir", "Sepersepuluhnya. −20 dB masih menyala, atau menu Probe keliru.")),
         "V", "Vpp terbesar"),
    Misi("redam", "Peredam −20 dB", "Sama seperti sebelumnya.",
         "1. Atur AMPL sampai tepat 2 Vpp.\n2. Tekan SHIFT, lalu 8.\n3. Kecilkan VOLTS/DIV dan "
         "ukur lagi.", _contoh(vpp=2.0, volt=0.5), (),
         ((0.17, 0.235, "tepat", "Sepersepuluhnya. Manual mengizinkan selisih 1 dB, sekitar 12%."),
          (1.8, 2.2, "hampir", "Belum berubah. Lampu −20dB harus menyala.")),
         "V", "Vpp sesudah diredam"),
    Misi("redam_offset", "Apakah offset ikut diredam?", "Sama seperti sebelumnya.",
         "Manual tidak menjelaskan ini, jadi alat Anda yang menentukan.\n1. SHIFT 2, AMPL 4 Vpp.\n"
         "2. Tarik OFFSET, atur +2 V. Kopling osiloskop DC.\n3. Tekan SHIFT, lalu 8.\n4. Lihat "
         "letak titik tengah gelombangnya.", _contoh_offset,
         (("Titik tengahnya tetap di +2 V", "tepat", "Dicatat. Simulator memakai perilaku ini."),
          ("Titik tengahnya turun ke +0,2 V", "tepat", "Dicatat. Simulator sekarang meniru alat "
                                                       "Anda."))),
    Misi("duty", "Duty cycle 30%", "Sama seperti sebelumnya.",
         "1. WAVE ke gelombang kotak, 1 kHz.\n2. SHIFT 7, lalu 3 0 Hz/%.\n3. Baca Duty di menu "
         "Measure osiloskop.", _contoh("kotak", 1000, duty=30, waktu=2.5e-4), (),
         ((28, 32, "tepat", "Cocok."),
          (68, 72, "hampir", "Terbalik: yang Anda baca bagian rendahnya.")), "%", "Duty"),
    Misi("potong", "Puncak terpotong", "Sama seperti sebelumnya.",
         "1. SHIFT 2, AMPL penuh.\n2. Tarik OFFSET dan putar penuh ke kanan.\n3. Lihat bagian atas "
         "gelombangnya.", _contoh(vpp=20.0, volt=5.0),
         (("Rata di sekitar +10 V", "tepat", "Benar. Itu batas keluarannya tanpa beban."),
          ("Tetap sinus utuh", "salah", "Offsetnya belum bekerja. Tarik kenopnya sampai terasa "
                                        "keluar."),
          ("Keluar dari layar", "hampir", "Perbesar VOLTS/DIV atau turunkan posisinya, lalu lihat "
                                          "lagi."))),
    Misi("ttl", "Tinggi TTL", "Kabel BNC dari TTL/CMOS OUTPUT ke CH1.",
         "1. Tekan kenop TTL/CMOS ke dalam.\n2. SHIFT 9 sampai lampu TTL menyala.\n3. Ukur Vpp-nya.",
         _contoh("kotak", 1000, waktu=2.5e-4), (),
         ((3.0, 5.6, "tepat", "Sesuai manual: sedikitnya 3 V."),
          (5.6, 17, "hampir", "Itu CMOS. Tekan kenop TTL/CMOS ke dalam."),
          (0, 3.0, "hampir", "Terlalu kecil. Periksa menu Probe, harus x1.")), "V", "Vpp TTL"),
]


def _contoh_modus(modus, span, tarik=False, **kw):
    siap = _siap(**kw)

    def contoh(o):
        m, titik, _ = siap(o)
        m.sfg.span_tarik = tarik
        m.sfg.atur("span", span)
        m.sfg.modus = modus
        return m, titik
    return contoh


def _contoh_counter(o):
    m, titik, _ = _siap()(o)
    m.ganti_luar(SinyalLuar(25000.0, tujuan="counter"))
    m.sfg.hitung = True
    return m, titik


MISI += [
    Misi("sweep", "Sapu 1 kHz (hanya seri 2100)", "Kabel BNC dari OUTPUT ke CH1.",
         "1. SHIFT 2, lalu 1 kHz.\n2. SHIFT 5. Lampu SWEEP menyala.\n3. Putar SWEEP TIME ke FAST, "
         "lalu SWEEP SPAN perlahan ke MAX.\n4. Lihat penghitung frekuensi osiloskop.",
         _contoh_modus("sweep", 0.5, f=1000, waktu=2.5e-4),
         (("Frekuensinya naik, lalu mengulang", "tepat", "Benar, itu sweep."),
          ("Frekuensinya tetap 1 kHz", "hampir", "SWEEP SPAN mungkin masih di 0."),
          ("Lampu SWEEP tidak menyala", "salah", "Alat Anda mungkin SFG-2010, yang memang tidak "
                                                 "punya sweep."))),
    Misi("am", "AM (hanya seri 2100)", "Kabel BNC dari OUTPUT ke CH1.",
         "1. SHIFT 2, lalu 20 kHz.\n2. SHIFT, lalu titik. Lampu AM menyala.\n3. Tarik SWEEP SPAN "
         "dan putar ke MAX.\n4. TIME/DIV 500 µs, naikkan trigger LEVEL mendekati puncak.\n5. Ukur "
         "satu gelombang pembungkusnya.",
         _contoh_modus("am", 0.95, True, f=20000, vpp=8.0, volt=2.0, waktu=5e-4), (),
         ((2.2e-3, 2.8e-3, "tepat", "Cocok dengan pemodulasi 400 Hz di dalamnya."),
          (4e-5, 6e-5, "hampir", "Itu gelombang cepatnya. Ukur naik-turun tingginya.")), "s",
         "Periode pembungkusnya"),
    Misi("counter", "Counter (hanya seri 2100)",
         "Kabel BNC dari TTL/CMOS OUTPUT ke COUNTER INPUT.",
         "1. Tekan kenop TTL/CMOS ke dalam.\n2. Isi 25 kHz, lalu SHIFT 9.\n3. Tekan SHIFT 1 dan "
         "baca layarnya.", _contoh_counter, (),
         ((24990, 25010, "tepat", "Counter membaca frekuensi yang dibuat alatnya sendiri."),
          (0, 5, "hampir", "Tidak ada sinyal. Periksa kabelnya dan lampu TTL.")), "Hz",
         "Frekuensi yang terbaca"),
]


class ModulMisi:
    """Pengganti modul misi untuk halaman Misi."""
    DAFTAR = MISI
    periksa_angka = staticmethod(periksa_angka)
