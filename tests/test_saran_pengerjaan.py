import json
import unittest
from datetime import date

from models import TugasPribadi
from services import PengaturBeban, AsistenAI, LayananAI

HARI_INI = date(2026, 11, 18)


class LayananPalsu(LayananAI):
    def __init__(self, balasan):
        self.balasan = balasan

    def kirim_prompt(self, prompt):
        return self.balasan


class TestSaranPengerjaan(unittest.TestCase):
    def setUp(self):
        self.service = PengaturBeban()
        self.service.tambah_tugas(TugasPribadi("A", "Laporan", date(2026, 11, 20), 4))
        self.service.tambah_tugas(TugasPribadi("B", "Belajar", date(2026, 11, 25), 6))

    def jalankan(self, balasan):
        asisten = AsistenAI(LayananPalsu(balasan))
        return asisten.saran_pengerjaan(self.service.buat_saran(HARI_INI),
                                        self.service.cek_minggu_kritis(HARI_INI),
                                        HARI_INI)

    def test_json_valid_entri_tidak_masuk_akal_dibuang(self):
        hasil = self.jalankan(json.dumps({
            "urutan": [{"kode": "B", "alasan": "besar"},
                       {"kode": "A", "alasan": "dekat"},
                       {"kode": "Z", "alasan": "tidak ada"}],
            "cicilan": [
                {"kode": "A", "tanggal": "18-11-2026", "jam": 2, "catatan": "mulai"},
                {"kode": "A", "tanggal": "30-11-2026", "jam": 2, "catatan": "lewat deadline"},
                {"kode": "Q", "tanggal": "19-11-2026", "jam": 2, "catatan": "kode salah"},
                {"kode": "B", "tanggal": "19-11-2026", "jam": 3, "catatan": "cicil"}],
            "peringatan": "Padat"}))
        self.assertEqual([u.kode for u in hasil.urutan], ["B", "A"])
        self.assertEqual([(c.kode, c.tanggal) for c in hasil.cicilan],
                         [("A", date(2026, 11, 18)), ("B", date(2026, 11, 19))])
        self.assertEqual((hasil.peringatan, hasil.sumber), ("Padat", "ai"))

    def test_tugas_terlewat_ai_ditaruh_di_akhir(self):
        hasil = self.jalankan(json.dumps(
            {"urutan": [{"kode": "B", "alasan": "x"}], "cicilan": [], "peringatan": ""}))
        self.assertEqual([u.kode for u in hasil.urutan], ["B", "A"])

    def test_json_rusak_pakai_cadangan(self):
        hasil = self.jalankan("bukan json")
        self.assertEqual(hasil.sumber, "cadangan")
        self.assertEqual([u.kode for u in hasil.urutan],
                         [t.kode for t in self.service.daftar_urut_prioritas(HARI_INI)])
        self.assertTrue(hasil.cicilan)
        for c in hasil.cicilan:
            self.assertLessEqual(c.tanggal, self.service.cari_tugas(c.kode).deadline)

    def test_tanpa_tugas(self):
        hasil = AsistenAI(LayananPalsu("")).saran_pengerjaan([], [], HARI_INI)
        self.assertEqual((hasil.urutan, hasil.cicilan), ([], []))


if __name__ == "__main__":
    unittest.main()