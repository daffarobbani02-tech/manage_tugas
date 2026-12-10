import time
from datetime import datetime

from models import SesiBelajar


class Stopwatch:
    """Mengukur lama user mengerjakan tugas atau belajar.

    Alur status: berhenti -> mulai() -> berjalan <-> jeda() / lanjut()
    -> berhenti() mencatat satu SesiBelajar ke PengaturBeban.
    """

    def __init__(self, service, jam=time.monotonic, sekarang=datetime.now):
        self._service = service
        self._jam = jam              # bisa diganti jam palsu saat testing
        self._sekarang = sekarang
        self._status = "berhenti"    # "berhenti", "berjalan", atau "jeda"
        self._kode = None
        self._waktu_mulai = None
        self._terkumpul = 0.0        # detik dari bagian yang sudah selesai
        self._titik = 0.0            # penanda jam saat bagian terakhir dimulai

    @property
    def status(self):
        return self._status

    @property
    def kode_tugas(self):
        return self._kode

    def detik_berjalan(self):
        """Total detik kerja sejauh ini, untuk ditampilkan GUI tiap detik."""
        if self._status == "berjalan":
            return self._terkumpul + (self._jam() - self._titik)
        return self._terkumpul

    def mulai(self, kode_tugas=None):
        if self._status != "berhenti":
            raise ValueError("Stopwatch masih aktif, hentikan dulu.")
        if kode_tugas is not None:
            tugas = self._service.cari_tugas(kode_tugas)  # ValueError jika tidak ada
            if tugas.selesai:
                raise ValueError("Tugas sudah selesai, tidak bisa diukur lagi.")
        self._kode = kode_tugas
        self._waktu_mulai = self._sekarang()
        self._terkumpul = 0.0
        self._titik = self._jam()
        self._status = "berjalan"

    def jeda(self):
        if self._status != "berjalan":
            raise ValueError("Stopwatch tidak sedang berjalan.")
        self._terkumpul = self.detik_berjalan()
        self._status = "jeda"

    def lanjut(self):
        if self._status != "jeda":
            raise ValueError("Stopwatch tidak sedang dijeda.")
        self._titik = self._jam()
        self._status = "berjalan"

    def berhenti(self):
        """Hentikan dan catat sesinya. Mengembalikan objek SesiBelajar."""
        if self._status == "berhenti":
            raise ValueError("Stopwatch belum dimulai.")
        sesi = SesiBelajar(self._kode, self._waktu_mulai, self.detik_berjalan())
        self._service.tambah_sesi(sesi)
        self._status = "berhenti"
        self._kode = None
        self._terkumpul = 0.0
        return sesi