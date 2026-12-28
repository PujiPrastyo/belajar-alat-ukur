"""Materi GPP-4323: bagian panel, pelajaran, tugas terpandu, dan misi alat asli."""

from dataclasses import dataclass
from typing import Callable

from misi import Misi, periksa_angka
from pelajaran import Pelajaran
from psu import Kanal

BAGIAN = {
    "layar": ("layar", "Empat bagian untuk empat kanal: tegangan, arus, dan daya yang terukur, lalu "
                       "setelannya di bawah."),
    "fungsi": ("tombol F1 sampai F6", "Artinya tertulis di baris paling bawah layar."),
    "angka": ("tombol angka", "Mengetik nilai setelah memilih Voltage atau Current."),
    "kenop": ("kenop putar", "Mengubah angka yang bergaris bawah."),
    "panah": ("tombol panah", "Memindahkan garis bawah ke angka lain."),
    "CH1": ("tombol CH1", "Memilih kanal yang akan disetel. Belum menyalakan keluarannya."),
    "OUT1": ("tombol On/Off CH1", "Menyalakan keluaran CH1. Hijau berarti ada tegangan."),
    "OUT3": ("tombol On/Off CH3", "Menyalakan keluaran CH3. Hijau berarti ada tegangan."),
    "ALL": ("tombol All On/Off", "Menyalakan atau mematikan semua keluaran."),
    "Lock": ("tombol Lock", "Mengunci panel supaya tidak tersenggol. F6 membukanya."),
    "Memory": ("tombol Memory", "Menyimpan dan memanggil setelan."),
    "System": ("tombol System", "Info alat, kecerahan layar, bunyi, dan setelan saat dinyalakan."),
    "Advance": ("tombol Advance", "Jenis tampilan, Sequence, Delay, Monitor, dan Recorder."),
    "POWER": ("tombol POWER", "Menyalakan dan mematikan alat."),
    "1+": ("terminal + CH1", "Kutub positif CH1, juga + untuk seri dan paralel."),
    "1-": ("terminal − CH1", "Kutub negatif CH1. Saat seri menjadi COM."),
    "2-": ("terminal − CH2", "Kutub negatif CH2. Saat seri menjadi − dari tegangan gabungan."),
    "3+": ("terminal + CH3", "Kutub positif CH3, paling tinggi 5 V, 1 A."),
    "4+": ("terminal + CH4", "Kutub positif CH4, paling tinggi 15 V, 1 A."),
    "GND": ("terminal GND", "Terhubung ke tanah lewat steker, terpisah dari semua kanal."),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "tombol CH": "CH1", "On/Off": "OUT1", "F1": "fungsi", "F3": "fungsi", "F4": "fungsi",
    "F5": "fungsi", "F6": "fungsi", "CH1+": "1+", "CH1−": "1-", "CH2−": "2-", "Lock": "Lock",
    "Memory": "Memory", "putar kenop": "kenop", "Sequence": "Advance", "Recorder": "Advance", "CC": "layar",
    "CV": "layar",
}

