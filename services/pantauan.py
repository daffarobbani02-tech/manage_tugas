import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

NAMA_HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


@dataclass
class RingkasanWaktu:
    periode: str                        # "minggu" atau "bulan"
    mulai: date
    akhir: date
    per_hari: list                      # [(tanggal, jam)], semua hari dalam periode
    per_tugas: list                     # [(kode atau "umum", jam)], terbanyak dulu
    total_jam: float
    jumlah_sesi: int
    hari_aktif: int                     # hari yang ada sesinya
    rata_per_hari_aktif: float
    hari_terbaik: Optional[date]        # None jika belum ada sesi
    jam_periode_lalu: float             # periode lalu pada jumlah hari yang sama
    perubahan_persen: Optional[float]   # None jika periode lalu 0 jam


def rentang_periode(hari_ini, periode):
    """Minggu = Senin sampai Minggu, bulan = tanggal 1 sampai akhir bulan."""
    if periode == "minggu":
        mulai = hari_ini - timedelta(days=hari_ini.weekday())
        return mulai, mulai + timedelta(days=6)
    if periode == "bulan":
        hari_terakhir = calendar.monthrange(hari_ini.year, hari_ini.month)[1]
        return hari_ini.replace(day=1), hari_ini.replace(day=hari_terakhir)
    raise ValueError("Periode harus 'minggu' atau 'bulan'.")


def total_per_hari(daftar_sesi, mulai, akhir):
    """{tanggal: jam} untuk setiap hari mulai..akhir, hari tanpa sesi = 0."""
    hasil = {mulai + timedelta(days=i): 0.0 for i in range((akhir - mulai).days + 1)}
    for s in daftar_sesi:
        if s.tanggal in hasil:
            hasil[s.tanggal] += s.durasi_jam
    return hasil


def ringkasan(daftar_sesi, hari_ini, periode="minggu"):
    mulai, akhir = rentang_periode(hari_ini, periode)
    per_hari = total_per_hari(daftar_sesi, mulai, akhir)
    sesi_periode = [s for s in daftar_sesi if mulai <= s.tanggal <= akhir]

    per_tugas = {}
    for s in sesi_periode:
        kunci = s.kode_tugas or "umum"
        per_tugas[kunci] = per_tugas.get(kunci, 0.0) + s.durasi_jam

    total = sum(per_hari.values())
    hari_aktif = sum(1 for jam in per_hari.values() if jam > 0)

    # Pembanding yang adil: periode lalu dengan jumlah hari yang sama,
    # bukan periode lalu yang penuh (periode ini kan belum selesai).
    mulai_lalu, akhir_lalu = rentang_periode(mulai - timedelta(days=1), periode)
    batas = min(akhir_lalu, mulai_lalu + (hari_ini - mulai))
    jam_lalu = sum(total_per_hari(daftar_sesi, mulai_lalu, batas).values())
    perubahan = round((total - jam_lalu) / jam_lalu * 100, 1) if jam_lalu > 0 else None

    return RingkasanWaktu(
        periode=periode, mulai=mulai, akhir=akhir,
        per_hari=[(t, round(j, 2)) for t, j in per_hari.items()],
        per_tugas=sorted(((k, round(j, 2)) for k, j in per_tugas.items()),
                         key=lambda kv: -kv[1]),
        total_jam=round(total, 2),
        jumlah_sesi=len(sesi_periode),
        hari_aktif=hari_aktif,
        rata_per_hari_aktif=round(total / hari_aktif, 2) if hari_aktif else 0.0,
        hari_terbaik=max(per_hari, key=per_hari.get) if total > 0 else None,
        jam_periode_lalu=round(jam_lalu, 2),
        perubahan_persen=perubahan,
    )


def grafik_teks(r, lebar=20):
    """Grafik batang sederhana untuk terminal. GUI boleh menggambar sendiri."""
    puncak = max((jam for _, jam in r.per_hari), default=0)
    baris = []
    for tanggal, jam in r.per_hari:
        panjang = round(jam / puncak * lebar) if puncak > 0 else 0
        baris.append(f"{NAMA_HARI[tanggal.weekday()]} {tanggal:%d-%m} | "
                     f"{'#' * panjang} {jam:.1f} jam")
    return "\n".join(baris)