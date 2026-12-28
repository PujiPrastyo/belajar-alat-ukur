"""Pembaca protokol UART, I²C, SPI, 1-Wire, dan PWM. Pilihan dan tulisannya mengikuti decoder sigrok."""

from dataclasses import dataclass

NAMA = {"uart": "UART", "i2c": "I²C", "spi": "SPI", "onewire": "1-Wire", "pwm": "PWM"}
BAUD = (300, 1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600)
# Kanal: (kunci, tulisan, wajib). Pilihan: (kunci, tulisan, nilai awal, nilai yang ada).
KANAL = {
    "uart": (("rx", "RX (UART receive line)", False), ("tx", "TX (UART transmit line)", False)),
    "i2c": (("scl", "SCL (Serial clock line) *", True), ("sda", "SDA (Serial data line) *", True)),
    "spi": (("clk", "CLK (Clock) *", True), ("miso", "MISO (Master in, slave out)", False),
            ("mosi", "MOSI (Master out, slave in)", False), ("cs", "CS# (Chip-select)", False)),
    "onewire": (("owr", "OWR (1-Wire signal line) *", True),),
    "pwm": (("data", "Data (Data line) *", True),),
}
PILIHAN = {
    "uart": (("baud", "Baud rate", 115200, BAUD), ("bit", "Data bits", 8, (5, 6, 7, 8, 9)),
             ("paritas", "Parity", "none", ("none", "odd", "even")),
             ("stop", "Stop bits", 1.0, (1.0, 1.5, 2.0)),
             ("urut", "Bit order", "lsb-first", ("lsb-first", "msb-first")),
             ("format", "Data format", "hex", ("ascii", "dec", "hex", "oct", "bin"))),
    "i2c": (("alamat", "Displayed slave address format", "shifted", ("shifted", "unshifted")),),
    "spi": (("cs_aktif", "CS# polarity", "active-low", ("active-low", "active-high")),
            ("cpol", "Clock polarity", 0, (0, 1)), ("cpha", "Clock phase", 0, (0, 1)),
            ("urut", "Bit order", "msb-first", ("msb-first", "lsb-first"))),
    "onewire": (),
    "pwm": (("polaritas", "Polarity", "active-high", ("active-low", "active-high")),),
}
# Perintah pertama setelah reset, dan banyaknya byte alamat ROM sesudahnya.
PERINTAH_ROM = {0x33: ("Read ROM", 8), 0x55: ("Match ROM", 8), 0xCC: ("Skip ROM", 0),
                0xF0: ("Search ROM", 0), 0xEC: ("Alarm search", 0)}


@dataclass(frozen=True)
class Tanda:
    """Satu kotak hasil bacaan. teks: dari yang paling panjang sampai yang paling pendek."""
    dari: float
    sampai: float
    jenis: str                # start, data, bit, stop, ack, nack, alamat, paritas, salah
    teks: tuple
    nilai: int = None


class Pembaca:
    def __init__(self, jenis):
        self.jenis = jenis
        self.kanal = {k: None for k, _, _ in KANAL[jenis]}
        self.pilihan = {k: awal for k, _, awal, _ in PILIHAN[jenis]}
        self.baris = []       # [(nama barisnya, [Tanda, ...])]

    @property
    def nama(self):
        return NAMA[self.jenis]

    @property
    def lengkap(self):
        """Kanal yang diperlukan sudah dipilih semua."""
        k = self.kanal
        if any(k[n] is None for n, _, wajib in KANAL[self.jenis] if wajib):
            return False
        return self.jenis in ("i2c", "onewire", "pwm") or any(k[n] is not None for n in (
            ("rx", "tx") if self.jenis == "uart" else ("miso", "mosi")))

    def baca(self, rekaman):
        self.baris = []
        if rekaman is None or not self.lengkap:
            return
        kanal = {n: rekaman.kanal[i] for n, i in self.kanal.items() if i is not None}
        if self.jenis == "uart":
            for n in ("rx", "tx"):
                if n in kanal:
                    self.baris += _uart(rekaman, kanal[n], self.pilihan, n.upper())
        else:
            self.baris = {"i2c": _i2c, "spi": _spi, "onewire": _onewire,
                          "pwm": _pwm}[self.jenis](rekaman, kanal, self.pilihan)

    def tanda(self, *jenis):
        """Semua tanda dari jenis ini, dari semua baris."""
        return [t for _, isi in self.baris for t in isi if t.jenis in jenis]

    def nilai(self, awalan=""):
        """Byte yang terbaca di baris yang namanya diawali awalan."""
        return [t.nilai for nama, isi in self.baris if nama.startswith(awalan)
                for t in isi if t.jenis in ("data", "alamat")]


def tulis_byte(x, format_, bit=8):
    if format_ == "ascii":
        return chr(x) if 32 <= x <= 126 else f"[{x:02X}]"
    return {"hex": f"{x:0{(bit + 3) // 4}X}", "dec": str(x), "oct": f"{x:03o}",
            "bin": f"{x:0{bit}b}"}[format_]