DAFTAR = [
    Pelajaran("panel", "Mengenal panel GPP-4323",
              "Catu daya ini berisi empat sumber tegangan yang terpisah.\n\nCH1 dan CH2: 0–32 V, 3 "
              "A. CH3: 0–5 V, 1 A. CH4: 0–15 V, 1 A.\n\nTombol CH memilih kanal yang disetel. "
              "Tombol On/Off di bawahnya yang benar-benar menyalakan keluaran.", "kenali",
              target=10),
    Pelajaran("volt", "Tegangan dan batas arus",
              "Pilih kanal, lalu F1 (Voltage), ketik angkanya, dan akhiri dengan F1 (V) atau F2 "
              "(mV). Batas arus sama caranya lewat F2 (Current).\n\nSelalu setel keduanya sebelum "
              "menyambungkan rangkaian, baru tekan On/Off.", "praktik",
              ("lampu", "papan", "halus")),
    Pelajaran("cc", "CV dan CC: siapa yang mengatur",
              "Selama arusnya di bawah batas, tegangannya tetap: tertulis CV (hijau).\n\nJika "
              "rangkaian ingin lebih, arusnya ditahan di batas dan tegangannya turun: tertulis CC "
              "(merah).\n\nCC bukan kerusakan alat. Itu tanda rangkaian menarik lebih dari yang Anda "
              "izinkan.", "praktik", ("cc", "korslet", "led")),
    Pelajaran("lindung", "Proteksi OVP dan OCP",
              "Batas arus menahan. OCP memutus: keluarannya langsung mati jika arusnya sampai ke "
              "angka itu.\n\nOVP memutus jika tegangannya melewati batas, misalnya karena salah "
              "putar kenop.\n\nKeduanya ada di menu Protect (F3). Abu-abu berarti mati, putih "
              "berarti siap, merah berarti baru saja memutus.", "praktik", ("ovp", "ocp")),
    Pelajaran("seri", "Seri: tegangan lebih tinggi",
              "F4 (Series) menyambungkan CH1 dan CH2 di dalam alat. Ambil dari CH1+ dan CH2−: "
              "tegangannya dua kali Vset CH1, sampai 64 V.\n\nTerminal CH1− menjadi COM. CH1+ ke COM "
              "positif, CH2− ke COM negatif, cocok untuk rangkaian yang membutuhkan ±15 V.",
              "praktik", ("seri", "simetris")),
    Pelajaran("paralel", "Paralel: arus lebih besar",
              "F5 (Parallel) menggabungkan CH1 dan CH2 di terminal CH1. Tegangannya tetap, tetapi "
              "arusnya bisa sampai 6 A.\n\nCH1 mengatur keduanya. Jangan menyambung dua kanal "
              "paralel dengan kabel sendiri tanpa mode ini.", "praktik", ("paralel",)),
    Pelajaran("load", "Mode Load: catu daya menjadi beban",
              "CH1 dan CH2 bisa menyerap daya. Berguna untuk menguji aki dan adaptor.\n\nCC menarik "
              "arus tetap, CV menahan tegangan, CR berlaku seperti resistor. Paling besar 50 W per "
              "kanal; lebih dari itu OPP memutus.", "praktik", ("aki", "aki_lemah")),
    Pelajaran("aman", "Mengunci dan menyimpan",
              "Lock mencegah setelan berubah karena tersenggol. Tombol On/Off tetap bekerja, dan F6 "
              "membuka kunci.\n\nMemory menyimpan setelan semua kanal. Memanggilnya selalu "
              "mematikan keluaran dulu.", "praktik", ("kunci", "memori")),
    Pelajaran("lanjut", "Menu Advance",
              "Sequence menjalankan daftar tegangan satu per satu, misalnya untuk menguji alat di "
              "beberapa tegangan catu.\n\nDelay menyalakan dan mematikan keluaran bergantian. "
              "Monitor mematikan keluaran saat tegangan, arus, atau dayanya melewati batas.\n\n"
              "Recorder mencatat keluaran secara berkala, dan bisa disimpan ke flashdisk.",
              "praktik", ("sequence", "pantau", "rekam")),
    Pelajaran("setel", "Menyetel dari permintaan",
              "Urutan yang aman: pilih kanal, tegangan, batas arus, proteksi, baru On/Off.", "setel",
              ("campur",), 5),
    Pelajaran("akhir", "Ujian akhir",
              "Sepuluh permintaan campuran. Semuanya sudah pernah Anda latih.", "setel",
              ("campur",), 10),
]


@dataclass(frozen=True)
class Tugas:
    kunci: str            # disimpan di catudaya.json, jangan diubah
    judul: str
    uraian: str
    cara: str
    siapkan: Callable     # (o) -> (meja, None, None)
    cek: Callable         # (o, meja) -> kekurangannya, atau ""
    tanya: str = ""
    satuan: str = ""
    jawaban: Callable = None
    toleransi: float = 0.05
    setelah: str = ""
    larang: tuple = ()


def kosongkan(psu):
    """Setelan awal: semua mati, 0 V, proteksi mati."""
    psu.nyala, psu.aktif, psu.rangkai, psu.menu = True, 1, "", "utama"
    psu.lanjut.henti_semua()
    psu.lanjut.awal()
    psu.kunci, psu.pesan, psu.medan, psu.ketik, psu.kursor = False, "", "", "", 0
    for n, k in psu.kanal.items():
        k.pakai(Kanal(n).setelan())
        k.keluar, k.trip = False, ""


