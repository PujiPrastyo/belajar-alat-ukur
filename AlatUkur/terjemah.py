"""Menerjemahkan aplikasi saat kodenya dimuat.

Semua teks ditulis langsung di kode, dalam bahasa Indonesia. Untuk bahasa lain, teks yang ada di
kamus diganti sebelum kodenya dijalankan, jadi kode dan pelajarannya tidak perlu diubah.

Kamusnya terjemahan/<bahasa>/<alat>.json, ditambah umum.json yang berlaku untuk semua alat:

    "Mulai latihan": "Start practice"
    "{} dari {} pelajaran lulus.": "{} of {} lessons passed."    isi f-string, berurutan
    "Ukur {} di {}": "At {1}, measure {0}"                       atau disebut nomornya
    "ajakan:malam": "evening"                    hanya di ajakan.py, kecuali kunci dan pembanding
    "kasus_lab=mati": "dead"                     hanya nilai {...} di kasus_lab.py
    "gambar_psu:Lampu": null                     tidak diterjemahkan di gambar_psu.py

Teks yang sama selalu diterjemahkan sama di satu alat, sehingga perbandingan antarteks tetap benar.
Yang disimpan di berkas kemajuan memakai kunci yang tidak pernah masuk kamus.
"""

import ast
import json
import re
from pathlib import Path

BAHASA = (("id", "Indonesia"), ("en", "English"))
FOLDER = Path(__file__).resolve().parent / "terjemahan"
# Nama folder di proyek. Di dalam .exe foldernya sudah memakai nama kamusnya.
KAMUS = {"AlatUkur": "utama", "Multimeter": "multimeter", "MultimeterDigital": "digital",
         "LcrMeter": "lcr", "Osiloskop": "osiloskop", "LogicAnalyzer": "logika",
         "Pembangkit": "pembangkit", "CatuDaya": "catudaya", "Lab": "lab"}

# Berisi nama folder dan berkas, bukan teks yang tampil.
TETAP = {"tempat", "versi"}

_BERMODUL = re.compile(r"[a-z_0-9]+[:=]")      # "ajakan:malam", hanya berlaku di satu modul

aktif = "id"
_INGAT, _KODE = {}, {}


def atur(bahasa):
    """Berlaku untuk modul yang dimuat sesudahnya."""
    global aktif
    aktif = bahasa if bahasa in dict(BAHASA) else "id"


def kamus(bahasa, nama):
    if (bahasa, nama) not in _INGAT:
        isi = {}
        for berkas in ("umum", nama):
            try:
                isi |= json.loads((FOLDER / bahasa / f"{berkas}.json").read_text("utf-8"))
            except OSError:
                pass                         # alat ini belum diterjemahkan
        _INGAT[bahasa, nama] = isi
    return _INGAT[bahasa, nama]


def asli(teks):
    """Teks Indonesianya, untuk kunci yang disimpan di berkas kemajuan."""
    if aktif == "id":
        return teks
    return next((k for (bahasa, _), isi in _INGAT.items() if bahasa == aktif
                 for k, v in isi.items() if v == teks and not _BERMODUL.match(k)), teks)


def pola(n):
    """Isi f-string sebagai teks: nilainya ditulis {}."""
    return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)


def penjelasan(pohon):
    """id() setiap docstring. Isinya tidak pernah tampil."""
    return {id(n.body[0].value) for n in ast.walk(pohon)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}


class _Pengganti(ast.NodeTransformer):
    def __init__(self, isi, modul, lewati):
        self.isi, self.modul, self.lewati = isi, modul, lewati

        self.kunci, self.nilai = set(), set()        # id() isi {kunci: nilai}, dan pembanding

    def _cari(self, teks, n=None):
        if self.isi.get(f"{self.modul}:{teks}", "") is None:
            return None
        calon = [teks]
        if id(n) not in self.kunci:
            calon.insert(0, f"{self.modul}:{teks}")
        if id(n) in self.nilai:
            calon.insert(0, f"{self.modul}={teks}")
        return next((self.isi[c] for c in calon if c in self.isi), None)

    def visit_Dict(self, n):
        self.kunci |= {id(k) for k in n.keys}
        self.nilai |= {id(v) for v in n.values}
        return self.generic_visit(n)

    def visit_Compare(self, n):
        self.kunci |= {id(x) for x in ast.walk(n)}
        return self.generic_visit(n)

    def visit_Subscript(self, n):
        self.kunci.add(id(n.slice))
        return self.generic_visit(n)

    def visit_Constant(self, n):
        if isinstance(n.value, str) and id(n) not in self.lewati:
            baru = self._cari(n.value, n)
            if baru is not None:
                return ast.copy_location(ast.Constant(baru), n)
        return n

    def visit_JoinedStr(self, n):
        baru = self._cari(pola(n))
        for v in n.values:
            if isinstance(v, ast.FormattedValue):
                v.value = self.visit(v.value)
        if baru is None:
            return n
        nilai, bagian, urut = [v for v in n.values if isinstance(v, ast.FormattedValue)], [], 0
        for i, x in enumerate(re.split(r"\{(\d*)\}", baru)):
            if i % 2:
                bagian.append(nilai[int(x) if x else urut])
                urut += 1
            elif x:
                bagian.append(ast.copy_location(ast.Constant(x), n))
        return ast.copy_location(ast.JoinedStr(bagian), n)

    def visit_Call(self, n):
        """angka.replace(".", ",") membuat koma desimal, yang hanya dipakai di bahasa Indonesia."""
        self.generic_visit(n)
        if (isinstance(n.func, ast.Attribute) and n.func.attr == "replace"
                and [getattr(a, "value", None) for a in n.args[:2]] == [".", ","]):
            n.args[1] = ast.copy_location(ast.Constant("."), n.args[1])
        return n


def kompilasi(berkas):
    """Kode sebuah modul, dalam bahasa yang aktif. Kode osiloskop dipakai enam alat, jadi diingat."""
    if (aktif, berkas) not in _KODE:
        _KODE[aktif, berkas] = _kompilasi(berkas)
    return _KODE[aktif, berkas]


def _kompilasi(berkas):
    teks = berkas.read_text(encoding="utf-8")
    if aktif == "id" or berkas.stem in TETAP:
        return compile(teks, str(berkas), "exec")
    pohon = ast.parse(teks, str(berkas))
    isi = kamus(aktif, KAMUS.get(berkas.parent.name, berkas.parent.name))
    return compile(_Pengganti(isi, berkas.stem, penjelasan(pohon)).visit(pohon), str(berkas), "exec")
