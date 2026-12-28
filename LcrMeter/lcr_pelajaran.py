"""Materi DE-5000: bagian panel, pelajaran, tugas terpandu, dan misi alat asli."""

import random
from dataclasses import dataclass
from typing import Callable

from lcr_komponen import SEMUA, kotak_sortir, sepasang
from misi import Misi
from pelajaran import Pelajaran

BAGIAN = {
    "layar": ("layar utama", "Angka besar: nilai L, C, atau R. Di kirinya tertulis Ls, Cp, dan "
                             "seterusnya."),
    "layar2": ("layar kedua", "Angka kecil: D, Q, ESR, sudut fase, atau selisih persen."),
    "POWER": ("tombol POWER", "Menyalakan dan mematikan alat."),
    "LCR": ("tombol LCR AUTO", "Berganti dari otomatis ke L, C, R, lalu DCR."),
    "FREQ": ("tombol FREQ", "Frekuensi uji: 1 kHz, 10 kHz, 100 kHz, 100 Hz, 120 Hz."),
    "LAMPU": ("tombol lampu", "Menyalakan lampu layar."),
    "SORTING": ("tombol SORTING", "Memilah komponen menjadi PASS dan FAIL."),
    "PC": ("tombol PC ▲", "Mengirim data ke komputer. Saat menyetel SORTING menjadi panah atas."),
    "CAL": ("tombol CAL", "Ditahan dua detik untuk menolkan kabel jepitnya."),
    "DQ": ("tombol D/Q/ESR/θ", "Memilih isi layar kedua. Juga panah kiri saat menyetel SORTING."),
    "SETUP": ("tombol SETUP", "Mengubah nilai acuan dan toleransi SORTING."),
    "SERPAL": ("tombol SER/PAL", "Memilih hitungan seri atau paralel. Juga panah kanan."),
    "ENTER": ("tombol ENTER", "Menerima setelan SORTING."),
    "REL": ("tombol REL %", "Menjadikan bacaan sekarang acuan, lalu menampilkan selisihnya."),
    "HOLD": ("tombol HOLD", "Menahan angka di layar."),
    "SLOT": ("soket komponen", "Kaki komponen atau kabel jepit TL-21 masuk ke sini."),
    "JACKGUARD": ("terminal GUARD", "Pelindung untuk mengurangi gangguan pada nilai yang kecil."),
    "JACK-": ("terminal −", "Untuk steker banana hitam."),
    "JACK+": ("terminal +", "Untuk steker banana merah."),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "angka besar": "layar", "angka kecil": "layar2", "LCR AUTO": "LCR", "frekuensi tinggi": "FREQ",
    "CAL": "CAL", "ESR": "DQ", "hambatan seri": "SERPAL", "REL %": "REL", "SORTING": "SORTING",
    "SETUP": "SETUP", "ENTER": "ENTER", "panah kiri": "DQ", "kabel jepit": "SLOT",
    "layar utama": "layar",
}