def _siap(benda="r10", merah="1+", hitam="1-", **setelan):
    """setelan: ch1=(volt, ampere), hidup=(kanal, ...)"""
    def siap(o):
        m = o.meja
        kosongkan(m.psu)
        for nama, isi in setelan.items():
            if nama.startswith("ch"):
                m.psu.setel(int(nama[2]), "v", isi[0])
                m.psu.setel(int(nama[2]), "i", isi[1])
        m.ganti_benda(benda)
        m.pasang_kabel(merah, hitam)
        return m, None, None
    return siap


def _utuh(m):
    return "" if not m.benda.rusak else f"{m.benda.pesan_rusak} Tekan “Ulangi dari awal”."


def _hidup(m, n):
    return "" if m.psu.kanal[n].keluar else f"Keluaran CH{n} belum menyala. Tekan On/Off-nya."


def _dekat(x, sasaran, toleransi=0.02):
    return abs(x - sasaran) <= toleransi * max(abs(sasaran), 1e-9)


def _cek_lampu(o, m):
    k = m.psu.kanal[1]
    return _utuh(m) or ("" if _dekat(k.v, 12) else "Vset CH1 belum 12 V.") or (
        "" if k.i >= 1.25 else "Batas arusnya terlalu kecil untuk lampu 1,2 A.") or _hidup(m, 1)


def _cek_papan(o, m):
    if _utuh(m):
        return _utuh(m)
    if m.kabel != {"merah": "3+", "hitam": "3-"}:
        return "Pindahkan kabelnya ke terminal CH3: merah ke +, hitam ke −."
    k = m.psu.kanal[3]
    return ("" if _dekat(k.v, 5) else "Vset CH3 belum 5 V.") or (
        "" if k.i <= 0.25 else "Turunkan batas arus CH3 ke 0,2 A supaya papannya aman.") or _hidup(m, 3)


def _cek_halus(o, m):
    k = m.psu.kanal[1]
    return "" if abs(k.v - 13.8) < 1e-6 else f"Vset-nya {k.v:.3f} V, seharusnya 13,8 V.".replace(
        ".", ",", 1)


def _cek_cc(o, m):
    k = m.psu.kanal[1]
    return _utuh(m) or _hidup(m, 1) or ("" if k.cc and _dekat(k.i, 0.5) else
                                       "Turunkan batas arusnya ke 0,5 A sampai tertulis CC.")


def _cek_korslet(o, m):
    k = m.psu.kanal[1]
    return _hidup(m, 1) or ("" if k.i <= 0.101 else "Batas arusnya masih di atas 0,1 A.")


def _cek_led(o, m):
    k = m.psu.kanal[1]
    if _utuh(m):
        return _utuh(m)
    return _hidup(m, 1) or ("" if 0.008 <= m.benda.arus <= 0.022 else
                            "Arus LED-nya seharusnya sekitar 10 sampai 20 mA.") or (
        "" if k.cc else "Yang mengatur harus batas arusnya, jadi harus tertulis CC.")


def _cek_ovp(o, m):
    k = m.psu.kanal[1]
    if not k.ovp_nyala:
        return "OVP belum menyala. F3 (Protect), lalu F3 (OVP ON)."
    if not _dekat(k.ovp, 13):
        return "OVP belum 13 V."
    return "" if k.trip == "OVP" else "Naikkan Vset melewati 13 V dan lihat apa yang terjadi."


def _cek_ocp(o, m):
    k = m.psu.kanal[1]
    if not k.ocp_nyala:
        return "OCP belum menyala. F3 (Protect), lalu F4 (OCP ON)."
    if not _dekat(k.ocp, 0.8):
        return "OCP belum 0,8 A."
    return "" if k.trip == "OCP" else "Nyalakan keluarannya. Resistor 10 Ω di 12 V menarik 1,2 A."


def _cek_seri(o, m):
    p = m.psu
    if p.rangkai != "SER":
        return "Tekan F4 (Series)."
    if m.kabel != {"merah": "1+", "hitam": "2-"}:
        return "Kabel merah ke CH1+, kabel hitam ke CH2−."
    return ("" if _dekat(p.kanal[1].v, 24) else "Vset CH1 seharusnya 24 V, setengah dari 48 V.") or (
        _hidup(m, 1) or _hidup(m, 2))


