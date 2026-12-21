import unittest
from datetime import date

from models import TugasPribadi, TugasKelompok
from services import PengaturBeban

HARI_INI = date(2026, 12, 21)


class TestKalender(unittest.TestCase):
    def setUp(self):
        self.s = PengaturBeban()
        self.s.tambah_tugas(TugasPribadi("A", "Satu", date(2026, 12, 24), 2))
        self.s.tambah_tugas(TugasPribadi("B", "Dua", date(2026, 12, 24), 2))
        self.s.tambah_tugas(TugasPribadi("C", "Tiga", date(2026, 12, 30), 2))
        self.s.tambah_tugas(TugasPribadi("D", "Bulan lain", date(2027, 1, 5), 2))

    def test_tanggal_dengan_deadline(self):
        self.assertEqual(self.s.tanggal_dengan_deadline(2026, 12),
                         {date(2026, 12, 24): 2, date(2026, 12, 30): 1})

    def test_tugas_selesai_tidak_diberi_titik(self):
        self.s.tandai_selesai("C")
        self.assertEqual(self.s.tanggal_dengan_deadline(2026, 12), {date(2026, 12, 24): 2})

    def test_tugas_pada_tanggal_urut_skor(self):
        self.s.tambah_tugas(TugasKelompok("E", "Kelompok", date(2026, 12, 24), 2, 3))
        hasil = self.s.tugas_pada_tanggal(date(2026, 12, 24), HARI_INI)
        self.assertEqual(hasil[0].kode, "E")            # kelompok mendapat +10
        self.assertEqual({t.kode for t in hasil}, {"A", "B", "E"})

    def test_tanggal_kosong(self):
        self.assertEqual(self.s.tugas_pada_tanggal(date(2026, 12, 25), HARI_INI), [])

    def test_tugas_selesai_tidak_muncul(self):
        self.s.tandai_selesai("A")
        kode = [t.kode for t in self.s.tugas_pada_tanggal(date(2026, 12, 24), HARI_INI)]
        self.assertEqual(kode, ["B"])


if __name__ == "__main__":
    unittest.main()