"""Materi logic analyzer: bagian PulseView, pelajaran, tugas terpandu, dan misi alat asli."""

from dataclasses import dataclass
from typing import Callable

from misi import Misi
from pelajaran import Pelajaran

BAGIAN = {
    "rekam": ("tombol Run", "Mulai merekam. Selama menunggu pemicu tulisannya menjadi Stop."),
    "pilih_alat": ("pilihan alat", "Menyambungkan PulseView ke alatnya: driver fx2lafw, lalu Scan."),
    "banyak": ("jumlah cuplikan", "Panjang rekaman = jumlah cuplikan ÷ laju cuplik."),
    "laju": ("laju cuplik", "Berapa kali per detik setiap kanal dibaca, paling cepat 24 MHz."),
    "perbesar": ("tombol Zoom In dan Zoom Out", "Memperbesar dan memperkecil waktu, sama dengan roda "
                                                "mouse."),
    "muat": ("tombol Zoom to Fit", "Menampilkan seluruh rekaman."),
    "kursor": ("tombol kursor", "Dua garis untuk mengukur waktu dan frekuensi."),
    "probe": ("tombol Configure Channels", "Memilih kanal yang ditampilkan."),
    "kunci": ("tombol Configure Device", "Mengatur bagian rekaman sebelum pemicu."),
    "pembaca": ("tombol pembaca protokol", "Menambahkan pembaca UART, I²C, SPI, 1-Wire, atau PWM."),
    "penggaris": ("skala waktu", "Titik nolnya di pemicu, atau di awal rekaman."),
    "label": ("nama kanal", "Klik untuk mengganti nama dan memilih pemicunya."),
    "jejak": ("bidang jejak", "Hijau berarti tinggi, merah berarti rendah."),
    "alat": ("logic analyzer", "Delapan masukan, −0,5 sampai 5,25 V. Lebih dari itu bisa rusak."),
    "GND": ("kabel GND", "Selalu dipasang lebih dulu, ke GND rangkaian."),
    "kanal": ("kabel kanal", "Nomornya sama dengan D0 sampai D7 di layar."),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "alatnya kotak kecil": "alat", "GND alat": "GND", "kanal ke jalur": "kanal", "Scan": "pilih_alat",
    "laju cuplik": "laju", "jumlah cuplikan": "banyak", "nama kanalnya": "label", "t = 0": "penggaris",
    "tombol kursor": "kursor", "memperbesar": "perbesar", "baud rate": "pembaca", "SCL": "kanal",
    "CPOL": "pembaca", "semua kanal": "label",
}