DAFTAR = [
    Pelajaran("panel", "Mengenal panel DE-5000",
              "LCR meter mengukur induktansi (L), kapasitansi (C), dan hambatan (R).\n\nCaranya: "
              "komponen diberi sinyal AC kecil, 0,5 V, lalu arus dan sudut fasenya diukur. Dari situ "
              "semua angkanya dihitung.\n\nAlat ini tidak untuk mengukur tegangan. Jangan pernah "
              "menyambungkannya ke rangkaian yang menyala.", "kenali", target=10),
    Pelajaran("nilai", "Mengukur otomatis",
              "Saat dinyalakan, DE-5000 memilih sendiri antara L, C, dan R.\n\n• Fasenya hampir nol: "
              "R.\n• Arusnya tertinggal: L.\n• Arusnya mendahului: C.\n\nAngka besar adalah "
              "nilainya. Angka kecil di atasnya menunjukkan mutunya: Q untuk induktor, D untuk "
              "kapasitor.", "praktik", ("resistor", "film", "kumparan")),
    Pelajaran("frek", "Memilih frekuensi uji",
              "Nilai yang kecil butuh frekuensi tinggi, nilai yang besar butuh frekuensi rendah.\n\n"
              "• Induktor µH dan kapasitor pF: 100 kHz atau 10 kHz.\n• nF sampai beberapa µF, dan "
              "mH: 1 kHz atau 10 kHz.\n• Elektrolit dan trafo listrik: 100 atau 120 Hz.\n\nJika "
              "frekuensinya tidak cocok, induktor kecil terbaca sebagai hambatan, dan kapasitor "
              "besar menjadi OL.", "praktik", ("kecil", "pico", "elko")),
    Pelajaran("cal", "Menolkan kabel dengan CAL",
              "Kabel jepit punya hambatan, induktansi, dan kapasitansi sendiri. Untuk nilai kecil, "
              "itu mengubah hasilnya.\n\n1. Jepitan terbuka, tahan CAL dua detik: OPEn.\n2. CAL: "
              "hitung mundur, lalu PASS.\n3. CAL: Srt. Satukan kedua jepitan.\n4. CAL: hitung mundur, "
              "lalu PASS.\n5. CAL sekali lagi untuk selesai.\n\nHitungan mundurnya 30 detik di alat "
              "asli; di sini dipercepat.", "praktik", ("cal", "shunt")),
    Pelajaran("rugi", "D, Q, dan ESR",
              "Komponen nyata selalu punya rugi.\n\n• ESR: hambatan seri di dalamnya, dalam ohm.\n"
              "• D = ESR ÷ reaktansi. Kapasitor yang baik mendekati nol.\n• Q = 1 ÷ D. Induktor yang "
              "baik nilainya besar.\n\nElektrolit yang mengering kapasitansinya turun dan ESR-nya "
              "naik. Induktor yang lilitannya korslet Q-nya jatuh, walaupun hambatan DC-nya hampir "
              "normal.", "praktik", ("esr_baik", "esr_kering", "q_korslet")),
    Pelajaran("susun", "Seri atau paralel",
              "Rugi komponen bisa dianggap hambatan seri (Ls, Cs) atau paralel (Lp, Cp).\n\n• "
              "Impedansi tinggi, di atas 10 kΩ: paralel, karena kebocorannya yang berarti.\n• "
              "Impedansi rendah, di bawah 10 Ω: seri, karena ESR-nya yang berarti.\n• Di antaranya, "
              "keduanya hampir sama.\n\nPada komponen yang baik hasilnya sama. Jika jauh berbeda, "
              "ruginya besar.", "praktik", ("paralel", "beda")),
    Pelajaran("dcr", "Hambatan DC kumparan",
              "DCR mengukur hambatan kawatnya dengan arus searah. Mode ini tidak pernah dipilih "
              "otomatis: tekan LCR AUTO sampai tertulis DCR.\n\nPakai untuk memastikan kumparan tidak "
              "putus, dan membandingkan dua kumparan yang sama. Speaker 8 Ω biasanya terbaca 6 "
              "sampai 7 Ω.", "praktik", ("speaker", "trafo")),
    Pelajaran("selisih", "Membandingkan dengan REL %",
              "REL % menjadikan bacaan sekarang acuan. Komponen berikutnya ditampilkan bersama "
              "selisihnya dalam persen.\n\nBerguna untuk mencari pasangan yang nilainya sama, "
              "misalnya di filter stereo.\n\nREL % tidak tersedia saat LCR otomatis.", "praktik",
              ("rel",)),
    Pelajaran("sortir", "Memilah dengan SORTING",
              "Untuk memeriksa banyak komponen yang sama.\n\n1. Pilih L, C, atau R, dan jepit salah "
              "satunya.\n2. SORTING, lalu SETUP.\n3. Panah mengubah nilai acuannya, lalu ENTER.\n4. "
              "Panah kiri dan kanan memilih toleransi, lalu ENTER.\n\nSetelah itu layar utama hanya "
              "menunjukkan PASS atau FAIL.", "praktik", ("sortir",)),
    Pelajaran("aman", "Kosongkan kapasitor lebih dulu",
              "Di panelnya tertulis “Discharge Capacitor Before Test”. Kapasitor yang masih berisi "
              "mengalirkan arusnya ke alat ukur dan bisa merusaknya.\n\nKosongkan lewat resistor, "
              "misalnya 100 Ω 5 W, bukan dengan obeng. Periksa dengan multimeter sampai di bawah 1 "
              "V.\n\nKomponen juga harus dilepas dari rangkaiannya, setidaknya satu kakinya.",
              "praktik",
              ("muatan",)),
    Pelajaran("ukur", "Mengukur sendiri",
              "Komponennya acak. Baca frekuensi yang diminta, setel alatnya, lalu tulis hasilnya "
              "lengkap dengan awalan satuannya, misalnya 98,6 nF.", "ukur", ("campur",), 6),
    Pelajaran("akhir", "Ujian akhir",
              "Sepuluh pengukuran campuran. Semuanya sudah pernah Anda latih.", "ukur", ("campur",),
              10),
]


