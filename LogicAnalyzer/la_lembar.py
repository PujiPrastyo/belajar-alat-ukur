"""Lembar kerja untuk logic analyzer asli, dengan sebuah Arduino Uno sebagai sumber sinyalnya."""

from lembar_alat import SERIBU, Isian, Lembar, Ukur

_PWM = 490.2                                 # pin 9 Arduino Uno: 16 MHz / 64 / 510
_LEBAR = 64 / 255 / _PWM


def _persen(nilai, p):
    """nilai: fungsi dari isian. p: persen yang masih wajar."""
    return lambda x: (nilai(x), nilai(x) * (1 - p / 100), nilai(x) * (1 + p / 100))


_KABEL = ("Arduino Uno dan kabel USB-nya", "Logic analyzer, PulseView, dan dua kabel penjepit")
_SETENGAH = ((2, "Dua kali lipatnya. Mungkin kursornya mengapit dua pulsa."),
             (0.5, "Setengahnya. Mungkin kursornya hanya mengapit sebagian."))
DAFTAR = (
    Lembar("pwm", "PWM dari Arduino", "Mengukur frekuensi dan lebar pulsa PWM di pin 9.", _KABEL,
           ("Unggah programnya. Sambungkan GND alat ke GND Arduino, lalu CH0 ke pin 9.",
            "Rekam di 1 MHz, 100 k cuplikan.",
            "Dengan kursor, ukur satu periode, lalu satu pulsa tinggi."), (),
           (Ukur("frek", "Frekuensi", "Hz", "Kursor dari tepi naik ke tepi naik.",
                 _persen(lambda x: _PWM, 2.5),
                 ((2, "Itu frekuensi pin 5 dan 6. Periksa nomor pinnya."), *_SETENGAH[1:], *SERIBU)),
            Ukur("lebar", "Lebar pulsa tinggi", "s", "Kursor dari tepi naik ke tepi turun.",
                 _persen(lambda x: _LEBAR, 3),
                 ((191 / 64, "Itu bagian rendahnya. Ukur bagian yang hijau."),
                  (255 / 64, "Itu satu periode penuh."), *SERIBU))),
           "Pulsanya 64/255 bagian dari periode, tepat seperti angka di analogWrite.",
           "Angka apa di analogWrite supaya pulsanya tepat setengah periode?",
           "void setup() {\n  analogWrite(9, 64);   // 64 dari 255, sekitar 25%\n}\n\nvoid loop() {}"),
    Lembar("uart", "Lebar bit UART", "Membuktikan hubungan baud rate dengan lebar satu bit.", _KABEL,
           ("Unggah programnya. GND ke GND, CH0 ke pin 1 (TX).",
            "Pemicu turun di D0, 1 MHz, 100 k cuplikan, lalu Run.",
            "Huruf U adalah 01010101, jadi setiap pulsanya selebar satu bit. Ukur salah satunya.",
            "Ukur juga dari tepi turun bit start sampai tepi turun bit start berikutnya.",
            "Tambahkan pembaca UART dan pastikan hurufnya terbaca."),
           (Isian("baud", "Baud rate di program", "", 9600.0),),
           (Ukur("bit", "Lebar satu bit", "s", "Kursor di kedua tepi satu pulsa.",
                 _persen(lambda x: 1 / x["baud"], 2.5), (*_SETENGAH, *SERIBU)),
            Ukur("bingkai", "Waktu satu huruf", "s", "Dari bit start ke bit start berikutnya.",
                 _persen(lambda x: 10 / x["baud"], 2.5),
                 ((0.8, "Itu hanya 8 bit datanya. Bit start dan stop ikut dihitung."),
                  (0.9, "Kurang satu bit. Bit start dan stop ikut dihitung."), *SERIBU))),
           "Satu bit = 1 ÷ baud rate, dan satu huruf memakai 10 bit: start, 8 data, dan stop.",
           "Berapa huruf per detik paling banyak pada 115200 baud?",
           "void setup() {\n  Serial.begin(9600);\n}\n\nvoid loop() {\n  Serial.print(\"UU\");\n"
           "  delay(50);\n}"),
    Lembar("cuplik", "Akibat laju cuplik yang rendah",
           "Melihat sendiri bagaimana laju cuplik membatasi ketelitian waktu.", _KABEL,
           ("Pakai program dan sambungan lembar 1.", "Rekam di 1 MHz, lalu ukur lebar pulsa tingginya.",
            "Ganti ke 20 kHz, rekam lagi, lalu ukur pulsa yang sama."), (),
           (Ukur("cepat", "Lebar pulsa di 1 MHz", "s", "Kursor dari tepi naik ke tepi turun.",
                 _persen(lambda x: _LEBAR, 3), ((191 / 64, "Itu bagian rendahnya."), *SERIBU)),
            Ukur("lambat", "Lebar pulsa di 20 kHz", "s", "Satu cuplikan setiap 50 µs.",
                 lambda x: (5e-4, 4.4e-4, 5.6e-4), ((191 / 64, "Itu bagian rendahnya."), *SERIBU))),
           "Di 20 kHz hasilnya selalu kelipatan 50 µs. Ketelitian waktunya satu cuplikan.",
           "Berapa laju cuplik paling rendah supaya lebar pulsa ini terukur sampai 1%?",
           "void setup() {\n  analogWrite(9, 64);\n}\n\nvoid loop() {}"),
    Lembar("i2c", "Clock I²C", "Mengukur kecepatan jalur I²C dan waktu yang dipakai satu byte.",
           (*_KABEL[:1], "Modul I²C apa saja, misalnya OLED, RTC, atau sensor",
            "Logic analyzer, PulseView, dan tiga kabel penjepit"),
           ("Jalankan programnya, atau program modul Anda sendiri. SCL ada di A5, SDA di A4.",
            "GND ke GND, CH0 ke SCL, CH1 ke SDA. Pemicu turun di D1, 4 MHz, 100 k cuplikan.",
            "Ukur satu periode SCL, lalu dari bit pertama sebuah byte sampai bit pertama byte "
            "berikutnya."),
           (Isian("frek", "Clock yang disetel", "Hz", 1e5),),
           (Ukur("scl", "Frekuensi SCL", "Hz", "Kursor dari tepi naik ke tepi naik SCL.",
                 lambda x: (x["frek"], 0.8 * x["frek"], 1.03 * x["frek"]), SERIBU,
                 kecil="Lebih lambat dari setelannya. Resistor pull-up yang terlalu besar bisa menjadi "
                       "sebabnya."),
            Ukur("byte", "Waktu satu byte", "s", "Sembilan clock: 8 bit dan ACK.",
                 lambda x: (9 / x["frek"], 8.7 / x["frek"], 13 / x["frek"]),
                 ((8 / 9, "Kurang satu clock. ACK ikut dihitung."), *SERIBU))),
           "Setiap byte memakai sembilan clock, karena penerimanya menjawab dengan ACK.",
           "Berapa lama membaca 7 byte waktu dari jam DS1307, termasuk alamatnya?",
           "#include <Wire.h>\n\nvoid setup() {\n  Wire.begin();\n}\n\nvoid loop() {\n"
           "  for (byte a = 8; a < 120; a++) {   // memindai semua alamat\n"
           "    Wire.beginTransmission(a);\n    Wire.endTransmission();\n  }\n  delay(200);\n}"),
)
