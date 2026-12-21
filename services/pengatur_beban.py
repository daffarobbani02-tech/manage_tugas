from datetime import date, datetime

from models import (Tugas, TugasKuliah, TugasKelompok, MataKuliah,
                    SesiBelajar, PesanChat)
from utils.validasi import (valid_teks, valid_estimasi, valid_bobot,
                            valid_anggota, valid_detail)
from .analisis_beban import AnalisisBeban
from .pantauan import ringkasan


class PengaturBeban:
    """Menyimpan data (di memori) dan mengatur alur aplikasi."""

    def __init__(self, analisis=None):
        self.daftar_tugas = {}   # kode -> Tugas
        self.daftar_matkul = {}  # kode -> MataKuliah
        self.daftar_sesi = []    # SesiBelajar dari stopwatch
        self.daftar_chat = []    # PesanChat tanya jawab AI
        self.maks_pesan_tersimpan = 200   # per percakapan, yang lama dibuang
        self._analisis = analisis if analisis is not None else AnalisisBeban()
        self.on_ubah = None      # fungsi yang dipanggil setiap data berubah

    def beritahu_ubah(self):
        if self.on_ubah is not None:
            self.on_ubah()

    # ---------- data master ----------
    def tambah_matkul(self, kode, nama, sks):
        if not (valid_teks(kode) and valid_teks(nama)):
            raise ValueError("Kode dan nama mata kuliah tidak boleh kosong.")
        if not (isinstance(sks, int) and 1 <= sks <= 6):
            raise ValueError("SKS harus bilangan bulat 1 sampai 6.")
        if kode in self.daftar_matkul:
            raise ValueError(f"Kode mata kuliah {kode} sudah digunakan.")
        matkul = MataKuliah(kode, nama, sks)
        self.daftar_matkul[kode] = matkul
        self.beritahu_ubah()
        return matkul

    def tambah_tugas(self, tugas, asisten=None):
        """Tambah tugas. Jika estimasi_jam kosong (None), diisi oleh AI lewat
        asisten. Itu butuh internet, jadi di GUI jalankan di thread."""
        if not isinstance(tugas, Tugas):
            raise ValueError("Objek yang ditambahkan bukan Tugas.")
        if not (valid_teks(tugas.kode) and valid_teks(tugas.judul)):
            raise ValueError("Kode dan judul tugas tidak boleh kosong.")
        if tugas.kode in self.daftar_tugas:
            raise ValueError(f"Kode tugas {tugas.kode} sudah digunakan.")
        if not isinstance(tugas.deadline, date):
            raise ValueError("Deadline harus berupa tanggal.")
        if not valid_detail(tugas.detail):
            raise ValueError("Detail tugas harus teks, maksimal 1000 karakter.")
        if isinstance(tugas, TugasKuliah):
            if not valid_bobot(tugas.bobot):
                raise ValueError("Bobot harus bilangan bulat 1 sampai 100.")
            if self.daftar_matkul.get(tugas.matkul.kode) is not tugas.matkul:
                raise ValueError("Mata kuliah belum terdaftar.")
        if isinstance(tugas, TugasKelompok):
            if not valid_anggota(tugas.jumlah_anggota):
                raise ValueError("Tugas kelompok minimal 2 anggota.")
            if (tugas.matkul is not None
                    and self.daftar_matkul.get(tugas.matkul.kode) is not tugas.matkul):
                raise ValueError("Mata kuliah belum terdaftar.")
        if tugas.estimasi_jam is None:   # cek lain lolos dulu, baru panggil AI
            self._isi_estimasi_ai(tugas, asisten)
        if not valid_estimasi(tugas.estimasi_jam):
            raise ValueError("Estimasi jam harus bilangan bulat positif.")
        self.daftar_tugas[tugas.kode] = tugas
        self.beritahu_ubah()
        return tugas

    def _isi_estimasi_ai(self, tugas, asisten):
        if asisten is None:
            raise ValueError(
                "Estimasi kosong. Isi estimasi sendiri atau aktifkan asisten AI.")
        matkul = getattr(tugas, "matkul", None)
        matkul = matkul.nama if matkul is not None else None
        hasil = asisten.estimasi_selesai(tugas.judul, type(tugas).__name__,
                tugas.detail, matkul=matkul,
                faktor_kecepatan=self.faktor_kecepatan())
        tugas.estimasi_jam = hasil.estimasi_jam
        tugas.estimasi_sumber = hasil.sumber
        tugas.alasan_estimasi = hasil.alasan
    
    def faktor_kecepatan(self, minimal_tugas=2):
        """Rata-rata (jam nyata / estimasi AI) dari tugas selesai yang diukur
        stopwatch. None jika datanya belum cukup."""
        sampel = [t for t in self.daftar_tugas.values()
                  if t.selesai and t.estimasi_sumber == "ai" and t.jam_aktual > 0]
        if len(sampel) < minimal_tugas:
            return None
        faktor = sum(t.jam_aktual for t in sampel) / sum(t.estimasi_jam for t in sampel)
        return round(max(0.3, min(3.0, faktor)), 2)

    def bandingkan_estimasi(self, kode):
        """Untuk tampilan: (estimasi_jam, jam_nyata, rasio). Rasio None jika
        stopwatch belum pernah dipakai pada tugas ini."""
        t = self.cari_tugas(kode)
        rasio = round(t.jam_aktual / t.estimasi_jam, 2) if t.jam_aktual > 0 else None
        return t.estimasi_jam, round(t.jam_aktual, 2), rasio

    def cari_tugas(self, kode):
        tugas = self.daftar_tugas.get(kode)
        if tugas is None:
            raise ValueError(f"Tugas {kode} tidak ditemukan.")
        return tugas

    def tandai_selesai(self, kode):
        tugas = self.cari_tugas(kode)
        tugas.tandai_selesai()  # ValueError jika sudah selesai
        self.beritahu_ubah()
        return tugas

    def tambah_sesi(self, sesi):
        """Catat sesi stopwatch dan tambahkan lamanya ke jam_aktual tugasnya."""
        if not isinstance(sesi, SesiBelajar):
            raise ValueError("Objek yang ditambahkan bukan SesiBelajar.")
        if sesi.durasi_detik < 0:
            raise ValueError("Durasi sesi tidak boleh negatif.")
        if sesi.kode_tugas is not None:
            self.cari_tugas(sesi.kode_tugas).jam_aktual += sesi.durasi_jam
        self.daftar_sesi.append(sesi)
        self.beritahu_ubah()
        return sesi

    # ---------- tampilan data ----------
    def daftar_urut_prioritas(self, hari_ini):
        """Tugas belum selesai, skor tertinggi dulu (seri: deadline lebih dekat)."""
        belum = [t for t in self.daftar_tugas.values() if not t.selesai]
        return sorted(
            belum,
            key=lambda t: (-t.hitung_prioritas(hari_ini), t.deadline, t.kode),
        )

    # ---------- analisis (didelegasikan) ----------
    def cek_minggu_kritis(self, hari_ini):
        """Hanya tugas belum selesai yang deadline-nya belum lewat."""
        mendatang = [t for t in self.daftar_tugas.values()
                     if not t.selesai and t.deadline >= hari_ini]
        return self._analisis.minggu_kritis(mendatang)

    def buat_saran(self, hari_ini):
        """List of (tugas, tanggal_mulai, hari_dibutuhkan, sudah_lewat), urut prioritas."""
        saran = []
        for tugas in self.daftar_urut_prioritas(hari_ini):
            mulai, hari, lewat = self._analisis.saran_mulai(tugas, hari_ini)
            saran.append((tugas, mulai, hari, lewat))
        return saran
    
    def saran_ai(self, asisten, hari_ini, jam_per_hari=2):
        """Satu pintu untuk front end. Butuh internet, jalankan di thread."""
        return asisten.saran_pengerjaan(self.buat_saran(hari_ini),
                                        self.cek_minggu_kritis(hari_ini),
                                        hari_ini, jam_per_hari)
    
        # ---------- riwayat chat AI ----------
    def tambah_pesan(self, kunci, peran, isi):
        """kunci = kode tugas yang dibahas, atau "umum"."""
        if peran not in ("user", "ai"):
            raise ValueError("Peran pesan harus 'user' atau 'ai'.")
        if not valid_teks(isi):
            raise ValueError("Isi pesan tidak boleh kosong.")
        if kunci != "umum":
            self.cari_tugas(kunci)            # ValueError jika tugas tidak ada
        pesan = PesanChat(kunci, peran, isi, datetime.now())
        self.daftar_chat.append(pesan)
        sekunci = [p for p in self.daftar_chat if p.kunci == kunci]
        if len(sekunci) > self.maks_pesan_tersimpan:
            self.daftar_chat.remove(sekunci[0])
        self.beritahu_ubah()
        return pesan

    def riwayat_chat(self, kunci="umum"):
        return [p for p in self.daftar_chat if p.kunci == kunci]

    def hapus_riwayat(self, kunci="umum"):
        self.daftar_chat[:] = [p for p in self.daftar_chat if p.kunci != kunci]
        self.beritahu_ubah()

    def tanya_ai(self, asisten, pertanyaan, kode_tugas=None):
        """Satu pintu untuk tab tanya jawab. Butuh internet, jalankan di thread.
        Pesan hanya disimpan ke riwayat jika AI online."""
        tugas = self.cari_tugas(kode_tugas) if kode_tugas else None
        kunci = kode_tugas or "umum"
        jawaban = asisten.tanya(pertanyaan, tugas, self.riwayat_chat(kunci))
        if asisten.online:
            self.tambah_pesan(kunci, "user", pertanyaan.strip())
            self.tambah_pesan(kunci, "ai", jawaban)
        return jawaban
    
    def pantauan(self, hari_ini, periode="minggu"):
        """Ringkasan waktu belajar dari stopwatch. periode: "minggu" atau "bulan"."""
        return ringkasan(self.daftar_sesi, hari_ini, periode)
    
    def tanggal_dengan_deadline(self, tahun, bulan):
        """{tanggal: jumlah tugas belum selesai} untuk satu bulan.
        Dipakai kalender untuk memberi titik pada tanggal yang punya deadline."""
        hasil = {}
        for t in self.daftar_tugas.values():
            if not t.selesai and t.deadline.year == tahun and t.deadline.month == bulan:
                hasil[t.deadline] = hasil.get(t.deadline, 0) + 1
        return hasil

    def tugas_pada_tanggal(self, tanggal, hari_ini):
        """Tugas belum selesai dengan deadline pada tanggal itu, skor tertinggi dulu.
        Daftar kosong jika tidak ada, jadi pop up tinggal menampilkan 'tidak ada tugas'."""
        cocok = [t for t in self.daftar_tugas.values()
                 if not t.selesai and t.deadline == tanggal]
        return sorted(cocok, key=lambda t: t.hitung_prioritas(hari_ini), reverse=True)