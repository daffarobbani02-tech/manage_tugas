import unittest
from datetime import date

from models import MataKuliah, TugasKuliah, TugasKelompok, TugasPribadi
from services import (
    AnalisisBeban,
    LayananAI,
    LayananAIError,
    AsistenAI,
    HasilEstimasi,
)

HARI_INI = date(2026, 11, 18)


class DummyAI(LayananAI):
    """Pengganti GeminiAI khusus unit test (tanpa internet & kuota API)."""

    def __init__(self, respons_tetap=None, gagal=False):
        self.respons_tetap = respons_tetap
        self.gagal = gagal
        self.prompt_terakhir = None

    def kirim_prompt(self, prompt: str) -> str:
        self.prompt_terakhir = prompt
        if self.gagal:
            raise LayananAIError("Simulasi koneksi gagal")
        return self.respons_tetap


class TestAsistenAI(unittest.TestCase):
    def setUp(self):
        self.matkul = MataKuliah("IF201", "PBO", 3)
        self.tugas_kuliah = TugasKuliah(
            "T1", "Laporan OOP", date(2026, 11, 20), 6, self.matkul, 20
        )
        self.tugas_kelompok = TugasKelompok(
            "T2", "Proyek UAS", date(2026, 11, 21), 15, 3
        )
        self.tugas_pribadi = TugasPribadi("T3", "Belajar UTS", date(2026, 11, 22), 4)

    def test_layanan_tidak_valid_ditolak(self):
        with self.assertRaises(ValueError):
            AsistenAI("bukan layanan ai")

    def test_pandu_tugas_mengirim_konteks_matkul(self):
        dummy = DummyAI("Langkah 1: Pahami class dan object.")
        asisten = AsistenAI(dummy)

        hasil = asisten.pandu_tugas(
            self.tugas_kuliah, "Bedanya inheritance dan composition?"
        )
        self.assertEqual(hasil, "Langkah 1: Pahami class dan object.")
        self.assertIn("Laporan OOP", dummy.prompt_terakhir)
        self.assertIn("PBO", dummy.prompt_terakhir)
        self.assertIn("inheritance", dummy.prompt_terakhir)

    def test_estimasi_selesai_parsing_json_ke_dataclass(self):
        respons_ai = (
            '```json\n'
            '{"estimasi_jam": 8, "estimasi_hari": 4, "alasan": "Perlu riset dan coding"}\n'
            '```'
        )
        asisten = AsistenAI(DummyAI(respons_ai))

        hasil = asisten.estimasi_selesai("Proyek OOP", "Kelompok", jam_per_hari=2)
        self.assertIsInstance(hasil, HasilEstimasi)
        self.assertEqual(hasil.estimasi_jam, 8)
        self.assertEqual(hasil.estimasi_hari, 4)
        self.assertIn("riset", hasil.alasan)

    def test_estimasi_selesai_fallback_jika_respons_rusak(self):
        asisten = AsistenAI(DummyAI("Maaf saya tidak yakin jamnya."))
        hasil = asisten.estimasi_selesai("Tugas Esai", "Kuliah", jam_per_hari=2)
        self.assertEqual(hasil.estimasi_jam, 4)
        self.assertEqual(hasil.estimasi_hari, 2)

    def test_estimasi_selesai_fallback_jika_api_error(self):
        asisten = AsistenAI(DummyAI(gagal=True))
        hasil = asisten.estimasi_selesai("Tugas Esai", "Kuliah", jam_per_hari=2)
        self.assertEqual(hasil.estimasi_jam, 4)
        self.assertEqual(hasil.estimasi_hari, 2)

    def test_saran_cicil_tanpa_minggu_kritis(self):
        dummy = DummyAI("Tidak seharusnya dipanggil")
        asisten = AsistenAI(dummy)

        hasil = asisten.saran_cicil_minggu_padat([], HARI_INI)
        self.assertIn("Tidak ada minggu kritis", hasil)
        self.assertIsNone(dummy.prompt_terakhir)

    def test_saran_cicil_minggu_kritis_mengurutkan_prioritas(self):
        analisis = AnalisisBeban(jam_per_hari=2, ambang_jam=20)
        kritis = analisis.minggu_kritis(
            [self.tugas_pribadi, self.tugas_kuliah, self.tugas_kelompok]
        )
        dummy = DummyAI("Hari 1 kerjakan T1 dulu.")
        asisten = AsistenAI(dummy)

        hasil = asisten.saran_cicil_minggu_padat(kritis, HARI_INI, jam_per_hari=2)
        self.assertEqual(hasil, "Hari 1 kerjakan T1 dulu.")
        self.assertLess(
            dummy.prompt_terakhir.index("[T1]"), dummy.prompt_terakhir.index("[T3]")
        )


if __name__ == "__main__":
    unittest.main()