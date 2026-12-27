"""Soal menyetel GPP-4323: sasaran acak, pemeriksaan, dan langkah penyelesaiannya."""

import random
from dataclasses import dataclass

import satuan
from psu import BATAS

JENIS = {"volt": "Tegangan dan batas arus", "lindung": "OVP dan OCP", "seri": "Seri",
         "paralel": "Paralel", "load": "Mode Load"}
KESALAHAN = {"kanal": "Kanal yang salah", "v": "Vset keliru", "i": "Iset keliru",
             "satuan": "Salah menekan V, mV, A, atau mA", "ovp": "OVP keliru", "ocp": "OCP keliru",
             "mati": "Keluaran belum dinyalakan", "rangkai": "Mode seri atau paralel keliru",
             "load": "Mode Load keliru"}


@dataclass(frozen=True)
class Soal:
    jenis: str
    kanal: int = 1
    v: float = 0.0            # Vset, atau nilai mode Load
    i: float = 0.0
    ovp: float = 0.0
    ocp: float = 0.0
    load: str = ""            # CC, CV, atau CR

    @property
    def tanya(self):
        v, i = satuan.tulis(self.v, "V"), satuan.tulis(self.i, "A")
        if self.jenis == "volt":
            return f"Nyalakan CH{self.kanal} dengan {v}, batas arus {i}."
        if self.jenis == "lindung":
            return (f"CH{self.kanal}: {v}, dengan OVP {satuan.tulis(self.ovp, 'V')} dan OCP "
                    f"{satuan.tulis(self.ocp, 'A')} menyala.")
        if self.jenis == "seri":
            return f"Rangkai CH1 dan CH2 seri supaya CH1+ ke CH2− menghasilkan {v}, batas {i}."
        if self.jenis == "paralel":
            return f"Rangkai CH1 dan CH2 paralel: {v}, sanggup memberi {i}."
        nilai = {"CC": f"arus tetap {i}", "CV": f"tegangan tetap {v}",
                 "CR": f"hambatan tetap {satuan.tulis(self.v, 'Ω')}"}[self.load]
        return f"Jadikan CH{self.kanal} beban dengan {nilai}, lalu nyalakan."


def buat(jenis, acak=random):
    if jenis == "campur":
        jenis = acak.choice(list(JENIS))
    kanal = acak.choice((1, 2, 3, 4)) if jenis in ("volt", "lindung") else 1
    v = {1: (3.3, 5.0, 9.0, 12.0, 13.8, 15.0, 24.0), 3: (1.8, 2.5, 3.3, 5.0),
         4: (3.3, 5.0, 9.0, 12.0)}[1 if kanal == 2 else kanal]
    i = (0.05, 0.1, 0.25, 0.5, 0.8) if kanal > 2 else (0.02, 0.1, 0.25, 0.5, 1.0, 1.5, 2.0)
    if jenis == "volt":
        return Soal(jenis, kanal, acak.choice(v), acak.choice(i))
    if jenis == "lindung":
        volt = acak.choice(v)
        ovp = min(round(volt * 1.1 + 0.3, 1), BATAS[kanal].ovp)
        return Soal(jenis, kanal, volt, 0.0, ovp, acak.choice((0.1, 0.2, 0.5, 0.8, 1.0)))
    if jenis == "seri":
        return Soal(jenis, 1, acak.choice((36.0, 40.0, 48.0, 60.0, 30.0)),
                    acak.choice((0.5, 1.0, 1.5, 2.0)))
    if jenis == "paralel":
        return Soal(jenis, 1, acak.choice((3.3, 5.0, 12.0)), acak.choice((4.0, 5.0, 6.0)))
    load = acak.choice(("CC", "CV", "CR"))
    kanal = acak.choice((1, 2))
    return {"CC": Soal(jenis, kanal, 0.0, acak.choice((0.2, 0.5, 1.0, 2.0)), load=load),
            "CV": Soal(jenis, kanal, acak.choice((5.0, 9.0, 11.0)), load=load),
            "CR": Soal(jenis, kanal, float(acak.choice((10, 24, 47, 100))), load=load)}[load]


def _nilai(sekarang, sasaran, kunci, nama, satu, desimal):
    """(benar, pesan, kesalahan) untuk satu setelan."""
    if abs(sekarang - sasaran) <= 0.51 * 10 ** -desimal:
        return True, "", ""
    if sasaran and any(abs(sekarang / sasaran / x - 1) < 1e-6 for x in (1e-3, 1e3)):
        return False, f"{nama}: angkanya benar, tetapi satuannya keliru.", "satuan"
    return False, (f"{nama} masih {satuan.tulis(sekarang, satu)}, seharusnya "
                   f"{satuan.tulis(sasaran, satu)}."), kunci