DAFTAR = [
    Pelajaran("panel", "Mengenal PulseView",
              "Osiloskop menggambar bentuk tegangan. Logic analyzer hanya mencatat tinggi atau rendah, "
              "tetapi di delapan jalur sekaligus, dan lebih lama.\n\nAlatnya kotak kecil 8 kanal 24 "
              "MHz. Yang menggambar dan membaca datanya program PulseView di komputer.", "kenali",
              target=10),
    Pelajaran("sambung", "Menyambungkan dengan aman",
              "1. GND alat ke GND rangkaian, sebelum yang lain.\n2. Kanal ke jalur sinyalnya.\n3. Di "
              "PulseView pilih driver fx2lafw, USB, Scan, lalu OK.\n\nDi atas 2,0 V terbaca tinggi, di "
              "bawah 0,8 V terbaca rendah. Cocok untuk rangkaian 3,3 V dan 5 V.\n\nDi Windows, alat "
              "aslinya memerlukan driver WinUSB, dipasang dengan Zadig yang ikut bersama PulseView.",
              "praktik", ("kenal", "kabel")),
    Pelajaran("cuplik", "Laju dan jumlah cuplikan",
              "Laju cuplik menentukan ketelitian waktu. Pakai paling sedikit 4 sampai 5 kali perubahan "
              "tercepat. Untuk mengukur lebar pulsa, lebih banyak lagi.\n\nJika terlalu lambat, sinyal "
              "cepat terlihat pelan atau hilang (alias).\n\nPanjang rekaman = jumlah cuplikan ÷ laju. "
              "100 k cuplikan di 1 MHz berarti 0,1 detik.", "praktik", ("alias", "panjang")),
    Pelajaran("picu", "Menunggu dengan pemicu",
              "Tanpa pemicu, rekaman dimulai kapan saja. Dengan pemicu, PulseView menunggu sampai "
              "syaratnya terjadi.\n\nKlik nama kanalnya, lalu pilih: rendah, tinggi, naik, turun, atau "
              "berubah. Jika beberapa kanal diberi pemicu, semuanya harus terpenuhi bersamaan.\n\n"
              "Garis putus-putus biru menandai saat pemicunya, yaitu t = 0.", "praktik",
              ("picu", "picu_dua")),
    Pelajaran("kursor", "Mengukur dengan kursor",
              "Tombol kursor memunculkan dua garis. Di antara benderanya tertulis jarak waktu, lalu "
              "kebalikannya, yaitu frekuensi.\n\nGarisnya menempel sendiri ke tepi sinyal yang dekat. "
              "Putar roda mouse untuk memperbesar.\n\nPeriode: dari tepi naik ke tepi naik. Lebar "
              "pulsa: dari tepi naik ke tepi turun.", "praktik", ("pwm", "servo")),
    Pelajaran("uart", "Membaca UART",
              "UART memakai satu jalur untuk setiap arah, tanpa clock. Saat diam jalurnya tinggi.\n\n"
              "Setiap byte: bit start (rendah), 8 bit data mulai dari yang paling rendah, lalu bit "
              "stop "
              "(tinggi).\n\nPengirim dan pembaca harus memakai baud rate yang sama. Jika belum "
              "diketahui, ukur pulsa yang paling sempit: baud rate = 1 ÷ lebarnya.", "praktik",
              ("teks", "baud")),
    Pelajaran("i2c", "Membaca I²C",
              "I²C memakai dua jalur untuk banyak perangkat: SCL (clock) dan SDA (data).\n\n• "
              "Start: SDA "
              "turun saat SCL tinggi.\n• 7 bit alamat, lalu satu bit baca atau tulis.\n• ACK: "
              "perangkatnya menarik SDA rendah. NACK: tidak ada yang menjawab.\n• Stop: SDA naik saat "
              "SCL tinggi.\n\nBanyak lembar data menulis alamat 8 bit, dua kali lipat alamat 7 bitnya.",
              "praktik", ("alamat", "nack")),
    Pelajaran("spi", "Membaca SPI",
              "SPI memakai empat jalur: CS memilih perangkat, CLK mengatur irama, MOSI dari "
              "mikrokontroler, dan MISO dari perangkatnya.\n\nAda empat mode:\n• CPOL: tingkat CLK "
              "saat "
              "diam.\n• CPHA: data dibaca di tepi pertama (0) atau kedua (1).\n\nModenya keliru? "
              "Bitnya "
              "bergeser dan byte-nya salah.", "praktik", ("flash", "mode")),
    Pelajaran("onewire", "Membaca 1-Wire dan PWM",
              "1-Wire memakai satu kabel data untuk perintah dan jawabannya. Sensor suhu DS18B20 "
              "memakainya.\n\n• Reset: jalurnya ditarik rendah 480 µs, lalu sensornya menjawab "
              "“hadir”.\n• Bit 1: rendah sebentar, sekitar 6 µs. Bit 0: rendah 60 µs.\n• Byte dikirim "
              "mulai dari bit yang paling rendah.\n\nPembaca PWM menuliskan duty cycle setiap periode, "
              "jadi Anda tidak perlu mengukurnya dengan kursor.\n\nDi PulseView asli, 1-Wire dibaca "
              "dua pembaca yang ditumpuk: link layer, lalu network layer.",
              "praktik", ("suhu1w", "duty")),
    Pelajaran("rusak", "Mencari penyebab kerusakan",
              "• Semua kanal kacau: GND belum tersambung.\n• Selalu rendah: tegangannya di bawah 2 V, "
              "salah pin, atau perangkatnya mati.\n• Byte tidak masuk akal: baud rate, mode, atau "
              "kanalnya tertukar.\n• Sinyal terlalu pelan: laju cupliknya kurang.\n\nRS-232 di "
              "konektor "
              "DB9 sampai ±12 V. Ukur sisi TTL-nya, sebelum MAX232.", "praktik",
              ("tanpa_gnd", "lemah", "pantul", "rs232")),
    Pelajaran("baca", "Membaca sendiri",
              "Setiap soal sudah direkam. Ukur dengan kursor atau tambahkan pembaca protokolnya, lalu "
              "tulis jawabannya. Byte ditulis heksadesimal, misalnya 0x4A.", "baca", ("campur",), 6),
    Pelajaran("akhir", "Ujian akhir",
              "Sepuluh rekaman campuran. Semuanya sudah pernah Anda latih.", "baca", ("campur",), 10),
]