def _cek_simetris(o, m):
    p = m.psu
    if p.rangkai != "SER":
        return "Tekan F4 (Series)."
    if not _dekat(p.kanal[1].v, 15):
        return "Vset CH1 seharusnya 15 V."
    if _hidup(m, 1) or _hidup(m, 2):
        return _hidup(m, 1) or _hidup(m, 2)
    return "" if m.kabel == {"merah": "2-", "hitam": "1-"} else (
        "Pindahkan kabel merah ke CH2−, dan kabel hitam ke COM (CH1−).")


def _cek_paralel(o, m):
    p = m.psu
    if p.rangkai != "PAR":
        return "Tekan F5 (Parallel)."
    if p.kanal[1].v < 30.5:
        return "Naikkan Vset CH1 sampai 32 V."
    if _hidup(m, 1) or _hidup(m, 2):
        return _hidup(m, 1) or _hidup(m, 2)
    return "" if m.benda.arus > 3.05 else "Arusnya belum lebih dari 3 A. Naikkan batas arus CH1."


def _cek_aki(o, m):
    k = m.psu.kanal[1]
    if not k.load:
        return "Tekan F6 (Load Mode)."
    if k.jenis != "CC" or not _dekat(k.li, 2):
        return "Pilih CC, lalu Iset 2 A."
    return _hidup(m, 1)


def _hambatan(m):
    """Hambatan dalam aki, dari tegangan tanpa beban dan dengan beban."""
    return m.benda.dalam


def _cek_kunci(o, m):
    p = m.psu
    if not p.kunci:
        return "Tekan Lock."
    return "" if p.kanal[1].keluar else "Sekarang nyalakan CH1. On/Off tetap bekerja saat terkunci."


def _cek_memori(o, m):
    isi = m.psu.memori.get("3")
    if not isi or not _dekat(isi[1][0], 9) or not _dekat(isi[1][1], 0.25):
        return "Setel CH1 ke 9 V dan 0,25 A, tekan Memory, putar kenop ke nomor 3, lalu F3 (Save)."
    k = m.psu.kanal[1]
    if not m.sudah_kosong:
        m.sudah_kosong = _dekat(k.v, 5)
        return "Tersimpan. Sekarang ubah Vset CH1 menjadi 5 V, lalu tekan Periksa."
    return "" if _dekat(k.v, 9) else "Panggil lagi: Memory, nomor 3, lalu F4 (Recall)."


def _cek_sequence(o, m):
    s = m.psu.lanjut.seq[1]
    if s.awal or s.grup != 3:
        return "Setel Start 0 dan Groups 3 di F1 (Set)."
    for n, volt in enumerate((3.0, 6.0, 9.0)):
        v, _, lama = s.baris(n)
        if abs(v - volt) > 0.01 or lama != 2:
            return f"Grup {n} seharusnya {volt:.0f} V selama 2 detik. Ubah di F2 (Edit)."
    if s.tuntas:
        return ""
    return "Tunggu sampai grup terakhir." if s.mulai is not None else "Sekarang tekan F5 (SEQ.On)."


def _cek_pantau(o, m):
    p = m.psu.lanjut.pantau[1]
    if p.tanda["i"] != ">" or not _dekat(p.nilai["i"], 0.5):
        return "Advance, F4 (Monitor), F2 (Current). Setel > 0,5 A dengan F4 (Define) dan F1 (Set)."
    if "Outoff" not in p.henti:
        return "Pilih Outoff di F4 (Stop Type)."
    if p.terpicu:
        return ""
    return ("Tekan F5 (MON.On), lalu nyalakan CH1." if not p.jalan else
            "Monitor sudah siaga. Nyalakan CH1.")


def _cek_rekam(o, m):
    j = m.psu.lanjut
    if j.rekam_grup != 5 or j.rekam_jeda != 1:
        return "Setel Period 1 detik (F1) dan Groups 5 (F2)."
    if len(j.data_rekam) >= 5:
        return ""
    return "Tunggu sampai 5 catatan." if j.rekam_mulai is not None else "Tekan F5 (REC.On)."


def _siap_menyala(*arg, **kw):
    siap = _siap(*arg, **kw)

    def mulai(o):
        hasil = siap(o)
        o.meja.psu.kanal[1].keluar = True
        o.meja.sambung()
        return hasil
    return mulai