def periksa(s, meja):
    p = meja.psu
    if not p.nyala:
        return False, "Alatnya masih mati. Tekan POWER.", "mati"
    k = p.kanal[s.kanal]
    rangkai = {"seri": "SER", "paralel": "PAR"}.get(s.jenis, "")
    if p.rangkai != rangkai:
        nama = {"SER": "seri", "PAR": "paralel", "": "mandiri (Independent)"}[rangkai]
        return False, f"CH1 dan CH2 seharusnya {nama}.", "rangkai"
    if k.load != (s.jenis == "load"):
        return False, (f"CH{s.kanal} belum di mode Load. Tekan F6." if s.jenis == "load" else
                       f"CH{s.kanal} masih di mode Load. Tekan F6 (PWR Mode)."), "load"
    if s.jenis == "load":
        if k.jenis != s.load:
            return False, f"Modenya masih {k.jenis}, seharusnya {s.load}.", "load"
        syarat = [{"CC": (k.li, s.i, "i", "Iset", "A", 3), "CV": (k.lv, s.v, "v", "Vset", "V", 2),
                   "CR": (k.lr, s.v, "v", "Rset", "Ω", 0)}[s.load]]
    else:
        v = s.v / 2 if s.jenis == "seri" else s.v
        syarat = [(k.v, v, "v", "Vset", "V", 3)]
        if s.jenis == "paralel":
            syarat.append((k.i, s.i / 2, "i", "Iset CH1", "A", 4))
        elif s.jenis == "lindung":
            syarat += [(k.ovp, s.ovp, "ovp", "OVP", "V", 1), (k.ocp, s.ocp, "ocp", "OCP", "A", 2)]
        else:
            syarat.append((k.i, s.i, "i", "Iset", "A", 4))
        if s.jenis == "seri":
            syarat.append((p.kanal[2].i, s.i, "i", "Iset CH2", "A", 4))
    for x in syarat:
        hasil = _nilai(*x)
        if not hasil[0]:
            salah = next((n for n, lain in p.kanal.items() if n != s.kanal and not rangkai
                          and abs(lain.v - s.v) < 1e-6 and s.v), None)
            if salah and x[2] == "v" and s.jenis != "load":
                return False, f"Nilainya masuk ke CH{salah}. Tekan CH{s.kanal} dulu.", "kanal"
            return hasil
    if s.jenis == "lindung" and not (k.ovp_nyala and k.ocp_nyala):
        nama = "OCP" if k.ovp_nyala else "OVP"
        return False, f"{nama} masih mati (abu-abu). Nyalakan di menu Protect.", nama.lower()
    if s.jenis != "lindung":
        hidup = [p.kanal[n].keluar for n in ((1, 2) if rangkai else (s.kanal,))]
        if not all(hidup):
            return False, "Keluarannya belum menyala. Tekan On/Off di bawah nama kanalnya.", "mati"
    return True, "Tepat!", ""


def _ketik(x):
    return " ".join(f"{x:g}")


def langkah(s):
    baris = []
    if s.jenis in ("seri", "paralel"):
        f = "F4 (Series)" if s.jenis == "seri" else "F5 (Parallel)"
        v = s.v / 2 if s.jenis == "seri" else s.v
        baris = [f"{f}. Keluaran CH1 dan CH2 mati otomatis.",
                 f"CH1, F1, {_ketik(v)}, F1 (V)." + (
                     " Tegangannya setengah, karena dijumlahkan." if s.jenis == "seri" else "")]
        if s.jenis == "seri":
            baris += [f"F2, {_ketik(s.i)}, F1 (A).", f"CH2, F2, {_ketik(s.i)}, F1 (A)."]
        else:
            baris.append(f"F2, {_ketik(s.i / 2)}, F1 (A). Arusnya setengah, karena dijumlahkan.")
        baris.append("Nyalakan On/Off CH1 dan CH2.")
    elif s.jenis == "load":
        nama, nilai, unit = {"CC": ("Iset", s.i, "A"), "CV": ("Vset", s.v, "V"),
                             "CR": ("Rset", s.v, "OHM")}[s.load]
        baris = [f"CH{s.kanal}, F6 (Load Mode).", f"F4 atau F5 sampai tertulis {s.load}.",
                 f"F1 ({nama}), {_ketik(nilai)}, F1 ({unit}).", f"On/Off CH{s.kanal}."]
    else:
        baris = [f"CH{s.kanal}, F1 (Voltage), {_ketik(s.v)}, F1 (V)."]
        if s.jenis == "volt":
            baris += [f"F2 (Current), {_ketik(s.i)}, F1 (A).", f"On/Off CH{s.kanal}."]
        else:
            baris += [f"F3 (Protect), F1 (OVP), {_ketik(s.ovp)}, F1 (V).",
                      f"F2 (OCP), {_ketik(s.ocp)}, F1 (A).",
                      "F3 dan F4 untuk menyalakan keduanya. Tulisannya menjadi putih."]
    return "\n".join(f"{i}. {b}" for i, b in enumerate(baris, 1))


BANYAK = 5


def kunci(s):
    return f"{s.jenis}|{s.kanal}|{s.v}|{s.i}|{s.ovp}|{s.ocp}|{s.load}"


def dari_kunci(teks):
    try:
        jenis, kanal, v, i, ovp, ocp, load = teks.split("|")
        s = Soal(jenis, int(kanal), float(v), float(i), float(ovp), float(ocp), load)
    except ValueError:
        return None
    sah = jenis in JENIS and s.kanal in BATAS and (jenis != "load" or load in ("CC", "CV", "CR"))
    return s if sah else None


def susun(kemajuan, acak=random):
    """Soal ulangan yang jatuh tempo lebih dulu, lalu soal baru sampai lima."""
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo()) if s][:BANYAK]
    while len(daftar) < BANYAK:
        s = buat("campur", acak)
        if s not in daftar:
            daftar.append(s)
    return daftar