@dataclass(frozen=True)
class Tugas:
    kunci: str            # disimpan di lcr.json, jangan diubah
    judul: str
    uraian: str
    cara: str
    siapkan: Callable     # (o) -> (meja, None, None)
    cek: Callable         # (o, meja) -> kekurangannya, atau ""
    tanya: str = ""
    satuan: str = ""
    jawaban: Callable = None
    toleransi: float = 0.012
    setelah: str = ""
    larang: tuple = ()


def _siap(komponen="", nyala=True, nol=True, rak=(), jepit=True):
    def siap(o):
        o.meja.awal(nyala, nol, SEMUA.get(komponen), [SEMUA[k] for k in rak], jepit)
        return o.meja, None, None
    return siap


def _siap_pasangan(o):
    daftar = sepasang()
    o.meja.awal(komponen=daftar[0], rak=daftar)
    return o.meja, None, None


def _siap_sortir(o):
    daftar = kotak_sortir(random)
    o.meja.awal(komponen=daftar[0], rak=daftar)
    return o.meja, None, None


def _hz(f):
    return f"{f / 1000:g} kHz" if f >= 1000 else f"{f:g} Hz"


def _syarat(jenis="", frek=(), kedua="", susun="", nol=False, dipilih=False):
    """Pemeriksaan umum. dipilih: modenya harus dipilih sendiri, bukan otomatis."""
    def cek(o, m):
        a, b = m.lcr, m.bacaan
        if not a.nyala:
            return "Alatnya masih mati. Tekan POWER."
        if a.cal:
            return "Alatnya masih di menu CAL. Selesaikan dulu."
        if not m.terpasang:
            return m.pesan or "Komponennya belum terjepit. Tekan “Pasang”."
        if nol and not (a.nol_buka and a.nol_pendek):
            return "Kabel jepitnya belum dinolkan. Tahan CAL dua detik."
        if frek and a.frek not in frek and a.mode != "DCR":
            return f"Frekuensinya {_hz(a.frek)}. Tekan FREQ sampai {' atau '.join(map(_hz, frek))}."
        if jenis and b.jenis != jenis or dipilih and a.mode == "AUTO":
            return f"Tekan LCR AUTO sampai tertulis {jenis if jenis == 'DCR' else jenis + 's'}."
        if susun and b.susun != susun:
            return f"Masih tertulis {b.jenis}{b.susun}. Tekan SER/PAL."
        if kedua and b.kedua != kedua:
            return f"Layar kedua belum menunjukkan {kedua}. Tekan D/Q/ESR/θ."
        return "Nilainya di luar batas ukur (OL)." if b.kode == "ol" else ""
    return cek


def _cek_cal(o, m):
    a = m.lcr
    if a.cal:
        return "Belum selesai. Lanjutkan sampai PASS kedua, lalu tekan CAL sekali lagi."
    if not a.nol_buka:
        return "OPEN belum lulus. Buka kedua jepitan, lalu tahan CAL dua detik."
    return "" if a.nol_pendek else "SHORT belum lulus. Satukan kedua jepitan saat tertulis Srt."