# --- UART ----------------------------------------------------------------

def _uart(r, k, o, nama):
    w = r.laju / o["baud"]                               # cuplikan per bit
    bit, data, salah = [], [], []
    n, paritas = o["bit"], o["paritas"]
    pos = 0
    while True:
        e = k.tepi_sesudah(pos, 0)
        panjang = 1 + n + (paritas != "none")
        if e is None or e + (panjang + 0.5) * w >= r.banyak:
            break

        def di(ke):
            return k.nilai(int(e + (ke + 0.5) * w))
        nilai = [di(1 + i) for i in range(n)]
        for i, x in enumerate(nilai):
            bit.append(Tanda(e + (1 + i) * w, e + (2 + i) * w, "bit", (str(x),), x))
        if di(0):                                        # pulsanya lebih pendek dari satu bit
            salah.append(Tanda(e, e + w, "salah", ("Frame error", "Frame err", "FE")))
        data.append(Tanda(e, e + w, "start", ("Start bit", "Start", "S")))
        urut = nilai if o["urut"] == "lsb-first" else nilai[::-1]
        isi = sum(x << i for i, x in enumerate(urut))
        data.append(Tanda(e + w, e + (1 + n) * w, "data", (tulis_byte(isi, o["format"], n),), isi))
        if paritas != "none":
            benar = (sum(nilai) + di(1 + n) + (paritas == "odd")) % 2 == 0
            data.append(Tanda(e + (1 + n) * w, e + (2 + n) * w, "paritas" if benar else "salah",
                              ("Parity bit", "Parity", "P") if benar else
                              ("Parity error", "Parity err", "PE")))
        stop = di(panjang)
        akhir = e + (panjang + o["stop"]) * w
        if stop:
            data.append(Tanda(e + panjang * w, akhir, "stop", ("Stop bit", "Stop", "T")))
        else:
            salah.append(Tanda(e + panjang * w, akhir, "salah", ("Frame error", "Frame err", "FE")))
        pos = max(e + 1, int(e + (panjang + 0.5) * w))
    return [(f"{nama} bits", bit), (f"{nama} data", data)] + (
        [(f"{nama} warnings", salah)] if salah else [])


# --- I2C -----------------------------------------------------------------

def _i2c(r, kanal, o):
    c, d = kanal["scl"], kanal["sda"]
    bit, data = [], []
    mulai = False                                        # di antara START dan STOP
    kumpul, alamat, tulis = [], True, True
    saat = sorted({*c.tepi, *d.tepi})
    for i in saat:
        c0, c1, d0, d1 = c.nilai(i - 1), c.nilai(i), d.nilai(i - 1), d.nilai(i)
        if c0 and c1 and d0 != d1:                       # SDA berganti saat SCL tinggi
            if d1 == 0:
                data.append(Tanda(i, i, "start",
                                  ("Start repeat", "Sr") if mulai else ("Start", "S")))
                mulai, alamat, kumpul = True, True, []
            elif mulai:
                data.append(Tanda(i, i, "stop", ("Stop", "P")))
                mulai = False
            continue
        if not (mulai and c1 and not c0):
            continue
        lebar = _lebar_clock(c, i)
        kumpul.append((i, d1, lebar))
        if len(kumpul) == 8:                 # bitnya baru ditulis setelah satu byte lengkap
            bit += [Tanda(a, a + l, "bit", (str(x),), x) for a, x, l in kumpul]
            nilai = sum(x << (7 - n) for n, (_, x, _) in enumerate(kumpul))
            dari, sampai = kumpul[0][0], i + lebar
            if alamat:
                tulis = not nilai & 1
                x = nilai >> 1 if o["alamat"] == "shifted" else nilai
                arah = "write" if tulis else "read"
                data.append(Tanda(dari, sampai, "alamat", (f"Address {arah}: {x:02X}",
                                                           f"A{arah[0].upper()}: {x:02X}",
                                                           f"{x:02X}"), x))
            else:
                arah = "write" if tulis else "read"
                data.append(Tanda(dari, sampai, "data", (f"Data {arah}: {nilai:02X}",
                                                         f"D{arah[0].upper()}: {nilai:02X}",
                                                         f"{nilai:02X}"), nilai))
        elif len(kumpul) == 9:
            data.append(Tanda(i, i + lebar, "nack" if d1 else "ack", ("NACK", "N") if d1 else
                              ("ACK", "A")))
            kumpul, alamat = [], False
    return [("Bits", bit), ("Address/data", data)]


def _lebar_clock(c, i):
    """Panjang satu clock dalam cuplikan, dari tepi naik ini ke yang berikutnya."""
    lanjut = c.tepi_sesudah(i + 1, 1)
    turun = c.tepi_sesudah(i + 1, 0)
    separuh = (turun - i) * 2 if turun else 1
    return min(lanjut - i, separuh * 1.5) if lanjut else separuh


# --- SPI -----------------------------------------------------------------

