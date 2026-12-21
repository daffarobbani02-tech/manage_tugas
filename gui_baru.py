import calendar
import os
import threading
from datetime import date, timedelta
from tkinter import messagebox

import customtkinter as ctk
from dotenv import load_dotenv

from models import TugasKuliah, TugasKelompok, TugasPribadi
from services import (
    AsistenAI,
    GeminiAI,
    LayananAIOffline,
    PengaturBeban,
    Stopwatch,
    grafik_teks,
)
from services.layanan_ai import LayananAIError
from services.penyimpanan import PenyimpananOtomatis
from utils.validasi import parse_tanggal

load_dotenv()

# ================= PALET WARNA =================
BG_UTAMA = "#FAF9F5"        # Krem lembut
BG_SIDEBAR = "#F5F4EE"      # Krem sedikit lebih pekat
KARTU_PUTIH = "#FFFFFF"
BIRU_UTAMA = "#18A0FB"      # Chip aktif & tombol +
BIRU_HOVER = "#0D8CE0"
BIRU_LOGO = "#5B9BF8"
ORANYE_BANNER = "#FF9F1C"   # Kartu stopwatch
ORANYE_HOVER = "#E88B0C"
CHIP_MATI = "#EFEFEF"
CHIP_HOVER = "#E4E4E4"
TEKS_GELAP = "#1F2937"
TEKS_REDUP = "#6B7280"
TEKS_UTAMA = TEKS_GELAP
GARIS = "#E8E6DF"

WARNA_KARTU = {
    "TugasKuliah": "#FEF6D8",    # Kuning pastel
    "TugasKelompok": "#E8F4FD",  # Biru pastel
    "TugasPribadi": "#E9F8EF",   # Mint pastel
}


def format_durasi(detik: float) -> str:
    detik = max(0, int(detik))
    jam, sisa = divmod(detik, 3600)
    menit, dtk = divmod(sisa, 60)
    return f"{jam:02d}:{menit:02d}:{dtk:02d}"


def buat_asisten() -> AsistenAI:
    kunci = os.getenv("GEMINI_API_KEY", "").strip()
    if kunci and not kunci.startswith("masukkan_api_key"):
        try:
            return AsistenAI(GeminiAI(kunci))
        except Exception:
            pass
    return AsistenAI(LayananAIOffline())


