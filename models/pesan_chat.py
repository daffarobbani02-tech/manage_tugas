from dataclasses import dataclass
from datetime import datetime


@dataclass
class PesanChat:
    """Satu pesan dalam tanya jawab dengan AI."""
    kunci: str        # kode tugas yang dibahas, atau "umum"
    peran: str        # "user" atau "ai"
    isi: str
    waktu: datetime