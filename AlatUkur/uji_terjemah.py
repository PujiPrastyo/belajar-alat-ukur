"""Tes terjemahan: semua teks di kode punya padanan, dan isinya utuh. Jalankan: python uji_terjemah.py

Jika ada yang belum diterjemahkan, tambahkan ke terjemahan/en/<alat>.json. Teks yang memang sama di
kedua bahasa, misalnya nama tombol alat, ditulis dengan padanan yang sama.
"""

import ast
import json
import random
import re
import unittest
from pathlib import Path

import terjemah
from pemuat import Pemuat

AKAR = Path(__file__).resolve().parent.parent
# bahasa.py berisi tulisan bawaan Qt, suara.py tidak punya teks, dan sisanya bukan bagian aplikasi.
LEWATI = {"bahasa", "suara", "terjemah", "main", "buat_exe", "buat_installer", *terjemah.TETAP}


def modul(folder):
    return [p for p in sorted((AKAR / folder).glob("*.py"))
            if p.stem not in LEWATI and not p.stem.startswith("uji")]


def teks_di(berkas):
    """(teks, baris) setiap teks di sebuah modul, kecuali docstring. Isi f-string ditulis {}."""
    pohon = ast.parse(berkas.read_text(encoding="utf-8"))
    lewati = terjemah.penjelasan(pohon)
    for n in ast.walk(pohon):
        if isinstance(n, ast.JoinedStr):
            lewati |= {id(v) for v in n.values}
            yield terjemah.pola(n), n.lineno
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in lewati:
            yield n.value, n.lineno


def tampil(teks):
    """Kira-kira: dua kata berurutan, atau kata berhuruf besar. Kunci dan gaya tidak termasuk."""
    isi = re.sub(r"\{\}|<[^>]+>", " ", teks)
    if re.search(r"[{;]\s*[\w-]+:|^#|background|QPush|font-", isi):
        return False
    return bool(re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}", isi)
                or re.fullmatch(r"[A-Z][a-z]{2,}.*", isi.strip(), re.S))


def kata_sisipan(p):
    """(kata, baris) yang dipilih di dalam f-string, misalnya {'naik' if x else 'turun'}."""
    for luar in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if isinstance(luar, ast.FormattedValue) and isinstance(luar.value, ast.IfExp):
            for n in (luar.value.body, luar.value.orelse):
                if isinstance(n, ast.Constant) and re.fullmatch(r"[a-z]{3,}( [a-z]+)*", str(n.value)):
                    yield n.value, n.lineno


