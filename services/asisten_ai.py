from dataclasses import dataclass
import json
import math
import re
from datetime import date, timedelta

from utils.validasi import parse_tanggal

from models import Tugas, TugasKuliah, TugasKelompok
from .layanan_ai import LayananAI, LayananAIError, LayananAIOffline


@dataclass
class HasilEstimasi:
    """Data class untuk membungkus hasil estimasi waktu dari AI."""
    estimasi_jam: int
    estimasi_hari: int
    alasan: str
    sumber: str = "ai"    # "ai" atau "cadangan"

@dataclass
class LangkahUrutan:
    kode: str
    alasan: str


@dataclass
class JadwalCicilan:
    kode: str
    tanggal: date
    jam: int
    catatan: str


@dataclass
class HasilSaran:
    urutan: list          # list LangkahUrutan, kerjakan dari atas
    cicilan: list         # list JadwalCicilan, urut tanggal
    peringatan: str       # kosong jika beban aman
    sumber: str = "ai"    # "ai" atau "cadangan"


class AsistenAI:
    """Mengelola 3 fitur AI: panduan tugas, estimasi waktu, dan saran cicilan."""

    def __init__(self, layanan: LayananAI):
        if not isinstance(layanan, LayananAI):
            raise ValueError("Objek layanan harus turunan dari LayananAI.")
        self._layanan = layanan

    def _deskripsi_tugas(self, tugas: Tugas) -> str:
        """Ubah objek Tugas menjadi teks ringkas sebagai konteks untuk AI."""
        info = [
            f"Judul: {tugas.judul}",
            f"Jenis: {type(tugas).__name__}",
            f"Deadline: {tugas.deadline.strftime('%d-%m-%Y')}",
            f"Estimasi saat ini: {tugas.estimasi_jam} jam",
        ]
        if isinstance(tugas, TugasKuliah):
            info.append(
                f"Mata Kuliah: {tugas.matkul.nama} ({tugas.matkul.sks} SKS, bobot {tugas.bobot}%)"
            )
        elif isinstance(tugas, TugasKelompok):
            info.append(f"Jumlah Anggota: {tugas.jumlah_anggota} orang")
            if tugas.matkul is not None:
                info.append(f"Mata Kuliah: {tugas.matkul.nama} ({tugas.matkul.sks} SKS)")
        if tugas.detail:
            info.append(f"Detail dari dosen: {tugas.detail}")
        return " | ".join(info)

    def _ekstrak_json(self, teks: str) -> dict:
        """Ambil blok JSON dari jawaban AI meski dibungkus markdown ```json."""
        cocok = re.search(r"\{.*\}", teks.strip(), re.DOTALL)
        if not cocok:
            raise ValueError("Format JSON tidak ditemukan pada respons AI.")
        return json.loads(cocok.group(0))

    def pandu_tugas(self, tugas: Tugas, pertanyaan: str = "") -> str:
        """Menjelaskan ulang materi/konsep tugas dan memberi langkah pengerjaan."""
        if not isinstance(tugas, Tugas):
            raise ValueError("Parameter harus berupa objek Tugas.")

        tambahan = f"\nPertanyaan spesifik mahasiswa: {pertanyaan}" if pertanyaan.strip() else ""
        prompt = (
            "Kamu adalah asisten belajar mahasiswa yang menjelaskan dengan bahasa Indonesia "
            "yang santai, jelas, dan mudah dipahami.\n\n"
            f"Data tugas:\n{self._deskripsi_tugas(tugas)}{tambahan}\n\n"
            "Berikan panduan singkat berisi:\n"
            "1. Penjelasan inti materi/konsep tugas ini dengan bahasa sederhana.\n"
            "2. Langkah konkret pengerjaan dari awal sampai selesai (3-5 langkah).\n"
            "3. Tips agar tidak terjebak kesalahan umum."
        )
        return self._layanan.kirim_prompt(prompt)
    
    @property
    def online(self) -> bool:
        """False jika memakai LayananAIOffline (jawabannya bukan dari AI)."""
        return not isinstance(self._layanan, LayananAIOffline)

    def tanya(self, pertanyaan: str, tugas: Tugas = None,
              riwayat: list = None, maks_pesan: int = 10) -> str:
        """Tanya jawab bebas. riwayat = list PesanChat dari lama ke baru."""
        if not pertanyaan or not pertanyaan.strip():
            raise ValueError("Pertanyaan tidak boleh kosong.")
        if tugas is not None and not isinstance(tugas, Tugas):
            raise ValueError("Parameter tugas harus berupa objek Tugas.")

        bagian = [
            "Kamu adalah asisten belajar mahasiswa. Jelaskan dengan bahasa Indonesia "
            "yang santai, jelas, dan singkat. Bimbing mahasiswa memahami dan "
            "mengerjakan sendiri, jangan menuliskan seluruh jawaban tugasnya."
        ]
        if tugas is not None:
            bagian.append(f"Tugas yang sedang dibahas:\n{self._deskripsi_tugas(tugas)}")
        pesan = (riwayat or [])[-maks_pesan:]      # hanya yang terbaru, hemat token
        if pesan:
            percakapan = "\n".join(
                f"{'Mahasiswa' if p.peran == 'user' else 'Asisten'}: {p.isi[:1500]}"
                for p in pesan)
            bagian.append(f"Percakapan sebelumnya:\n{percakapan}")
        bagian.append(f"Pertanyaan mahasiswa sekarang:\n{pertanyaan.strip()}")
        return self._layanan.kirim_prompt("\n\n".join(bagian))

    def estimasi_selesai(
        self,
        judul: str,
        jenis_tugas: str,
        detail: str = "",
        jam_per_hari: int = 2,
        matkul: str = None,
        faktor_kecepatan: float = None,
    ) -> HasilEstimasi:
        """Meminta AI mengestimasi total jam dan hari pengerjaan tugas."""
        if not judul or not judul.strip():
            raise ValueError("Judul tugas tidak boleh kosong.")
        if jam_per_hari <= 0:
            raise ValueError("jam_per_hari harus positif.")
        
        konteks = ""
        if faktor_kecepatan is not None:
            konteks = (
                "Konteks kecepatan kerja: dari tugas-tugas sebelumnya, mahasiswa ini "
                f"rata-rata butuh {faktor_kecepatan}x dari estimasi awal. "
                "Sesuaikan estimasimu dengan kecepatan ini.\n"
            )

        prompt = (
            "Kamu adalah asisten manajemen waktu mahasiswa. Estimasi waktu pengerjaan "
            "tugas berikut secara realistis untuk mahasiswa S1. Perhatikan detail tugas jika ada.\n"
            f"Judul tugas: {judul}\n"
            f"Jenis tugas: {jenis_tugas}\n"
            f"Mata kuliah: {matkul if matkul else '-'}\n"
            f"Detail tambahan: {detail if detail else '-'}\n"
            f"Kapasitas belajar mahasiswa: {jam_per_hari} jam per hari.\n"
            f"{konteks}\n"
            "Balas HANYA dengan JSON valid tanpa teks lain dengan format persis seperti ini:\n"
            '{"estimasi_jam": 4, "estimasi_hari": 2, "alasan": "Penjelasan singkat 1-2 kalimat"}'
        )

        try:
            teks = self._layanan.kirim_prompt(prompt)
            data = self._ekstrak_json(teks)
            jam = max(1, int(data["estimasi_jam"]))
            hari = max(1, int(data.get("estimasi_hari", math.ceil(jam / jam_per_hari))))
            alasan = str(data.get("alasan", "Estimasi berdasarkan kompleksitas tugas."))
            return HasilEstimasi(estimasi_jam=jam, estimasi_hari=hari, alasan=alasan)
        except (LayananAIError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            jam_default = 4
            if faktor_kecepatan:
                jam_default = max(1, round(4 * faktor_kecepatan))
            return HasilEstimasi(
                estimasi_jam=jam_default,
                estimasi_hari=math.ceil(jam_default / jam_per_hari),
                alasan="Menggunakan estimasi cadangan karena AI sedang offline atau respons tidak valid.",
                sumber="cadangan",
            )

    def saran_cicil_minggu_padat(
        self,
        daftar_minggu_kritis: list,
        hari_ini,
        jam_per_hari: int = 2,
    ) -> str:
        """Membuat strategi penyicilan harian dari hasil PengaturBeban.cek_minggu_kritis()."""
        if not daftar_minggu_kritis:
            return "Tidak ada minggu kritis saat ini. Kamu bisa mengerjakan tugas sesuai urutan prioritas normal."

        bagian_minggu = []
        for idx, minggu in enumerate(daftar_minggu_kritis, start=1):
            mulai = minggu["mulai"].strftime("%d-%m-%Y")
            selesai = minggu["selesai"].strftime("%d-%m-%Y")
            tugas_terurut = sorted(
                minggu["tugas"],
                key=lambda t: (-t.hitung_prioritas(hari_ini), t.deadline, t.kode),
            )
            rincian_tugas = "\n".join(
                f"  - [{t.kode}] {t.judul} ({type(t).__name__}) | "
                f"Deadline: {t.deadline.strftime('%d-%m-%Y')} | "
                f"Estimasi: {t.estimasi_jam} jam | "
                f"Skor Prioritas: {t.hitung_prioritas(hari_ini):.0f}"
                for t in tugas_terurut
            )
            bagian_minggu.append(
                f"Minggu Kritis #{idx} ({mulai} s.d. {selesai}) - "
                f"{minggu['jumlah']} tugas, total {minggu['total_jam']} jam:\n{rincian_tugas}"
            )

        ringkasan = "\n\n".join(bagian_minggu)
        prompt = (
            "Kamu adalah mentor manajemen waktu mahasiswa.\n"
            f"Tanggal hari ini: {hari_ini.strftime('%d-%m-%Y')}.\n"
            f"Kapasitas kerja mahasiswa: {jam_per_hari} jam/hari.\n\n"
            f"Berikut daftar minggu padat beserta tugas yang sudah diurutkan dari skor prioritas tertinggi:\n"
            f"{ringkasan}\n\n"
            "Buatkan strategi penyicilan yang realistis dalam bahasa Indonesia:\n"
            "1. Tentukan tugas mana yang WAJIB dicicil duluan dan alasannya.\n"
            "2. Pecah menjadi jadwal cicilan per hari sesuai kapasitas jam/hari.\n"
            "3. Berikan saran singkat jika total jam melebihi kapasitas mingguan."
        )
        return self._layanan.kirim_prompt(prompt)
    
    def saran_pengerjaan(self, saran_dasar, minggu_kritis, hari_ini,
                         jam_per_hari=2, maks_tugas=10) -> HasilSaran:
        """AI menentukan urutan pengerjaan dan jadwal cicilan.
        saran_dasar = PengaturBeban.buat_saran(), minggu_kritis = cek_minggu_kritis()."""
        if jam_per_hari <= 0:
            raise ValueError("jam_per_hari harus positif.")
        saran_dasar = saran_dasar[:maks_tugas]
        if not saran_dasar:
            return HasilSaran([], [], "Tidak ada tugas yang perlu dikerjakan.", "cadangan")

        tugas_map = {t.kode: t for t, _, _, _ in saran_dasar}   # urut skor prioritas
        daftar = "\n".join(
            f"- [{t.kode}] {t.judul} ({type(t).__name__}) | "
            f"Deadline: {t.deadline.strftime('%d-%m-%Y')} | "
            f"Sisa kerja: {max(0, t.estimasi_jam - t.jam_aktual):.1f} jam | "
            f"Skor prioritas: {t.hitung_prioritas(hari_ini):.0f}"
            + (f" | Detail: {t.detail}" if t.detail else "")
            for t in tugas_map.values()
        )
        minggu = "\n".join(
            f"- {m['mulai']:%d-%m-%Y} s.d. {m['selesai']:%d-%m-%Y}: "
            f"{m['jumlah']} tugas, {m['total_jam']} jam"
            for m in minggu_kritis
        ) or "- Tidak ada"

        prompt = (
            "Kamu adalah mentor manajemen waktu mahasiswa.\n"
            f"Tanggal hari ini: {hari_ini.strftime('%d-%m-%Y')}.\n"
            f"Kapasitas kerja: {jam_per_hari} jam per hari.\n\n"
            f"Tugas yang belum selesai (urut skor prioritas):\n{daftar}\n\n"
            f"Minggu kritis:\n{minggu}\n\n"
            "Tentukan:\n"
            "1. Urutan tugas yang sebaiknya dikerjakan lebih dulu, dengan alasan singkat.\n"
            "2. Jadwal cicilan per hari. Tanggal harus antara hari ini dan deadline "
            "tugas, dan total jam dalam sehari tidak boleh melebihi kapasitas.\n"
            "3. Peringatan singkat jika total beban melebihi kapasitas (kosongkan jika aman).\n\n"
            "Balas HANYA dengan JSON valid, format persis seperti ini:\n"
            '{"urutan": [{"kode": "T1", "alasan": "..."}], '
            '"cicilan": [{"kode": "T1", "tanggal": "20-11-2026", "jam": 2, "catatan": "..."}], '
            '"peringatan": "..."}'
        )
        try:
            data = self._ekstrak_json(self._layanan.kirim_prompt(prompt))
            return self._susun_saran(data, tugas_map, hari_ini)
        except (LayananAIError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            return self._saran_cadangan(saran_dasar, hari_ini, jam_per_hari)

    def _susun_saran(self, data, tugas_map, hari_ini) -> HasilSaran:
        """Ubah JSON AI jadi objek. Entri yang tidak masuk akal dibuang."""
        urutan, terlihat = [], set()
        for item in data["urutan"]:
            kode = item.get("kode")
            if kode in tugas_map and kode not in terlihat:
                urutan.append(LangkahUrutan(kode, str(item.get("alasan", ""))))
                terlihat.add(kode)
        for kode in tugas_map:          # tugas yang terlewat AI ditaruh di akhir
            if kode not in terlihat:
                urutan.append(LangkahUrutan(kode, "Tidak disebut AI, ikut skor prioritas."))

        cicilan = []
        for item in data.get("cicilan", []):
            try:
                tugas = tugas_map[item["kode"]]
                tanggal = parse_tanggal(item["tanggal"])
                jam = math.ceil(float(item["jam"]))
            except (KeyError, ValueError, TypeError):
                continue
            if jam <= 0 or not (hari_ini <= tanggal <= tugas.deadline):
                continue
            cicilan.append(JadwalCicilan(tugas.kode, tanggal, jam,
                                         str(item.get("catatan", ""))))
        cicilan.sort(key=lambda c: (c.tanggal, c.kode))
        return HasilSaran(urutan, cicilan, str(data.get("peringatan", "")), "ai")

    def _saran_cadangan(self, saran_dasar, hari_ini, jam_per_hari) -> HasilSaran:
        """Dipakai jika AI offline atau JSON-nya tidak bisa dibaca."""
        urutan, cicilan = [], []
        for tugas, mulai, _, _ in saran_dasar:
            sisa_hari = tugas.sisa_hari(hari_ini)
            alasan = (f"Skor prioritas {tugas.hitung_prioritas(hari_ini):.0f}, "
                      + ("deadline sudah lewat." if sisa_hari < 0
                         else f"deadline {sisa_hari} hari lagi."))
            urutan.append(LangkahUrutan(tugas.kode, alasan))
            sisa = max(1, math.ceil(tugas.estimasi_jam - tugas.jam_aktual))
            tanggal = max(mulai, hari_ini)
            while sisa > 0 and tanggal <= tugas.deadline:
                jam = min(jam_per_hari, sisa)
                cicilan.append(JadwalCicilan(tugas.kode, tanggal, jam,
                                             "Jadwal otomatis (AI tidak tersedia)."))
                sisa -= jam
                tanggal += timedelta(days=1)
        cicilan.sort(key=lambda c: (c.tanggal, c.kode))
        return HasilSaran(urutan, cicilan,
                          "AI tidak tersedia, memakai jadwal otomatis.", "cadangan")