def _cek_korslet(o, m):
    if m.komponen is not SEMUA["hubung"]:
        return "Yang ini Q-nya masih tinggi. Coba induktor satunya."
    return _syarat("L", (1e4,), "Q", dipilih=True)(o, m)


def _cek_rel(o, m):
    if m.lcr.acuan is None:
        return "REL % belum aktif. Jepit kapasitor no. 1, pilih Cs, lalu tekan REL %."
    if abs(m.lcr.acuan / m.rak[0].dut.nilai - 1) > 0.004:
        return "Acuannya bukan kapasitor no. 1. Matikan REL %, jepit no. 1, lalu tekan REL % lagi."
    return "" if m.terpasang is m.rak[1] else "Sekarang jepit kapasitor no. 2."


def _cek_sortir(o, m):
    s = m.lcr.sortir
    if m.lcr.mode != "C":
        return "Tekan LCR AUTO sampai tertulis Cs."
    if not s:
        return "SORTING belum aktif."
    if s["setel"]:
        return "Masih menyetel. Tekan ENTER sampai PASS atau FAIL muncul."
    if abs(s["acuan"] - 1e-8) > 1e-12:
        return f"Acuannya masih {m.lcr.angka_sortir()} nF, seharusnya 10,00 nF. Tekan SETUP."
    return "" if s["tol"] == 4 else "Toleransinya belum 5%. Tekan SETUP, lalu ENTER sekali."


def _cek_muatan(o, m):
    if m.muatan > 1:
        return m.pesan or "Kapasitornya masih berisi. Kosongkan dulu lewat resistor."
    return _syarat("C", (100.0, 120.0))(o, m)


def _utama(m):
    return m.bacaan.nilai


def _kedua(m):
    return m.bacaan.nilai2


def _banyak_lulus(m):
    return sum(abs(k.dut.nilai / 1e-8 - 1) <= 0.05 for k in m.rak)


