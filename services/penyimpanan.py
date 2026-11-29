import csv
import json

from models import TugasKuliah, TugasKelompok, TugasPribadi
from utils.validasi import parse_tanggal

FIELD_MATKUL = ["kode", "nama", "sks"]
FIELD_TUGAS = ["jenis", "kode", "judul", "deadline", "estimasi_jam",
               "selesai", "matkul_kode", "bobot", "jumlah_anggota"]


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
    }
    if isinstance(tugas, TugasKuliah):
        d["matkul_kode"] = tugas.matkul.kode
        d["bobot"] = tugas.bobot
    elif isinstance(tugas, TugasKelompok):
        d["jumlah_anggota"] = tugas.jumlah_anggota
    return d


def dict_ke_tugas(d, service):
    deadline = parse_tanggal(d["deadline"])
    estimasi = int(d["estimasi_jam"])

    if d["jenis"] == "TugasKuliah":
        matkul = service.daftar_matkul.get(d["matkul_kode"])
        if matkul is None:
            raise ValueError(f"Mata kuliah {d['matkul_kode']} tidak ditemukan.")
        tugas = TugasKuliah(d["kode"], d["judul"], deadline, estimasi,
                            matkul, int(d["bobot"]))
    elif d["jenis"] == "TugasKelompok":
        tugas = TugasKelompok(d["kode"], d["judul"], deadline, estimasi,
                              int(d["jumlah_anggota"]))
    elif d["jenis"] == "TugasPribadi":
        tugas = TugasPribadi(d["kode"], d["judul"], deadline, estimasi)
    else:
        raise ValueError(f"Jenis tugas '{d['jenis']}' tidak dikenal.")

    tugas.selesai = str(d["selesai"]) == "True"
    return tugas


def isi_service(service, daftar_matkul, daftar_tugas):
    service.daftar_matkul.clear()
    service.daftar_tugas.clear()
    try:
        for m in daftar_matkul:
            service.tambah_matkul(m["kode"], m["nama"], int(m["sks"]))
        for d in daftar_tugas:
            service.tambah_tugas(dict_ke_tugas(d, service))
    except KeyError as e:
        raise ValueError(f"Data tidak lengkap, kolom {e} tidak ada.")

def simpan_json(service, nama):
    data = {
        "matkul": [matkul_ke_dict(m) for m in service.daftar_matkul.values()],
        "tugas": [tugas_ke_dict(t) for t in service.daftar_tugas.values()],
    }
    with open(nama + ".json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def muat_json(service, nama):
    try:
        with open(nama + ".json", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"File {nama}.json tidak ditemukan.")
    except json.JSONDecodeError:
        raise ValueError(f"Isi {nama}.json bukan JSON yang valid.")
    isi_service(service, data["matkul"], data["tugas"])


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


def simpan_txt(service, nama):
    with open(nama + "_matkul.txt", "w", encoding="utf-8") as f:
        for m in service.daftar_matkul.values():
            d = matkul_ke_dict(m)
            f.write("|".join(str(d[k]) for k in FIELD_MATKUL) + "\n")

    with open(nama + "_tugas.txt", "w", encoding="utf-8") as f:
        for t in service.daftar_tugas.values():
            d = tugas_ke_dict(t)
            f.write("|".join(str(d.get(k, "")) for k in FIELD_TUGAS) + "\n")


def baca_baris_txt(path, field):
    hasil = []
    with open(path, encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris:
                continue
            bagian = baris.split("|")
            if len(bagian) != len(field):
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
