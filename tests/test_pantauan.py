import unittest
from datetime import date, datetime

from models import SesiBelajar
from services import PengaturBeban, ringkasan, grafik_teks

HARI_INI = date(2026, 11, 18)       # hari Rabu, minggunya 16-22 November


def sesi(tanggal, jam, kode=None):
    return SesiBelajar(kode, datetime(tanggal.year, tanggal.month, tanggal.day, 9, 0),
                       jam * 3600)


DATA = [
    sesi(date(2026, 10, 10), 4),      # bulan lalu, ikut pembanding bulan
    sesi(date(2026, 10, 31), 3),      # bulan lalu, di luar rentang pembanding
    sesi(date(2026, 11, 9), 1),       # minggu lalu, ikut pembanding minggu
    sesi(date(2026, 11, 10), 1),      # minggu lalu, ikut pembanding minggu
    sesi(date(2026, 11, 12), 5),      # minggu lalu, setelah batas pembanding
    sesi(date(2026, 11, 16), 3, "A"),
    sesi(date(2026, 11, 18), 1, "A"),
    sesi(date(2026, 11, 18), 1),
]


class TestPantauan(unittest.TestCase):
    def test_ringkasan_minggu(self):
        r = ringkasan(DATA, HARI_INI, "minggu")
        self.assertEqual((r.mulai, r.akhir), (date(2026, 11, 16), date(2026, 11, 22)))
        self.assertEqual([j for _, j in r.per_hari], [3.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0])
        self.assertEqual(r.total_jam, 5.0)
        self.assertEqual((r.jumlah_sesi, r.hari_aktif, r.rata_per_hari_aktif), (3, 2, 2.5))
        self.assertEqual(r.hari_terbaik, date(2026, 11, 16))
        self.assertEqual(r.per_tugas, [("A", 4.0), ("umum", 1.0)])
        self.assertEqual((r.jam_periode_lalu, r.perubahan_persen), (2.0, 150.0))

    def test_ringkasan_bulan(self):
        r = ringkasan(DATA, HARI_INI, "bulan")
        self.assertEqual((r.mulai, r.akhir), (date(2026, 11, 1), date(2026, 11, 30)))
        self.assertEqual(len(r.per_hari), 30)
        self.assertEqual((r.total_jam, r.jumlah_sesi), (12.0, 6))
        self.assertEqual((r.jam_periode_lalu, r.perubahan_persen), (4.0, 200.0))

    def test_belum_ada_sesi(self):
        r = ringkasan([], HARI_INI)
        self.assertEqual((r.total_jam, r.hari_aktif, r.rata_per_hari_aktif), (0.0, 0, 0.0))
        self.assertIsNone(r.hari_terbaik)
        self.assertIsNone(r.perubahan_persen)

    def test_periode_salah(self):
        with self.assertRaises(ValueError):
            ringkasan(DATA, HARI_INI, "tahun")

    def test_grafik_teks(self):
        teks = grafik_teks(ringkasan(DATA, HARI_INI, "minggu"))
        self.assertEqual(len(teks.splitlines()), 7)
        self.assertIn("Sen 16-11", teks)
        self.assertIn("3.0 jam", teks)

    def test_lewat_service(self):
        service = PengaturBeban()
        service.tambah_sesi(sesi(date(2026, 11, 17), 1.5))
        self.assertEqual(service.pantauan(HARI_INI).total_jam, 1.5)


if __name__ == "__main__":
    unittest.main()