class UjiKamus(unittest.TestCase):
    def test_kata_sisipan(self):
        """Satu kata di tengah kalimat tidak terlihat seperti teks, jadi dicari tersendiri."""
        for folder, nama in terjemah.KAMUS.items():
            isi = terjemah.kamus("en", nama)
            kurang = [f"{p.name}:{n} {t}" for p in modul(folder) for t, n in kata_sisipan(p)
                      if not {t, f"{p.stem}:{t}"} & set(isi)]
            self.assertEqual(kurang, [], folder)

    def test_lengkap(self):
        """Setiap teks yang tampil ada di kamus."""
        for bahasa, _ in terjemah.BAHASA[1:]:
            for folder, nama in terjemah.KAMUS.items():
                isi, kurang = terjemah.kamus(bahasa, nama), []
                for p in modul(folder):
                    kurang += [f"{p.name}:{n} {t[:70]!r}" for t, n in teks_di(p)
                               if tampil(t) and t not in isi and f"{p.stem}:{t}" not in isi
                               and f"{p.stem}={t}" not in isi]
                with self.subTest(bahasa=bahasa, folder=folder):
                    self.assertEqual(kurang, [])

    def test_tidak_usang(self):
        """Tidak ada terjemahan untuk teks yang sudah dihapus atau diubah di kode."""
        for bahasa, _ in terjemah.BAHASA[1:]:
            semua = set()
            for folder, nama in terjemah.KAMUS.items():
                di = {p.stem: {t for t, _ in teks_di(p)} for p in modul(folder)}
                punya = set().union(*di.values())
                semua |= punya
                berkas = terjemah.FOLDER / bahasa / f"{nama}.json"
                usang = []
                for kunci in json.loads(berkas.read_text("utf-8")):
                    m = re.match(r"(\w+)[:=](.*)", kunci, re.S)
                    if kunci not in punya and not (m and m[2] in di.get(m[1], ())):
                        usang.append(kunci[:70])
                with self.subTest(bahasa=bahasa, folder=folder):
                    self.assertEqual(usang, [])
            umum = json.loads((terjemah.FOLDER / bahasa / "umum.json").read_text("utf-8"))
            self.assertEqual([k[:70] for k in umum if k not in semua], [])

    def test_utuh(self):
        """Jumlah isian, baris, dan spasi tepinya sama. Angkanya memakai titik desimal."""
        for berkas in sorted(terjemah.FOLDER.glob("*/*.json")):
            for asli, jadi in json.loads(berkas.read_text("utf-8")).items():
                if jadi is None:
                    continue
                asli = re.sub(r"^[a-z_0-9]+[:=](?=.)", "", asli)      # tanpa nama modulnya
                with self.subTest(berkas=berkas.name, teks=asli[:60]):
                    self.assertEqual(asli.count("\n"), jadi.count("\n"))
                    self.assertEqual(len(re.findall(r"\{\}", asli)),
                                     len(re.findall(r"\{\d*\}", jadi)) or asli.count("{}"))
                    self.assertEqual((asli[:1] == " ", asli[-1:] == " "),
                                     (jadi[:1] == " ", jadi[-1:] == " "))
                    self.assertNotRegex(jadi, r"(?<![\d.])\d+,\d(?!\d\d)")


class UjiPengganti(unittest.TestCase):
    ISI = {"Halo dunia": "Hello world", "{} dari {}": "{1} has {0}", "m:mati": "off", "m=mati": "dead",
           "Lampu": "Lamp", "m:Lampu": None}

    def jalankan(self, kode):
        pohon = ast.parse(kode)
        ganti = terjemah._Pengganti(self.ISI, "m", terjemah.penjelasan(pohon))
        ruang = {}
        exec(compile(ganti.visit(pohon), "m", "exec"), ruang)
        return ruang

    def test_teks(self):
        r = self.jalankan('"""Halo dunia"""\na = "Halo dunia"\nb = f"{1 + 1} dari {7}"\n'
                          'c = f"{\'Halo dunia\'}!"\nd = "Halo lagi"')
        self.assertEqual((r["__doc__"], r["a"], r["b"], r["c"], r["d"]),
                         ("Halo dunia", "Hello world", "7 has 2", "Hello world!", "Halo lagi"))
        self.assertEqual(self.jalankan('a = "Lampu"')["a"], "Lampu")

    def test_hanya_yang_tampil(self):
        """Kunci dan pembanding tetap, supaya jalannya kode tidak berubah."""
        r = self.jalankan('a = {"mati": "mati"}\nb = "mati"\nc = a["mati"] if "x" != "mati" else 0\n'
                          'd = [k for k in ("mati", "nyala") if k in ("mati",)]')
        self.assertEqual((r["a"], r["b"]), ({"mati": "dead"}, "off"))

    def test_koma_desimal(self):
        r = self.jalankan('a = f"{1.5:g}".replace(".", ",")\nb = "1,5".replace(",", ".")')
        self.assertEqual((r["a"], r["b"]), ("1.5", "1.5"))