@dataclass(frozen=True)
class Tugas:
    kunci: str            # disimpan di logika.json, jangan diubah
    judul: str
    uraian: str
    cara: str
    siapkan: Callable     # (o) -> (meja, None, None)
    cek: Callable         # (o, meja) -> kekurangannya, atau ""
    tanya: str = ""
    satuan: str = ""      # "hex" untuk jawaban heksadesimal
    jawaban: Callable = None
    toleransi: float = 0.02
    setelah: str = ""
    larang: tuple = ()

    def __post_init__(self):
        if self.satuan == "hex":                         # satu byte harus tepat
            object.__setattr__(self, "toleransi", 0.0)


def _siap(papan, kabel=None, tersambung=True, rekam=False, **setelan):
    def siap(o):
        o.meja.awal(papan, kabel, tersambung, **setelan)
        if rekam:
            o.meja.rekam_diam()
        return o.meja, None, None
    return siap


def _terpasang(m, *pin):
    """Kekurangan kabelnya. GND selalu diperiksa lebih dulu."""
    if m.pesan:
        return m.pesan
    if m.kabel.get("GND") != "GND":
        return "GND belum tersambung. Seret penjepit G ke pin GND."
    for nama in pin:
        if nama not in m.kanal_ke:
            return f"Pin {nama} belum tersambung ke salah satu kanal."
    return ""


def _terekam(m, *pin):
    """Kabelnya lengkap dan sudah direkam sesudah terpasang."""
    if _terpasang(m, *pin):
        return _terpasang(m, *pin)
    r = m.sesi.rekaman
    if m.sesi.menunggu:
        return "Masih menunggu pemicunya. Periksa syaratnya, atau tekan Stop."
    if r is None:
        return "Belum direkam. Tekan Run."
    if any(m.kabel_rekam.get(k) != m.kabel.get(k) for k in ("GND", *(m.kanal_ke[n] for n in pin))):
        return "Kabelnya berubah sesudah direkam. Tekan Run lagi."
    if any(not r.kanal[m.kanal_ke[n]].tepi for n in pin):
        return "Belum ada sinyal di rekamannya. Tekan Run lagi, atau rekam lebih lama."
    return ""


def _kursor(m, benar, apa, toleransi=0.02):
    if m.sesi.kursor is None:
        return "Kursornya belum dinyalakan."
    tepat = abs(m.sesi.beda / benar - 1) <= toleransi
    return "" if tepat else f"Kedua kursor belum tepat mengapit {apa}."


def _pembaca(m, jenis, kanal, nama):
    """(Pembaca atau None, kekurangannya). kanal: {kunci: nama pin}"""
    ada = [p for p in m.sesi.pembaca if p.jenis == jenis]
    if not ada:
        return None, f"Tambahkan pembaca {nama} lewat tombol segi enam kuning-hijau."
    p = ada[-1]
    if not p.lengkap:
        return None, "Klik label pembacanya, lalu pilih kanalnya."
    for kunci, pin in kanal.items():
        if p.kanal[kunci] != m.kanal_ke.get(pin):
            return None, f"Kanal {kunci.upper()} pada pembacanya belum menunjuk ke pin {pin}."
    return p, ""


def _cek_kenal(o, m):
    return "" if m.sesi.tersambung else ("PulseView belum mengenali alatnya. Klik <No Device>, pilih "
                                         "fx2lafw, USB, Scan, lalu OK.")


def _cek_kabel(o, m):
    return _terekam(m, "TX")


def _cek_alias(o, m):
    if _terpasang(m, "CLK"):
        return _terpasang(m, "CLK")
    if m.sesi.rekaman.laju < 8e6:
        return "Clock-nya 2 MHz. Pilih laju paling sedikit 4 kali lipatnya, lalu tekan Run."
    return _terekam(m, "CLK") or _kursor(m, 5e-7, "satu periode, dari tepi naik ke tepi naik", 0.13)


def _cek_panjang(o, m):
    if _terekam(m, "SERVO"):
        return _terekam(m, "SERVO")
    r = m.sesi.rekaman
    if r.lama < 0.1 - 1e-9:
        return f"Rekamannya baru {r.lama * 1000:g} ms. Naikkan jumlah cuplikan atau turunkan lajunya."
    return "" if r.laju >= 1e5 else "Lajunya terlalu pelan. Pilih 100 kHz atau lebih."


def _cek_picu(o, m):
    if _terekam(m, "TX"):
        return _terekam(m, "TX")
    if m.sesi.pemicu.get(m.kanal_ke["TX"]) != "f":
        return "Bit start dimulai dengan tepi turun. Klik nama kanalnya, pilih pemicu turun."
    return "" if m.sesi.rekaman.dipicu else "Pemicunya sudah benar. Tekan Run."