TUGAS = [
    Tugas("resistor", "Mengukur resistor", "Resistor 4,7 kΩ sudah terjepit, alatnya masih mati. "
          "Nyalakan, lalu baca hasilnya.", "Tekan POWER. Semua tanda menyala sebentar, lalu alatnya "
          "memilih R sendiri.", _siap("r4k7", nyala=False), _syarat("R"), "Berapa hambatannya?", "Ω",
          _utama, setelah="Layar atas menunjukkan sudut fasenya. Pada resistor hampir 0°."),
    Tugas("film", "Mengukur kapasitor", "Kapasitor film bertulisan 104 (100 nF).", "Biarkan otomatis. "
          "Alatnya memilih C.", _siap("c104"), _syarat("C"), "Berapa kapasitansinya?", "F", _utama,
          setelah="Tanda Cs berarti hitungan seri. D-nya hampir nol, tanda kapasitor film yang baik."),
    Tugas("kumparan", "Mengukur induktor", "Induktor bertulisan 102 (1 mH).", "Biarkan otomatis. "
          "Alatnya memilih L.", _siap("l1m"), _syarat("L"), "Berapa induktansinya?", "H", _utama,
          setelah="Di layar atas sekarang tertulis Q, bukan D."),
    Tugas("kecil", "Induktor yang terbaca R", "Induktor 10 µH ini terbaca sebagai hambatan. Ganti "
          "frekuensinya sampai alatnya mengenalinya.", "Tekan FREQ sampai 100 kHz.", _siap("l10u"),
          _syarat("L", (1e5,)), "Berapa induktansinya?", "H", _utama,
          setelah="Di 1 kHz reaktansinya hanya 0,06 Ω, kalah oleh hambatan kawatnya. Di 100 kHz "
                  "menjadi 6,5 Ω."),
    Tugas("pico", "Kapasitor beberapa pF", "Kapasitor keramik bertulisan 22 (22 pF). Ukur di 100 kHz "
          "supaya angka di belakang komanya lebih banyak.", "Tekan FREQ sampai 100 kHz.",
          _siap("c22p"), _syarat("C", (1e5,)), "Berapa kapasitansinya?", "F", _utama,
          setelah="Bandingkan dengan 1 kHz: di sana hanya terbaca sampai 0,1 pF."),
    Tugas("elko", "Kapasitor elektrolit", "Elektrolit 100 µF ini bekerja di catu daya, yang riaknya "
          "100 Hz. Ukur di frekuensi yang sesuai.", "Tekan FREQ sampai 100 Hz atau 120 Hz.",
          _siap("elko"), _syarat("C", (100.0, 120.0)), "Berapa kapasitansinya?", "F", _utama,
          setelah="Pabrik juga menuliskan nilai elektrolit pada 100 atau 120 Hz. Di 100 kHz "
                  "hasilnya OL."),
    Tugas("cal", "Menolkan kabel jepit", "Alat ini belum dinolkan. Lakukan OPEN lalu SHORT.",
          "Tekan “Lepas”, tahan CAL dua detik, lalu tekan CAL. Setelah PASS tekan CAL, tekan "
          "“Satukan”, lalu CAL. Setelah PASS tekan CAL sekali lagi.",
          _siap(nol=False, jepit=False), _cek_cal,
          setelah="Ulangi setiap kali kabel jepitnya diganti, atau setelah alat lama tidak dipakai."),
    Tugas("shunt", "Hambatan sangat kecil", "Resistor semen 0R22, dan alatnya belum dinolkan. Lihat "
          "angkanya, nolkan, lalu ukur lagi.", "Lakukan CAL seperti tadi, lalu tekan “Pasang”.",
          _siap("shunt", nol=False), _syarat("R", nol=True), "Berapa hambatannya?", "Ω", _utama,
          toleransi=0.02, setelah="Sebelum dinolkan, 0,09 Ω dari kabelnya ikut terbaca."),
    Tugas("esr_baik", "ESR elektrolit yang baik", "Elektrolit 100 µF yang masih baik. Tampilkan "
          "ESR-nya di 1 kHz.", "LCR AUTO sampai Cs, lalu D/Q/ESR/θ sampai ESR.", _siap("elko"),
          _syarat("C", (1e3,), "ESR", dipilih=True), "Berapa ESR-nya?", "Ω", _kedua, toleransi=0.03,
          setelah="Catat angkanya. Tugas berikutnya memakai kapasitor yang sama, tetapi bekas."),
    Tugas("esr_kering", "ESR elektrolit bekas", "Elektrolit 100 µF dari catu daya yang berdengung. "
          "Ukur ESR-nya di 1 kHz.", "LCR AUTO sampai Cs, lalu D/Q/ESR/θ sampai ESR.", _siap("kering"),
          _syarat("C", (1e3,), "ESR", dipilih=True), "Berapa ESR-nya?", "Ω", _kedua, toleransi=0.03,
          setelah="Kapasitansinya tinggal sekitar 40%, dan ESR-nya puluhan kali lipat. Ganti."),
    Tugas("q_korslet", "Mencari lilitan yang korslet", "Dua induktor 1 mH. Salah satunya korslet "
          "antar-lilitan. Temukan, dan biarkan yang rusak terjepit di 10 kHz, dengan Q di layar atas.",
          "LCR AUTO sampai Ls, FREQ sampai 10 kHz. Klik kedua induktor di kotaknya bergantian. Yang "
          "Q-nya jauh lebih rendah yang rusak.", _siap("l1m", rak=("l1m", "hubung")), _cek_korslet,
          "Berapa Q yang rusak?", "", _kedua, toleransi=0.03,
          setelah="Lilitan yang korslet menyerap daya seperti trafo yang dibebani. DCR-nya hanya "
                  "turun sedikit, jadi multimeter tidak bisa menemukannya."),
    Tugas("paralel", "Memilih hitungan paralel", "Kapasitor 10 nF di 120 Hz impedansinya sekitar 130 "
          "kΩ. Ukur dengan susunan yang tepat.", "LCR AUTO sampai Cs, FREQ sampai 120 Hz, lalu "
          "SER/PAL sampai Cp.", _siap("c103"), _syarat("C", (100.0, 120.0), susun="p"),
          "Berapa Cp-nya?", "F", _utama,
          setelah="Untuk impedansi setinggi ini yang berarti kebocorannya, bukan ESR-nya."),
    Tugas("beda", "Saat Ls dan Lp berbeda", "Induktor yang korslet tadi, di 10 kHz. Lihat Ls-nya, lalu "
          "ganti ke Lp.", "LCR AUTO sampai Ls, FREQ sampai 10 kHz, lalu SER/PAL.", _siap("hubung"),
          _syarat("L", (1e4,), susun="p"), "Berapa Lp-nya?", "H", _utama, toleransi=0.02,
          setelah="Pada induktor yang baik Ls dan Lp hampir sama. Bedanya sebesar ini berarti "
                  "ruginya besar."),
    Tugas("speaker", "Hambatan DC speaker", "Speaker 8 Ω. Ukur hambatan kawatnya.", "Tekan LCR AUTO "
          "sampai tertulis DCR.", _siap("speaker"), _syarat("DCR"), "Berapa DCR-nya?", "Ω", _utama,
          setelah="8 Ω adalah impedansinya di sekitar 400 Hz. Hambatan DC-nya selalu lebih kecil."),
    Tugas("trafo", "Gulungan primer trafo", "Trafo 220 V yang sudah dilepas dari listrik. Pastikan "
          "gulungan primernya tidak putus.", "Tekan LCR AUTO sampai tertulis DCR.", _siap("trafo"),
          _syarat("DCR"), "Berapa DCR-nya?", "Ω", _utama,
          setelah="Kalau putus tertulis OL. Induktansinya bisa diukur di 100 Hz: belasan henry."),
    Tugas("rel", "Mencari pasangan yang sama", "Dua kapasitor 100 nF. Jadikan no. 1 acuan, lalu "
          "bandingkan no. 2.", "LCR AUTO sampai Cs, jepit no. 1, tekan REL %. Lalu klik no. 2 di "
          "kotaknya.", _siap_pasangan, _cek_rel, "Berapa persen selisihnya?", "%", _kedua,
          toleransi=0.04, setelah="Terlalu besar untuk filter stereo. Cari yang di bawah 1%."),
    Tugas("sortir", "Memilah enam kapasitor", "Enam kapasitor 10 nF ±5%. Setel SORTING dengan acuan "
          "10,00 nF dan toleransi 5%, lalu periksa satu per satu.",
          "LCR AUTO sampai Cs, SORTING, SETUP. Panah kiri dan kanan memilih angka, ▲ dan ▼ "
          "mengubahnya sampai 10.000. ENTER. Panah kanan sampai Tol ±5%. ENTER. Lalu klik "
          "kapasitornya satu per satu.", _siap_sortir, _cek_sortir, "Berapa yang lulus?", "",
          _banyak_lulus, toleransi=0.01, setelah="Layar atas tetap menunjukkan nilainya."),
    Tugas("muatan", "Kapasitor yang masih berisi", "Elektrolit 470 µF ini baru dilepas dari catu daya "
          "24 V. Ukur kapasitansinya dengan aman.", "Tekan “Kosongkan lewat resistor” dulu, baru "
          "“Pasang”. FREQ sampai 100 atau 120 Hz.", _siap("isi", jepit=False), _cek_muatan,
          "Berapa kapasitansinya?", "F", _utama,
          setelah="470 µF pada 24 V menyimpan 0,14 joule. Cukup untuk merusak masukan alat ukur."),
]


