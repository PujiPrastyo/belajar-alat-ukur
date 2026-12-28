"""Uji sinyal, perekaman, pemicu, dan pembaca protokol. Jalankan: python uji_logika.py"""

import random
import unittest

import jalur
from jalur import PAPAN, crc_dallas, onewire, tetap
from logika import LAJU, Rekaman, Sesi, cuplik, jalur_terpasang
from pembaca import Pembaca


def sesi(papan, kabel, laju, banyak=100_000, gnd=True, **picu):
    s = Sesi(random.Random(5))
    s.laju, s.banyak = laju, banyak
    s.pemicu = {int(k[1]): v for k, v in picu.items()}
    s.jalur = jalur_terpasang(PAPAN[papan], {**kabel, **({"GND": "GND"} if gnd else {})})
    s.rekam(s.jalur)
    return s


def baca(s, jenis, kanal, **pilihan):
    p = s.tambah_pembaca(jenis)
    p.kanal.update(kanal)
    p.pilihan.update(pilihan)
    p.baca(s.rekaman)
    return p


class UjiRekaman(unittest.TestCase):
    def test_pwm(self):
        s = sesi("pwm", {0: "MOTOR"}, 1e6, 10_000)
        k = s.rekaman.kanal[0]
        naik = k.tepi_sesudah(1, 1)
        self.assertAlmostEqual(k.tepi_sesudah(naik + 1, 0) - naik, 250, delta=1)
        self.assertAlmostEqual(k.tepi_sesudah(naik + 1, 1) - naik, 1000, delta=1)
        self.assertEqual(s.rekaman.lama, 0.01)

    def test_alias(self):
        """Clock 2 MHz yang dicuplik terlalu lambat terlihat jauh lebih pelan, atau diam."""
        cepat, lambat = (sesi("pwm", {0: "CLK"}, x, 1000).rekaman.kanal[0] for x in (24e6, 1e6))
        self.assertAlmostEqual(len(cepat.tepi), 1000 / 6, delta=2)
        self.assertLess(len(lambat.tepi), 10)

    def test_masukan(self):
        """1,8 V tidak pernah terbaca tinggi, dan tanpa GND yang terbaca hanya derau."""
        self.assertEqual(sesi("lemah", {0: "TX"}, 1e6).rekaman.kanal[0].tepi, [])
        a = sesi("uart", {0: "TX"}, 1e6, gnd=False)
        b = sesi("uart", {0: "TX"}, 1e6)
        self.assertNotEqual(len(a.rekaman.kanal[0].tepi), len(b.rekaman.kanal[0].tepi))
        self.assertGreater(len(a.rekaman.kanal[0].tepi), 100)
        self.assertGreater(PAPAN["rs232"].pin["DB9"].volt, 5.25)

    def test_pemicu(self):
        s = sesi("uart", {0: "TX"}, 1e6, k0="f")
        r = s.rekaman
        self.assertEqual((r.kanal[0].nilai(r.picu - 1), r.kanal[0].nilai(r.picu)), (1, 0))
        self.assertEqual(r.waktu(r.picu), 0)
        s = sesi("hitung", {0: "Q0", 1: "Q1", 2: "Q2"}, 4e6, k0="r", k1="1", k2="1")
        r = s.rekaman
        self.assertEqual([r.kanal[i].nilai(r.picu) for i in range(3)], [1, 1, 1])
        s = sesi("uart", {0: "VCC"}, 1e6, k0="f")            # tidak pernah turun
        self.assertTrue(s.menunggu)
        self.assertIsNone(s.rekaman)

    def test_ringan(self):
        """Sinyal cepat dengan laju lambat tidak membuat rekamannya berat."""
        for papan, pin in (("pwm", "CLK"), ("spi", "CLK")):
            for laju in (LAJU[0], LAJU[-1]):
                s = sesi(papan, {0: pin}, laju, 1_000_000)
                self.assertLessEqual(len(s.rekaman.kanal[0].tepi), 300_000)

    def test_mulai_di_tepi(self):
        """Rekaman yang mulai tepat di sebuah tepi tetap menunjukkan tingkat yang benar."""
        for frek, duty in ((800, 0.6), (1000, 0.95), (2500, 0.5), (3000, 0.1)):
            for benih in range(40):
                s = Sesi(random.Random(benih))
                s.laju, s.banyak, s.pemicu = 1e6, 10_000, {0: "r"}
                s.rekam({0: jalur.pwm(frek, duty)})
                k, i = s.rekaman.kanal[0], s.rekaman.picu
                self.assertEqual((k.nilai(i - 1), k.nilai(i)), (0, 1), (frek, duty, benih))

    def test_genap(self):
        for p in PAPAN.values():
            for nama, j in p.pin.items():
                self.assertTrue(all(0 <= t < j.periode for t in j.tepi), (p.kunci, nama))
        with self.assertRaises(ValueError):
            jalur.Jalur(1, (0.1,))


