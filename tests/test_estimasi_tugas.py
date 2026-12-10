import unittest
from datetime import date

from models import TugasKuliah, TugasPribadi
from services import (PengaturBeban, AsistenAI, HasilEstimasi,
                      LayananAIOffline, LayananAI)

DEADLINE = date(2026, 11, 25)


class AsistenPalsu:
    """Pengganti AsistenAI: mengembalikan hasil tetap dan mencatat panggilan."""
    def __init__(self, hasil):
        self.hasil = hasil
        self.dipanggil = []

    def estimasi_selesai(self, judul, jenis, detail, matkul=None, faktor_kecepatan=None):
        self.dipanggil.append((judul, jenis, detail, matkul))
        return self.hasil

class LayananCatat(LayananAI):
    """Menyimpan prompt terakhir dan membalas JSON tetap."""
    def __init__(self):
        self.prompt = ""

    def kirim_prompt(self, prompt):
        self.prompt = prompt
        return '{"estimasi_jam": 5, "estimasi_hari": 3, "alasan": "ok"}'
    
class TestEstimasiTugas(unittest.TestCase):
    def setUp(self):
        self.service = PengaturBeban()
        self.pbo = self.service.tambah_matkul("IF201", "PBO", 3)

    def test_estimasi_kosong_diisi_ai(self):
        asisten = AsistenPalsu(HasilEstimasi(5, 3, "Butuh riset"))
        tugas = TugasKuliah("T1", "Laporan", DEADLINE, None, self.pbo, 30,
                            "Maks 5 halaman")
        self.service.tambah_tugas(tugas, asisten=asisten)
        self.assertEqual(tugas.estimasi_jam, 5)
        self.assertEqual(tugas.estimasi_sumber, "ai")
        self.assertEqual(tugas.alasan_estimasi, "Butuh riset")
        self.assertEqual(asisten.dipanggil,
                         [("Laporan", "TugasKuliah", "Maks 5 halaman", "PBO")])
        self.assertIn("T1", self.service.daftar_tugas)

    def test_estimasi_manual_tidak_memanggil_ai(self):
        asisten = AsistenPalsu(HasilEstimasi(9, 9, "x"))
        tugas = TugasPribadi("T1", "Belajar", DEADLINE, 6)
        self.service.tambah_tugas(tugas, asisten=asisten)
        self.assertEqual(asisten.dipanggil, [])
        self.assertEqual((tugas.estimasi_jam, tugas.estimasi_sumber), (6, "user"))

    def test_hasil_cadangan_ditandai(self):
        asisten = AsistenPalsu(HasilEstimasi(4, 2, "cadangan", sumber="cadangan"))
        tugas = TugasPribadi("T1", "Belajar", DEADLINE, None)
        self.service.tambah_tugas(tugas, asisten=asisten)
        self.assertEqual(tugas.estimasi_sumber, "cadangan")

    def test_asisten_offline_memberi_estimasi_cadangan(self):
        asisten = AsistenAI(LayananAIOffline())
        tugas = TugasPribadi("T1", "Belajar", DEADLINE, None)
        self.service.tambah_tugas(tugas, asisten=asisten)
        self.assertEqual((tugas.estimasi_jam, tugas.estimasi_sumber), (4, "cadangan"))

    def test_kosong_tanpa_asisten_ditolak(self):
        tugas = TugasPribadi("T1", "Belajar", DEADLINE, None)
        with self.assertRaises(ValueError):
            self.service.tambah_tugas(tugas)
        self.assertNotIn("T1", self.service.daftar_tugas)

    def test_data_lain_salah_ai_tidak_dipanggil(self):
        asisten = AsistenPalsu(HasilEstimasi(5, 3, "x"))
        tugas = TugasKuliah("T1", "Laporan", DEADLINE, None, self.pbo, 0)  # bobot salah
        with self.assertRaises(ValueError):
            self.service.tambah_tugas(tugas, asisten=asisten)
        self.assertEqual(asisten.dipanggil, [])

    def test_detail_terlalu_panjang_ditolak(self):
        tugas = TugasPribadi("T1", "Belajar", DEADLINE, 2, "x" * 1001)
        with self.assertRaises(ValueError):
            self.service.tambah_tugas(tugas)
            
    def test_faktor_kecepatan(self):
        s = self.service
        self.assertIsNone(s.faktor_kecepatan())            # belum ada data
        for kode, est, nyata in (("A", 4, 6.0), ("B", 6, 9.0)):
            t = TugasPribadi(kode, kode, DEADLINE, est)
            t.estimasi_sumber = "ai"
            s.tambah_tugas(t)
            t.jam_aktual = nyata
            s.tandai_selesai(kode)
        self.assertEqual(s.faktor_kecepatan(), 1.5)        # 15 jam / 10 jam

    def test_faktor_masuk_prompt(self):
        layanan = LayananCatat()
        asisten = AsistenAI(layanan)
        asisten.estimasi_selesai("Laporan", "TugasKuliah", "", faktor_kecepatan=1.5)
        self.assertIn("1.5x", layanan.prompt)
        asisten.estimasi_selesai("Laporan", "TugasKuliah", "")
        self.assertNotIn("Konteks kecepatan", layanan.prompt)


if __name__ == "__main__":
    unittest.main()