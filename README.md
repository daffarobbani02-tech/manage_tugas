# TugasKu — Aplikasi Manajemen Tugas Kuliah

Aplikasi desktop manajemen tugas kuliah berbasis **Python OOP** yang menggabungkan **Algoritma Pembobotan Prioritas** dan **Large Language Model (Google Gemini API)** sebagai pemandu pengerjaan tugas.

## Anggota Kelompok (Kelas 2025B — S1 Kecerdasan Artifisial, UNESA)


 | Abdullah Daffa Ad Dien Robbaanii  25032014067 
 | Muhammad Fajar Novyanto Ramadhani  25032014084 
 | Muhammad Panji Asmoro Bangun  25032014088 |

---

## Fitur Utama

* **Manajemen Tugas Berbasis OOP:** Mendukung kategori `TugasKuliah`, `TugasKelompok`, dan `TugasPribadi` dengan penyimpanan lokal di `data.json`.
* **Algoritma Pembobotan Prioritas & Deteksi Minggu Kritis:** Mengurutkan tugas berdasarkan tenggat waktu, bobot nilai, dan estimasi jam pengerjaan serta mendeteksi minggu dengan beban berlebih.
* **Asisten AI (Google Gemini API):**
  1. **Panduan Tugas:** Menjelaskan ulang inti materi dan memecah tugas menjadi langkah pengerjaan konkret.
  2. **Estimasi Waktu Selesai:** Memperkirakan total jam dan hari pengerjaan dalam bentuk terstruktur (`HasilEstimasi`).
  3. **Saran Cicilan Minggu Padat:** Menyusun jadwal cicilan harian saat terjadi penumpukan deadline.
* **Mode Fallback Offline:** Tetap berjalan aman tanpa *crash* menggunakan `LayananAIOffline` apabila koneksi terputus atau API key belum dikonfigurasi.
* **Antarmuka GUI & CLI:** Dapat dijalankan melalui antarmuka desktop (`main_GUI.py`) maupun terminal (`main.py`).

---

## Struktur Proyek

```text
manage_tugas/
├── GUI/                  # Komponen antarmuka pengguna (GUI)
├── models/               # Class model (MataKuliah, Tugas, TugasKuliah, dll.)
├── services/             # Analisis beban, pengatur beban, layanan AI, dan asisten AI
├── tests/                # Unit test otomatis (unittest)
├── utils/                # Helper validasi input
├── data.json             # Penyimpanan lokal data tugas & mata kuliah
├── main_GUI.py           # Entry point aplikasi mode GUI
├── main.py               # Entry point aplikasi mode CLI
├── requirements.txt      # Daftar dependensi eksternal
└── .env.example          # Contoh konfigurasi environment variable
```

---

## Cara Instalasi & Menjalankan

### 1. Clone Repositori
```bash
git clone [https://github.com/daffarobbani02-tech/manage_tugas.git](https://github.com/daffarobbani02-tech/manage_tugas.git)
cd manage_tugas
```

### 2. Buat & Aktifkan Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependensi
```bash
pip install -r requirements.txt
```

### 4. Konfigurasi API Key Gemini
1. Dapatkan API key gratis dari [Google AI Studio](https://aistudio.google.com/).
2. Salin file `.env.example` menjadi file baru bernama `.env` di folder utama proyek.
3. Isi API key pada file `.env`:
   ```env
   GEMINI_API_KEY=masukkan_api_key_gemini_kamu_di_sini
   ```
   *(Catatan: Aplikasi tetap bisa dijalankan dalam mode offline tanpa API key, tetapi fitur AI akan menampilkan pesan fallback.)*

### 5. Jalankan Aplikasi
* **Mode GUI (Utama):**
  ```bash
  python main_GUI.py
  ```
* **Mode Terminal (CLI):**
  ```bash
  python main.py
  ```

---

## Menjalankan Unit Test

Pengujian otomatis menggunakan modul `unittest` dan `DummyAI` (tidak membutuhkan koneksi internet maupun kuota API):

```bash
python -m unittest discover -s tests -v
```