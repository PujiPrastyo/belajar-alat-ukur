"""Kalimat dan angka ringkasan hasil belajar di halaman Setelan."""

from datetime import date


def kapan(tanggal, ada=False, hari_ini=None):
    """tanggal: ISO, atau "" jika tidak ada. ada: sudah ada hasil dari versi tanpa tanggal."""
    if not tanggal:
        return "Tidak tercatat" if ada else "Belum pernah"
    hari = date.fromisoformat(tanggal)
    lama = ((hari_ini or date.today()) - hari).days
    if lama <= 0:
        return "Hari ini"
    if lama == 1:
        return "Kemarin"
    return f"{lama} hari lalu" if lama < 30 else f"{hari:%d-%m-%Y}"


def persen(benar, jumlah):
    return f"{100 * benar / jumlah:.0f}%" if jumlah else "–"


def baris(h, hari_ini=None):
    """Isi satu baris tabel: pelajaran, tugas, soal, ujian, dan terakhir belajar."""
    benar, jumlah = h["soal"]
    return (f"{h['lulus']} dari {h['semua']}",
            "{} dari {}".format(*h["tugas"]) if h["tugas"] else "–",
            f"{persen(benar, jumlah)}  ({benar} dari {jumlah})" if jumlah else "–",
            f"{h['ujian'][-1]}  (terbaik {max(h['ujian'])})" if h["ujian"] else "–",
            kapan(h["terakhir"], h["ada"], hari_ini))


def total(semua):
    """Satu kalimat untuk semua alat."""
    lulus, banyak = (sum(h[x] for h in semua) for x in ("lulus", "semua"))
    benar, jumlah = (sum(h["soal"][i] for h in semua) for i in (0, 1))
    soal = f"{jumlah} soal dijawab, {persen(benar, jumlah)} benar" if jumlah else "belum ada soal"
    return f"{lulus} dari {banyak} pelajaran dan proyek selesai, {soal}."


def kecil(teks):
    """Huruf pertamanya kecil, kecuali singkatan seperti OVP."""
    return teks if teks[1:2].isupper() else teks[:1].lower() + teks[1:]


def catatan(h):
    """Yang paling perlu dilatih dan kesalahan yang paling sering."""
    isi = []
    if h["terlemah"]:
        isi.append(f"Paling perlu dilatih: {kecil(h['terlemah'])}.")
    if h["kesalahan"]:
        isi.append("Kesalahan tersering: "
                   + ", ".join(f"{kecil(nama)} ({n}×)" for nama, n in h["kesalahan"]) + ".")
    return " ".join(isi)