class UjiKunci(unittest.TestCase):
    """Kunci yang disimpan di berkas kemajuan sama di semua bahasa."""
    FOLDER = {"multimeter": ("Multimeter", "Osiloskop"),
              "digital": ("MultimeterDigital", "Multimeter", "Osiloskop"),
              "lcr": ("LcrMeter", "Osiloskop"), "osiloskop": ("Osiloskop",),
              "logika": ("LogicAnalyzer", "Osiloskop"), "pembangkit": ("Pembangkit", "Osiloskop"),
              "catudaya": ("CatuDaya", "Osiloskop"),
              "lab": ("Lab", "Pembangkit", "CatuDaya", "LcrMeter", "LogicAnalyzer", "Osiloskop")}

    def kunci(self, bahasa, nama):
        terjemah.atur(bahasa)
        self.addCleanup(terjemah.atur, "id")
        pemuat = Pemuat(tuple(AKAR / f for f in self.FOLDER[nama]), f"kunci_{bahasa}_{nama}")
        hasil, isi = {}, terjemah.kamus("en", nama)     # yang ada di kamus: nama yang tampil
        isi = set(isi) | set(isi.values())
        for p in modul(self.FOLDER[nama][0]):
            m = pemuat.ambil(p.stem)
            for x, x_isi in vars(m).items():
                if x.isupper() and isinstance(x_isi, dict):
                    hasil[p.stem, x] = [k for k in x_isi if isinstance(k, str) and k not in isi]
                elif x.isupper() and isinstance(x_isi, (list, tuple)):
                    hasil[p.stem, x] = [getattr(k, "kunci", None) for k in x_isi]
        return hasil

    def test_sama(self):
        for nama in self.FOLDER:
            asli = self.kunci("id", nama)
            for bahasa, _ in terjemah.BAHASA[1:]:
                with self.subTest(alat=nama, bahasa=bahasa):
                    self.assertGreater(sum(map(len, asli.values())), 5)
                    self.assertEqual(self.kunci(bahasa, nama), asli)

    def test_soal_ulangan(self):
        """Soal yang salah dijawab dalam satu bahasa muncul lagi dalam bahasa lain."""
        acak = random.Random(5)
        for bahasa, _ in terjemah.BAHASA[1:]:
            for nama, modul_soal in (("multimeter", "harian"), ("digital", "cd_soal"),
                                     ("osiloskop", "harian"), ("lcr", "lcr_soal"),
                                     ("logika", "la_soal"), ("pembangkit", "sfg_soal"),
                                     ("catudaya", "psu_soal")):
                kunci = {}
                for b in ("id", bahasa):
                    terjemah.atur(b)
                    self.addCleanup(terjemah.atur, "id")
                    m = Pemuat(tuple(AKAR / f for f in self.FOLDER[nama]), f"ulang_{b}_{nama}").ambil(
                        modul_soal)
                    kunci[b] = m, {self._kunci(m, s) for s in self._soal(m, nama, acak)} - {""}
                    self.assertGreater(len(kunci[b][1]), 8, nama)
                for dari, ke in (("id", bahasa), (bahasa, "id")):
                    terjemah.atur(ke)
                    for k in kunci[dari][1]:
                        with self.subTest(alat=nama, dari=dari, kunci=k):
                            s = kunci[ke][0].dari_kunci(k)
                            self.assertIsNotNone(s)
                            self.assertEqual(self._kunci(kunci[ke][0], s), k)

    def _kunci(self, m, s):
        return m.kunci(s) if hasattr(m, "kunci") else s.kunci

    def _soal(self, m, nama, acak):
        if nama == "multimeter":
            p, s = m.pelajaran, m.soal
            return ([m.SoalSesi("teori", t) for t in p.TEORI]
                    + [m.SoalSesi("baca", s.buat_soal(f, True, acak)) for f in m.meter.BACA for _ in range(4)])
        if nama == "digital":
            return ([m.Soal("teori", t) for t in m.TEORI]
                    + [m.buat(j, acak) for j in ("satuan", "teliti") for _ in range(9)])
        sumber = m if hasattr(m, "JENIS") else m.soal
        return [sumber.buat(j, acak=acak) for j in sumber.JENIS for _ in range(6)]


if __name__ == "__main__":
    unittest.main()
