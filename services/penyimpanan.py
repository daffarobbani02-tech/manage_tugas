import csv
import json
import os
from datetime import datetime

from models import TugasKuliah, TugasKelompok, TugasPribadi, SesiBelajar, PesanChat
from utils.validasi import parse_tanggal
from .pengatur_beban import PengaturBeban

FIELD_MATKUL = ["kode", "nama", "sks"]
FIELD_TUGAS = ["jenis", "kode", "judul", "deadline", "estimasi_jam", "selesai",
               "matkul_kode", "bobot", "jumlah_anggota",
               "detail", "estimasi_sumber", "jam_aktual", "alasan_estimasi"]
SUMBER_VALID = ("user", "ai", "cadangan")


# ---------- objek <-> dict ----------
def matkul_ke_dict(matkul):
    return {"kode": matkul.kode, "nama": matkul.nama, "sks": matkul.sks}


def tugas_ke_dict(tugas):
    d = {
        "jenis": type(tugas).__name__,
        "kode": tugas.kode,
        "judul": tugas.judul,
        "deadline": tugas.deadline.strftime("%d-%m-%Y"),
        "estimasi_jam": tugas.estimasi_jam,
        "selesai": tugas.selesai,
        "detail": tugas.detail,
        "estimasi_sumber": tugas.estimasi_sumber,
        "jam_aktual": round(tugas.jam_aktual, 4),
        "alasan_estimasi": tugas.alasan_estimasi,
    }
    if isinstance(tugas, TugasKuliah):
        d["matkul_kode"] = tugas.matkul.kode
        d["bobot"] = tugas.bobot
    elif isinstance(tugas, TugasKelompok):
        d["jumlah_anggota"] = tugas.jumlah_anggota
        if tugas.matkul is not None:
            d["matkul_kode"] = tugas.matkul.kode
    return d


def dict_ke_tugas(d, service):
    deadline = parse_tanggal(d["deadline"])
    estimasi = int(d["estimasi_jam"])
    detail = d.get("detail") or ""

    if d["jenis"] == "TugasKuliah":
        matkul = service.daftar_matkul.get(d["matkul_kode"])
        if matkul is None:
            raise ValueError(f"Mata kuliah {d['matkul_kode']} tidak ditemukan.")
        tugas = TugasKuliah(d["kode"], d["judul"], deadline, estimasi,
                            matkul, int(d["bobot"]), detail)
    elif d["jenis"] == "TugasKelompok":
        matkul = None
        if d.get("matkul_kode"):                  # opsional
            matkul = service.daftar_matkul.get(d["matkul_kode"])
            if matkul is None:
                raise ValueError(f"Mata kuliah {d['matkul_kode']} tidak ditemukan.")
        tugas = TugasKelompok(d["kode"], d["judul"], deadline, estimasi,
                              int(d["jumlah_anggota"]), detail, matkul)
    elif d["jenis"] == "TugasPribadi":
        tugas = TugasPribadi(d["kode"], d["judul"], deadline, estimasi, detail)
    else:
        raise ValueError(f"Jenis tugas '{d['jenis']}' tidak dikenal.")

    # kolom baru: file lama (tanpa kolom ini) tetap bisa dimuat
    sumber = d.get("estimasi_sumber") or "user"
    tugas.estimasi_sumber = sumber if sumber in SUMBER_VALID else "user"
    tugas.jam_aktual = float(d.get("jam_aktual") or 0)
    tugas.alasan_estimasi = d.get("alasan_estimasi") or ""
    tugas.selesai = str(d["selesai"]) == "True"
    return tugas


def sesi_ke_dict(sesi):
    return {"kode_tugas": sesi.kode_tugas,
            "mulai": sesi.mulai.isoformat(),
            "durasi_detik": round(sesi.durasi_detik, 1)}


def dict_ke_sesi(d, service):
    kode = d.get("kode_tugas") or None
    if kode is not None and kode not in service.daftar_tugas:
        raise ValueError(f"Sesi merujuk tugas {kode} yang tidak ada.")
    return SesiBelajar(kode, datetime.fromisoformat(d["mulai"]),
                       float(d["durasi_detik"]))

def pesan_ke_dict(p):
    return {"kunci": p.kunci, "peran": p.peran, "isi": p.isi,
            "waktu": p.waktu.isoformat()}


def dict_ke_pesan(d, service):
    if d["kunci"] != "umum" and d["kunci"] not in service.daftar_tugas:
        raise ValueError(f"Pesan merujuk tugas {d['kunci']} yang tidak ada.")
    if d["peran"] not in ("user", "ai"):
        raise ValueError("Peran pesan tidak valid.")
    return PesanChat(d["kunci"], d["peran"], d["isi"],
                     datetime.fromisoformat(d["waktu"]))

def isi_service(service, daftar_matkul, daftar_tugas, daftar_sesi=(), daftar_chat=()):
    """Isi dulu ke PengaturBeban sementara. Data lama baru diganti kalau
    semua data valid, jadi file rusak tidak menghapus data di memori."""
    baru = PengaturBeban()
    try:
        for m in daftar_matkul:
            baru.tambah_matkul(m["kode"], m["nama"], int(m["sks"]))
        for d in daftar_tugas:
            baru.tambah_tugas(dict_ke_tugas(d, baru))
        for s in daftar_sesi:
            baru.daftar_sesi.append(dict_ke_sesi(s, baru))
        for c in daftar_chat:
            baru.daftar_chat.append(dict_ke_pesan(c, baru))
    except KeyError as e:
        raise ValueError(f"Data tidak lengkap, kolom {e} tidak ada.")

    service.daftar_matkul.clear()
    service.daftar_matkul.update(baru.daftar_matkul)
    service.daftar_tugas.clear()
    service.daftar_tugas.update(baru.daftar_tugas)
    service.daftar_sesi[:] = baru.daftar_sesi
    service.daftar_chat[:] = baru.daftar_chat
    service.beritahu_ubah()


