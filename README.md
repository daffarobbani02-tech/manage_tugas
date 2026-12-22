# TugasKu: Aplikasi Manajemen Tugas Kuliah

Aplikasi desktop manajemen tugas kuliah berbasis **Python OOP** yang menggabungkan **algoritma pembobotan prioritas** dan **Large Language Model (Google Gemini API)** sebagai pemandu pengerjaan. TugasKu tidak hanya mencatat tugas, tetapi juga menentukan tugas mana yang harus dikerjakan lebih dulu, mendeteksi minggu yang terlalu padat, dan membantu menyusun jadwal cicilan.

## Anggota Kelompok

Kelas 2025B, S1 Kecerdasan Artifisial, Universitas Negeri Surabaya.
Dosen pengampu: Risky Dewi Intan Puspitasari, M.Kom.

| Nama | NIM |
|---|---|
| Abdullah Daffa Ad Dien Robbaanii | 25032014067 |
| Muhammad Fajar Novyanto Ramadhani | 25032014084 |
| Muhammad Panji Asmoro Bangun | 25032014088 |

---

## Fitur

| Fitur | Penjelasan |
|---|---|
| Pencatatan tugas | Tiga jenis tugas: **kuliah** (dengan mata kuliah dan bobot nilai), **kelompok** (dengan jumlah anggota), dan **pribadi**. Tiap tugas dapat diberi detail tambahan |
| Skor prioritas | Daftar tugas diurutkan otomatis dari skor tertinggi. Skor dihitung dari sisa hari menuju deadline, lalu disesuaikan menurut jenis tugas |
| Deteksi minggu kritis | Minggu ditandai kritis jika total estimasi lebih dari 20 jam atau berisi minimal 3 tugas |
| Estimasi waktu oleh AI | Estimasi jam boleh diisi sendiri. Jika dikosongkan, AI memperkirakannya dari judul, jenis tugas, mata kuliah, dan detail tugas |
| Saran pengerjaan | AI menyusun urutan pengerjaan dan jadwal cicilan harian saat deadline menumpuk |
| Tanya jawab AI | Bertanya tentang tugas tertentu atau hal umum. Riwayat percakapan ikut diingat |
| Stopwatch belajar | Mengukur lama belajar atau mengerjakan tugas. Hasilnya dipakai untuk menyesuaikan estimasi AI dengan kecepatan kerja pengguna |
| Pantauan belajar | Grafik aktivitas belajar per minggu atau per bulan |
| Kalender deadline | Menandai tanggal yang memiliki deadline |
| Simpan otomatis | Data tersimpan di `data.json` setiap ada perubahan dan dimuat kembali saat aplikasi dibuka |
| Mode offline | Jika API key belum diatur, aplikasi tetap berjalan dan fitur AI menampilkan pesan cadangan |

## Cara Kerja Prioritas

Setiap tugas mendapat **skor urgensi** dari sisa hari menuju deadline:

| Sisa hari | Skor urgensi |
|---|---|
| Sudah lewat | 100 |
| 0 sampai 1 hari | 80 |
| 2 sampai 3 hari | 60 |
| 4 sampai 7 hari | 40 |
| Lebih dari 7 hari | 20 |

Skor urgensi lalu disesuaikan menurut jenis tugas:

| Jenis tugas | Skor akhir |
|---|---|
| Kuliah | skor urgensi + (bobot × 0,5) |
| Kelompok | skor urgensi + 10 |
| Pribadi | skor urgensi × 0,7 |

Skor tidak disimpan, melainkan dihitung ulang setiap kali daftar ditampilkan, sehingga urutan ikut berubah seiring berjalannya hari.

---

## Antarmuka

| Mode | Perintah | Keterangan |
|---|---|---|
| GUI terbaru | `python gui_baru.py` | Tampilan utama TugasKu dengan sidebar: Semua Tugas, Tambah Tugas, Analisis & Cicilan, Asisten AI, Pantauan Belajar |
| GUI versi awal | `python main_GUI.py` | Tampilan berbasis tab (paket `GUI/`) |
| Terminal | `python main.py` | Menu teks untuk fitur inti |

---

## Struktur Proyek

```text
manage_tugas/
├── gui_baru.py          # GUI terbaru (titik masuk utama)
├── main_GUI.py          # Titik masuk GUI versi awal
├── main.py              # Antarmuka terminal (CLI)
├── demo.backend.py      # Skrip demo back end
├── GUI/                 # Komponen GUI versi awal
├── models/              # MataKuliah, Tugas (abstract), TugasKuliah, TugasKelompok,
│                        # TugasPribadi, SesiBelajar, PesanChat
├── services/            # PengaturBeban, AnalisisBeban, AsistenAI, LayananAI
│                        # (GeminiAI, LayananAIOffline), Stopwatch, pantauan, penyimpanan
├── utils/               # Validasi input
├── tests/               # Unit test (13 file)
├── data.json            # Data tersimpan (dibuat dan diperbarui otomatis)
├── requirements.txt     # Dependensi eksternal
└── .env.example         # Contoh konfigurasi API key
```