def _siap_memori(o):
    o.meja.psu.memori.pop("3", None)
    o.meja.sudah_kosong = False
    return _siap()(o)


TUGAS = [
    Tugas("lampu", "Nyalakan lampu 12 V", "Lampu 12 V, 1,2 A sudah tersambung ke CH1. Nyalakan "
          "dengan terang penuh.",
          "CH1, F1, 1 2, F1 (V). F2, 1 . 5, F1 (A). Lalu On/Off di bawah CH1.",
          _siap("lampu"), _cek_lampu, "Berapa daya yang terbaca?", "W",
          lambda m: m.benda.volt * m.benda.arus,
          setelah="Daya = tegangan × arus. Batas arusnya sengaja sedikit di atas kebutuhan lampu."),
    Tugas("papan", "Beri daya papan 5 V", "Papan mikrokontroler ini rusak di atas 6 V atau jika "
          "terbalik. Beri 5 V dari CH3, dengan batas arus 0,2 A.",
          "Seret kabel merah ke CH3+ dan hitam ke CH3−. CH3, F1, 5, F1. F2, 0 . 2, F1. On/Off CH3.",
          _siap("papan"), _cek_papan,
          setelah="CH3 paling tinggi 5,5 V, jadi salah ketik pun tidak merusak papannya."),
    Tugas("halus", "Geser dengan kenop", "Ubah Vset CH1 dari 12 V menjadi 13,8 V tanpa mengetik.",
          "F1, tekan panah kiri sampai garis bawahnya di angka pertama setelah koma, lalu putar "
          "kenop 18 langkah.", _siap("r100", ch1=(12.0, 1.0)), _cek_halus,
          setelah="13,8 V adalah tegangan pengisian aki mobil."),
    Tugas("cc", "Lihat CC bekerja", "Resistor 10 Ω di 12 V ingin menarik 1,2 A. Batasi menjadi 0,5 A.",
          "F2, 0 . 5, F1. Nyalakan CH1, lalu lihat tulisan CV berubah menjadi CC merah.",
          _siap("r10", ch1=(12.0, 3.0)), _cek_cc, "Berapa tegangannya sekarang?", "V",
          lambda m: m.benda.volt,
          setelah="Tegangannya turun menjadi 0,5 A × 10 Ω = 5 V. Arusnya yang dijaga tetap."),
    Tugas("korslet", "Mengatur batas arus dengan korslet",
          "Cara umum menyetel batas arus: korsletkan kabelnya, lalu setel arusnya. Buat 0,1 A.",
          "F1, 5, F1. F2, 0 . 1, F1. Nyalakan CH1. Arusnya berhenti di 0,1 A.",
          _siap("korslet"), _cek_korslet, "Berapa volt yang terbaca saat korslet?", "V",
          lambda m: m.benda.volt, 0.6,
          "Hampir 0 V. Catu daya ini aman dikorslet selama batas arusnya bekerja."),
    Tugas("led", "LED tanpa resistor", "Nyalakan LED tanpa resistor dengan aman, memakai batas arus.",
          "Setel batas arusnya dulu: F2, 1 5, F2 (mA). Baru F1, 5, F1, lalu On/Off.",
          _siap("led0"), _cek_led,
          setelah="Batas arus 15 mA menjaganya. Di rangkaian sungguhan tetap pakai resistor."),
    Tugas("ovp", "OVP memutus", "Pasang OVP 13 V, lalu buktikan bahwa OVP memutus.",
          "F3 (Protect), F1 (OVP), 1 3, F1. F3 (OVP ON), F6. Nyalakan CH1, lalu naikkan Vset ke 14 V.",
          _siap("r100", ch1=(12.0, 0.5)), _cek_ovp,
          setelah="Tulisan OVP menjadi merah dan keluarannya mati. Tekan On/Off untuk menyalakan "
                  "lagi setelah Vset diturunkan."),
    Tugas("ocp", "OCP memutus", "Pasang OCP 0,8 A pada CH1 12 V dengan resistor 10 Ω.",
          "F3, F2 (OCP), 0 . 8, F1. F4 (OCP ON), F6. Lalu On/Off CH1.",
          _siap("r10", ch1=(12.0, 3.0)), _cek_ocp,
          setelah="Bedanya dengan batas arus: OCP mematikan keluaran, bukan menahan arusnya."),
    Tugas("seri", "Buat 48 V", "Satu kanal hanya sampai 32 V. Buat 48 V untuk resistor 100 Ω.",
          "F4 (Series). CH1, F1, 2 4, F1. Kabel merah di CH1+, hitam di CH2−. Nyalakan CH1 dan CH2.",
          _siap("r100", ch1=(0.0, 0.5), ch2=(0.0, 0.5)), _cek_seri,
          "Berapa tegangan di resistornya?", "V", lambda m: abs(m.benda.volt),
          setelah="24 V + 24 V. Hati-hati: di atas 60 V DC mulai berbahaya bila tersentuh."),
    Tugas("simetris", "Tegangan negatif", "Buat −15 V terhadap COM.",
          "F4 (Series), Vset CH1 15 V, nyalakan CH1 dan CH2. COM ada di CH1−. Kabel hitam di COM, "
          "merah di CH2−.", _siap("r100", ch1=(0.0, 0.5), ch2=(0.0, 0.5)), _cek_simetris,
          setelah="Multimeternya terbaca terbalik karena titik itu 15 V di bawah COM. CH1+ ke COM "
                  "tetap +15 V."),
    Tugas("paralel", "Lebih dari 3 A", "Beri resistor 10 Ω arus lebih dari 3 A.",
          "F5 (Parallel). CH1: 32 V, 3 A. Kabel di CH1+ dan CH1−. Nyalakan CH1 dan CH2.",
          _siap("r10kuat"), _cek_paralel, "Berapa arusnya?", "A", lambda m: m.benda.arus,
          setelah="Setiap kanal memberi setengahnya."),
    Tugas("aki", "Uji aki yang sehat", "Tarik 2 A dari aki 12 V memakai mode Load.",
          "Kabel aki sudah di CH1. F6 (Load Mode), F1 (Iset), 2, F1 (A). On/Off CH1.",
          _siap("aki"), _cek_aki, "Berapa tegangan aki saat ditarik 2 A?", "V",
          lambda m: m.benda.volt, 0.01,
          "Turunnya hanya 0,3 V. Hambatan dalam = 0,3 V ÷ 2 A = 0,15 Ω, berarti sehat."),
    Tugas("aki_lemah", "Uji aki yang lemah", "Tanpa beban aki ini masih 12,4 V. Tarik 2 A dan cari "
          "hambatan dalamnya.",
          "Sama seperti tadi. Hambatan dalam = (tegangan tanpa beban − tegangan dengan beban) ÷ 2 A.",
          _siap("aki_lemah"), _cek_aki, "Berapa hambatan dalamnya?", "Ω", _hambatan, 0.1,
          "2 Ω terlalu besar. Tegangan tanpa beban saja tidak cukup untuk menilai aki."),
    Tugas("kunci", "Kunci panelnya", "CH1 sudah disetel 9 V. Kunci panelnya, lalu nyalakan CH1.",
          "Tekan Lock. Coba F1: tidak bereaksi. Lalu On/Off CH1.", _siap("r100", ch1=(9.0, 0.5)),
          _cek_kunci, setelah="Tekan F6 untuk membuka kunci."),
    Tugas("memori", "Simpan dan panggil", "Simpan CH1 9 V, 0,25 A ke nomor 3, ubah menjadi 5 V, lalu "
          "panggil lagi.",
          "F1 9 F1, F2 0 . 2 5 F1. Memory, putar kenop ke 3, F3 (Save), F6. F1 5 F1, Periksa. "
          "Memory, F4 (Recall).", _siap_memori, _cek_memori,
          setelah="Setelah dipanggil, semua keluaran mati. Nyalakan lagi setelah memeriksanya."),
    Tugas("sequence", "Tegangan bertahap", "Buat CH1 mengeluarkan 3 V, 6 V, lalu 9 V, masing-masing "
          "2 detik.",
          "Advance, F2. F1 (Set), F3 (Groups) 3 F1, F6. F2 (Edit): F3 3 F1, F2 2 F1. Putar kenop ke "
          "grup 1: F3 6 F1, F2 2 F1. Grup 2: F3 9 F1, F2 2 F1. F6, F5 (SEQ.On).",
          _siap("r100", ch1=(0.0, 0.5)), _cek_sequence,
          setelah="Lampu SEQ di atas layar menunjukkan urutannya sedang berjalan."),
    Tugas("pantau", "Mati otomatis", "CH1 12 V memberi arus ke resistor 10 Ω. Buat Monitor yang "
          "mematikannya jika arusnya lebih dari 0,5 A.",
          "Advance, F4. F2 (Current): F4 (Define) sampai >, F1 (Set) 0 . 5 F1, F6. F5 (MON.On), lalu "
          "On/Off CH1.", _siap("r10", ch1=(12.0, 3.0)), _cek_pantau,
          setelah="Bedanya dengan OCP: Monitor juga bisa mengawasi tegangan dan daya, dan bisa "
                  "sekadar memberi tahu."),
    Tugas("rekam", "Merekam keluaran", "CH1 sudah menyala. Rekam keluarannya 5 kali, setiap 1 detik.",
          "Advance, F5. F1 (Period) 1 F1, F2 (Groups) 5 F1, F5 (REC.On).",
          _siap_menyala("r10", ch1=(5.0, 1.0)), _cek_rekam,
          setelah="Untuk menyimpannya: F4 (Memory), panah kanan ke USB, F3 (Save). Berkasnya ada di "
                  "folder usb."),
]


