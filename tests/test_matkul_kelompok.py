import unittest
from datetime import date

from models import TugasKelompok, MataKuliah
from services import PengaturBeban
from services.penyimpanan import tugas_ke_dict, dict_ke_tugas

DEADLINE = date(2026, 12, 28)


class TestMatkulKelompok(unittest.TestCase):
    def setUp(self):
        self.service = PengaturBeban()
        self.pbo = self.service.tambah_matkul("IF201", "PBO", 3)

    def test_kelompok_dengan_matkul(self):
        t = TugasKelompok("K1", "UAS OOP", DEADLINE, 10, 3, "", self.pbo)
        self.service.tambah_tugas(t)
        self.assertIs(self.service.cari_tugas("K1").matkul, self.pbo)
        self.assertIn("PBO", str(t))

    def test_kelompok_tanpa_matkul_tetap_boleh(self):
        t = TugasKelompok("K1", "Acara himpunan", DEADLINE, 6, 4)
        self.service.tambah_tugas(t)
        self.assertIsNone(t.matkul)

    def test_matkul_tidak_terdaftar_ditolak(self):
        asing = MataKuliah("XX1", "Asing", 2)
        t = TugasKelompok("K1", "Proyek", DEADLINE, 6, 3, "", asing)
        with self.assertRaises(ValueError):
            self.service.tambah_tugas(t)

    def test_simpan_dan_muat(self):
        self.service.tambah_tugas(TugasKelompok("K1", "UAS OOP", DEADLINE, 10, 3, "", self.pbo))
        self.service.tambah_tugas(TugasKelompok("K2", "Acara", DEADLINE, 4, 5))
        baru = PengaturBeban()
        baru.tambah_matkul("IF201", "PBO", 3)
        for kode in ("K1", "K2"):
            data = tugas_ke_dict(self.service.cari_tugas(kode))
            baru.tambah_tugas(dict_ke_tugas(data, baru))
        self.assertEqual(baru.cari_tugas("K1").matkul.kode, "IF201")
        self.assertIsNone(baru.cari_tugas("K2").matkul)


if __name__ == "__main__":
    unittest.main()