def _cek_picu_dua(o, m):
    pin = ("Q0", "Q1", "Q2", "Q3")
    if _terekam(m, *pin):
        return _terekam(m, *pin)
    r = m.sesi.rekaman
    nilai = [r.kanal[m.kanal_ke[n]].nilai(r.picu) for n in pin]
    if not r.dipicu:
        return "Belum ada pemicunya. Klik nama kanalnya satu per satu."
    isi = sum(x << i for i, x in enumerate(nilai))
    return "" if isi == 9 else (f"Saat pemicunya, pencacahnya bernilai {isi}, bukan 9 (Q3 Q2 Q1 Q0 "
                                "= 1001).")


def _cek_teks(o, m):
    if _terekam(m, "TX"):
        return _terekam(m, "TX")
    p, kurang = _pembaca(m, "uart", {}, "UART")
    if p is None:
        return kurang
    if m.kanal_ke["TX"] not in p.kanal.values():
        return "Pilih kanal yang tersambung ke pin TX."
    if p.pilihan["baud"] != 9600:
        return "Baud rate-nya belum 9600."
    ascii_ = p.pilihan["format"] == "ascii"
    return "" if ascii_ else "Ganti Data format ke ascii supaya hurufnya terbaca."


def _cek_baud(o, m):
    if _terekam(m, "TX"):
        return _terekam(m, "TX")
    p, kurang = _pembaca(m, "uart", {}, "UART")
    if p is None:
        return kurang
    if p.pilihan["baud"] != 38400 or m.kanal_ke["TX"] not in p.kanal.values():
        return "Hasilnya belum masuk akal. Ukur pulsa yang paling sempit, lalu pakai 1 ÷ lebarnya."
    return "" if p.tanda("data") else "Tekan Run sekali lagi, rekamannya belum berisi byte utuh."


def _cek_alamat(o, m):
    if _terekam(m, "SCL", "SDA"):
        return _terekam(m, "SCL", "SDA")
    p, kurang = _pembaca(m, "i2c", {"scl": "SCL", "sda": "SDA"}, "I²C")
    if p is None:
        return kurang
    return "" if p.tanda("alamat") else "Rekamannya belum memuat alamatnya. Tekan Run lagi."


def _cek_flash(o, m):
    pin = ("CS", "CLK", "MOSI", "MISO")
    if _terekam(m, *pin):
        return _terekam(m, *pin)
    p, kurang = _pembaca(m, "spi", {"clk": "CLK", "mosi": "MOSI", "miso": "MISO", "cs": "CS"}, "SPI")
    if p is None:
        return kurang
    if m.sesi.rekaman.laju < 8e6:
        return "Laju cupliknya kurang untuk clock-nya. Pilih 8 MHz atau lebih, lalu tekan Run."
    benar = [t.nilai for t in p.tanda("data")][:1]
    return "" if benar else "Rekamannya belum memuat byte utuh. Tekan Run lagi."


def _cek_mode(o, m):
    if _cek_flash(o, m):
        return _cek_flash(o, m)
    p = [p for p in m.sesi.pembaca if p.jenis == "spi"][-1]
    if p.pilihan["cpol"] != 0:
        return "CLK rendah saat diam, jadi Clock polarity-nya 0."
    return "" if p.pilihan["cpha"] == 1 else ("Datanya berganti di tepi naik, jadi dibacanya di tepi "
                                              "turun: Clock phase 1.")


def _cek_1wire(o, m):
    if _terekam(m, "DQ"):
        return _terekam(m, "DQ")
    p, kurang = _pembaca(m, "onewire", {"owr": "DQ"}, "1-Wire")
    if p is None:
        return kurang
    if m.sesi.rekaman.laju < 2.5e5:
        return "Bit 1 hanya 6 µs. Pilih laju 1 MHz atau lebih, lalu tekan Run."
    return "" if len(p.tanda("data")) > 3 else "Rekamannya belum memuat jawabannya. Tekan Run lagi."


def _cek_pwm(o, m):
    if _terekam(m, "MOTOR"):
        return _terekam(m, "MOTOR")
    p, kurang = _pembaca(m, "pwm", {"data": "MOTOR"}, "PWM")
    if p is None:
        return kurang
    return "" if p.tanda("data") else "Rekam lebih lama, supaya ada periode yang utuh."


def _cek_gnd(o, m):
    if m.kabel.get("GND") != "GND":
        return "Semua kanalnya kacau. Kabel apa yang belum terpasang?"
    return _cek_kabel(o, m)


def _cek_lemah(o, m):
    if _terpasang(m, "TX"):
        return _terpasang(m, "TX")
    return "" if m.sesi.rekaman is not None else "Tekan Run, lalu lihat apa yang terekam."