Alur ketergantungan antarlapisan satu arah: antarmuka, lalu `services`, lalu `models`, lalu `utils`.

## Penerapan OOP

| Konsep | Penerapan |
|---|---|
| Abstraction | `Tugas` dan `LayananAI` adalah abstract class (`ABC`) dengan method abstract `hitung_prioritas()` dan `kirim_prompt()` |
| Inheritance | `TugasKuliah`, `TugasKelompok`, `TugasPribadi` mewarisi `Tugas`. `GeminiAI` dan `LayananAIOffline` mewarisi `LayananAI` |
| Polymorphism | Setiap jenis tugas menulis ulang `hitung_prioritas()` dengan rumus berbeda. `AsistenAI` dapat memakai layanan AI apa pun, termasuk `DummyAI` untuk pengujian |
| Encapsulation | API key disimpan sebagai atribut private pada `GeminiAI`. Validasi data terpusat di `PengaturBeban`. Status tugas diubah hanya lewat `tandai_selesai()` |
| Association dan aggregation | `TugasKuliah` terkait dengan `MataKuliah`. `PengaturBeban` mengelola koleksi tugas dan mata kuliah |

---

## Instalasi dan Menjalankan

Dibutuhkan **Python 3.10 atau lebih baru**. Aplikasi dikembangkan di Windows.

### 1. Clone repositori

```bash
git clone https://github.com/daffarobbani02-tech/manage_tugas.git
cd manage_tugas
```

### 2. Buat dan aktifkan virtual environment (disarankan)

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Jika PowerShell menolak dengan pesan *running scripts is disabled*, jalankan sekali `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, lalu ulangi perintah aktivasi.

macOS atau Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Pasang dependensi

```bash
python -m pip install -r requirements.txt
```

| Pustaka | Fungsi |
|---|---|
| `customtkinter` | Antarmuka grafis |
| `google-genai` | Menghubungkan Python ke Gemini API |
| `python-dotenv` | Membaca API key dari file `.env` |

Di Linux, Tkinter kadang perlu dipasang terpisah (misalnya paket `python3-tk`).

### 4. Atur API key Gemini (opsional)

1. Buat API key gratis di [Google AI Studio](https://aistudio.google.com/).
2. Salin `.env.example` menjadi `.env` di folder utama proyek.
3. Isi API key:

   ```env
   GEMINI_API_KEY=isi_api_key_kamu_di_sini
   ```

Tanpa API key, aplikasi berjalan dalam **mode offline**: perhitungan prioritas dan deteksi minggu kritis tetap bekerja, tetapi fitur AI hanya menampilkan pesan cadangan. Tugas dengan estimasi kosong membutuhkan AI, jadi saat offline estimasi perlu diisi sendiri. File `.env` sudah ada di `.gitignore` sehingga tidak ikut terunggah.

### 5. Jalankan

```bash
python gui_baru.py
```

Jalankan perintah dari folder utama proyek (folder yang berisi `main.py`), bukan dari dalam subfolder.

---

## Penyimpanan Data

- Data mata kuliah, tugas, sesi stopwatch, dan riwayat chat disimpan ke `data.json` secara otomatis setiap ada perubahan.
- Saat aplikasi dibuka, `data.json` dimuat kembali. Jika file belum ada, aplikasi mulai dengan data contoh.
- Jika isi `data.json` rusak, file diganti namanya menjadi `data.json.rusak` dan aplikasi mulai dari data kosong, sehingga file lama tidak hilang.
- Modul `services/penyimpanan.py` juga menyediakan fungsi simpan dan muat untuk format **CSV** dan **TXT**.

## Menjalankan Unit Test

```bash
python -m unittest discover -s tests -v
```

Tes memakai `DummyAI` sebagai pengganti layanan AI, jadi tidak membutuhkan internet maupun API key. Saat ini terdapat 88 tes.

## Catatan Penggunaan AI

Saat fitur AI dipakai, data tugas yang relevan (judul, jenis, mata kuliah, detail, dan deadline) dikirim ke Google Gemini API. Hasil AI berupa saran dan tidak diverifikasi oleh program, sedangkan perhitungan prioritas dan deteksi minggu kritis dilakukan oleh kode dan hasilnya selalu konsisten.
