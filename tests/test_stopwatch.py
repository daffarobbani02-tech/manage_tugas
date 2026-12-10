import os
import tempfile
import unittest
from datetime import date, datetime

from models import TugasPribadi
from services import PengaturBeban, Stopwatch
from services.penyimpanan import PenyimpananOtomatis


class JamPalsu:
    """Jam buatan: waktu hanya maju kalau kita ubah sendiri."""
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestStopwatch(unittest.TestCase):
    def setUp(self):
        self.service = PengaturBeban()
        self.service.tambah_tugas(TugasPribadi("T1", "Belajar", date(2026, 11, 25), 4))
        self.jam = JamPalsu()
        self.sw = Stopwatch(self.service, jam=self.jam,
                            sekarang=lambda: datetime(2026, 11, 20, 9, 0, 0))

    def test_alur_lengkap_waktu_jeda_tidak_dihitung(self):
        self.sw.mulai("T1")
        self.jam.t = 60
        self.sw.jeda()
        self.jam.t = 500          # lama dijeda, tidak dihitung
        self.sw.lanjut()
        self.jam.t = 560
        sesi = self.sw.berhenti()
        self.assertEqual(sesi.durasi_detik, 120)
        self.assertAlmostEqual(self.service.cari_tugas("T1").jam_aktual, 120 / 3600)
        self.assertEqual(len(self.service.daftar_sesi), 1)
        self.assertEqual(self.sw.status, "berhenti")

    def test_sesi_tanpa_tugas(self):
        self.sw.mulai()
        self.jam.t = 30
        sesi = self.sw.berhenti()
        self.assertIsNone(sesi.kode_tugas)
        self.assertEqual(self.service.cari_tugas("T1").jam_aktual, 0)

    def test_detik_berjalan(self):
        self.sw.mulai()
        self.jam.t = 10
        self.assertEqual(self.sw.detik_berjalan(), 10)
        self.sw.jeda()
        self.jam.t = 99
        self.assertEqual(self.sw.detik_berjalan(), 10)

    def test_urutan_salah_ditolak(self):
        with self.assertRaises(ValueError):
            self.sw.jeda()
        with self.assertRaises(ValueError):
            self.sw.berhenti()
        self.sw.mulai()
        with self.assertRaises(ValueError):
            self.sw.mulai()
        with self.assertRaises(ValueError):
            self.sw.lanjut()

    def test_tugas_tidak_ada_atau_sudah_selesai(self):
        with self.assertRaises(ValueError):
            self.sw.mulai("X9")
        self.service.tandai_selesai("T1")
        with self.assertRaises(ValueError):
            self.sw.mulai("T1")

    def test_sesi_ikut_tersimpan_dan_dimuat(self):
        folder = tempfile.TemporaryDirectory()
        path = os.path.join(folder.name, "data.json")
        PenyimpananOtomatis(self.service, path).aktifkan()
        self.sw.mulai("T1")
        self.jam.t = 120
        self.sw.berhenti()

        baru = PengaturBeban()
        PenyimpananOtomatis(baru, path).muat()
        self.assertEqual(baru.daftar_sesi, self.service.daftar_sesi)
        self.assertAlmostEqual(baru.cari_tugas("T1").jam_aktual, 120 / 3600, places=4)
        folder.cleanup()


if __name__ == "__main__":
    unittest.main()