def _spi(r, kanal, o):
    clk, cs = kanal["clk"], kanal.get("cs")
    aktif = 0 if o["cs_aktif"] == "active-low" else 1
    naik = o["cpol"] == o["cpha"]                        # tepi tempat datanya dibaca
    hasil, lain = {n: ([], []) for n in ("miso", "mosi") if n in kanal}, []
    kumpul = []

    def pilih(i):
        return cs is None or cs.nilai(i) == aktif
    batas = list(cs.tepi) if cs is not None else []
    for i in clk.tepi:
        while batas and batas[0] <= i:
            if kumpul and cs.nilai(batas[0]) != aktif:   # CS lepas sebelum satu byte penuh
                lain.append(Tanda(kumpul[0], batas[0], "salah",
                                  ("CS# was deasserted during this data word!", "CS#")))
            batas.pop(0)
            kumpul = []
        if clk.nilai(i) != naik or not pilih(i):
            continue
        kumpul.append(i)
        if len(kumpul) < 8:
            continue
        lebar = (kumpul[-1] - kumpul[0]) / 7
        for n, (bit, data) in hasil.items():
            nilai = [kanal[n].nilai(x) for x in kumpul]
            urut = nilai[::-1] if o["urut"] == "msb-first" else nilai
            isi = sum(x << b for b, x in enumerate(urut))
            bit += [Tanda(x - lebar / 2, x + lebar / 2, "bit", (str(v),), v)
                    for x, v in zip(kumpul, nilai)]
            data.append(Tanda(kumpul[0] - lebar / 2, kumpul[-1] + lebar / 2, "data",
                              (f"{isi:02X}",), isi))
        kumpul = []
    baris = []
    for n, (bit, data) in hasil.items():
        baris += [(f"{n.upper()} bits", bit), (f"{n.upper()} data", data)]
    return baris + ([("Other", lain)] if lain else [])


# --- 1-Wire --------------------------------------------------------------

def _onewire(r, kanal, _):
    """Kecepatan biasa: reset 480 µs, lalu satu bit setiap 60 sampai 120 µs."""
    k, us = kanal["owr"], r.laju / 1e6
    turun = [i for i in k.tepi if not k.nilai(i)]
    naik = [i for i in k.tepi if k.nilai(i)]
    bit, data = [], []
    kumpul, sisa, perintah, hadir = [], 0, False, False
    for i in turun:
        akhir = next((j for j in naik if j > i), None)
        if akhir is None:
            break
        rendah = (akhir - i) / us
        if rendah >= 480 * 0.98:             # satu cuplikan boleh meleset
            data.append(Tanda(i, akhir, "start", ("Reset", "R")))
            kumpul, sisa, perintah, hadir = [], 0, False, True
            continue
        if hadir:
            data.append(Tanda(i, akhir, "ack", ("Presence: true", "P")))
            hadir, perintah = False, True
            continue
        if not data:
            continue                         # rekamannya mulai di tengah percakapan
        x = 1 if rendah < 30 else 0
        kumpul.append((i, x))
        bit.append(Tanda(i, i + 60 * us, "bit", (str(x),), x))
        if len(kumpul) < 8:
            continue
        nilai, dari, sampai = sum(x << n for n, (_, x) in enumerate(kumpul)), kumpul[0][0], i + 60 * us
        kumpul = []
        if perintah:
            nama, sisa = PERINTAH_ROM.get(nilai, ("unrecognized", 0))
            data.append(Tanda(dari, sampai, "alamat", (
                f"ROM command: 0x{nilai:02X} '{nama}'", f"ROM: {nilai:02X}", f"{nilai:02X}"), nilai))
            perintah = False
        elif sisa:
            sisa -= 1
            data.append(Tanda(dari, sampai, "alamat", (f"ROM: 0x{nilai:02X}", f"{nilai:02X}"), nilai))
        else:
            data.append(Tanda(dari, sampai, "data", (f"Data: 0x{nilai:02X}", f"{nilai:02X}"), nilai))
    return [("Bits", bit), ("1-Wire", data)]


# --- PWM -----------------------------------------------------------------

def _waktu(detik):
    for kali, satuan in ((1, "s"), (1e3, "ms"), (1e6, "µs")):
        if detik * kali >= 1:
            return f"{detik * kali:.1f} {satuan}"
    return f"{detik * 1e9:.1f} ns"


def _pwm(r, kanal, o):
    k, aktif = kanal["data"], o["polaritas"] == "active-high"
    mulai = [i for i in k.tepi if bool(k.nilai(i)) == aktif]
    henti = [i for i in k.tepi if bool(k.nilai(i)) != aktif]
    duty, periode = [], []
    for a, b in zip(mulai, mulai[1:]):
        c = next((i for i in henti if a < i <= b), b)
        x = 100 * (c - a) / (b - a)
        duty.append(Tanda(a, b, "data", (f"{x:.6f}%", f"{x:.0f}%"), x))
        periode.append(Tanda(a, b, "bit", (_waktu((b - a) / r.laju),), (b - a) / r.laju))
    return [("Duty cycle", duty), ("Period", periode)]
