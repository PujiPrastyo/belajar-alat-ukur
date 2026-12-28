"""Menyimpan dan memulihkan kemajuan semua alat dalam satu berkas zip."""

import json
import os
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

CIRI = "belajar-alat-ukur"
BATAS_UKURAN = 50_000_000                    # isi zip setelah dibuka
FOLDER_IKUT = ("kartu_sd", "catatan_foto", "usb")  # folder data di sebelah berkas kemajuan


class CadanganRusak(ValueError):
    """Berkasnya bukan cadangan aplikasi ini, atau isinya tidak bisa dibaca."""


def _isi(berkas):
    """[(kunci alat, nama di dalam zip, Path)] yang ada sekarang."""
    hasil = []
    for kunci, p in berkas.items():
        if p.is_file():
            hasil.append((kunci, p.name, p))
        for nama in FOLDER_IKUT:
            folder = p.parent / nama
            if folder.is_dir():
                hasil += [(kunci, f"{nama}/{f.relative_to(folder).as_posix()}", f)
                          for f in sorted(folder.rglob("*")) if f.is_file()]
    return hasil


def simpan(tujuan, berkas):
    """berkas: {kunci alat: Path kemajuannya}. Mengembalikan jumlah alat yang ikut."""
    tujuan = Path(tujuan)
    sementara = tujuan.with_name(tujuan.name + ".tmp")
    isi = _isi(berkas)
    try:
        with zipfile.ZipFile(sementara, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("isi.json", json.dumps(
                {"ciri": CIRI, "versi": 1, "waktu": f"{datetime.now():%Y-%m-%dT%H:%M:%S}"}))
            for kunci, nama, p in isi:
                z.write(p, f"{kunci}/{nama}")
        os.replace(sementara, tujuan)
    finally:
        sementara.unlink(missing_ok=True)
    return len({k for k, _, _ in isi})


def periksa(asal, berkas):
    """(waktu, {kunci: {nama: bytes}}). CadanganRusak jika tidak aman dipulihkan."""
    try:
        with zipfile.ZipFile(asal) as z:
            info = json.loads(z.read("isi.json"))
            if info["ciri"] != CIRI or info["versi"] != 1:
                raise CadanganRusak("versi")
            if sum(i.file_size for i in z.infolist()) > BATAS_UKURAN:
                raise CadanganRusak("ukuran")
            hasil = {}
            for i in z.infolist():
                if i.is_dir() or i.filename == "isi.json":
                    continue
                bagian = PurePosixPath(i.filename).parts
                if not _sah(bagian, berkas):
                    raise CadanganRusak(i.filename)
                hasil.setdefault(bagian[0], {})["/".join(bagian[1:])] = z.read(i)
            for kunci, isi in hasil.items():
                nama = berkas[kunci].name
                if nama in isi and not isinstance(json.loads(isi[nama]), dict):
                    raise CadanganRusak(nama)
            return datetime.fromisoformat(info["waktu"]), hasil
    except CadanganRusak:
        raise
    except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile, RuntimeError) as e:
        raise CadanganRusak(str(e)) from e


def baca_folder(folder, berkas, subfolder):
    """Kemajuan di folder aplikasi yang lama, berbentuk sama dengan isi periksa().

    subfolder: {kunci alat: nama foldernya}. Kemajuannya di sana, atau langsung di folder itu.
    Berkasnya hanya dibaca. {} jika tidak ada satu pun.
    """
    lama = {}
    for kunci, p in berkas.items():
        for calon in (Path(folder) / subfolder[kunci] / p.name, Path(folder) / p.name):
            if calon.is_file():
                lama[kunci] = calon
                break
    try:
        isi = _isi(lama)
        if sum(p.stat().st_size for _, _, p in isi) > BATAS_UKURAN:
            raise CadanganRusak("ukuran")
        hasil = {}
        for kunci, nama, p in isi:
            hasil.setdefault(kunci, {})[nama] = p.read_bytes()
        for kunci, p in lama.items():
            if not isinstance(json.loads(hasil[kunci][p.name]), dict):
                raise CadanganRusak(p.name)
        return hasil
    except CadanganRusak:
        raise
    except (OSError, ValueError) as e:
        raise CadanganRusak(str(e)) from e


def ada_isi(data):
    """data: kemajuan satu alat. Setelan saja belum dihitung sebagai kemajuan."""
    return any(nilai for kunci, nilai in data.items() if kunci != "setelan")


def berisi(isi, berkas):
    """Alat yang kemajuannya tidak kosong, dari hasil periksa() atau baca_folder()."""
    return [kunci for kunci, daftar in isi.items() if berkas[kunci].name in daftar
            and ada_isi(json.loads(daftar[berkas[kunci].name]))]


def _sah(bagian, berkas):
    """Hanya berkas kemajuan dan isi folder data yang boleh ditulis, tidak ke tempat lain."""
    if len(bagian) < 2 or bagian[0] not in berkas or any(
            b in ("..", ".") or ":" in b or "\\" in b for b in bagian):
        return False
    return (len(bagian) == 2 and bagian[1] == berkas[bagian[0]].name
            or len(bagian) > 2 and bagian[1] in FOLDER_IKUT)


def pulihkan(asal, berkas, folder):
    """Menulis isi cadangan. Kemajuan yang sekarang disimpan dulu di folder ini.

    Mengembalikan Path cadangan otomatis itu. Alat yang tidak ada di cadangan dibiarkan.
    """
    _, isi = periksa(asal, berkas)           # diperiksa seluruhnya sebelum ada yang ditulis
    lama = Path(folder) / f"Sebelum dipulihkan {datetime.now():%Y-%m-%d %H.%M.%S}.zip"
    simpan(lama, berkas)
    tulis(isi, berkas)
    return lama


def tulis(isi, berkas):
    """isi: hasil periksa() atau baca_folder(). Alat yang tidak disebut dibiarkan."""
    for kunci, daftar in isi.items():
        for nama, data in daftar.items():
            tujuan = berkas[kunci].parent / nama
            tujuan.parent.mkdir(parents=True, exist_ok=True)
            sementara = tujuan.with_name(tujuan.name + ".tmp")
            try:
                sementara.write_bytes(data)
                os.replace(sementara, tujuan)
            finally:
                sementara.unlink(missing_ok=True)