class UjiPembaca(unittest.TestCase):
    def test_uart(self):
        s = sesi("uart", {0: "TX", 1: "RX"}, 1e6, k0="f")
        p = baca(s, "uart", {"rx": 0}, baud=9600, format="ascii")
        teks = "".join(t.teks[0] for t in p.tanda("data"))
        self.assertTrue(teks.startswith("HALO[0D][0A]"), teks)
        self.assertEqual(p.tanda("salah"), [])
        self.assertEqual([n for n, _ in p.baris], ["RX bits", "RX data"])
        keliru = baca(s, "uart", {"rx": 0}, baud=19200)
        self.assertNotEqual(keliru.nilai()[:4], list(b"HALO"))
        self.assertTrue(keliru.tanda("salah") or keliru.nilai() != list(b"HALO"))

    def test_paritas(self):
        j = jalur.uart(b"\x41\x43", 9600, 0.01, paritas="even")
        s = Sesi(random.Random(1))
        s.laju, s.banyak, s.pemicu = 1e6, 10_000, {0: "f"}
        s.rekam({0: j})
        benar = baca(s, "uart", {"rx": 0}, baud=9600, paritas="even")
        self.assertEqual((benar.nilai()[:2], benar.tanda("salah")), ([0x41, 0x43], []))
        salah = baca(s, "uart", {"rx": 0}, baud=9600, paritas="odd")
        self.assertEqual(salah.tanda("salah")[0].teks[0], "Parity error")

    def test_i2c(self):
        s = sesi("i2c", {0: "SCL", 1: "SDA"}, 4e6, 20_000, k1="f", k0="1")
        p = baca(s, "i2c", {"scl": 0, "sda": 1})
        teks = [t.teks[0] for t in p.baris[1][1]]
        self.assertEqual(teks[:16], [
            "Start", "Address write: 68", "ACK", "Data write: 00", "ACK", "Start repeat",
            "Address read: 68", "ACK", "Data read: 45", "ACK", "Data read: 30", "ACK", "Data read: 12",
            "NACK", "Stop", "Start"])
        self.assertIn("Address read: 48", teks)
        self.assertEqual(len(p.baris[0][1]) % 8, 0)          # clock untuk STOP bukan bit data
        p.pilihan["alamat"] = "unshifted"
        p.baca(s.rekaman)
        self.assertEqual(p.tanda("alamat")[0].teks[0], "Address write: D0")
        tukar = baca(s, "i2c", {"scl": 1, "sda": 0})
        self.assertNotEqual(tukar.nilai()[:3], p.nilai()[:3])

    def test_nack(self):
        s = sesi("nack", {0: "SCL", 1: "SDA"}, 2e6, 20_000, k1="f", k0="1")
        p = baca(s, "i2c", {"scl": 0, "sda": 1})
        self.assertEqual([t.teks[0] for t in p.baris[1][1]][:4],
                         ["Start", "Address write: 50", "NACK", "Stop"])

    def test_spi(self):
        kanal = {0: "CS", 1: "CLK", 2: "MOSI", 3: "MISO"}
        semua = {"cs": 0, "clk": 1, "mosi": 2, "miso": 3}
        s = sesi("spi", kanal, 24e6, 40_000, k0="f")
        p = baca(s, "spi", semua)
        self.assertEqual((p.nilai("MOSI")[:4], p.nilai("MISO")[:4]),
                         ([0x9F, 0, 0, 0], [0, 0xEF, 0x40, 0x16]))
        s = sesi("suhu", kanal, 24e6, 40_000, k0="f")
        hasil = {(a, b): baca(s, "spi", semua, cpol=a, cpha=b).nilai("MOSI")[:2]
                 for a in (0, 1) for b in (0, 1)}
        self.assertEqual(hasil[0, 1], [0x01, 0x00])
        self.assertNotEqual(hasil[0, 0], [0x01, 0x00])
        self.assertNotEqual(hasil[1, 1], [0x01, 0x00])

    def test_belum_lengkap(self):
        s = sesi("i2c", {0: "SCL", 1: "SDA"}, 4e6, 20_000)
        p = baca(s, "i2c", {"scl": 0})
        self.assertEqual((p.lengkap, p.baris), (False, []))