def _cek_pantul(o, m):
    if _terekam(m, "KEY"):
        return _terekam(m, "KEY")
    if m.sesi.pemicu.get(m.kanal_ke["KEY"]) not in ("f", "e") or not m.sesi.rekaman.dipicu:
        return "Pakai pemicu turun pada kanal KEY, lalu tekan Run."
    cukup = m.sesi.rekaman.laju >= 1e5
    return "" if cukup else "Pilih laju 100 kHz atau lebih supaya pantulannya terlihat."


def _cek_rs232(o, m):
    if "TTL" not in m.kanal_ke:
        return m.pesan or "Pilih pin yang tegangannya aman, yaitu TTL."
    return _terekam(m, "TTL")


def _tetap(x):
    return lambda m: x


def _berapa_turun(m):
    """Banyak tepi turun KEY di rekamannya."""
    k = m.sesi.rekaman.kanal[m.kanal_ke["KEY"]]
    return sum(not k.nilai(i) for i in k.tepi)


_UART = {"GND": "GND", 0: "TX"}
_I2C = {"GND": "GND", 0: "SCL", 1: "SDA"}
_SPI = {"GND": "GND", 0: "CS", 1: "CLK", 2: "MOSI", 3: "MISO"}

TUGAS = [
    Tugas("kenal", "Mengenalkan alat ke PulseView", "PulseView baru dibuka dan belum mengenali "
                                                    "alatnya.",
          "Klik <No Device>. Pilih fx2lafw, USB, tekan Scan, lalu OK.", _siap("uart", tersambung=False),
          _cek_kenal, setelah="Tidak ditemukan di alat asli? Pasang driver WinUSB dengan Zadig, "
                              "atau coba "
                              "kabel USB lain."),
    Tugas("kabel", "Merekam sinyal pertama", "Papan ini mengirim teks lewat pin TX. Pasang kabelnya, "
          "lalu rekam.", "Seret penjepit G ke GND, lalu penjepit 0 ke TX. Tekan Run.",
          _siap("uart", laju=1e6, banyak=100_000), _cek_kabel,
          setelah="Garis hijau berarti tinggi. UART yang sedang diam memang tinggi."),
    Tugas("alias", "Sinyal yang tertangkap keliru", "CLK sebenarnya 2 MHz, tetapi di 1 MHz tampak diam "
          "atau pelan. Pilih laju yang cukup, rekam lagi, lalu apit satu periodenya dengan kursor.",
          "Pilih 24 MHz, tekan Run. Putar roda mouse sampai pulsanya jelas, nyalakan kursor, lalu "
          "seret "
          "ke dua tepi naik yang berurutan.",
          _siap("pwm", {"GND": "GND", 0: "CLK"}, laju=1e6, banyak=10_000, rekam=True), _cek_alias,
          "Berapa frekuensi yang tertulis di antara kursor?", "Hz", lambda m: 1 / m.sesi.beda,
          setelah="Di 24 MHz satu periode hanya 12 cuplikan, jadi hasilnya bisa meleset satu "
                  "cuplikan."),
    Tugas("panjang", "Merekam lebih lama", "Pulsa servo berulang setiap 20 ms. Rekam paling sedikit 5 "
          "periode (0,1 detik) dengan laju 100 kHz atau lebih.",
          "100 k cuplikan di 1 MHz tepat 0,1 detik. Lalu tekan Run.",
          _siap("pwm", {"GND": "GND", 0: "SERVO"}, laju=1e6, banyak=1000), _cek_panjang,
          setelah="Laju tinggi dan rekaman panjang sama-sama menambah cuplikan. Pilih yang "
                  "diperlukan."),
    Tugas("picu", "Memicu pada bit start", "Rekam UART supaya selalu mulai tepat di bit start-nya.",
          "Klik label D0, pilih pemicu turun, lalu tekan Run.", _siap("uart", _UART, laju=1e6,
                                                                     banyak=100_000), _cek_picu,
          setelah="Garis putus-putus biru ada tepat di tepi turun pertama, di t = 0."),
    Tugas("picu_dua", "Pemicu dari empat kanal", "Rekam saat pencacah bernilai 9, yaitu Q3 Q2 Q1 Q0 = "
          "1 0 0 1.", "D0 (Q0) tinggi, D1 rendah, D2 rendah, D3 tinggi. Lalu tekan Run.",
          _siap("hitung", {"GND": "GND", 0: "Q0", 1: "Q1", 2: "Q2", 3: "Q3"}, laju=1e6, banyak=1000),
          _cek_picu_dua, setelah="Osiloskop dua kanal tidak bisa melakukan ini."),
    Tugas("pwm", "Mengukur PWM", "MOTOR adalah PWM. Ukur lebar pulsa tingginya dengan kursor.",
          "Perbesar dengan roda mouse. Nyalakan kursor, seret ke tepi naik dan tepi turun pulsa yang "
          "sama.", _siap("pwm", {"GND": "GND", 0: "MOTOR"}, laju=1e6, banyak=10_000, rekam=True),
          lambda o, m: _terekam(m, "MOTOR") or _kursor(m, 2.5e-4, "satu pulsa tinggi"),
          "Berapa lebar pulsanya?", "s", lambda m: m.sesi.beda,
          setelah="Periodenya 1 ms, jadi duty cycle-nya 25%."),
    Tugas("servo", "Mengukur frekuensi", "Ukur frekuensi pulsa servonya.",
          "Tempatkan kursor di dua tepi naik yang berurutan. Frekuensinya angka kedua di antara "
          "kursor.",
          _siap("pwm", {"GND": "GND", 0: "SERVO"}, laju=1e6, banyak=100_000, rekam=True),
          lambda o, m: _terekam(m, "SERVO") or _kursor(m, 0.02, "satu periode"),
          "Berapa frekuensinya?", "Hz", lambda m: 1 / m.sesi.beda,
          setelah="Servo biasa memakai 50 Hz. Lebar pulsanya, 1 sampai 2 ms, menentukan sudutnya."),
    Tugas("teks", "Membaca teks UART", "TX mengirim teks pada 9600 baud, 8N1. Tampilkan hurufnya.",
          "Tekan tombol segi enam, pilih UART. RX = D0, Baud rate = 9600, Data format = ascii.",
          _siap("uart", _UART, laju=1e6, banyak=100_000, pemicu={0: "f"}, rekam=True), _cek_teks,
          "Dalam heksadesimal, huruf pertamanya berapa?", "hex", _tetap(0x48),
          setelah="Teksnya HALO. H = 0x48. [0D][0A] di akhirnya berarti ganti baris."),
    Tugas("baud", "Mencari baud rate", "Modul GPS ini baud rate-nya tidak diketahui. Temukan, lalu "
          "pakai di pembaca UART.", "Ukur pulsa paling sempit dengan kursor: sekitar 26 µs, atau 38,4 "
          "kHz. Setel Baud rate = 38400.",
          _siap("gps", _UART, laju=4e6, banyak=100_000, pemicu={0: "f"}, rekam=True), _cek_baud,
          "Byte pertamanya dalam heksadesimal?", "hex", _tetap(0x24),
          setelah="0x24 adalah “$”. Semua kalimat NMEA dari GPS dimulai dengan huruf itu."),
    Tugas("alamat", "Mencari alamat I²C", "Dua perangkat di jalur yang sama. Baca alamat yang "
                                          "dipanggil "
          "pertama.", "Tambahkan pembaca I²C. SCL = D0, SDA = D1.",
          _siap("i2c", _I2C, laju=4e6, banyak=10_000, pemicu={1: "f"}, rekam=True), _cek_alamat,
          "Alamat pertamanya?", "hex", _tetap(0x68),
          setelah="0x68 adalah jam DS1307. Ganti Displayed slave address format ke unshifted: "
                  "alamatnya menjadi D0, bentuk 8 bitnya."),
    Tugas("nack", "Perangkat yang tidak menjawab", "EEPROM ini tidak pernah menyimpan data. Baca "
          "percakapannya, dan lihat jawabannya.", "Tambahkan pembaca I²C. SCL = D0, SDA = D1. Lihat "
          "tanda setelah alamatnya.", _siap("nack", _I2C, laju=4e6, banyak=10_000, pemicu={1: "f"},
                                            rekam=True), _cek_alamat,
          "Alamat yang tidak dijawab?", "hex", _tetap(0x50),
          setelah="NACK (N) berarti tidak ada yang menjawab. Periksa kaki alamat A0–A2, catu dayanya, "
                  "dan kabelnya."),
    Tugas("flash", "Membaca identitas flash", "Perintah 9F meminta identitas. Baca byte kedua di MISO, "
          "yaitu kode pabriknya.", "Tambahkan pembaca SPI. CLK = D1, MISO = D3, MOSI = D2, CS# = D0.",
          _siap("spi", _SPI, tampil={0, 1, 2, 3}, laju=24e6, banyak=10_000, pemicu={0: "f"},
                rekam=True), _cek_flash,
          "Kode pabriknya?", "hex", _tetap(0xEF),
          setelah="EF = Winbond. Dua byte berikutnya, 40 16, berarti seri W25Q dengan 4 MB."),
    Tugas("mode", "Mencari mode SPI", "Modul suhu ini dibaca dengan mode 0 dan hasilnya aneh. "
                                      "Lihat CLK "
          "saat diam dan saat datanya berganti, lalu betulkan.",
          "CLK = D1, MISO = D3, MOSI = D2, CS# = D0. Clock polarity = 0, Clock phase = 1.",
          _siap("suhu", _SPI, tampil={0, 1, 2, 3}, laju=24e6, banyak=10_000, pemicu={0: "f"},
                rekam=True), _cek_mode,
          "Byte kedua di MISO?", "hex", _tetap(0x40),
          setelah="MOSI sekarang 01 00 00: membaca register 01. Mode ini disebut mode 1."),
    Tugas("suhu1w", "Membaca sensor suhu 1-Wire", "Mikrokontroler meminta isi memori DS18B20 dengan "
          "perintah BE. Baca byte pertama yang dijawab sensornya.",
          "Tambahkan pembaca 1-Wire, OWR = D0. Setelah Reset ada CC (Skip ROM), lalu BE, lalu "
          "jawabannya.",
          _siap("onewire", {"GND": "GND", 0: "DQ"}, tampil={0}, laju=1e6, banyak=100_000,
                pemicu={0: "f"}, rekam=True), _cek_1wire,
          "Byte pertama jawabannya?", "hex", _tetap(0xB1),
          setelah="B1 lalu 01 dibaca terbalik: 0x01B1 = 433. Dibagi 16 menjadi 27,06 °C."),
    Tugas("duty", "Duty cycle tanpa kursor", "Baca duty cycle MOTOR dengan pembaca PWM.",
          "Tambahkan pembaca PWM, Data = D0. Angkanya ada di baris Duty cycle.",
          _siap("pwm", {"GND": "GND", 0: "MOTOR"}, tampil={0}, laju=1e6, banyak=100_000,
                rekam=True), _cek_pwm,
          "Berapa duty cycle-nya?", "%", _tetap(25),
          setelah="Untuk PWM yang berubah-ubah, cara ini jauh lebih cepat daripada kursor."),
    Tugas("tanpa_gnd", "Semua kanal kacau", "TX sudah tersambung, tetapi rekamannya acak. Cari "
          "sebabnya, perbaiki, lalu rekam ulang.", "Seret penjepit G ke pin GND, lalu tekan Run.",
          _siap("uart", {0: "TX"}, laju=1e6, banyak=100_000, rekam=True), _cek_gnd,
          setelah="Tanpa GND bersama, alat tidak punya acuan untuk menilai tinggi dan rendah."),
    Tugas("lemah", "Sinyal yang selalu rendah", "Modul ini menurut osiloskop mengirim data 1,8 V. "
          "Sambungkan dan rekam.", "G ke GND, 0 ke TX, lalu tekan Run.",
          _siap("lemah", laju=4e6, banyak=100_000), _cek_lemah,
          "Berapa volt paling rendah yang pasti terbaca tinggi?", "V", _tetap(2.0),
          setelah="1,8 V belum mencapai 2,0 V. Pasang pengubah tingkat 1,8 V ke 3,3 V di antaranya."),
    Tugas("pantul", "Tombol yang memantul", "Sekali ditekan, programnya menghitung beberapa kali. "
                                            "Rekam "
          "saat tombolnya turun.", "Klik D0, pilih pemicu turun, tekan Run. Perbesar di sekitar t = 0.",
          _siap("tombol", {"GND": "GND", 0: "KEY"}, laju=1e6, banyak=10_000), _cek_pantul,
          "Berapa kali sinyalnya turun di rekaman ini?", "", _berapa_turun, toleransi=0.01,
          setelah="Kontak logam memantul beberapa milidetik. Tunggu 10–20 ms di program sebelum "
                  "membaca "
                  "tombolnya lagi."),
    Tugas("rs232", "Memilih pin yang aman", "Papan RS-232. Rekam datanya dari pin yang aman untuk alat "
          "ini.", "G ke GND, 0 ke TTL, lalu tekan Run. DB9 jangan disentuh.",
          _siap("rs232", laju=1e6, banyak=100_000), _cek_rs232,
          setelah="DB9 bertegangan ±12 V. Masukan alat ini paling tinggi 5,25 V."),
]