class ModulTugas:
    DAFTAR = TUGAS
    KUNCI = {t.kunci: t for t in TUGAS}


def _contoh(*arg, **kw):
    siap = _siap(*arg, **kw)

    def contoh(o):
        m, _, _ = siap(o)
        for n in kw.get("hidup", (1, 0)):
            if n in m.psu.kanal:
                m.psu.kanal[n].keluar = True
        m.sambung()
        return m, None
    return contoh


MISI = [
    Misi("nyala", "Periksa sebelum menyalakan", "GPP-4323 tanpa kabel apa pun di terminalnya.",
         "1. Periksa sakelar tegangan di panel belakang: harus sesuai listrik 220 V.\n2. Tekan "
         "POWER.\n3. Lihat tombol On/Off keempat kanal.", _contoh("r100", ch1=(0.0, 1.0), hidup=()),
         (("Semua On/Off padam", "tepat", "Benar. Setel dulu, baru nyalakan."),
          ("Ada yang hijau", "hampir", "Tekan All On/Off untuk mematikannya sebelum memasang kabel."),
          ("Layar tetap gelap", "salah", "Cabut kabelnya, lalu periksa sakelar tegangan dan "
                                         "sekeringnya."))),
    Misi("volt", "Cocokkan dengan multimeter", "Multimeter di DCV, probe ke terminal CH1.",
         "1. CH1: 12 V, batas 0,1 A.\n2. Nyalakan On/Off CH1.\n3. Baca multimeternya.",
         _contoh("r100", ch1=(12.0, 0.5)), (),
         ((11.6, 12.4, "tepat", "Cocok, termasuk ketelitian multimeter analog 3%."),
          (10.5, 13.5, "hampir", "Agak jauh. Periksa titik nol jarum multimeternya.")), "V",
         "Tegangan di multimeter"),
    Misi("korslet", "Batas arus", "Satu kabel jepit di terminal CH1.",
         "1. CH1: 3 V, batas arus 0,5 A.\n2. Hubungkan CH1+ dan CH1− dengan kabel jepit.\n3. "
         "Nyalakan, lalu baca arusnya.", _contoh("korslet", ch1=(3.0, 0.5)), (),
         ((0.48, 0.52, "tepat", "Batas arusnya bekerja, dan tertulis CC."),
          (0, 0.05, "hampir", "Kabelnya belum menghubungkan kedua terminal.")), "A",
         "Arus yang terbaca"),
    Misi("seri", "Tegangan seri", "Multimeter di DCV 50 V, probe di CH1+ dan CH2−.",
         "1. F4 (Series).\n2. Vset CH1 10 V.\n3. Nyalakan CH1 dan CH2.\n4. Baca multimeternya.",
         _contoh("r100", "1+", "2-", ch1=(10.0, 0.5)), (),
         ((19, 21, "tepat", "Benar: 10 V + 10 V."),
          (9, 11, "hampir", "Itu satu kanal saja. Probe hitamnya di CH2−, bukan CH1−.")), "V",
         "Tegangan gabungan"),
]


class ModulMisi:
    DAFTAR = MISI
    periksa_angka = staticmethod(periksa_angka)
