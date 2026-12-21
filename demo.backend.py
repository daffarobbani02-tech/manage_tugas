import os
import tempfile
from datetime import date, datetime, timedelta

from dotenv import load_dotenv

from models import TugasKuliah, TugasPribadi, SesiBelajar
from services import (PengaturBeban, AsistenAI, GeminiAI, LayananAIOffline,
                      Stopwatch, grafik_teks)
from services.penyimpanan import PenyimpananOtomatis

load_dotenv()
HARI_INI = date.today()


def judul(teks):
    print(f"\n=== {teks} ===")


# --- siapkan layanan AI (online jika ada API key, kalau tidak offline) ---
asisten = AsistenAI(LayananAIOffline())
if kunci and not kunci.startswith("masukkan_api_key"):
    try:
        asisten = AsistenAI(GeminiAI(kunci))
    except Exception as e:
        print("Gemini tidak bisa dipakai, memakai mode offline:", e)


# --- simpan otomatis ke file sementara (tidak menyentuh data.json aslimu) ---
folder = tempfile.mkdtemp()
path = os.path.join(folder, "data_demo.json")
service = PengaturBeban()
PenyimpananOtomatis(service, path).aktifkan()

# --- 1. tambah matkul dan tugas; estimasi dikosongkan -> AI yang mengisi ---
judul("1. Tambah tugas dengan estimasi kosong")
pbo = service.tambah_matkul("IF201", "Pemrograman Berbasis Objek", 3)
t1 = TugasKuliah("T1", "Laporan proyek OOP", HARI_INI + timedelta(days=3),
                 None, pbo, 30, "Maks 5 halaman, format PDF")
service.tambah_tugas(t1, asisten=asisten)
print(f"{t1.judul}: {t1.estimasi_jam} jam (sumber: {t1.estimasi_sumber})")
print("Alasan:", t1.alasan_estimasi)

t2 = TugasPribadi("T2", "Belajar probabilitas", HARI_INI + timedelta(days=6), 5)
service.tambah_tugas(t2)

# --- 2. stopwatch (sesi tiruan supaya tidak perlu menunggu) ---
judul("2. Stopwatch")
sw = Stopwatch(service)
sw.mulai("T1")
print("Status:", sw.status)
sw.berhenti()
for hari_lalu, jam, kode in ((1, 2.0, "T1"), (2, 1.5, None), (3, 3.0, "T2")):
    waktu = datetime.combine(HARI_INI - timedelta(days=hari_lalu), datetime.min.time())
    service.tambah_sesi(SesiBelajar(kode, waktu.replace(hour=9), jam * 3600))
print("jam_aktual T1:", round(service.cari_tugas("T1").jam_aktual, 2), "jam")
print("Estimasi vs nyata T1:", service.bandingkan_estimasi("T1"))

# --- 3. saran pengerjaan dari AI ---
judul("3. Saran pengerjaan")
saran = service.saran_ai(asisten, HARI_INI)
print("Sumber:", saran.sumber, "|", saran.peringatan)
for u in saran.urutan:
    print(f"  Urutan {u.kode}: {u.alasan}")
for c in saran.cicilan[:6]:
    print(f"  Cicil {c.kode} {c.tanggal:%d-%m} {c.jam} jam: {c.catatan}")

# --- 4. tanya jawab dengan riwayat ---
judul("4. Tanya jawab")
print(service.tanya_ai(asisten, "Bagian mana yang sebaiknya kukerjakan dulu?", "T1"))
print("Pesan tersimpan:", len(service.riwayat_chat("T1")))

# --- 5. pantauan ---
judul("5. Pantauan minggu ini")
r = service.pantauan(HARI_INI, "minggu")
print(grafik_teks(r))
print(f"Total {r.total_jam} jam, {r.hari_aktif} hari aktif, "
      f"perubahan vs minggu lalu: {r.perubahan_persen}")

# --- 6. simpan otomatis: muat ulang dari file ---
judul("6. Muat ulang dari file")
baru = PengaturBeban()
PenyimpananOtomatis(baru, path).muat()
print("Tugas:", len(baru.daftar_tugas), "| Sesi:", len(baru.daftar_sesi),
      "| Pesan chat:", len(baru.daftar_chat))
print("File:", path)
