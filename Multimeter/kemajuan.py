"""Menyimpan hasil latihan ke kemajuan.json di folder aplikasi."""

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

# Pada versi .exe, berkasnya disimpan di sebelah file .exe.
_FOLDER = Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent
BERKAS = _FOLDER / "kemajuan.json"

KATEGORI = {
    "DCV": "Baca skala DCV",
    "ACV": "Baca skala ACV",
    "DCA": "Baca skala DCA",
    "OHM": "Baca skala Ω",
    "lain": "Baca skala lain",
    "batas": "Pilih batas ukur",
    "komponen": "Uji komponen",
    "alat": "Cek alat",
    "rangkaian": "Cari kerusakan",
    "kasus": "Kasus perbaikan",
    "beban": "Pengaruh alat",
}

NILAI_LULUS = 80  # nilai ujian minimum


def kategori_baca(fungsi):
    """Skala di luar empat fungsi dasar dihitung bersama sebagai 'lain'."""
    return fungsi if fungsi in KATEGORI else "lain"


TERAKHIR = 20  # penilaian memakai 20 soal terakhir, supaya kemajuan cepat terlihat


class Kemajuan:
    KATEGORI = KATEGORI
    BUATAN = ("catatan", "rakitan", "lembar")           # dibuat pengguna sendiri

    def __init__(self, berkas=BERKAS):
        self.berkas = Path(berkas)
        self.gagal_simpan = False
        self.data = self._kosong()
        self._muat()

    @staticmethod
    def _kosong():
        return {"kategori": {}, "kesalahan": {}, "harian": {}, "pelajaran": [],
                "ujian": [], "catatan": [], "setelan": {}, "misi": [], "ulang": {},
                "harian_selesai": {}, "rakitan": [], "hari": {}, "lembar": {}}

    def _muat(self):
        try:
            isi = json.loads(self.berkas.read_text(encoding="utf-8"))
            for kunci, bawaan in self.data.items():
                # Berkas dari versi lama belum punya semua kunci.
                nilai = isi.get(kunci, bawaan)
                if type(nilai) is not type(bawaan):
                    raise TypeError(kunci)
                self.data[kunci] = nilai
            for k in self.data["kategori"].values():
                k["benar"], k["jumlah"], k["akhir"] = (
                    int(k["benar"]), int(k["jumlah"]), [bool(x) for x in k["akhir"]])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # Jangan menimpa berkas yang rusak: sisihkan, siapa tahu masih berguna.
            self.data = self._kosong()
            try:
                os.replace(self.berkas, self.berkas.with_suffix(".rusak.json"))
            except OSError:
                pass

    def _simpan(self):
        # Ditulis ke berkas sementara dulu supaya tidak rusak jika terhenti di tengah.
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.data, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
            os.replace(sementara, self.berkas)
            self.gagal_simpan = False
        except OSError:
            self.gagal_simpan = True

    def hitung_hari(self):
        """Satu kegiatan lagi hari ini, selain menjawab soal. Belum disimpan ke berkas."""
        hari = date.today().isoformat()
        self.data["hari"][hari] = self.data["hari"].get(hari, 0) + 1

    def per_hari(self):
        """Jumlah kegiatan pada tiap tanggal."""
        return {k: self.data["hari"].get(k, 0) + self.data["harian"].get(k, {"jumlah": 0})["jumlah"]
                for k in {**self.data["harian"], **self.data["hari"]}}

    def catat(self, kategori, benar, kesalahan=""):
        k = self.data["kategori"].setdefault(kategori,
                                             {"benar": 0, "jumlah": 0, "akhir": []})
        k["jumlah"] += 1
        k["benar"] += bool(benar)
        k["akhir"] = (k["akhir"] + [bool(benar)])[-TERAKHIR:]
        k["tanggal"] = date.today().isoformat()
        if kesalahan:
            daftar = self.data["kesalahan"]
            daftar[kesalahan] = daftar.get(kesalahan, 0) + 1
        hari = self.data["harian"].setdefault(date.today().isoformat(),
                                              {"benar": 0, "jumlah": 0})
        hari["jumlah"] += 1
        hari["benar"] += bool(benar)
        self._simpan()

    # --- Pelajaran, ujian, catatan, dan setelan --------------------------

    def lulus(self, pelajaran):
        return pelajaran in self.data["pelajaran"]

    def catat_lulus(self, pelajaran):
        if not self.lulus(pelajaran):
            self.data["pelajaran"].append(pelajaran)
            self.hitung_hari()
            self._simpan()

    def catat_ujian(self, nilai, detik):
        self.data["ujian"].append({"tanggal": date.today().isoformat(), "nilai": nilai,
                                   "detik": detik})
        self.hitung_hari()
        self._simpan()

    def nilai_ujian(self):
        """(nilai terakhir, nilai terbaik), atau None jika belum pernah ujian."""
        nilai = [u["nilai"] for u in self.data["ujian"]]
        return (nilai[-1], max(nilai)) if nilai else None

    def misi_selesai(self, misi):
        return misi in self.data["misi"]

    def catat_misi(self, misi):
        if not self.misi_selesai(misi):
            self.data["misi"].append(misi)
            self.hitung_hari()
            self._simpan()

    def simpan_rakitan(self, isi):
        self.data["rakitan"] = isi
        self._simpan()

    def tambah_catatan(self, catatan):
        self.data["catatan"].append({"tanggal": date.today().isoformat(), **catatan})
        self._simpan()

    def hapus_catatan_terakhir(self):
        if self.data["catatan"]:
            self.data["catatan"].pop()
            self._simpan()

    def setelan(self, kunci, bawaan):
        return self.data["setelan"].get(kunci, bawaan)

    def ubah_setelan(self, kunci, nilai):
        self.data["setelan"][kunci] = nilai
        self._simpan()

    # --- Latihan harian --------------------------------------------------

    def catat_ulang(self, kunci, benar, hari=None):
        """Soal yang salah dijadwalkan lagi. Yang benar mundur makin jauh, lalu hilang."""
        from harian import JEDA, berikutnya
        hari, ulang = hari or date.today(), self.data["ulang"]
        if not kunci or (benar and kunci not in ulang):
            return
        tahap = ulang[kunci]["tahap"] + 1 if benar else 0
        if tahap >= len(JEDA):
            del ulang[kunci]
        else:
            ulang[kunci] = {"tahap": tahap, "tanggal": berikutnya(tahap, hari)}
        self._simpan()

    def jatuh_tempo(self, hari=None):
        """Kunci soal yang waktunya diulang, yang paling lama lebih dulu."""
        hari = (hari or date.today()).isoformat()
        siap = [(x["tanggal"], k) for k, x in self.data["ulang"].items() if x["tanggal"] <= hari]
        return [k for _, k in sorted(siap)]

    def perlu_dilatih(self, kategori, hari=None):
        """Bobot 1 sampai 6: makin sering salah dan makin lama ditinggal, makin besar."""
        k = self.data["kategori"].get(kategori)
        if not k or not k["akhir"]:
            return 3.0
        try:
            lama = ((hari or date.today()) - date.fromisoformat(k["tanggal"])).days
        except (KeyError, ValueError):  # catatan dari versi lama
            lama = 7
        return 1 + 3 * (1 - self.nilai(kategori)) + 2 * min(max(lama, 0), 14) / 14

    def harian_sudah(self, hari=None):
        return self.data["harian_selesai"].get("tanggal") == (hari or date.today()).isoformat()

    def runtun(self, hari=None):
        """Berapa hari berturut-turut latihan harian selesai."""
        hari, x = hari or date.today(), self.data["harian_selesai"]
        masih = (hari.isoformat(), (hari - timedelta(days=1)).isoformat())
        return x.get("runtun", 0) if x.get("tanggal") in masih else 0

    def catat_harian(self, hari=None):
        hari = hari or date.today()
        if not self.harian_sudah(hari):
            self.data["harian_selesai"] = {"runtun": self.runtun(hari) + 1,
                                           "tanggal": hari.isoformat()}
            self._simpan()

    # --- Mengatur ulang ---------------------------------------------------

    def _pembelajaran(self):
        """Kunci yang isinya hasil belajar, bukan setelan atau buatan pengguna."""
        return [k for k in self.data if k not in self.BUATAN and k != "setelan"]

    def ada_hasil(self):
        return any(self.data[k] for k in self._pembelajaran())

    def atur_ulang(self, semua=False):
        """Belajar dari awal. Rakitan dan catatan pengguna hanya ikut terhapus jika semua."""
        kosong = self._kosong()
        for k in self._pembelajaran() + (list(self.BUATAN) if semua else []):
            self.data[k] = kosong[k]
        self._simpan()

    def jumlah_soal(self):
        """(benar, jumlah) dari semua soal yang pernah dijawab."""
        semua = self.data["kategori"].values()
        return sum(k["benar"] for k in semua), sum(k["jumlah"] for k in semua)

    def terakhir(self):
        """Tanggal kegiatan yang terakhir, atau "" jika belum ada."""
        return max(self.per_hari(), default="")

    # --- Ringkasan -------------------------------------------------------

    def jumlah(self, kategori):
        k = self.data["kategori"].get(kategori, {"benar": 0, "jumlah": 0})
        return k["benar"], k["jumlah"]

    def nilai(self, kategori):
        """Bagian yang benar dari soal-soal terakhir, atau None jika belum pernah."""
        akhir = self.data["kategori"].get(kategori, {}).get("akhir")
        return sum(akhir) / len(akhir) if akhir else None

    def terlemah(self):
        """Kategori yang paling perlu dilatih, atau None jika datanya belum cukup."""
        calon = [k for k in self.KATEGORI if self.jumlah(k)[1] >= 3 and self.nilai(k) < 1]
        return min(calon, key=self.nilai) if calon else None

    def kesalahan_tersering(self, banyak=2):
        urut = sorted(self.data["kesalahan"].items(), key=lambda x: -x[1])
        return urut[:banyak]

    def bobot(self):
        """Dipakai soal campuran: jenis yang lemah atau belum dicoba lebih sering muncul."""
        return {k: 2.0 if self.nilai(k) is None else 1 + 3 * (1 - self.nilai(k))
                for k in self.KATEGORI}

    def hari_ini(self):
        h = self.data["harian"].get(date.today().isoformat(), {"benar": 0, "jumlah": 0})
        return h["benar"], h["jumlah"]
