"""Menyimpan hasil latihan ke osiloskop.json di folder aplikasi."""

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from harian import JEDA, berikutnya

# Pada versi .exe, berkasnya disimpan di sebelah file .exe.
FOLDER = Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent
BERKAS = FOLDER / "osiloskop.json"
TERAKHIR = 20


class Kemajuan:
    BUATAN = ("memori", "rakitan", "catatan", "cocok", "lembar")     # dibuat pengguna sendiri

    def __init__(self, berkas=BERKAS):
        self.berkas = Path(berkas)
        self.gagal_simpan = False
        self.data = self._kosong()
        self._muat()

    @staticmethod
    def _kosong():
        return {"baca": {}, "kesalahan": {}, "tugas": [], "pelajaran": [], "setelan": {},
                "misi": [], "ulang": {}, "harian_selesai": {}, "memori": {}, "latihan": {},
                "tantangan": [], "rakitan": {}, "catatan": [], "ujian": [], "cocok": {},
                "hari": {}, "lembar": {}}

    def _muat(self):
        try:
            isi = json.loads(self.berkas.read_text(encoding="utf-8"))
            for kunci, bawaan in self.data.items():
                nilai = isi.get(kunci, bawaan)
                if type(nilai) is not type(bawaan):
                    raise TypeError(kunci)
                self.data[kunci] = nilai
            for k in self.data["baca"].values():
                k["benar"], k["jumlah"], k["akhir"] = (
                    int(k["benar"]), int(k["jumlah"]), [bool(x) for x in k["akhir"]])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # Berkas rusak disisihkan, tidak ditimpa.
            self.data = self._kosong()
            try:
                os.replace(self.berkas, self.berkas.with_suffix(".rusak.json"))
            except OSError:
                pass

    def _simpan(self):
        sementara = self.berkas.with_suffix(".tmp")
        try:
            sementara.write_text(json.dumps(self.data, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
            os.replace(sementara, self.berkas)
            self.gagal_simpan = False
        except OSError:
            self.gagal_simpan = True

    def hitung_hari(self):
        """Satu kegiatan lagi hari ini, untuk grafik mingguan. Belum disimpan ke berkas."""
        hari = date.today().isoformat()
        self.data["hari"][hari] = self.data["hari"].get(hari, 0) + 1

    def per_hari(self):
        """Jumlah kegiatan pada tiap tanggal."""
        return dict(self.data["hari"])

    def catat_baca(self, jenis, benar, kesalahan=""):
        k = self.data["baca"].setdefault(jenis, {"benar": 0, "jumlah": 0, "akhir": []})
        k["jumlah"] += 1
        k["benar"] += bool(benar)
        k["akhir"] = (k["akhir"] + [bool(benar)])[-TERAKHIR:]
        if kesalahan:
            daftar = self.data["kesalahan"]
            daftar[kesalahan] = daftar.get(kesalahan, 0) + 1
        self.hitung_hari()
        self._simpan()

    def jumlah(self, jenis):
        k = self.data["baca"].get(jenis, {"benar": 0, "jumlah": 0})
        return k["benar"], k["jumlah"]

    def nilai(self, jenis):
        """Bagian yang benar dari soal-soal terakhir, atau None jika belum pernah."""
        akhir = self.data["baca"].get(jenis, {}).get("akhir")
        return sum(akhir) / len(akhir) if akhir else None

    def terlemah(self):
        calon = [k for k in self.data["baca"] if self.jumlah(k)[1] >= 3 and self.nilai(k) < 1]
        return min(calon, key=self.nilai) if calon else None

    def selesai(self, tugas):
        return tugas in self.data["tugas"]

    def lulus(self, pelajaran):
        return pelajaran in self.data["pelajaran"]

    def catat(self, daftar, kunci):
        """Menandai sesuatu selesai. daftar: 'tugas', 'pelajaran', atau 'misi'."""
        if kunci not in self.data[daftar]:
            self.data[daftar].append(kunci)
            self.hitung_hari()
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
        semua = [*self.data["baca"].values(), *self.data["latihan"].values()]
        return sum(k["benar"] for k in semua), sum(k["jumlah"] for k in semua)

    def terakhir(self):
        """Tanggal kegiatan yang terakhir, atau "" jika belum ada."""
        return max(self.per_hari(), default="")

    # --- Kasus, klip, dan meja gabungan ----------------------------------

    def catat_latihan(self, jenis, benar):
        k = self.data["latihan"].setdefault(jenis, {"benar": 0, "jumlah": 0})
        k["jumlah"] += 1
        k["benar"] += bool(benar)
        self.hitung_hari()
        self._simpan()

    def jumlah_latihan(self, jenis):
        k = self.data["latihan"].get(jenis, {"benar": 0, "jumlah": 0})
        return k["benar"], k["jumlah"]

    def simpan_memori(self, memori):
        """Setelan panel S1 sampai S15."""
        self.data["memori"] = memori
        self._simpan()

    def simpan_rakitan(self, nama, isi):
        """Rangkaian di papan rakit yang diberi nama sendiri."""
        self.data["rakitan"][nama] = isi
        self._simpan()

    # --- Ujian, catatan alat asli, dan pencocokan ------------------------

    def catat_ujian(self, nilai, lama, salah):
        """salah: kunci materi yang jawabannya salah."""
        self.data["ujian"] = (self.data["ujian"] + [
            {"tanggal": date.today().isoformat(), "nilai": nilai, "detik": lama,
             "salah": salah}])[-20:]
        self.hitung_hari()
        self._simpan()

    def tambah_catatan(self, isi):
        self.data["catatan"].append(isi)
        self._simpan()

    def hapus_catatan(self, isi):
        if isi in self.data["catatan"]:
            self.data["catatan"].remove(isi)
            self._simpan()

    def catat_cocok(self, kunci, sama, catatan):
        self.data["cocok"][kunci] = {"sama": sama, "catatan": catatan}
        self.hitung_hari()
        self._simpan()

    # --- Latihan harian --------------------------------------------------

    def catat_ulang(self, kunci, benar, hari=None):
        """Soal yang salah dijadwalkan lagi. Yang benar mundur makin jauh, lalu hilang."""
        hari, ulang = hari or date.today(), self.data["ulang"]
        if benar and kunci not in ulang:
            return
        tahap = ulang[kunci]["tahap"] + 1 if benar else 0
        if tahap >= len(JEDA):
            del ulang[kunci]
        else:
            ulang[kunci] = {"tahap": tahap, "tanggal": berikutnya(tahap, hari)}
        self._simpan()

    def jatuh_tempo(self, hari=None):
        hari = (hari or date.today()).isoformat()
        siap = [(x["tanggal"], k) for k, x in self.data["ulang"].items() if x["tanggal"] <= hari]
        return [k for _, k in sorted(siap)]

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

    def setelan(self, kunci, bawaan):
        return self.data["setelan"].get(kunci, bawaan)

    def ubah_setelan(self, kunci, nilai):
        self.data["setelan"][kunci] = nilai
        self._simpan()
