"""Daftar untuk mencocokkan simulator dengan GDS-1022 yang asli, menu demi menu."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Langkah:
    kunci: str
    judul: str
    tombol: tuple             # tombol yang ditekan di simulator (nama, atau nomor F mulai dari 0)
    lihat: str


DAFTAR = (
    Langkah("panel", "Susunan panel", (),
            "Letak dan tulisan semua tombol, kenop, dan colokannya."),
    Langkah("ch1", "Menu CH 1", ("CH1",), "Lima tulisan di sisi kanan layar."),
    Langkah("math", "Menu MATH", ("MATH",), "Lima tulisan di sisi kanan layar, lalu isi F1."),
    Langkah("acquire", "Menu Acquire", ("Acquire",), "Urutan Normal, Average, dan Peak-Detect."),
    Langkah("display", "Menu Display", ("Display",), "Tulisan F1 sampai F5."),
    Langkah("utility", "Menu Utility", ("Utility",), "Letak Hardcopy dan ProbeComp."),
    Langkah("probecomp", "Menu ProbeComp", ("Utility", 1),
            "Pilihan bentuk, frekuensi, dan duty sinyal uji."),
    Langkah("cursor", "Menu Cursor", ("Cursor",), "Angka T1, T2, dan selisihnya."),
    Langkah("measure", "Menu Measure", ("Measure",), "Lima hasil ukur yang muncul pertama kali."),
    Langkah("simpan", "Menu Save/Recall", ("Save/Recall",), "Tulisan F1 sampai F5."),
    Langkah("waktu", "Menu HORIZONTAL", ("H MENU",), "Letak Main, Window, Roll, dan XY."),
    Langkah("trigger", "Menu TRIGGER", ("T MENU",), "Type, Source, Mode, dan Slope."),
    Langkah("bawah", "Tulisan di bawah layar", ("CH1",),
            "Letak VOLTS/DIV, TIME/DIV, keterangan trigger, dan penghitung frekuensi."),
)


def laporan(isi):
    """Teks hasil pencocokan. isi: kunci -> {'sama': bool, 'catatan': str}"""
    baris = ["Hasil mencocokkan simulator dengan GDS-1022 asli", ""]
    for x in DAFTAR:
        h = isi.get(x.kunci)
        hasil = "belum diperiksa" if h is None else "sama" if h["sama"] else "BERBEDA"
        baris.append(f"- {x.judul}: {hasil}")
        if h and h["catatan"]:
            baris.append(f"  {h['catatan']}")
    return "\n".join(baris) + "\n"