class ModulTugas:
    DAFTAR = TUGAS
    KUNCI = {t.kunci: t for t in TUGAS}


# --- Misi dengan alat asli -----------------------------------------------

def _contoh(*arg, pembaca=None, kanal=None, pilihan=None, **kw):
    siap = _siap(*arg, rekam=True, **kw)

    def contoh(o):
        m, _, _ = siap(o)
        if pembaca:
            p = m.sesi.tambah_pembaca(pembaca)
            p.kanal.update(kanal or {})
            p.pilihan.update(pilihan or {})
            p.baca(m.sesi.rekaman)
            m.segarkan()
        return m, None
    return contoh


MISI = [
    Misi("kenal", "Alatnya dikenali", "Logic analyzer, kabel USB, dan PulseView yang sudah terpasang.",
         "1. Colokkan alatnya.\n2. Pilih driver fx2lafw, Scan.\n3. Jika tidak ada, jalankan Zadig dan "
         "pasang WinUSB untuk alat itu, lalu Scan lagi.", _contoh("uart", _UART, laju=1e6),
         (("Muncul “Saleae Logic”", "tepat", "Benar. Kebanyakan alat 24 MHz 8 kanal dikenali "
                                             "dengan nama "
                                            "itu."),
          ("Tidak ada perangkat", "hampir", "Coba kabel USB lain. Banyak kabel hanya untuk mengisi "
                                            "daya."),
          ("Muncul dengan nama lain", "tepat", "Tidak apa-apa selama driver-nya fx2lafw."))),
    Misi("blink", "PWM dari Arduino", "Arduino dengan analogWrite(9, 64), GND ke GND, CH ke pin 9.",
         "1. Rekam di 1 MHz, 100 k cuplikan.\n2. Ukur frekuensinya dengan kursor.",
         _contoh("pwm", {"GND": "GND", 0: "MOTOR"}, laju=1e6, banyak=10_000), (),
         ((470, 510, "tepat", "Benar, pin 9 memakai sekitar 490 Hz."),
          (950, 1000, "hampir", "Itu frekuensi pin 5 dan 6. Periksa nomor pinnya."),
          (1500, 2500, "hampir", "Itu kebalikan lebar pulsanya. Ukur satu periode.")), "Hz",
         "Frekuensi yang terbaca"),
    Misi("serial", "Membaca Serial.println", "Arduino dengan Serial.begin(9600), CH ke pin TX (1).",
         "1. Pemicu turun, 1 MHz.\n2. Tambahkan pembaca UART, 9600 baud, ascii.",
         _contoh("uart", _UART, laju=1e6, banyak=100_000, pemicu={0: "f"}, pembaca="uart",
                 kanal={"rx": 0}, pilihan={"baud": 9600, "format": "ascii"}),
         (("Teksnya terbaca", "tepat", "Benar. [0D][0A] di akhirnya berasal dari println."),
          ("Huruf acak", "hampir", "Baud rate di pembacanya belum sama dengan di program."),
          ("Banyak Frame error", "hampir", "Baud rate-nya keliru, atau GND belum tersambung."))),
    Misi("lebar", "Lebar satu bit", "Rekaman yang sama.",
         "1. Perbesar satu byte.\n2. Ukur pulsa yang paling sempit dengan kursor.",
         _contoh("uart", _UART, laju=1e6, banyak=100_000, pemicu={0: "f"}), (),
         ((1.0e-4, 1.09e-4, "tepat", "Benar: 1 ÷ 9600 = 104 µs."),
          (1.9e-4, 2.2e-4, "hampir", "Itu dua bit yang sama nilainya. Cari yang lebih sempit.")), "s",
         "Lebar satu bit"),
    Misi("i2c", "Memindai modul I²C", "Modul I²C apa saja, misalnya OLED atau RTC, dan programnya.",
         "1. SCL dan SDA ke dua kanal, GND ke GND.\n2. Pemicu turun di SDA, 4 MHz.\n3. Tambahkan "
         "pembaca "
         "I²C.", _contoh("i2c", _I2C, laju=4e6, banyak=10_000, pemicu={1: "f"}, pembaca="i2c",
                         kanal={"scl": 0, "sda": 1}),
         (("Alamat, lalu ACK", "tepat", "Benar. Perangkatnya menjawab."),
          ("Alamat, lalu NACK", "hampir", "Alamatnya keliru, atau modulnya belum mendapat daya."),
          ("Tidak ada Start", "salah", "SCL dan SDA mungkin tertukar, atau programnya belum "
                                       "mengirim."))),
]


class ModulMisi:
    DAFTAR = MISI

    @staticmethod
    def periksa_angka(misi, x):
        for dari, sampai, status, pesan in misi.rentang:
            if dari <= x <= sampai:
                return status, pesan
        return "salah", "Hasilnya jauh dari yang wajar. Periksa letak kursor dan awalan satuannya."