class UjiOneWireDanPwm(unittest.TestCase):
    def rekam(self, papan, pin, jenis, kanal, laju=1e6, banyak=100_000, **pilihan):
        return self.baca(PAPAN[papan].pin[pin], jenis, kanal, laju, banyak, **pilihan)

    def baca(self, jalur_, jenis, kanal, laju=1e6, banyak=100_000, **pilihan):
        p = Pembaca(jenis)
        p.kanal[kanal] = 0
        p.pilihan.update(pilihan)
        p.baca(Rekaman(laju, banyak, [cuplik(jalur_, 0.0, laju, banyak)]))
        return p

    def test_ds18b20(self):
        p = self.rekam("onewire", "DQ", "onewire", "owr")
        self.assertEqual([t.jenis for t in p.tanda("start", "ack")][:2], ["start", "ack"])
        self.assertEqual(p.tanda("alamat")[0].teks[0], "ROM command: 0xCC 'Skip ROM'")
        data = [t.nilai for t in p.tanda("data")][:10]
        self.assertEqual(data[:3], [0xBE, 0xB1, 0x01])
        self.assertEqual(data[9], crc_dallas(data[1:9]))
        self.assertAlmostEqual((data[2] << 8 | data[1]) / 16, 27.06, 2)

    def test_crc(self):
        """Contoh dari catatan aplikasi pabriknya: ROM 02 1C B8 01 00 00 00, pemeriksanya A2."""
        self.assertEqual(crc_dallas((0x02, 0x1C, 0xB8, 0x01, 0, 0, 0)), 0xA2)

    def test_match_rom(self):
        isi = (0x55, 1, 2, 3, 4, 5, 6, 7, 8, 0x44)
        p = self.baca(onewire(isi, 0.02), "onewire", "owr", banyak=15_000)
        self.assertEqual([t.nilai for t in p.tanda("alamat")], list(isi[:9]))
        self.assertEqual([t.nilai for t in p.tanda("data")], [0x44])

    def test_pwm(self):
        p = self.rekam("pwm", "MOTOR", "pwm", "data")
        t = p.tanda("data")[3]
        self.assertAlmostEqual(t.nilai, 25, 1)
        self.assertEqual(p.baris[1][1][3].teks[0], "1.0 ms")
        p = self.rekam("pwm", "MOTOR", "pwm", "data", polaritas="active-low")
        self.assertAlmostEqual(p.tanda("data")[3].nilai, 75, 1)

    def test_tanpa_sinyal(self):
        for jenis, kanal in (("onewire", "owr"), ("pwm", "data")):
            self.assertFalse(Pembaca(jenis).lengkap)
            self.assertEqual(self.baca(tetap(1), jenis, kanal, banyak=1000).tanda("data"), [])


if __name__ == "__main__":
    unittest.main()