# ---------- JSON ----------
def data_service(service):
    return {
        "matkul": [matkul_ke_dict(m) for m in service.daftar_matkul.values()],
        "tugas": [tugas_ke_dict(t) for t in service.daftar_tugas.values()],
        "sesi": [sesi_ke_dict(s) for s in service.daftar_sesi],
        "chat": [pesan_ke_dict(p) for p in service.daftar_chat],
    }


def tulis_json(path, data):
    """Tulis ke file sementara dulu, baru diganti: file tidak setengah jadi
    kalau aplikasi mati di tengah menulis."""
    sementara = path + ".tmp"
    with open(sementara, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(sementara, path)


def simpan_json(service, nama):
    tulis_json(nama + ".json", data_service(service))


def muat_json(service, nama):
    try:
        with open(nama + ".json", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"File {nama}.json tidak ditemukan.")
    except json.JSONDecodeError:
        raise ValueError(f"Isi {nama}.json bukan JSON yang valid.")
    try:
        isi_service(service, data["matkul"], data["tugas"], data.get("sesi", []),data.get("chat", []))
    except KeyError as e:
        raise ValueError(f"Data tidak lengkap, kolom {e} tidak ada.")


# ---------- simpan dan muat otomatis ----------
class PenyimpananOtomatis:
    """Simpan ke data.json setiap data berubah, muat saat aplikasi dibuka."""

    def __init__(self, service, path="data.json"):
        self.service = service
        self.path = path
        self.error_terakhir = None

    def aktifkan(self):
        """Mulai simpan otomatis. Panggil SETELAH muat()."""
        self.service.on_ubah = self.simpan

    def simpan(self):
        """True jika berhasil. Kalau gagal, alasannya ada di error_terakhir."""
        try:
            tulis_json(self.path, data_service(self.service))
            self.error_terakhir = None
            return True
        except OSError as e:
            self.error_terakhir = str(e)
            return False

    def muat(self):
        """True jika file ada dan berhasil dimuat, False jika file belum ada.
        File rusak diganti namanya jadi .rusak lalu ValueError dilempar."""
        if not os.path.exists(self.path):
            return False
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            isi_service(self.service, data["matkul"], data["tugas"],
                        data.get("sesi", [],), data.get("chat", []))
        except (json.JSONDecodeError, KeyError, ValueError):
            os.replace(self.path, self.path + ".rusak")
            raise ValueError(
                f"{self.path} rusak, disalin ke {self.path}.rusak. "
                "Aplikasi mulai dari data kosong.")
        return True


# ---------- CSV ----------
def simpan_csv(service, nama):
    with open(nama + "_matkul.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELD_MATKUL)
        w.writeheader()
        for m in service.daftar_matkul.values():
            w.writerow(matkul_ke_dict(m))

    with open(nama + "_tugas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELD_TUGAS, restval="")
        w.writeheader()
        for t in service.daftar_tugas.values():
            w.writerow(tugas_ke_dict(t))


def muat_csv(service, nama):
    try:
        with open(nama + "_matkul.csv", newline="", encoding="utf-8") as f:
            daftar_matkul = list(csv.DictReader(f))
        with open(nama + "_tugas.csv", newline="", encoding="utf-8") as f:
            daftar_tugas = list(csv.DictReader(f))
    except FileNotFoundError:
        raise ValueError(f"File CSV '{nama}' tidak lengkap/tidak ditemukan.")
    isi_service(service, daftar_matkul, daftar_tugas)


# ---------- TXT (pemisah |) ----------
def bersih_txt(nilai):
    """Karakter | dan baris baru merusak format TXT, jadi diganti."""
    return str(nilai).replace("|", "/").replace("\r", " ").replace("\n", " ")


def simpan_txt(service, nama):
    with open(nama + "_matkul.txt", "w", encoding="utf-8") as f:
        for m in service.daftar_matkul.values():
            d = matkul_ke_dict(m)
            f.write("|".join(bersih_txt(d[k]) for k in FIELD_MATKUL) + "\n")

    with open(nama + "_tugas.txt", "w", encoding="utf-8") as f:
        for t in service.daftar_tugas.values():
            d = tugas_ke_dict(t)
            f.write("|".join(bersih_txt(d.get(k, "")) for k in FIELD_TUGAS) + "\n")


def baca_baris_txt(path, field):
    hasil = []
    with open(path, encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris:
                continue
            bagian = baris.split("|")
            if len(bagian) > len(field):
                raise ValueError(f"Format baris salah di {path}: {baris}")
            hasil.append(dict(zip(field, bagian)))
    return hasil


def muat_txt(service, nama):
    try:
        daftar_matkul = baca_baris_txt(nama + "_matkul.txt", FIELD_MATKUL)
        daftar_tugas = baca_baris_txt(nama + "_tugas.txt", FIELD_TUGAS)
    except FileNotFoundError:
        raise ValueError(f"File TXT '{nama}' tidak lengkap/tidak ditemukan.")
    isi_service(service, daftar_matkul, daftar_tugas)