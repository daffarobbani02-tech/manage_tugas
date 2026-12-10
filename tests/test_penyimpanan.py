import os
import tempfile
import unittest
from datetime import date

from models import TugasKuliah, TugasKelompok, TugasPribadi
from services import PengaturBeban
from services.penyimpanan import (PenyimpananOtomatis, simpan_json, muat_json,
                                  simpan_csv, muat_csv, simpan_txt, muat_txt)

HARI_INI = date(2026, 11, 18)


def isi(service):
    pbo = service.tambah_matkul("IF201", "PBO", 3)
    service.tambah_tugas(TugasKuliah("T1", "Laporan", date(2026, 11, 20), 6,
                                     pbo, 30, "Maks 5 halaman | format PDF"))
    service.tambah_tugas(TugasKelompok("T2", "Proyek", date(2026, 11, 25), 15, 3))
    service.tambah_tugas(TugasPribadi("T3", "Belajar", date(2026, 11, 22), 4))
    service.cari_tugas("T1").estimasi_sumber = "ai"
    service.cari_tugas("T1").jam_aktual = 2.5
    service.tandai_selesai("T3")


def ringkas(service):
    return [(t.kode, t.detail, t.estimasi_sumber, t.jam_aktual, t.selesai)
            for t in service.daftar_tugas.values()]


class TestPenyimpanan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.nama = os.path.join(self.folder.name, "data")

    def tearDown(self):
        self.folder.cleanup()

    def test_atribut_baru_default(self):
        t = TugasPribadi("T9", "X", date(2026, 11, 20), 2)
        self.assertEqual((t.detail, t.estimasi_sumber, t.jam_aktual), ("", "user", 0.0))

    def test_json_bolak_balik(self):
        a = PengaturBeban(); isi(a)
        simpan_json(a, self.nama)
        b = PengaturBeban(); muat_json(b, self.nama)
        self.assertEqual(ringkas(a), ringkas(b))

    def test_csv_bolak_balik(self):
        a = PengaturBeban(); isi(a)
        simpan_csv(a, self.nama)
        b = PengaturBeban(); muat_csv(b, self.nama)
        self.assertEqual(ringkas(a), ringkas(b))

    def test_txt_bolak_balik_dengan_pemisah_di_detail(self):
        a = PengaturBeban(); isi(a)
        simpan_txt(a, self.nama)
        b = PengaturBeban(); muat_txt(b, self.nama)
        self.assertEqual(b.cari_tugas("T1").detail, "Maks 5 halaman / format PDF")
        self.assertEqual(len(b.daftar_tugas), 3)

    def test_simpan_otomatis_setiap_perubahan(self):
        a = PengaturBeban()
        PenyimpananOtomatis(a, self.nama + ".json").aktifkan()
        isi(a)
        b = PengaturBeban()
        self.assertTrue(PenyimpananOtomatis(b, self.nama + ".json").muat())
        self.assertEqual(ringkas(a), ringkas(b))

    def test_muat_file_belum_ada(self):
        p = PenyimpananOtomatis(PengaturBeban(), self.nama + ".json")
        self.assertFalse(p.muat())

    def test_file_rusak_dicadangkan_dan_data_lama_aman(self):
        path = self.nama + ".json"
        with open(path, "w") as f:
            f.write("{ bukan json")
        s = PengaturBeban(); s.tambah_matkul("A1", "X", 2)
        p = PenyimpananOtomatis(s, path)
        with self.assertRaises(ValueError):
            p.muat()
        self.assertTrue(os.path.exists(path + ".rusak"))
        self.assertIn("A1", s.daftar_matkul)

    def test_data_tidak_valid_tidak_mengubah_service(self):
        s = PengaturBeban(); s.tambah_matkul("A1", "X", 2)
        with self.assertRaises(ValueError):
            from services.penyimpanan import isi_service
            isi_service(s, [{"kode": "B1", "nama": "Y", "sks": 3}],
                        [{"jenis": "Aneh", "kode": "T", "judul": "j",
                          "deadline": "01-01-2027", "estimasi_jam": 1, "selesai": False}])
        self.assertEqual(list(s.daftar_matkul), ["A1"])

    def test_file_lama_tanpa_kolom_baru_tetap_bisa_dimuat(self):
        import json
        data = {"matkul": [], "tugas": [{"jenis": "TugasPribadi", "kode": "T1",
                "judul": "Lama", "deadline": "20-11-2026", "estimasi_jam": 3,
                "selesai": False}]}
        with open(self.nama + ".json", "w") as f:
            json.dump(data, f)
        s = PengaturBeban(); muat_json(s, self.nama)
        t = s.cari_tugas("T1")
        self.assertEqual((t.detail, t.estimasi_sumber, t.jam_aktual), ("", "user", 0.0))


if __name__ == "__main__":
    unittest.main()
