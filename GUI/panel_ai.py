import threading
from tkinter import messagebox

import customtkinter

from services import LayananAIError
from .helper import WARNA_LABEL, WARNA_SUKSES, baca_angka

TEKS_BELUM_ADA = "(tidak ada tugas aktif)"


class PanelAI(customtkinter.CTkFrame):

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.tugas_map = {}
        self.sedang_memproses = False
        self.tombol_aksi = []

        self.grid_columnconfigure(0, weight=0, minsize=310)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.buat_panel_kontrol()
        self.buat_panel_hasil()
        self.ganti_mode("Panduan")

    def buat_panel_kontrol(self):
        frame = customtkinter.CTkFrame(self)
        frame.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)

        customtkinter.CTkLabel(
            frame, text="Asisten AI TugasKu", anchor="w",
            font=customtkinter.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, padx=15, pady=(12, 6), sticky="ew")

        self.menu_mode = customtkinter.CTkSegmentedButton(
            frame, values=["Panduan", "Estimasi", "Cicilan"],
            command=self.ganti_mode)
        self.menu_mode.set("Panduan")
        self.menu_mode.grid(row=1, column=0, padx=15, pady=(0, 12), sticky="ew")

        # --- Fitur 1: Panduan Tugas ---
        self.frame_panduan = customtkinter.CTkFrame(frame, fg_color="transparent")
        self.frame_panduan.grid_columnconfigure(0, weight=1)

        customtkinter.CTkLabel(
            self.frame_panduan, text="Pilih tugas aktif", anchor="w").grid(
            row=0, column=0, sticky="ew")
        self.menu_tugas = customtkinter.CTkOptionMenu(
            self.frame_panduan, values=[TEKS_BELUM_ADA])
        self.menu_tugas.grid(row=1, column=0, pady=(0, 8), sticky="ew")

        customtkinter.CTkLabel(
            self.frame_panduan, text="Pertanyaan spesifik (opsional)", anchor="w").grid(
            row=2, column=0, sticky="ew")
        self.entry_tanya = customtkinter.CTkEntry(
            self.frame_panduan, placeholder_text="misal: mulai dari bagian mana dulu?")
        self.entry_tanya.grid(row=3, column=0, pady=(0, 12), sticky="ew")

        btn_pandu = customtkinter.CTkButton(
            self.frame_panduan, text="Buat Panduan Tugas",
            command=self.jalankan_panduan)
        btn_pandu.grid(row=4, column=0, sticky="ew")
        self.tombol_aksi.append(btn_pandu)

        # --- Fitur 2: Estimasi Selesai ---
        self.frame_estimasi = customtkinter.CTkFrame(frame, fg_color="transparent")
        self.frame_estimasi.grid_columnconfigure(0, weight=1)

        customtkinter.CTkLabel(
            self.frame_estimasi, text="Judul tugas", anchor="w").grid(
            row=0, column=0, sticky="ew")
        self.entry_judul_est = customtkinter.CTkEntry(
            self.frame_estimasi, placeholder_text="contoh: Laporan Analisis Algoritma")
        self.entry_judul_est.grid(row=1, column=0, pady=(0, 6), sticky="ew")

        customtkinter.CTkLabel(
            self.frame_estimasi, text="Jenis tugas", anchor="w").grid(
            row=2, column=0, sticky="ew")
        self.menu_jenis_est = customtkinter.CTkOptionMenu(
            self.frame_estimasi, values=["Kuliah", "Kelompok", "Pribadi"])
        self.menu_jenis_est.grid(row=3, column=0, pady=(0, 6), sticky="ew")

        customtkinter.CTkLabel(
            self.frame_estimasi, text="Detail tambahan (opsional)", anchor="w").grid(
            row=4, column=0, sticky="ew")
        self.entry_detail_est = customtkinter.CTkEntry(
            self.frame_estimasi, placeholder_text="contoh: 10 halaman + coding Python")
        self.entry_detail_est.grid(row=5, column=0, pady=(0, 6), sticky="ew")

        customtkinter.CTkLabel(
            self.frame_estimasi, text="Kapasitas belajar (jam/hari)", anchor="w").grid(
            row=6, column=0, sticky="ew")
        self.entry_jam_est = customtkinter.CTkEntry(self.frame_estimasi)
        self.entry_jam_est.insert(0, "2")
        self.entry_jam_est.grid(row=7, column=0, pady=(0, 12), sticky="ew")

        btn_est = customtkinter.CTkButton(
            self.frame_estimasi, text="Hitung Estimasi Waktu",
            command=self.jalankan_estimasi)
        btn_est.grid(row=8, column=0, sticky="ew")
        self.tombol_aksi.append(btn_est)

        # --- Fitur 3: Saran Cicilan Minggu Padat ---
        self.frame_cicilan = customtkinter.CTkFrame(frame, fg_color="transparent")
        self.frame_cicilan.grid_columnconfigure(0, weight=1)

        customtkinter.CTkLabel(
            self.frame_cicilan,
            text="AI akan membaca daftar minggu kritis dari tugas aktifmu "
                 "lalu menyusun strategi cicilan harian sesuai kapasitas belajar.",
            anchor="w", justify="left", wraplength=275).grid(
            row=0, column=0, pady=(0, 10), sticky="ew")

        customtkinter.CTkLabel(
            self.frame_cicilan, text="Kapasitas belajar (jam/hari)", anchor="w").grid(
            row=1, column=0, sticky="ew")
        self.entry_jam_cicil = customtkinter.CTkEntry(self.frame_cicilan)
        self.entry_jam_cicil.insert(0, "2")
        self.entry_jam_cicil.grid(row=2, column=0, pady=(0, 12), sticky="ew")

        btn_cicil = customtkinter.CTkButton(
            self.frame_cicilan, text="Buat Saran Cicilan",
            command=self.jalankan_cicilan)
        btn_cicil.grid(row=3, column=0, sticky="ew")
        self.tombol_aksi.append(btn_cicil)

    def buat_panel_hasil(self):
        frame = customtkinter.CTkFrame(self)
        frame.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)

        header = customtkinter.CTkFrame(frame, fg_color="transparent")
        header.grid(row=0, column=0, padx=15, pady=(12, 6), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        customtkinter.CTkLabel(
            header, text="Respon Asisten AI", anchor="w",
            font=customtkinter.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, sticky="w")

        teks_mode = "Gemini Online" if self.app.ai_online else "Mode Offline"
        warna_mode = WARNA_SUKSES if self.app.ai_online else WARNA_LABEL["MENDESAK"]
        self.badge_mode = customtkinter.CTkLabel(
            header, text=teks_mode, width=105, corner_radius=6,
            fg_color=warna_mode, text_color="white",
            font=customtkinter.CTkFont(size=12, weight="bold"))
        self.badge_mode.grid(row=0, column=1, sticky="e")

        self.kotak_hasil = customtkinter.CTkTextbox(frame, wrap="word")
        self.kotak_hasil.grid(row=1, column=0, padx=15, pady=(0, 8), sticky="nsew")
        self.isi_hasil(
            "Pilih salah satu fitur di sebelah kiri untuk meminta bantuan Asisten AI.")

        footer = customtkinter.CTkFrame(frame, fg_color="transparent")
        footer.grid(row=2, column=0, padx=15, pady=(0, 12), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        self.status_proses = customtkinter.CTkLabel(footer, text="", anchor="w")
        self.status_proses.grid(row=0, column=0, sticky="ew")

        customtkinter.CTkButton(
            footer, text="Bersihkan", width=90,
            command=lambda: self.isi_hasil("")).grid(row=0, column=1, sticky="e")

    def ganti_mode(self, pilihan):
        for f in (self.frame_panduan, self.frame_estimasi, self.frame_cicilan):
            f.grid_forget()
        if pilihan == "Panduan":
            self.frame_panduan.grid(row=2, column=0, padx=15, sticky="ew")
        elif pilihan == "Estimasi":
            self.frame_estimasi.grid(row=2, column=0, padx=15, sticky="ew")
        else:
            self.frame_cicilan.grid(row=2, column=0, padx=15, sticky="ew")

    def isi_hasil(self, teks):
        self.kotak_hasil.configure(state="normal")
        self.kotak_hasil.delete("1.0", "end")
        self.kotak_hasil.insert("1.0", teks)
        self.kotak_hasil.configure(state="disabled")

    def _atur_loading(self, aktif, pesan=""):
        self.sedang_memproses = aktif
        state = "disabled" if aktif else "normal"
        for btn in self.tombol_aksi:
            btn.configure(state=state)
        self.status_proses.configure(text=pesan)

    def _jalankan_di_thread(self, fungsi_kerja, pesan_loading):
        if self.sedang_memproses:
            return
        self._atur_loading(True, pesan_loading)
        self.isi_hasil("Memproses permintaan ke Asisten AI...\nMohon tunggu sebentar.")

        def worker():
            try:
                hasil = fungsi_kerja()
                self.after(0, self._selesai_proses, hasil, None)
            except (LayananAIError, ValueError) as e:
                self.after(0, self._selesai_proses, None, str(e))
            except Exception as e:
                self.after(0, self._selesai_proses, None, f"Terjadi kesalahan: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def _selesai_proses(self, hasil, error):
        if not self.winfo_exists():
            return
        self._atur_loading(False, "")
        if error:
            self.isi_hasil(f"Gagal memproses permintaan AI:\n{error}")
            messagebox.showerror("Asisten AI", error)
            return
        self.isi_hasil(hasil)
        self.status_proses.configure(text="Selesai.", text_color=WARNA_SUKSES)

    def jalankan_panduan(self):
        kode = self.tugas_map.get(self.menu_tugas.get())
        if kode is None:
            messagebox.showerror("Gagal", "Belum ada tugas aktif yang bisa dipandu.")
            return
        tugas = self.app.service.daftar_tugas[kode]
        pertanyaan = self.entry_tanya.get().strip()

        self._jalankan_di_thread(
            lambda: self.app.asisten_ai.pandu_tugas(tugas, pertanyaan),
            f"Menyusun panduan untuk {tugas.judul}..."
        )

    def jalankan_estimasi(self):
        judul = self.entry_judul_est.get().strip()
        if not judul:
            messagebox.showerror("Gagal", "Judul tugas tidak boleh kosong.")
            return
        try:
            jam = baca_angka(self.entry_jam_est.get(), "Kapasitas belajar")
            if jam <= 0:
                raise ValueError("Kapasitas belajar harus lebih dari 0 jam.")
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            return

        jenis_tugas = self.menu_jenis_est.get()
        detail = self.entry_detail_est.get().strip()

        def kerja():
            est = self.app.asisten_ai.estimasi_selesai(
                judul, jenis_tugas, detail, jam_per_hari=jam)
            return (
                f"Estimasi Tugas: {judul} ({jenis_tugas})\n"
                f"{'=' * 48}\n"
                f"Perkiraan total waktu : {est.estimasi_jam} jam\n"
                f"Perkiraan selesai     : {est.estimasi_hari} hari ({jam} jam/hari)\n\n"
                f"Alasan:\n{est.alasan}"
            )

        self._jalankan_di_thread(kerja, "Menghitung estimasi waktu...")

    def jalankan_cicilan(self):
        try:
            jam = baca_angka(self.entry_jam_cicil.get(), "Kapasitas belajar")
            if jam <= 0:
                raise ValueError("Kapasitas belajar harus lebih dari 0 jam.")
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            return

        hari_ini = self.app.hari_ini()
        kritis = self.app.service.cek_minggu_kritis(hari_ini)

        self._jalankan_di_thread(
            lambda: self.app.asisten_ai.saran_cicil_minggu_padat(
                kritis, hari_ini, jam_per_hari=jam),
            "Menyusun strategi cicilan minggu padat..."
        )

    def segarkan(self):
        sebelumnya = self.menu_tugas.get()
        daftar = self.app.service.daftar_urut_prioritas(self.app.hari_ini())
        self.tugas_map = {f"{t.kode} - {t.judul}": t.kode for t in daftar}
        pilihan = list(self.tugas_map) or [TEKS_BELUM_ADA]
        self.menu_tugas.configure(values=pilihan)
        self.menu_tugas.set(sebelumnya if sebelumnya in pilihan else pilihan[0])