class AplikasiTugasKu(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("light")

        self.title("TugasKu — Pengatur Tugas Kuliah")
        self.geometry("1120x700")
        self.minsize(920, 600)
        self.configure(fg_color=BG_UTAMA)

        # ---- Inisialisasi Back End ----
        self.service = PengaturBeban()
        self.asisten = buat_asisten()
        self.penyimpanan = PenyimpananOtomatis(self.service, "data.json")
        self._muat_data_awal()
        self.penyimpanan.aktifkan()

        self.stopwatch = Stopwatch(self.service)
        self._sidebar_terbuka = True
        self._halaman_aktif = "tugas"
        self._filter_jenis = "Semua"
        self._tampil_selesai = False
        hari_ini = date.today()
        self._kal_tahun = hari_ini.year
        self._kal_bulan = hari_ini.month

        # ---- Bangun Layout Utama ----
        self._bangun_kerangka()
        self._bangun_halaman_tugas()
        self._bangun_halaman_tambah()
        self._bangun_halaman_analisis()
        self._bangun_halaman_chat()
        self._bangun_halaman_pantauan()

        self._pindah_halaman("tugas")
        self._tick_stopwatch()
        self.protocol("WM_DELETE_WINDOW", self._saat_tutup)

    def _muat_data_awal(self):
        try:
            ada_file = self.penyimpanan.muat()
        except ValueError as e:
            messagebox.showwarning("File Data Rusak", str(e))
            ada_file = False

        if not ada_file and not self.service.daftar_matkul:
            m1 = self.service.tambah_matkul("IF201", "Pemrograman Berorientasi Objek", 3)
            m2 = self.service.tambah_matkul("AI204", "Analisis Data Multivariat", 3)
            hari = date.today()
            self.service.tambah_tugas(
                TugasKuliah(
                    "T1", "Bikin Proposal Proyek", hari + timedelta(days=2),
                    4, m1, 30, "Lengkapi diagram UML dan rencana implementasi"
                )
            )
            self.service.tambah_tugas(
                TugasKuliah(
                    "T2", "Analisis Dataset ADM", hari + timedelta(days=5),
                    3, m2, 20, "Uji normalitas dan regresi berganda"
                )
            )
            self.service.tambah_tugas(
                TugasKelompok(
                    "T3", "Presentasi Algoritma", hari + timedelta(days=4),
                    3, 4, "Bagi slide per modul bersama kelompok"
                )
            )
            self.service.tambah_tugas(
                TugasPribadi(
                    "T4", "Review Materi Kuis", hari + timedelta(days=6),
                    2, "Rangkum catatan minggu 9-12"
                )
            )

    def _saat_tutup(self):
        if self.stopwatch.status != "berhenti":
            self.stopwatch.berhenti()
        self.destroy()

    # ================= KERANGKA SIDEBAR & KONTEN =================
    def _bangun_kerangka(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---- Sidebar ----
        self.sidebar = ctk.CTkFrame(
            self, width=255, corner_radius=0, fg_color=BG_SIDEBAR
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        header_sb = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header_sb.pack(fill="x", padx=16, pady=(20, 12))

        ctk.CTkLabel(
            header_sb, text="TugasKu",
            font=ctk.CTkFont("Segoe UI", 24, "bold"),
            text_color=BIRU_LOGO
        ).pack(side="left")

        status_online = self.asisten.online
        self.lencana_ai = ctk.CTkLabel(
            header_sb,
            text="● AI Online" if status_online else "● Offline",
            font=ctk.CTkFont("Segoe UI", 11, "bold"),
            fg_color="#FEF3C7" if status_online else "#E5E7EB",
            text_color="#B45309" if status_online else TEKS_REDUP,
            corner_radius=12, padx=10, pady=3
        )
        self.lencana_ai.pack(side="right", pady=4)

        # Kartu Stopwatch Hangat
        kartu_sw = ctk.CTkFrame(
            self.sidebar, fg_color=ORANYE_BANNER, corner_radius=16
        )
        kartu_sw.pack(fill="x", padx=14, pady=(0, 12))

        ctk.CTkLabel(
            kartu_sw, text="⏱ Fokus Stopwatch",
            font=ctk.CTkFont("Segoe UI", 12, "bold"), text_color="#FFFFFF"
        ).pack(anchor="w", padx=14, pady=(10, 0))

        self.lbl_sw_waktu = ctk.CTkLabel(
            kartu_sw, text="00:00:00",
            font=ctk.CTkFont("Consolas", 24, "bold"), text_color="#FFFFFF"
        )
        self.lbl_sw_waktu.pack(anchor="w", padx=14, pady=(2, 0))

        self.lbl_sw_tugas = ctk.CTkLabel(
            kartu_sw, text="Belajar Umum",
            font=ctk.CTkFont("Segoe UI", 11), text_color="#FFF7ED"
        )
        self.lbl_sw_tugas.pack(anchor="w", padx=14, pady=(0, 8))

        baris_sw = ctk.CTkFrame(kartu_sw, fg_color="transparent")
        baris_sw.pack(fill="x", padx=12, pady=(0, 12))

        self.btn_sw_mulai = ctk.CTkButton(
            baris_sw, text="Mulai", height=28, corner_radius=14,
            fg_color="#FFFFFF", hover_color="#FFF3E0",
            text_color=ORANYE_HOVER, font=ctk.CTkFont("Segoe UI", 12, "bold"),
            command=self._toggle_stopwatch
        )
        self.btn_sw_mulai.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self.btn_sw_stop = ctk.CTkButton(
            baris_sw, text="Simpan", height=28, width=68, corner_radius=14,
            fg_color="#CC7700", hover_color="#B36800",
            text_color="#FFFFFF", font=ctk.CTkFont("Segoe UI", 12, "bold"),
            command=self._stop_stopwatch, state="disabled"
        )
        self.btn_sw_stop.pack(side="right")

        # Kelompok Menu 1
        self.tombol_menu = {}
        grup1 = ctk.CTkFrame(self.sidebar, fg_color=KARTU_PUTIH, corner_radius=14)
        grup1.pack(fill="x", padx=14, pady=(0, 10))
        self._tambah_item_menu(grup1, "tugas", "📋  Semua Tugas")
        self._tambah_item_menu(grup1, "tambah", "➕  Tambah Tugas")
        self._tambah_item_menu(grup1, "analisis", "⚡  Analisis & Cicilan")

        # Kelompok Menu 2
        grup2 = ctk.CTkFrame(self.sidebar, fg_color=KARTU_PUTIH, corner_radius=14)
        grup2.pack(fill="x", padx=14, pady=(0, 10))
        self._tambah_item_menu(grup2, "chat", "💬  Asisten AI")
        self._tambah_item_menu(grup2, "pantauan", "📊  Pantauan Belajar")

        ctk.CTkLabel(
            self.sidebar, text="✓ Simpan otomatis ke data.json",
            font=ctk.CTkFont("Segoe UI", 11), text_color=TEKS_REDUP
        ).pack(side="bottom", pady=14)

        # ---- Area Utama ----
        self.area_kanan = ctk.CTkFrame(self, fg_color=BG_UTAMA, corner_radius=0)
        self.area_kanan.grid(row=0, column=1, sticky="nsew")
        self.area_kanan.grid_rowconfigure(1, weight=1)
        self.area_kanan.grid_columnconfigure(0, weight=1)

        topbar = ctk.CTkFrame(self.area_kanan, fg_color=BG_UTAMA, height=58)
        topbar.grid(row=0, column=0, sticky="ew", padx=20, pady=(12, 4))

        ctk.CTkButton(
            topbar, text="☰", width=38, height=38, corner_radius=10,
            fg_color="transparent", hover_color=CHIP_MATI,
            text_color=TEKS_GELAP, font=ctk.CTkFont("Segoe UI", 18),
            command=self._toggle_sidebar
        ).pack(side="left", padx=(0, 10))

        self.lbl_judul_hal = ctk.CTkLabel(
            topbar, text="Semua Tugas",
            font=ctk.CTkFont("Segoe UI", 20, "bold"), text_color=TEKS_GELAP
        )
        self.lbl_judul_hal.pack(side="left")

        ctk.CTkLabel(
            topbar, text=f"📅  {date.today().strftime('%d %b %Y')}",
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=KARTU_PUTIH, text_color=TEKS_GELAP,
            corner_radius=12, padx=12, pady=6
        ).pack(side="right")

        self.wadah = ctk.CTkFrame(self.area_kanan, fg_color=BG_UTAMA)
        self.wadah.grid(row=1, column=0, sticky="nsew", padx=20, pady=(4, 16))
        self.wadah.grid_rowconfigure(0, weight=1)
        self.wadah.grid_columnconfigure(0, weight=1)
        self.halaman = {}

        self.fab_tambah = ctk.CTkButton(
            self.area_kanan, text="+", width=56, height=56, corner_radius=28,
            fg_color=BIRU_UTAMA, hover_color=BIRU_HOVER,
            text_color="#FFFFFF", font=ctk.CTkFont("Segoe UI", 28, "bold"),
            command=lambda: self._pindah_halaman("tambah")
        )

    def _tambah_item_menu(self, parent, kunci: str, label: str):
        btn = ctk.CTkButton(
            parent, text=label, anchor="w", height=40, corner_radius=10,
            fg_color="transparent", hover_color="#F3F4F6",
            text_color=TEKS_GELAP, font=ctk.CTkFont("Segoe UI", 13),
            command=lambda k=kunci: self._pindah_halaman(k)
        )
        btn.pack(fill="x", padx=8, pady=4)
        self.tombol_menu[kunci] = btn

    def _toggle_sidebar(self):
        if self._sidebar_terbuka:
            self.sidebar.grid_remove()
        else:
            self.sidebar.grid()
        self._sidebar_terbuka = not self._sidebar_terbuka

    def _buat_halaman_scroll(self, kunci: str):
        bungkus = ctk.CTkFrame(self.wadah, fg_color=BG_UTAMA)
        bungkus.grid(row=0, column=0, sticky="nsew")
        self.halaman[kunci] = bungkus

        scroll = ctk.CTkScrollableFrame(bungkus, fg_color=BG_UTAMA)
        scroll.pack(fill="both", expand=True)
        return scroll

    def _pindah_halaman(self, kunci: str):
        self._halaman_aktif = kunci
        judul_map = {
            "tugas": "Semua Tugas",
            "tambah": "Tambah Tugas Baru",
            "analisis": "Analisis & Saran Cicilan AI",
            "chat": "Asisten AI",
            "pantauan": "Pantauan Jam Belajar",
        }
        self.lbl_judul_hal.configure(text=judul_map[kunci])

        for k, btn in self.tombol_menu.items():
            aktif = k == kunci
            btn.configure(
                fg_color="#EBF5FF" if aktif else "transparent",
                text_color=BIRU_UTAMA if aktif else TEKS_GELAP,
                font=ctk.CTkFont("Segoe UI", 13, "bold" if aktif else "normal"),
            )

        for k, hal in self.halaman.items():
            if k == kunci:
                hal.grid(row=0, column=0, sticky="nsew")
                hal.tkraise()
            else:
                hal.grid_remove()

        if kunci == "tugas":
            self.fab_tambah.place(relx=1.0, rely=1.0, x=-28, y=-28, anchor="se")
            self.fab_tambah.lift()
            self._muat_kartu_tugas()
        else:
            self.fab_tambah.place_forget()

        if kunci == "tambah":
            self._segarkan_dropdown_matkul()
        elif kunci == "analisis":
            self._segarkan_minggu_kritis()
        elif kunci == "chat":
            self._segarkan_konteks_chat()
        elif kunci == "pantauan":
            self._segarkan_pantauan()

    # ================= STOPWATCH SIDEBAR =================
    def _mulai_stopwatch_tugas(self, kode: str):
        if self.stopwatch.status != "berhenti":
            self.stopwatch.berhenti()
        try:
            self.stopwatch.mulai(kode)
            t = self.service.cari_tugas(kode)
            self.lbl_sw_tugas.configure(text=f"Fokus: {t.judul[:22]}")
            self.btn_sw_mulai.configure(text="Jeda")
            self.btn_sw_stop.configure(state="normal")
        except ValueError as e:
            messagebox.showwarning("Stopwatch", str(e))

    def _toggle_stopwatch(self):
        st = self.stopwatch.status
        if st == "berhenti":
            self.stopwatch.mulai(None)
            self.lbl_sw_tugas.configure(text="Belajar Umum")
            self.btn_sw_mulai.configure(text="Jeda")
            self.btn_sw_stop.configure(state="normal")
        elif st == "berjalan":
            self.stopwatch.jeda()
            self.btn_sw_mulai.configure(text="Lanjut")
        elif st == "jeda":
            self.stopwatch.lanjut()
            self.btn_sw_mulai.configure(text="Jeda")

    def _stop_stopwatch(self):
        if self.stopwatch.status != "berhenti":
            self.stopwatch.berhenti()
        self.lbl_sw_waktu.configure(text="00:00:00")
        self.lbl_sw_tugas.configure(text="Belajar Umum")
        self.btn_sw_mulai.configure(text="Mulai")
        self.btn_sw_stop.configure(state="disabled")
        if self._halaman_aktif == "tugas":
            self._muat_kartu_tugas()
        elif self._halaman_aktif == "pantauan":
            self._segarkan_pantauan()

    def _tick_stopwatch(self):
        if self.stopwatch.status != "berhenti":
            self.lbl_sw_waktu.configure(
                text=format_durasi(self.stopwatch.detik_berjalan())
            )
        self.after(500, self._tick_stopwatch)

    # ================= HALAMAN 1: SEMUA TUGAS =================
    def _bangun_halaman_tugas(self):
        frame = ctk.CTkFrame(self.wadah, fg_color=BG_UTAMA)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        self.halaman["tugas"] = frame

        baris_filter = ctk.CTkFrame(frame, fg_color="transparent")
        baris_filter.grid(row=0, column=0, sticky="ew", pady=(0, 14))

        self.chip_btn = {}
        for nama in ("Semua", "Kuliah", "Kelompok", "Pribadi"):
            b = ctk.CTkButton(
                baris_filter, text=nama, height=34, width=92, corner_radius=17,
                font=ctk.CTkFont("Segoe UI", 13, "bold"),
                command=lambda n=nama: self._pilih_filter(n)
            )
            b.pack(side="left", padx=(0, 8))
            self.chip_btn[nama] = b

        self.ent_cari = ctk.CTkEntry(
            baris_filter, placeholder_text="🔍 Cari tugas...", width=210, height=34,
            corner_radius=17, fg_color=KARTU_PUTIH, border_color=GARIS
        )
        self.ent_cari.pack(side="right")
        self.ent_cari.bind("<KeyRelease>", lambda _: self._muat_kartu_tugas())

        self.chk_selesai = ctk.CTkCheckBox(
            baris_filter, text="Tampilkan selesai", width=20,
            font=ctk.CTkFont("Segoe UI", 12), text_color=TEKS_REDUP,
            fg_color=BIRU_UTAMA, command=self._toggle_selesai
        )
        self.chk_selesai.pack(side="right", padx=(0, 14))

        area_utama = ctk.CTkFrame(frame, fg_color="transparent")
        area_utama.grid(row=1, column=0, sticky="nsew", padx=(0, 12), pady=(0, 8))
        area_utama.grid_columnconfigure(0, weight=1)
        area_utama.grid_columnconfigure(1, weight=0, minsize=300)
        area_utama.grid_rowconfigure(0, weight=1)

                # Kiri: daftar baris tugas berurutan
        self.scroll_tugas = ctk.CTkScrollableFrame(
                    area_utama, fg_color=BG_UTAMA, corner_radius=0
                )
        self.scroll_tugas.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.scroll_tugas.grid_columnconfigure(0, weight=1)

                # Kanan: panel kalender (~300 px)
        self.panel_kalender = ctk.CTkFrame(
                    area_utama, fg_color=KARTU_PUTIH, corner_radius=16,
                    border_width=1, border_color=GARIS, width=300
                )
        self.panel_kalender.grid(row=0, column=1, sticky="ns")
        self.panel_kalender.grid_propagate(False)
        self._perbarui_gaya_chip()

    def _pilih_filter(self, nama: str):
        self._filter_jenis = nama
        self._perbarui_gaya_chip()
        self._muat_kartu_tugas()

    def _toggle_selesai(self):
        self._tampil_selesai = bool(self.chk_selesai.get())
        self._muat_kartu_tugas()

    def _perbarui_gaya_chip(self):
        for nama, btn in self.chip_btn.items():
            aktif = nama == self._filter_jenis
            btn.configure(
                fg_color=BIRU_UTAMA if aktif else CHIP_MATI,
                hover_color=BIRU_HOVER if aktif else CHIP_HOVER,
                text_color="#FFFFFF" if aktif else TEKS_REDUP,
            )

    def _ambil_daftar_terurut(self):
        hari = date.today()
        hasil = []
        for item in self.service.daftar_urut_prioritas(hari):
            t = item[0] if isinstance(item, tuple) else item
            skor = item[1] if isinstance(item, tuple) else t.hitung_prioritas(hari)
            hasil.append((t, skor))
        if self._tampil_selesai:
            for t in self.service.daftar_tugas.values():
                if t.selesai:
                    hasil.append((t, 0))
        return hasil

    def _muat_kartu_tugas(self):
        for w in self.scroll_tugas.winfo_children():
            w.destroy()

        kata = self.ent_cari.get().strip().lower()
        map_jenis = {
            "Kuliah": "TugasKuliah",
            "Kelompok": "TugasKelompok",
            "Pribadi": "TugasPribadi",
        }
        daftar = []
        for t, skor in self._ambil_daftar_terurut():
            if self._filter_jenis != "Semua":
                if type(t).__name__ != map_jenis[self._filter_jenis]:
                    continue
            if kata and kata not in t.judul.lower() and kata not in t.detail.lower():
                continue
            daftar.append((t, skor))

        self._gambar_kalender()

        if not daftar:
            ctk.CTkLabel(
                self.scroll_tugas,
                text="Belum ada tugas di kategori ini.\nKlik tombol + biru di kanan bawah untuk menambahkan.",
                font=ctk.CTkFont("Segoe UI", 14), text_color=TEKS_REDUP
            ).grid(row=0, column=0, pady=60)
            return

        hari = date.today()
        for idx, (t, skor) in enumerate(daftar):
            self._buat_kartu_tugas(t, skor, hari, idx, 0)
    def _gambar_kalender(self):
        for w in self.panel_kalender.winfo_children():
            w.destroy()

        # Header bulan & tahun + tombol navigasi
        header = ctk.CTkFrame(self.panel_kalender, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 10))

        nama_bulan = [
            "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
            "Juli", "Agustus", "September", "Oktober", "November", "Desember"
        ]

        ctk.CTkButton(
            header, text="‹", width=28, height=28, corner_radius=8,
            fg_color="transparent", text_color=TEKS_UTAMA, hover_color="#E5E7EB",
            font=ctk.CTkFont("Segoe UI", 16, "bold"),
            command=lambda: self._geser_bulan(-1)
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text=f"{nama_bulan[self._kal_bulan]} {self._kal_tahun}",
            font=ctk.CTkFont("Segoe UI", 14, "bold"),
            text_color=TEKS_UTAMA
        ).pack(side="left", expand=True)

        ctk.CTkButton(
            header, text="›", width=28, height=28, corner_radius=8,
            fg_color="transparent", text_color=TEKS_UTAMA, hover_color="#E5E7EB",
            font=ctk.CTkFont("Segoe UI", 16, "bold"),
            command=lambda: self._geser_bulan(1)
        ).pack(side="right")

        # Grid tanggal
        grid = ctk.CTkFrame(self.panel_kalender, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=(0, 12))

        for c in range(7):
            grid.grid_columnconfigure(c, weight=1, uniform="kal")

        hari_label = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
        for c, h in enumerate(hari_label):
            ctk.CTkLabel(
                grid, text=h, font=ctk.CTkFont("Segoe UI", 11, "bold"),
                text_color=TEKS_REDUP
            ).grid(row=0, column=c, pady=(0, 6))

        # Kumpulkan tanggal yang punya deadline tugas (belum selesai)
        deadline_set = set()
        for t in self.service.daftar_tugas.values():
            if not t.selesai and t.deadline.year == self._kal_tahun and t.deadline.month == self._kal_bulan:
                deadline_set.add(t.deadline.day)

        hari_ini = date.today()
        cal = calendar.monthcalendar(self._kal_tahun, self._kal_bulan)
        for r, minggu in enumerate(cal, start=1):
            for c, tgl in enumerate(minggu):
                if tgl == 0:
                    continue
                is_today = (
                    tgl == hari_ini.day
                    and self._kal_bulan == hari_ini.month
                    and self._kal_tahun == hari_ini.year
                )
                ada_tugas = tgl in deadline_set

                if is_today:
                    bg, fg = BIRU_UTAMA, "#FFFFFF"
                elif ada_tugas:
                    bg, fg = "#FEE2E2", "#B91C1C"
                else:
                    bg, fg = "transparent", TEKS_UTAMA

                ctk.CTkLabel(
                    grid, text=str(tgl), width=32, height=32, corner_radius=16,
                    fg_color=bg, text_color=fg,
                    font=ctk.CTkFont("Segoe UI", 12, "bold" if (is_today or ada_tugas) else "normal")
                ).grid(row=r, column=c, pady=2)

    def _geser_bulan(self, delta: int):
        self._kal_bulan += delta
        if self._kal_bulan > 12:
            self._kal_bulan = 1
            self._kal_tahun += 1
        elif self._kal_bulan < 1:
            self._kal_bulan = 12
            self._kal_tahun -= 1
        self._gambar_kalender()

    def _buat_kartu_tugas(self, t, skor, hari, row, col):
        warna = "#F3F4F6" if t.selesai else WARNA_KARTU.get(type(t).__name__, "#FEF6D8")
        kartu = ctk.CTkFrame(
            self.scroll_tugas, fg_color=warna, corner_radius=16,
            border_width=1, border_color="#ECE9DD"
        )
        kartu.grid(row=row, column=col, sticky="nsew", padx=8, pady=8)

        baris_atas = ctk.CTkFrame(kartu, fg_color="transparent")
        baris_atas.pack(fill="x", padx=14, pady=(12, 4))

        sub = t.matkul.kode if isinstance(t, TugasKuliah) else type(t).__name__.replace("Tugas", "")
        ctk.CTkLabel(
            baris_atas, text=f"{t.kode} · {sub}",
            font=ctk.CTkFont("Segoe UI", 11, "bold"), text_color=TEKS_REDUP
        ).pack(side="left")

        sisa = t.sisa_hari(hari)
        if t.selesai:
            teks_badge, bg_b, fg_b = "Selesai", "#DCFCE7", "#15803D"
        elif sisa < 0:
            teks_badge, bg_b, fg_b = "Terlambat", "#FEE2E2", "#B91C1C"
        elif sisa <= 3:
            teks_badge, bg_b, fg_b = f"H-{sisa} Mendesak", "#FFEDD5", "#C2410C"
        else:
            teks_badge, bg_b, fg_b = f"H-{sisa} Aman", "#FFFFFF", TEKS_REDUP

        ctk.CTkLabel(
            baris_atas, text=teks_badge, fg_color=bg_b, text_color=fg_b,
            font=ctk.CTkFont("Segoe UI", 10, "bold"), corner_radius=10, padx=8, pady=2
        ).pack(side="right")

        ctk.CTkLabel(
            kartu, text=t.judul, anchor="w", justify="left", wraplength=240,
            font=ctk.CTkFont("Segoe UI", 15, "bold"), text_color=TEKS_GELAP
        ).pack(fill="x", padx=14, pady=(2, 4))

        isi_detail = t.detail if t.detail else (
            f"Matkul: {t.matkul.nama} (Bobot {t.bobot}%)" if isinstance(t, TugasKuliah)
            else f"{t.jumlah_anggota} anggota" if isinstance(t, TugasKelompok)
            else "Tugas mandiri"
        )
        ctk.CTkLabel(
            kartu, text=isi_detail, anchor="w", justify="left", wraplength=240,
            font=ctk.CTkFont("Segoe UI", 12), text_color="#4B5563"
        ).pack(fill="x", padx=14, pady=(0, 10))

        sumber_tag = {"ai": "AI", "cadangan": "Cadangan", "user": "Manual"}.get(
            t.estimasi_sumber, "Manual"
        )
        info_waktu = f"⏱ {t.estimasi_jam} jam ({sumber_tag})  ·  Aktual {t.jam_aktual:.1f}j"
        ctk.CTkLabel(
            kartu, text=info_waktu, anchor="w",
            font=ctk.CTkFont("Segoe UI", 11), text_color=TEKS_REDUP
        ).pack(fill="x", padx=14)

        ctk.CTkLabel(
            kartu, text=f"Deadline: {t.deadline.strftime('%d %b %Y')}  ·  Skor {skor:.0f}",
            anchor="w", font=ctk.CTkFont("Segoe UI", 11), text_color=TEKS_REDUP
        ).pack(fill="x", padx=14, pady=(0, 10))

        if not t.selesai:
            baris_aksi = ctk.CTkFrame(kartu, fg_color="transparent")
            baris_aksi.pack(fill="x", padx=12, pady=(0, 12))

            ctk.CTkButton(
                baris_aksi, text="▶ Fokus", height=28, width=76, corner_radius=14,
                fg_color="#FFFFFF", hover_color="#F3F4F6",
                text_color=TEKS_GELAP, font=ctk.CTkFont("Segoe UI", 11, "bold"),
                command=lambda k=t.kode: self._mulai_stopwatch_tugas(k)
            ).pack(side="left")

            ctk.CTkButton(
                baris_aksi, text="✓ Selesai", height=28, width=82, corner_radius=14,
                fg_color=BIRU_UTAMA, hover_color=BIRU_HOVER,
                text_color="#FFFFFF", font=ctk.CTkFont("Segoe UI", 11, "bold"),
                command=lambda k=t.kode: self._selesaikan_tugas(k)
            ).pack(side="right")

    def _selesaikan_tugas(self, kode: str):
        try:
            self.service.tandai_selesai(kode)
            self._muat_kartu_tugas()
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))

    # ================= HALAMAN 2: TAMBAH TUGAS & MATKUL =================
    def _bangun_halaman_tambah(self):
        frame = self._buat_halaman_scroll("tambah")

        kartu = ctk.CTkFrame(frame, fg_color=KARTU_PUTIH, corner_radius=16)
        kartu.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(
            kartu, text="Catat Tugas Baru",
            font=ctk.CTkFont("Segoe UI", 16, "bold"), text_color=TEKS_GELAP
        ).pack(anchor="w", padx=20, pady=(16, 10))

        grid_f = ctk.CTkFrame(kartu, fg_color="transparent")
        grid_f.pack(fill="x", padx=20)
        grid_f.grid_columnconfigure((0, 1), weight=1)

        self.cmb_jenis = ctk.CTkSegmentedButton(
            grid_f, values=["Tugas Kuliah", "Tugas Kelompok", "Tugas Pribadi"],
            selected_color=BIRU_UTAMA, selected_hover_color=BIRU_HOVER,
            command=self._ubah_form_jenis
        )
        self.cmb_jenis.set("Tugas Kuliah")
        self.cmb_jenis.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        self.ent_kode = self._field(grid_f, "Kode Tugas", "mis. T5", 1, 0)
        self.ent_judul = self._field(grid_f, "Judul Tugas", "mis. Laporan Bab 3", 1, 1)

        default_dl = (date.today() + timedelta(days=3)).strftime("%d-%m-%Y")
        self.ent_deadline = self._field(grid_f, "Deadline (DD-MM-YYYY)", default_dl, 2, 0)
        self.ent_deadline.insert(0, default_dl)

        self.ent_estimasi = self._field(
            grid_f, "Estimasi Jam (kosongkan agar AI menghitung)", "Kosong = Estimasi AI", 2, 1
        )

        self.frm_khusus = ctk.CTkFrame(grid_f, fg_color="transparent")
        self.frm_khusus.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 4))
        self.frm_khusus.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(self.frm_khusus, text="Mata Kuliah", font=ctk.CTkFont("Segoe UI", 12)).grid(
            row=0, column=0, sticky="w", padx=4
        )
        self.cmb_matkul = ctk.CTkOptionMenu(
            self.frm_khusus, values=["-"], fg_color=CHIP_MATI,
            button_color=BIRU_UTAMA, text_color=TEKS_GELAP
        )
        self.cmb_matkul.grid(row=1, column=0, sticky="ew", padx=4, pady=(2, 8))

        self.lbl_extra = ctk.CTkLabel(
            self.frm_khusus, text="Bobot Nilai (1-100)", font=ctk.CTkFont("Segoe UI", 12)
        )
        self.lbl_extra.grid(row=0, column=1, sticky="w", padx=4)
        self.ent_extra = ctk.CTkEntry(
            self.frm_khusus, placeholder_text="mis. 25", height=34, corner_radius=10
        )
        self.ent_extra.grid(row=1, column=1, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(
            kartu, text="Detail / Keterangan Dosen (opsional, membantu AI mengestimasi)",
            font=ctk.CTkFont("Segoe UI", 12), text_color=TEKS_GELAP
        ).pack(anchor="w", padx=24, pady=(6, 4))
        self.txt_detail = ctk.CTkTextbox(
            kartu, height=76, corner_radius=10, border_width=1, border_color=GARIS
        )
        self.txt_detail.pack(fill="x", padx=24, pady=(0, 12))

        self.lbl_status_tambah = ctk.CTkLabel(
            kartu, text="", font=ctk.CTkFont("Segoe UI", 12), text_color=BIRU_UTAMA
        )
        self.lbl_status_tambah.pack(anchor="w", padx=24)

        self.btn_simpan_tugas = ctk.CTkButton(
            kartu, text="Simpan Tugas", height=40, corner_radius=20,
            fg_color=BIRU_UTAMA, hover_color=BIRU_HOVER,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            command=self._simpan_tugas_klik
        )
        self.btn_simpan_tugas.pack(anchor="e", padx=24, pady=(6, 18))

        kartu_mk = ctk.CTkFrame(frame, fg_color=KARTU_PUTIH, corner_radius=16)
        kartu_mk.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            kartu_mk, text="Tambah Mata Kuliah Baru",
            font=ctk.CTkFont("Segoe UI", 15, "bold"), text_color=TEKS_GELAP
        ).pack(anchor="w", padx=20, pady=(14, 8))

        baris_mk = ctk.CTkFrame(kartu_mk, fg_color="transparent")
        baris_mk.pack(fill="x", padx=20, pady=(0, 16))
        self.ent_mk_kode = ctk.CTkEntry(baris_mk, placeholder_text="Kode (IF301)", width=110, height=36)
        self.ent_mk_kode.pack(side="left", padx=(0, 8))
        self.ent_mk_nama = ctk.CTkEntry(baris_mk, placeholder_text="Nama Mata Kuliah", height=36)
        self.ent_mk_nama.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.ent_mk_sks = ctk.CTkEntry(baris_mk, placeholder_text="SKS", width=65, height=36)
        self.ent_mk_sks.pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            baris_mk, text="Tambah Matkul", height=36, corner_radius=18,
            fg_color=BIRU_UTAMA, hover_color=BIRU_HOVER,
            command=self._simpan_matkul
        ).pack(side="right")

    def _field(self, parent, label, placeholder, row, col):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=row, column=col, sticky="ew", padx=4, pady=4)
        ctk.CTkLabel(box, text=label, font=ctk.CTkFont("Segoe UI", 12), text_color=TEKS_GELAP).pack(anchor="w")
        ent = ctk.CTkEntry(box, placeholder_text=placeholder, height=34, corner_radius=10)
        ent.pack(fill="x", pady=(2, 0))
        return ent

    def _ubah_form_jenis(self, pilihan):
        if pilihan == "Tugas Kuliah":
            self.cmb_matkul.configure(state="normal")
            self.lbl_extra.configure(text="Bobot Nilai (1-100)")
            self.ent_extra.configure(state="normal", placeholder_text="mis. 25")
        elif pilihan == "Tugas Kelompok":
            self.cmb_matkul.configure(state="disabled")
            self.lbl_extra.configure(text="Jumlah Anggota (min 2)")
            self.ent_extra.configure(state="normal", placeholder_text="mis. 4")
        else:
            self.cmb_matkul.configure(state="disabled")
            self.lbl_extra.configure(text="Tidak perlu diisi")
            self.ent_extra.delete(0, "end")
            self.ent_extra.configure(state="disabled")

    def _segarkan_dropdown_matkul(self):
        daftar = [f"{m.kode} - {m.nama}" for m in self.service.daftar_matkul.values()]
        if not daftar:
            daftar = ["Belum ada matkul"]
        self.cmb_matkul.configure(values=daftar)
        self.cmb_matkul.set(daftar[0])

    def _simpan_matkul(self):
        try:
            self.service.tambah_matkul(
                self.ent_mk_kode.get().strip(),
                self.ent_mk_nama.get().strip(),
                int(self.ent_mk_sks.get().strip()),
            )
            self.ent_mk_kode.delete(0, "end")
            self.ent_mk_nama.delete(0, "end")
            self.ent_mk_sks.delete(0, "end")
            self._segarkan_dropdown_matkul()
            messagebox.showinfo("Berhasil", "Mata kuliah ditambahkan.")
        except ValueError as e:
            messagebox.showerror("Validasi", str(e))

    def _simpan_tugas_klik(self):
        try:
            kode = self.ent_kode.get().strip()
            judul = self.ent_judul.get().strip()
            dl = parse_tanggal(self.ent_deadline.get().strip())
            teks_est = self.ent_estimasi.get().strip()
            estimasi = int(teks_est) if teks_est else None
            detail = self.txt_detail.get("1.0", "end").strip()
            jenis = self.cmb_jenis.get()

            if jenis == "Tugas Kuliah":
                kode_mk = self.cmb_matkul.get().split(" - ")[0]
                matkul = self.service.daftar_matkul.get(kode_mk)
                if not matkul:
                    raise ValueError("Pilih atau tambahkan mata kuliah terlebih dahulu.")
                tugas = TugasKuliah(kode, judul, dl, estimasi, matkul, int(self.ent_extra.get()), detail)
            elif jenis == "Tugas Kelompok":
                tugas = TugasKelompok(kode, judul, dl, estimasi, int(self.ent_extra.get()), detail)
            else:
                tugas = TugasPribadi(kode, judul, dl, estimasi, detail)
        except ValueError as e:
            messagebox.showerror("Input Tidak Valid", str(e))
            return

        self.btn_simpan_tugas.configure(state="disabled")
        self.lbl_status_tambah.configure(
            text="⏳ Menghitung estimasi AI..." if estimasi is None else "Menyimpan..."
        )

        def proses():
            try:
                self.service.tambah_tugas(tugas, asisten=self.asisten)
                self.after(0, lambda: self._selesai_tambah(tugas, None))
            except Exception as err:
                self.after(0, lambda e=err: self._selesai_tambah(None, e))

        threading.Thread(target=proses, daemon=True).start()

    def _selesai_tambah(self, tugas, err):
        self.btn_simpan_tugas.configure(state="normal")
        self.lbl_status_tambah.configure(text="")
        if err:
            messagebox.showerror("Gagal Menambah Tugas", str(err))
            return

        pesan = f"Tugas '{tugas.judul}' berhasil disimpan ({tugas.estimasi_jam} jam)."
        if tugas.estimasi_sumber == "ai" and tugas.alasan_estimasi:
            pesan += f"\n\nEstimasi AI: {tugas.alasan_estimasi}"
        elif tugas.estimasi_sumber == "cadangan":
            pesan += "\n\nCatatan: AI offline/tidak valid, memakai estimasi cadangan."
        messagebox.showinfo("Tersimpan", pesan)

        self.ent_kode.delete(0, "end")
        self.ent_judul.delete(0, "end")
        self.ent_estimasi.delete(0, "end")
        self.txt_detail.delete("1.0", "end")
        self._pindah_halaman("tugas")

    # ================= HALAMAN 3: ANALISIS & SARAN AI =================
    def _bangun_halaman_analisis(self):
        frame = self._buat_halaman_scroll("analisis")

        atas = ctk.CTkFrame(frame, fg_color=KARTU_PUTIH, corner_radius=16)
        atas.pack(fill="x", pady=(0, 14))

        baris = ctk.CTkFrame(atas, fg_color="transparent")
        baris.pack(fill="x", padx=20, pady=16)
        self.lbl_kritis = ctk.CTkLabel(
            baris, text="Mengecek beban mingguan...", justify="left",
            font=ctk.CTkFont("Segoe UI", 13), text_color=TEKS_GELAP
        )
        self.lbl_kritis.pack(side="left", fill="x", expand=True)

        self.btn_saran_ai = ctk.CTkButton(
            baris, text="✨ Minta Saran Cicilan AI", height=38, corner_radius=19,
            fg_color=BIRU_UTAMA, hover_color=BIRU_HOVER,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            command=self._minta_saran_ai
        )
        self.btn_saran_ai.pack(side="right")

        self.wadah_saran = ctk.CTkFrame(frame, fg_color="transparent")
        self.wadah_saran.pack(fill="both", expand=True)

    def _segarkan_minggu_kritis(self):
        kritis = self.service.cek_minggu_kritis(date.today())
        if not kritis:
            self.lbl_kritis.configure(
                text="✅ Tidak ada minggu kritis saat ini. Beban tugasmu masih aman!"
            )
        else:
            self.lbl_kritis.configure(
                text=f"⚠️ Terdeteksi {len(kritis)} minggu kritis (overload). Gunakan Saran AI untuk memecah cicilan."
            )

    def _minta_saran_ai(self):
        self.btn_saran_ai.configure(state="disabled", text="⏳ Menyusun saran...")
        for w in self.wadah_saran.winfo_children():
            w.destroy()

        def proses():
            try:
                hasil = self.service.saran_ai(self.asisten, date.today(), jam_per_hari=2)
                self.after(0, lambda h=hasil: self._tampilkan_saran(h, None))
            except Exception as err:
                self.after(0, lambda e=err: self._tampilkan_saran(None, e))

        threading.Thread(target=proses, daemon=True).start()

    def _tampilkan_saran(self, saran, err):
        self.btn_saran_ai.configure(state="normal", text="✨ Minta Saran Cicilan AI")
        if err:
            messagebox.showerror("Error Saran AI", str(err))
            return

        if saran.peringatan:
            banner = ctk.CTkFrame(self.wadah_saran, fg_color="#FEF3C7", corner_radius=14)
            banner.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(
                banner, text=f"💡 ({saran.sumber.upper()}) {saran.peringatan}",
                wraplength=760, justify="left",
                font=ctk.CTkFont("Segoe UI", 12, "bold"), text_color="#92400E"
            ).pack(anchor="w", padx=16, pady=12)

        k_urut = ctk.CTkFrame(self.wadah_saran, fg_color=KARTU_PUTIH, corner_radius=16)
        k_urut.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            k_urut, text="Urutan Prioritas Pengerjaan",
            font=ctk.CTkFont("Segoe UI", 15, "bold"), text_color=TEKS_GELAP
        ).pack(anchor="w", padx=18, pady=(14, 8))
        for i, u in enumerate(saran.urutan, 1):
            ctk.CTkLabel(
                k_urut, text=f"{i}. [{u.kode}] — {u.alasan}",
                wraplength=740, justify="left", font=ctk.CTkFont("Segoe UI", 13),
                text_color=TEKS_GELAP
            ).pack(anchor="w", padx=18, pady=3)
        ctk.CTkLabel(k_urut, text="", height=8).pack()

        k_cicil = ctk.CTkFrame(self.wadah_saran, fg_color=KARTU_PUTIH, corner_radius=16)
        k_cicil.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            k_cicil, text="Jadwal Cicilan Harian",
            font=ctk.CTkFont("Segoe UI", 15, "bold"), text_color=TEKS_GELAP
        ).pack(anchor="w", padx=18, pady=(14, 8))
        for c in saran.cicilan:
            baris = ctk.CTkFrame(k_cicil, fg_color="#FAF9F5", corner_radius=10)
            baris.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(
                baris,
                text=f"📅 {c.tanggal.strftime('%d %b')}  ·  {c.kode} ({c.jam} jam)  —  {c.catatan}",
                wraplength=720, justify="left", font=ctk.CTkFont("Segoe UI", 12),
                text_color=TEKS_GELAP
            ).pack(anchor="w", padx=12, pady=8)
        ctk.CTkLabel(k_cicil, text="", height=8).pack()

    # ================= HALAMAN 4: ASISTEN AI (CHAT) =================
    def _bangun_halaman_chat(self):
        frame = ctk.CTkFrame(self.wadah, fg_color=BG_UTAMA)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        self.halaman["chat"] = frame

        baris_atas = ctk.CTkFrame(frame, fg_color=KARTU_PUTIH, corner_radius=14)
        baris_atas.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkLabel(
            baris_atas, text="Topik:", font=ctk.CTkFont("Segoe UI", 13, "bold"),
            text_color=TEKS_GELAP
        ).pack(side="left", padx=(16, 8), pady=10)

        self.cmb_konteks = ctk.CTkOptionMenu(
            baris_atas, values=["umum"], width=260, fg_color=CHIP_MATI,
            button_color=BIRU_UTAMA, text_color=TEKS_GELAP,
            command=lambda _: self._muat_riwayat_chat()
        )
        self.cmb_konteks.pack(side="left", pady=10)

        ctk.CTkButton(
            baris_atas, text="🗑 Hapus Riwayat", height=32, corner_radius=16,
            fg_color="#FEE2E2", hover_color="#FECACA", text_color="#B91C1C",
            font=ctk.CTkFont("Segoe UI", 12, "bold"),
            command=self._hapus_riwayat_chat
        ).pack(side="right", padx=14, pady=10)

        self.scroll_chat = ctk.CTkScrollableFrame(
            frame, fg_color=KARTU_PUTIH, corner_radius=16
        )
        self.scroll_chat.grid(row=1, column=0, sticky="nsew", pady=(0, 10))

        baris_bawah = ctk.CTkFrame(frame, fg_color="transparent")
        baris_bawah.grid(row=2, column=0, sticky="ew")
        self.ent_chat = ctk.CTkEntry(
            baris_bawah, placeholder_text="Tanyakan langkah pengerjaan atau kesulitan tugasmu...",
            height=42, corner_radius=21, fg_color=KARTU_PUTIH, border_color=GARIS
        )
        self.ent_chat.pack(side="left", expand=True, fill="x", padx=(0, 10))
        self.ent_chat.bind("<Return>", lambda _: self._kirim_chat())

        self.btn_kirim = ctk.CTkButton(
            baris_bawah, text="Kirim", width=92, height=42, corner_radius=21,
            fg_color=BIRU_UTAMA, hover_color=BIRU_HOVER,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            command=self._kirim_chat
        )
        self.btn_kirim.pack(side="right")

    def _kode_chat_aktif(self):
        pil = self.cmb_konteks.get()
        return None if pil.startswith("Umum") else pil.split(" - ")[0]

    def _segarkan_konteks_chat(self):
        opsi = ["Umum (Semua Tugas)"] + [
            f"{t.kode} - {t.judul}" for t in self.service.daftar_tugas.values()
        ]
        self.cmb_konteks.configure(values=opsi)
        if self.cmb_konteks.get() not in opsi:
            self.cmb_konteks.set(opsi[0])
        self._muat_riwayat_chat()

    def _muat_riwayat_chat(self):
        for w in self.scroll_chat.winfo_children():
            w.destroy()
        kunci = self._kode_chat_aktif() or "umum"
        riwayat = self.service.riwayat_chat(kunci)
        if not riwayat:
            ctk.CTkLabel(
                self.scroll_chat,
                text="Belum ada percakapan. Mulai tanya Asisten AI di bawah!",
                font=ctk.CTkFont("Segoe UI", 13), text_color=TEKS_REDUP
            ).pack(pady=40)
            return

        for p in riwayat:
            adalah_user = p.peran == "user"
            bubble = ctk.CTkFrame(
                self.scroll_chat,
                fg_color=BIRU_UTAMA if adalah_user else "#FEF6D8",
                corner_radius=14
            )
            bubble.pack(
                anchor="e" if adalah_user else "w",
                padx=14, pady=5
            )
            ctk.CTkLabel(
                bubble, text=p.isi, wraplength=540, justify="left",
                font=ctk.CTkFont("Segoe UI", 13),
                text_color="#FFFFFF" if adalah_user else TEKS_GELAP
            ).pack(padx=14, pady=9)

    def _kirim_chat(self):
        teks = self.ent_chat.get().strip()
        if not teks:
            return
        kode = self._kode_chat_aktif()
        self.ent_chat.delete(0, "end")
        self.btn_kirim.configure(state="disabled", text="...")

        def proses():
            try:
                self.service.tanya_ai(self.asisten, teks, kode)
                self.after(0, lambda: self._selesai_chat(None))
            except LayananAIError as err:
                self.after(0, lambda e=err: self._selesai_chat(e))
            except Exception as err:
                self.after(0, lambda e=err: self._selesai_chat(e))

        threading.Thread(target=proses, daemon=True).start()

    def _selesai_chat(self, err):
        self.btn_kirim.configure(state="normal", text="Kirim")
        if err:
            messagebox.showwarning("Asisten AI", str(err))
        self._muat_riwayat_chat()

    def _hapus_riwayat_chat(self):
        kunci = self._kode_chat_aktif() or "umum"
        self.service.hapus_riwayat(kunci)
        self._muat_riwayat_chat()

    # ================= HALAMAN 5: PANTAUAN BELAJAR =================
    def _bangun_halaman_pantauan(self):
        frame = self._buat_halaman_scroll("pantauan")

        self.seg_periode = ctk.CTkSegmentedButton(
            frame, values=["minggu", "bulan"],
            selected_color=BIRU_UTAMA, selected_hover_color=BIRU_HOVER,
            command=lambda _: self._segarkan_pantauan()
        )
        self.seg_periode.set("minggu")
        self.seg_periode.pack(anchor="w", pady=(0, 14))

        self.wadah_pantauan = ctk.CTkFrame(frame, fg_color="transparent")
        self.wadah_pantauan.pack(fill="both", expand=True)

    def _segarkan_pantauan(self):
        for w in self.wadah_pantauan.winfo_children():
            w.destroy()

        r = self.service.pantauan(date.today(), self.seg_periode.get())

        baris = ctk.CTkFrame(self.wadah_pantauan, fg_color="transparent")
        baris.pack(fill="x", pady=(0, 14))
        baris.grid_columnconfigure((0, 1, 2), weight=1, uniform="stat")

        perubahan = "-" if r.perubahan_persen is None else f"{r.perubahan_persen:+.0f}%"
        stat_data = [
            ("Total Jam Belajar", f"{r.total_jam:.1f} jam", "#FEF6D8"),
            ("Hari Aktif", f"{r.hari_aktif} hari", "#E8F4FD"),
            ("vs Periode Lalu", perubahan, "#E9F8EF"),
        ]
        for idx, (judul, nilai, warna) in enumerate(stat_data):
            k = ctk.CTkFrame(baris, fg_color=warna, corner_radius=16)
            k.grid(row=0, column=idx, sticky="nsew", padx=6)
            ctk.CTkLabel(k, text=judul, font=ctk.CTkFont("Segoe UI", 12), text_color=TEKS_REDUP).pack(
                anchor="w", padx=16, pady=(14, 2)
            )
            ctk.CTkLabel(k, text=nilai, font=ctk.CTkFont("Segoe UI", 22, "bold"), text_color=TEKS_GELAP).pack(
                anchor="w", padx=16, pady=(0, 14)
            )

        kartu_grafik = ctk.CTkFrame(self.wadah_pantauan, fg_color=KARTU_PUTIH, corner_radius=16)
        kartu_grafik.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            kartu_grafik, text="Aktivitas Belajar Harian",
            font=ctk.CTkFont("Segoe UI", 15, "bold"), text_color=TEKS_GELAP
        ).pack(anchor="w", padx=18, pady=(14, 10))

        per_hari = getattr(r, "per_hari", None)
        pasangan = list(per_hari.items()) if isinstance(per_hari, dict) else list(per_hari or [])
        if pasangan:
            maks = max(max(jam for _, jam in pasangan), 1.0)
            for tgl, jam in pasangan:
                row = ctk.CTkFrame(kartu_grafik, fg_color="transparent")
                row.pack(fill="x", padx=18, pady=4)
                label_tgl = tgl.strftime("%a %d/%m") if hasattr(tgl, "strftime") else str(tgl)
                ctk.CTkLabel(row, text=label_tgl, width=80, anchor="w", font=ctk.CTkFont("Segoe UI", 12)).pack(
                    side="left"
                )
                bar = ctk.CTkProgressBar(
                    row, height=14, corner_radius=7, progress_color=BIRU_UTAMA, fg_color=CHIP_MATI
                )
                bar.set(min(1.0, jam / maks))
                bar.pack(side="left", expand=True, fill="x", padx=10)
                ctk.CTkLabel(row, text=f"{jam:.1f} j", width=48, anchor="e", font=ctk.CTkFont("Segoe UI", 12)).pack(
                    side="right"
                )
        else:
            ctk.CTkLabel(
                kartu_grafik, text=grafik_teks(r), justify="left",
                font=ctk.CTkFont("Consolas", 12), text_color=TEKS_GELAP
            ).pack(anchor="w", padx=18, pady=(0, 14))
        ctk.CTkLabel(kartu_grafik, text="", height=10).pack()


if __name__ == "__main__":
    app = AplikasiTugasKu()
    app.mainloop()