class ModulTugas:
    DAFTAR = TUGAS
    KUNCI = {t.kunci: t for t in TUGAS}


# --- Misi dengan alat asli -----------------------------------------------

def _contoh(komponen="", mode="AUTO", frek=1e3, kedua=None, cara="", **siap):
    def contoh(o):
        m, _, _ = _siap(komponen, **siap)(o)
        m.lcr.setel(mode, frek, kedua)
        if cara:
            m.jepitan(cara)
        m.hitung()
        m.segarkan()
        return m, None
    return contoh


MISI = [
    Misi("cal", "Nolkan sebelum mulai", "DE-5000 dengan kabel jepit TL-21, tanpa komponen.",
         "1. Tahan CAL dua detik, jepitan terbuka. Tekan CAL dan tunggu PASS.\n2. Tekan CAL, satukan "
         "jepitannya, tekan CAL lagi, dan tunggu PASS.\n3. Tekan CAL untuk selesai.",
         _contoh(nol=False), (("Keduanya PASS", "tepat", "Benar. Ulangi jika kabelnya diganti."),
                              ("OPEN FAIL", "hampir", "Jepitannya bersentuhan, atau masih memegang "
                                                      "komponen."),
                              ("SHORT FAIL", "hampir", "Jepitannya kurang rapat, atau kotor."))),
    Misi("r", "Resistor 1 kΩ", "Resistor 1 kΩ, sebaiknya yang 1% (lima gelang).",
         "1. Jepit resistornya.\n2. Biarkan otomatis di 1 kHz, lalu baca angkanya.",
         _contoh("r4k7"), (), ((980, 1020, "tepat", "Cocok dengan resistor 1%."),
                               (940, 1060, "tepat", "Wajar untuk resistor 5%."),
                               (0.9, 1.1, "hampir", "Tulis satuannya: 1k atau 1000.")), "Ω",
         "Hambatan yang terbaca"),
    Misi("c", "Kapasitor 100 nF", "Kapasitor bertulisan 104 yang belum dipasang.",
         "1. Jepit kapasitornya.\n2. Baca C di 1 kHz.", _contoh("c104"), (),
         ((8.5e-8, 1.15e-7, "tepat", "Wajar untuk toleransi 5 sampai 10%."),
          (5e-8, 1.8e-7, "hampir", "Keramik kelas Y5V memang bisa meleset 20 sampai 80%.")), "F",
         "Kapasitansi yang terbaca"),
    Misi("elko", "Pengaruh frekuensi pada elektrolit", "Elektrolit 100 µF, sudah dikosongkan.",
         "1. Ukur C di 120 Hz.\n2. Ganti ke 1 kHz.\n3. Bandingkan.", _contoh("elko", "C", 120.0),
         (("Turun beberapa persen", "tepat", "Benar. Elektrolit memang turun saat frekuensinya naik."),
          ("Sama persis", "hampir", "Periksa apakah frekuensinya sudah berganti."),
          ("Turun lebih dari separuh", "salah", "Kapasitornya sudah mengering. Periksa ESR-nya."))),
    Misi("esr", "ESR elektrolit", "Elektrolit 100 µF yang sama.",
         "1. LCR AUTO sampai Cs, 1 kHz.\n2. D/Q/ESR/θ sampai ESR.",
         _contoh("elko", "C", 1e3, "ESR"), (),
         ((0.02, 0.8, "tepat", "Masih baik."), (0.8, 3, "hampir", "Mulai tinggi untuk 100 µF."),
          (3, 1000, "salah", "Kapasitor ini sebaiknya diganti.")), "Ω", "ESR yang terbaca"),
    Misi("speaker", "DCR speaker", "Speaker 8 Ω yang dilepas dari penguatnya.",
         "1. Jepit kedua terminalnya.\n2. LCR AUTO sampai DCR.", _contoh("speaker", "DCR"), (),
         ((5.5, 7.8, "tepat", "Wajar untuk speaker 8 Ω."), (3, 4.2, "hampir", "Itu speaker 4 Ω."),
          (7.8, 9, "hampir", "Agak tinggi. Nolkan dulu dengan CAL.")), "Ω", "DCR yang terbaca"),
]


class ModulMisi:
    DAFTAR = MISI

    @staticmethod
    def periksa_angka(misi, x):
        for dari, sampai, status, pesan in misi.rentang:
            if dari <= x <= sampai:
                return status, pesan
        return "salah", "Hasilnya jauh dari yang wajar. Periksa frekuensi, mode, dan satuannya."
