import os
import tempfile
import unittest
from datetime import date

from models import TugasPribadi
from services import PengaturBeban, AsistenAI, LayananAI, LayananAIOffline
from services.penyimpanan import PenyimpananOtomatis


class LayananCatat(LayananAI):
    """Menyimpan prompt terakhir dan membalas teks tetap."""
    def __init__(self):
        self.prompt = ""

    def kirim_prompt(self, prompt):
        self.prompt = prompt
        return "Jawaban AI"


class TestChat(unittest.TestCase):
    def setUp(self):
        self.service = PengaturBeban()
        self.service.tambah_tugas(
            TugasPribadi("T1", "Laporan", date(2026, 11, 25), 4, "Maks 5 halaman"))
        self.layanan = LayananCatat()
        self.asisten = AsistenAI(self.layanan)

    def test_jawaban_dan_riwayat_tersimpan(self):
        jawaban = self.service.tanya_ai(self.asisten, "Apa itu OOP?", "T1")
        self.assertEqual(jawaban, "Jawaban AI")
        riwayat = self.service.riwayat_chat("T1")
        self.assertEqual([(p.peran, p.isi) for p in riwayat],
                         [("user", "Apa itu OOP?"), ("ai", "Jawaban AI")])
        self.assertEqual(self.service.riwayat_chat("umum"), [])
        self.assertIn("Maks 5 halaman", self.layanan.prompt)   # konteks tugas ikut
        self.service.hapus_riwayat("T1")
        self.assertEqual(self.service.riwayat_chat("T1"), [])

    def test_riwayat_ikut_ke_prompt(self):
        self.service.tanya_ai(self.asisten, "Pertanyaan pertama")
        self.service.tanya_ai(self.asisten, "Pertanyaan kedua")
        self.assertIn("Pertanyaan pertama", self.layanan.prompt)

    def test_hanya_pesan_terbaru_dikirim(self):
        for i in range(8):
            self.service.tanya_ai(self.asisten, f"soal-{i}")
        self.asisten.tanya("terbaru", riwayat=self.service.riwayat_chat("umum"),
                           maks_pesan=4)
        self.assertNotIn("soal-0", self.layanan.prompt)
        self.assertIn("soal-7", self.layanan.prompt)

    def test_mode_offline_tidak_disimpan(self):
        jawaban = self.service.tanya_ai(AsistenAI(LayananAIOffline()), "Halo")
        self.assertIn("Offline", jawaban)
        self.assertEqual(self.service.riwayat_chat("umum"), [])

    def test_pesan_lama_dibuang_jika_melebihi_batas(self):
        self.service.maks_pesan_tersimpan = 4
        for i in range(5):
            self.service.tambah_pesan("umum", "user", f"p{i}")
        isi = [p.isi for p in self.service.riwayat_chat("umum")]
        self.assertEqual(isi, ["p1", "p2", "p3", "p4"])

    def test_input_salah_ditolak(self):
        with self.assertRaises(ValueError):
            self.service.tanya_ai(self.asisten, "   ")
        with self.assertRaises(ValueError):
            self.service.tanya_ai(self.asisten, "Halo", "X9")
        with self.assertRaises(ValueError):
            self.service.tambah_pesan("umum", "robot", "x")

    def test_riwayat_tersimpan_dan_dimuat(self):
        folder = tempfile.TemporaryDirectory()
        path = os.path.join(folder.name, "data.json")
        PenyimpananOtomatis(self.service, path).aktifkan()
        self.service.tanya_ai(self.asisten, "Halo", "T1")
        baru = PengaturBeban()
        PenyimpananOtomatis(baru, path).muat()
        self.assertEqual(baru.daftar_chat, self.service.daftar_chat)
        folder.cleanup()


if __name__ == "__main__":
    unittest.main()