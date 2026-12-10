from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class SesiBelajar:
    """Satu sesi kerja yang diukur stopwatch."""
    kode_tugas: Optional[str]   # None = belajar umum (tanpa tugas tertentu)
    mulai: datetime             # kapan sesi dimulai
    durasi_detik: float         # lama kerja bersih (waktu jeda tidak dihitung)

    @property
    def tanggal(self):
        return self.mulai.date()

    @property
    def durasi_jam(self):
        return self.durasi_detik / 3600