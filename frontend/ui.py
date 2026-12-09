"""Antarmuka Tkinter + tkintermapview (peta OpenStreetMap).

Kiri  : peta. Klik penanda untuk memilih titik jemput lalu titik antar.
Kanan : tab Navigasi (fitur wajib), Dijkstra (animasi langkah), Graph (BFS/DFS/MST).
Bawah : panel COMMAND yang mencatat setiap perintah beserta waktunya.

UI hanya MEMANGGIL backend dan menggambar hasilnya. Semua algoritma ada di backend/.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from time import perf_counter

import tkintermapview
from PIL import Image, ImageDraw, ImageFont, ImageTk

from backend.rute import rute_sesuai_urutan, rute_greedy, rute_optimal
from backend.dijkstra import dijkstra, bangun_jalur, INF
from backend.traversal import bfs, dfs_iteratif, dfs_rekursif, prim

MAKS_ANTAR = 6

WARNA = {
    "simpul": "#ffffff",
    "jemput": "#f5c400",
    "antar": "#ef5da8",
    "jalan": "#9aa0a6",
    "Sesuai Urutan": "#1e6fd9",
    "Greedy": "#f08c00",
    "Optimal (brute force)": "#2b8a3e",
    "kunci": "#2b8a3e",
    "aktif": "#f08c00",
    "mst": "#7048e8",
    "pohon": "#1e6fd9",
}


def _font(ukuran, tebal=True):
    nama = "DejaVuSans-Bold.ttf" if tebal else "DejaVuSans.ttf"
    for kandidat in (nama, "arialbd.ttf" if tebal else "arial.ttf"):
        try:
            return ImageFont.truetype(kandidat, ukuran)
        except OSError:
            pass
    return ImageFont.load_default()


class Aplikasi(tk.Tk):
    def __init__(self, G):
        super().__init__()
        self.G = G
        self.title("Proyek 2 - Aplikasi Navigasi Multi Tujuan")
        self.geometry("1360x820")
        self.minsize(1100, 680)
        try:
            self.state("zoomed")        # Windows: buka maksimal
        except tk.TclError:
            pass

        self.jemput = None
        self.antar = []
        self._ikon_cache = {}
        self._overlay_path = []      # garis rute / pohon yang sedang tampil
        self._overlay_label = []     # label km di tengah ruas
        self._label_semua = []
        self._animasi = None
        self._dj = None

        self._buat_ui()
        self._gambar_graf()
        self._perbarui_status()
        self.after(600, self._pas_peta)
        self._log("muat_graf", "graf", None,
                  "{} lokasi, {} ruas jalan dimuat".format(G.jumlah_simpul(), G.jumlah_sisi()))

    # ================================================================ UI
    def _buat_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Judul.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Kecil.TLabel", font=("Segoe UI", 9))
        style.configure("Status.TLabel", font=("Segoe UI", 10, "bold"),
                        background="#f1f3f5", padding=8)

        atas = ttk.Frame(self, padding=(10, 8, 10, 4))
        atas.pack(fill="x")
        ttk.Label(atas, text="Aplikasi Navigasi Multi Lokasi", style="Judul.TLabel").pack(side="left")
        ttk.Label(atas, text="Struktur Data & Analisa Algoritma (EC234303) - Proyek 2",
                  style="Kecil.TLabel").pack(side="left", padx=14)

        bawah = ttk.LabelFrame(self, text="COMMAND", padding=4)
        bawah.pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        self.log = tk.Text(bawah, height=6, font=("Consolas", 9), state="disabled",
                           background="#1e1e1e", foreground="#d4d4d4")
        self.log.pack(fill="x")

        tengah = ttk.PanedWindow(self, orient="horizontal")
        tengah.pack(fill="both", expand=True, padx=10)

        kiri = ttk.Frame(tengah)
        self.peta = tkintermapview.TkinterMapView(kiri, corner_radius=0)
        self.peta.pack(fill="both", expand=True)
        self.peta.set_position(-7.2810, 112.7930)
        self.peta.set_zoom(15)
        ttk.Label(kiri, style="Kecil.TLabel",
                  text="Peta (c) kontributor OpenStreetMap  |  angka di garis = jarak ruas (km)  |  "
                       "kuning = titik jemput, pink = titik antar").pack(anchor="w")
        tengah.add(kiri, weight=3)

        kanan = ttk.Frame(tengah, width=470)
        self.tab = ttk.Notebook(kanan)
        self.tab.pack(fill="both", expand=True)
        tengah.add(kanan, weight=2)

        self._buat_tab_navigasi()
        self._buat_tab_dijkstra()
        self._buat_tab_graph()

    def _teks_hasil(self, induk, tinggi=18):
        bingkai = ttk.Frame(induk)
        teks = tk.Text(bingkai, height=tinggi, wrap="word", font=("Consolas", 9))
        gulir = ttk.Scrollbar(bingkai, command=teks.yview)
        teks.configure(yscrollcommand=gulir.set)
        gulir.pack(side="right", fill="y")
        teks.pack(side="left", fill="both", expand=True)
        teks.tag_configure("judul", font=("Consolas", 10, "bold"))
        teks.tag_configure("total", font=("Consolas", 10, "bold"), foreground="#c92a2a")
        return bingkai, teks

    def _buat_tab_navigasi(self):
        f = ttk.Frame(self.tab, padding=10)
        self.tab.add(f, text="Navigasi")

        langkah = ("1. Klik satu tempat sebagai titik jemput.\n"
                   "2. Klik 2-{} tempat lain sebagai titik antar, dalam urutan yang\n"
                   "    menurut Anda paling pendek. Klik lagi untuk membatalkan.\n"
                   "3. Jalankan, lalu bandingkan. Sesuai Urutan mengikuti urutan klik;\n"
                   "    Greedy mengabaikan urutan klik: dari posisi kurir, titik antar\n"
                   "    paling dekat selalu dituju lebih dulu.").format(MAKS_ANTAR)
        ttk.Label(f, text=langkah, justify="left").pack(anchor="w")

        self.status = ttk.Label(f, style="Status.TLabel", wraplength=430, justify="left")
        self.status.pack(fill="x", pady=8)

        self.daftar = tk.Listbox(f, height=7, font=("Consolas", 10), activestyle="none")
        self.daftar.pack(fill="x")

        tombol = ttk.Frame(f)
        tombol.pack(fill="x", pady=8)
        self.btn = {}
        for i, (nama, aksi) in enumerate((
                ("Sesuai Urutan", lambda: self._jalankan("urutan")),
                ("Otomatis (Greedy)", lambda: self._jalankan("greedy")),
                ("Optimal (Brute Force)", lambda: self._jalankan("optimal")),
                ("Bandingkan", self._bandingkan),
                ("Ulang", self._ulang))):
            b = ttk.Button(tombol, text=nama, command=aksi)
            b.grid(row=i // 3, column=i % 3, sticky="ew", padx=2, pady=2)
            self.btn[nama] = b
        for c in range(3):
            tombol.columnconfigure(c, weight=1)

        self.var_label = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Tampilkan jarak semua ruas jalan", variable=self.var_label,
                        command=self._toggle_label_semua).pack(anchor="w")

        bingkai, self.hasil = self._teks_hasil(f)
        bingkai.pack(fill="both", expand=True, pady=(6, 0))

    def _buat_tab_dijkstra(self):
        f = ttk.Frame(self.tab, padding=10)
        self.tab.add(f, text="Dijkstra (langkah)")
        ttk.Label(f, justify="left", text=(
            "Tabel jarak per iterasi seperti slide pertemuan 13. Sumber = titik jemput.\n"
            "Hijau = simpul sudah dikunci (jarak final), oranye = simpul yang baru dikunci.\n"
            "Garis biru = pohon jalur terpendek (parent).")).pack(anchor="w")

        baris = ttk.Frame(f)
        baris.pack(fill="x", pady=6)
        ttk.Button(baris, text="Jalankan", command=self._dijkstra_mulai).pack(side="left", padx=2)
        ttk.Button(baris, text="Langkah berikut", command=self._dijkstra_maju).pack(side="left", padx=2)
        ttk.Button(baris, text="Putar otomatis", command=self._dijkstra_putar).pack(side="left", padx=2)

        kolom = ("iter", "kunci", "relaksasi")
        self.tabel_dj = ttk.Treeview(f, columns=kolom, show="headings", height=10)
        for k, lebar in zip(kolom, (40, 150, 300)):
            self.tabel_dj.heading(k, text=k)
            self.tabel_dj.column(k, width=lebar, anchor="w", stretch=(k == "relaksasi"))
        self.tabel_dj.pack(fill="both", expand=True)

        kolom2 = ("simpul", "jarak (km)", "parent", "jalur")
        self.tabel_jarak = ttk.Treeview(f, columns=kolom2, show="headings", height=8)
        for k, lebar in zip(kolom2, (130, 70, 110, 300)):
            self.tabel_jarak.heading(k, text=k)
            self.tabel_jarak.column(k, width=lebar, anchor="w", stretch=(k == "jalur"))
        self.tabel_jarak.pack(fill="both", expand=True, pady=(6, 0))

        self._dj = None

    def _buat_tab_graph(self):
        f = ttk.Frame(self.tab, padding=10)
        self.tab.add(f, text="Graph (BFS / DFS / MST)")
        ttk.Label(f, justify="left", text=(
            "Traversal dimulai dari titik jemput. Angka di penanda = urutan kunjungan.\n"
            "BFS memakai queue (selapis demi selapis), DFS memakai stack (sedalam\n"
            "mungkin lalu mundur), Prim membangun Minimum Spanning Tree.")).pack(anchor="w")
        baris = ttk.Frame(f)
        baris.pack(fill="x", pady=6)
        ttk.Button(baris, text="BFS", command=self._bfs).pack(side="left", padx=2)
        ttk.Button(baris, text="DFS", command=self._dfs).pack(side="left", padx=2)
        ttk.Button(baris, text="MST (Prim)", command=self._prim).pack(side="left", padx=2)
        ttk.Button(baris, text="Info graf", command=self._info_graf).pack(side="left", padx=2)
        bingkai, self.hasil_graf = self._teks_hasil(f, 26)
        bingkai.pack(fill="both", expand=True)

    # ============================================================ ikon
    def _ikon(self, warna, label="", ukuran=26):
        kunci = (warna, label, ukuran)
        if kunci not in self._ikon_cache:
            s = 4  # gambar besar lalu diperkecil supaya halus
            img = Image.new("RGBA", (ukuran * s, ukuran * s), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.ellipse((3 * s, 3 * s, (ukuran - 3) * s, (ukuran - 3) * s),
                      fill=warna, outline="#212529", width=3 * s)
            if label:
                fnt = _font(int(ukuran * 0.5) * s)
                d.text((ukuran * s / 2, ukuran * s / 2), label, fill="#212529",
                       font=fnt, anchor="mm")
            img = img.resize((ukuran, ukuran), Image.LANCZOS)
            self._ikon_cache[kunci] = ImageTk.PhotoImage(img)
        return self._ikon_cache[kunci]

    def _ikon_km(self, teks, warna_tepi="#495057"):
        kunci = ("km", teks, warna_tepi)
        if kunci not in self._ikon_cache:
            fnt = _font(11)
            l, t, r, b = fnt.getbbox(teks)
            w, h = r - l + 8, b - t + 6
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rectangle((0, 0, w - 1, h - 1), fill="#fff9db", outline=warna_tepi, width=1)
            d.text((w / 2, h / 2), teks, fill="#212529", font=fnt, anchor="mm")
            self._ikon_cache[kunci] = ImageTk.PhotoImage(img)
        return self._ikon_cache[kunci]

    # ===================================================== gambar graf
    def _gambar_graf(self):
        G = self.G
        for u, v, _ in G.semua_sisi():
            self.peta.set_path([G.koordinat(u), G.koordinat(v)], color=WARNA["jalan"], width=3)
        self.penanda = {}
        for sid in G.simpul():
            lat, lon = G.koordinat(sid)
            m = self.peta.set_marker(lat, lon, text=G.nama(sid), icon=self._ikon(WARNA["simpul"]),
                                     font=("Segoe UI", 9, "bold"), text_color="#212529",
                                     command=self._klik_penanda, data=sid)
            self.penanda[sid] = m

    def _pas_peta(self):
        """Zoom peta supaya semua lokasi terlihat (dengan sedikit ruang tepi)."""
        lat = [self.G.koordinat(s)[0] for s in self.G.simpul()]
        lon = [self.G.koordinat(s)[1] for s in self.G.simpul()]
        self.peta.set_position((max(lat) + min(lat)) / 2, (max(lon) + min(lon)) / 2)
        # zoom tile OSM selalu bulat: pilih zoom terbesar yang masih memuat semua lokasi
        self.update_idletasks()
        lebar = max(self.peta.winfo_width(), 400) - 120
        tinggi = max(self.peta.winfo_height(), 300) - 80
        zoom = 12
        for z in range(16, 11, -1):
            px_per_derajat = 256 * (2 ** z) / 360
            if (max(lon) - min(lon)) * px_per_derajat <= lebar and \
               (max(lat) - min(lat)) * px_per_derajat <= tinggi:
                zoom = z
                break
        self.peta.set_zoom(zoom)

    def _naikkan_penanda(self):
        self.peta.canvas.tag_raise("marker")

    def _label_ruas(self, u, v, wadah, warna_tepi="#495057"):
        (la1, lo1), (la2, lo2) = self.G.koordinat(u), self.G.koordinat(v)
        km = self.G.bobot(u, v)
        m = self.peta.set_marker((la1 + la2) / 2, (lo1 + lo2) / 2,
                                 icon=self._ikon_km("{:.2f}".format(km), warna_tepi))
        wadah.append(m)

    def _toggle_label_semua(self):
        for m in self._label_semua:
            m.delete()
        self._label_semua = []
        if self.var_label.get():
            for u, v, _ in self.G.semua_sisi():
                self._label_ruas(u, v, self._label_semua)
        self._naikkan_penanda()

    def _bersihkan_overlay(self):
        self._hentikan_animasi()
        for p in self._overlay_path:
            p.delete()
        for m in self._overlay_label:
            m.delete()
        self._overlay_path, self._overlay_label = [], []

    def _gambar_jalur(self, jalur, warna, lebar, label=True):
        if len(jalur) < 2:
            return
        p = self.peta.set_path([self.G.koordinat(s) for s in jalur], color=warna, width=lebar)
        self._overlay_path.append(p)
        if label:
            for i in range(len(jalur) - 1):
                self._label_ruas(jalur[i], jalur[i + 1], self._overlay_label, warna)
        self._naikkan_penanda()

    # ===================================================== pilih titik
    def _klik_penanda(self, penanda):
        sid = penanda.data
        if self._animasi:
            self._hentikan_animasi()
        if self.jemput is None:
            self.jemput = sid
            self._log("pilih_jemput", "navigasi", None, self.G.nama(sid))
        elif sid == self.jemput:
            self._log("pilih", "navigasi", None, "{} sudah jadi titik jemput".format(self.G.nama(sid)))
            return
        elif sid in self.antar:
            self.antar.remove(sid)
            self._log("batal_antar", "navigasi", None, self.G.nama(sid))
        elif len(self.antar) >= MAKS_ANTAR:
            messagebox.showinfo("Batas titik antar", "Maksimal {} titik antar.".format(MAKS_ANTAR))
            return
        else:
            self.antar.append(sid)
            self._log("pilih_antar", "navigasi", None,
                      "#{} {}".format(len(self.antar), self.G.nama(sid)))
        self._dj = None
        self._bersihkan_overlay()
        self._perbarui_penanda()
        self._perbarui_status()

    def _perbarui_penanda(self, nomor=None, teks_tambahan=None):
        """nomor: dict sid -> label angka di ikon (default = urutan klik)."""
        for sid, m in self.penanda.items():
            nama = self.G.nama(sid)
            if sid == self.jemput:
                m.change_icon(self._ikon(WARNA["jemput"], "J", 30))
            elif sid in self.antar:
                label = str(self.antar.index(sid) + 1) if nomor is None else nomor.get(sid, "")
                m.change_icon(self._ikon(WARNA["antar"], label, 30))
            elif nomor is not None and sid in nomor:
                m.change_icon(self._ikon(WARNA["simpul"], nomor[sid], 28))
            else:
                m.change_icon(self._ikon(WARNA["simpul"]))
            if teks_tambahan and sid in teks_tambahan:
                m.set_text("{}  {}".format(nama, teks_tambahan[sid]))
            else:
                m.set_text(nama)
            m.calculate_text_y_offset()
            m.draw()

    def _perbarui_status(self):
        n = self.G.nama
        if self.jemput is None:
            teks = "Klik satu tempat di peta sebagai titik jemput."
        elif not self.antar:
            teks = "Titik jemput: {}. Sekarang klik titik antar pertama.".format(n(self.jemput))
        elif len(self.antar) == 1:
            teks = "1 titik antar dipilih. Klik minimal satu lagi."
        else:
            teks = "{} titik antar dipilih. Siap dijalankan.".format(len(self.antar))
        self.status.configure(text=teks)

        self.daftar.delete(0, "end")
        if self.jemput:
            self.daftar.insert("end", " J  {}".format(n(self.jemput)))
        for i, sid in enumerate(self.antar, 1):
            self.daftar.insert("end", " {}  {}".format(i, n(sid)))

        siap = self.jemput is not None and len(self.antar) >= 2
        for nama in ("Sesuai Urutan", "Otomatis (Greedy)", "Optimal (Brute Force)", "Bandingkan"):
            self.btn[nama].state(["!disabled"] if siap else ["disabled"])

    def _ulang(self):
        self._bersihkan_overlay()
        self.jemput, self.antar, self._dj = None, [], None
        self._perbarui_penanda()
        self._perbarui_status()
        self._tulis(self.hasil, "")
        self._log("ulang", "navigasi", None, "pilihan dikosongkan")

    # ===================================================== navigasi
    def _hitung(self, mode):
        fungsi = {"urutan": rute_sesuai_urutan, "greedy": rute_greedy,
                  "optimal": rute_optimal}[mode]
        t0 = perf_counter()
        hasil = fungsi(self.G, self.jemput, self.antar)
        return hasil, (perf_counter() - t0) * 1000

    def _jalankan(self, mode):
        try:
            hasil, ms = self._hitung(mode)
        except ValueError as e:
            messagebox.showerror("Tidak bisa dijalankan", str(e))
            return
        self._bersihkan_overlay()
        warna = WARNA[hasil.mode]
        for s in hasil.segmen:
            self._gambar_jalur(s["jalur"], warna, 6)
        nomor = {sid: str(i) for i, sid in enumerate(hasil.urutan[1:], 1)}
        self._perbarui_penanda(nomor)
        self._tulis(self.hasil, self._format_rute(hasil))
        self._log(mode, hasil.mode, ms, "total {:.2f} km, urutan {}".format(
            hasil.total, " > ".join(self.G.nama(s) for s in hasil.urutan)))

    def _format_rute(self, h):
        n = self.G.nama
        baris = ["[{}]".format(h.mode.upper()), ""]
        baris.append("Urutan kunjungan:")
        baris.append("  J " + n(h.urutan[0]))
        for i, sid in enumerate(h.urutan[1:], 1):
            baris.append("  {} {}".format(i, n(sid)))
        baris.append("")
        for i, s in enumerate(h.segmen, 1):
            baris.append("Segmen {}: {} -> {} = {:.2f} km".format(i, n(s["dari"]), n(s["ke"]), s["km"]))
            jalur = s["jalur"]
            for j in range(len(jalur) - 1):
                baris.append("    ruas {} -> {} : {:.2f} km".format(
                    n(jalur[j]), n(jalur[j + 1]), self.G.bobot(jalur[j], jalur[j + 1])))
        if h.catatan:
            baris.append("")
            baris.append("Keputusan:")
            for c in h.catatan:
                baris.append("  - " + c)
        baris.append("")
        baris.append("JARAK TOTAL: {:.2f} km".format(h.total))
        return "\n".join(baris)

    def _bandingkan(self):
        try:
            hasil = []
            for mode in ("urutan", "greedy", "optimal"):
                h, ms = self._hitung(mode)
                hasil.append((h, ms))
        except ValueError as e:
            messagebox.showerror("Tidak bisa dijalankan", str(e))
            return
        self._bersihkan_overlay()
        # lebar berbeda supaya garis yang menumpuk tetap terlihat
        for (h, _), lebar in zip(hasil, (12, 7, 3)):
            for s in h.segmen:
                self._gambar_jalur(s["jalur"], WARNA[h.mode], lebar, label=False)
        sudah = set()                  # label km cukup sekali per ruas
        for h, _ in hasil:
            for s in h.segmen:
                for j in range(len(s["jalur"]) - 1):
                    a, b = s["jalur"][j], s["jalur"][j + 1]
                    kunci = (a, b) if a < b else (b, a)
                    if kunci not in sudah:
                        sudah.add(kunci)
                        self._label_ruas(a, b, self._overlay_label)
        self._naikkan_penanda()

        kode = {"Sesuai Urutan": "U", "Greedy": "G", "Optimal (brute force)": "O"}
        tambahan = {}
        for h, _ in hasil:
            for i, sid in enumerate(h.urutan[1:], 1):
                tambahan[sid] = (tambahan.get(sid, "") + " {}{}".format(kode[h.mode], i)).strip()
        self._perbarui_penanda(teks_tambahan={k: "[" + v + "]" for k, v in tambahan.items()})

        n = self.G.nama
        u, g, o = hasil[0][0], hasil[1][0], hasil[2][0]
        baris = ["[BANDINGKAN]", "",
                 "Garis: biru tebal = Sesuai Urutan, oranye = Greedy, hijau tipis = Optimal",
                 "Label penanda: U = urutan Sesuai Urutan, G = Greedy, O = Optimal", "",
                 "{:<24}{:>10}  {}".format("Cara", "Total", "Urutan")]
        for h, ms in hasil:
            baris.append("{:<24}{:>7.2f} km  {}".format(
                h.mode, h.total, " > ".join(n(s) for s in h.urutan[1:])))
        baris.append("")

        def selisih(a, b):
            if a.total - b.total < 1e-9:
                return "sama dengan optimal"
            return "lebih panjang {:.2f} km ({:.1f}%) dari optimal".format(
                a.total - b.total, (a.total - b.total) / b.total * 100)

        baris.append("Sesuai Urutan : " + selisih(u, o))
        baris.append("Greedy        : " + selisih(g, o))
        baris.append("")
        if g.total - o.total > 1e-9:
            baris.append("Greedy TIDAK optimal di kasus ini: memilih yang terdekat sekarang")
            baris.append("bisa memaksa perjalanan jauh di akhir.")
        else:
            baris.append("Di kasus ini pilihan lokal greedy kebetulan juga optimal global.")
        baris.append("")
        baris.append("Keputusan greedy:")
        for c in g.catatan:
            baris.append("  - " + c)
        self._tulis(self.hasil, "\n".join(baris))
        self._log("bandingkan", "navigasi", sum(ms for _, ms in hasil),
                  "U {:.2f} | G {:.2f} | O {:.2f} km".format(u.total, g.total, o.total))

    # ===================================================== dijkstra
    def _dijkstra_mulai(self):
        if self.jemput is None:
            messagebox.showinfo("Dijkstra", "Pilih titik jemput dulu di tab Navigasi.")
            return
        self._bersihkan_overlay()
        t0 = perf_counter()
        jarak, parent, langkah = dijkstra(self.G, self.jemput, catat_langkah=True)
        ms = (perf_counter() - t0) * 1000
        self._dj = {"jarak": jarak, "parent": parent, "langkah": langkah, "i": 0}
        for t in (self.tabel_dj, self.tabel_jarak):
            t.delete(*t.get_children())
        self._perbarui_penanda(nomor={}, teks_tambahan={s: "(inf)" for s in self.G.simpul()})
        self._log("dijkstra", "dijkstra", ms, "sumber {}, {} iterasi".format(
            self.G.nama(self.jemput), len(langkah)))

    def _dijkstra_maju(self):
        if self._dj is None:
            self._dijkstra_mulai()
            if self._dj is None:
                return
        dj = self._dj
        if dj["i"] >= len(dj["langkah"]):
            self._hentikan_animasi()
            return
        L = dj["langkah"][dj["i"]]
        dj["i"] += 1
        n = self.G.nama
        rel = []
        for v, d, w, baru, lama in L["relaksasi"]:
            rel.append("{}: {:.2f}+{:.2f}={:.2f} < {}".format(
                n(v), d, w, baru, "inf" if lama == INF else "{:.2f}".format(lama)))
        self.tabel_dj.insert("", "end", values=(
            L["iterasi"], "{} ({:.2f})".format(n(L["kunci"]), L["d"]),
            " | ".join(rel) if rel else "-"))
        self.tabel_dj.see(self.tabel_dj.get_children()[-1])

        terkunci = [x["kunci"] for x in dj["langkah"][:dj["i"]]]
        teks = {}
        for s, d in L["jarak"].items():
            teks[s] = "(inf)" if d == INF else "({:.2f})".format(d)
        for sid, m in self.penanda.items():
            if sid == L["kunci"]:
                m.change_icon(self._ikon(WARNA["aktif"], str(L["iterasi"]), 30))
            elif sid in terkunci:
                m.change_icon(self._ikon(WARNA["kunci"], str(terkunci.index(sid) + 1), 28))
            m.set_text("{} {}".format(n(sid), teks[sid]))
            m.draw()
        # gambar sisi parent simpul yang baru dikunci
        u = L["kunci"]
        p = dj["parent"].get(u)
        if p is not None:
            self._gambar_jalur([p, u], WARNA["pohon"], 5, label=False)

        if dj["i"] == len(dj["langkah"]):
            self.tabel_jarak.delete(*self.tabel_jarak.get_children())
            for sid in sorted(self.G.simpul(), key=lambda s: dj["jarak"][s]):
                par = dj["parent"].get(sid)
                self.tabel_jarak.insert("", "end", values=(
                    n(sid), "{:.2f}".format(dj["jarak"][sid]), n(par) if par else "-",
                    " > ".join(n(x) for x in bangun_jalur(dj["parent"], sid))))
            self._log("dijkstra_selesai", "dijkstra", None, "semua simpul terkunci")

    def _dijkstra_putar(self):
        if self._dj is None or self._dj["i"] >= len(self._dj["langkah"]):
            self._dijkstra_mulai()
            if self._dj is None:
                return

        def tick():
            if self._dj is None or self._dj["i"] >= len(self._dj["langkah"]):
                self._animasi = None
                return
            self._dijkstra_maju()
            self._animasi = self.after(700, tick)
        tick()

    def _hentikan_animasi(self):
        if self._animasi:
            self.after_cancel(self._animasi)
            self._animasi = None

    # ===================================================== graph
    def _awal_traversal(self, judul):
        if self.jemput is None:
            messagebox.showinfo(judul, "Pilih titik jemput dulu di tab Navigasi.")
            return None
        self._bersihkan_overlay()
        return self.jemput

    def _bfs(self):
        s = self._awal_traversal("BFS")
        if s is None:
            return
        t0 = perf_counter()
        urutan, lapis, langkah = bfs(self.G, s)
        ms = (perf_counter() - t0) * 1000
        n = self.G.nama
        for v in urutan[1:]:            # pohon BFS: sisi dari simpul lapis sebelumnya
            for x, _ in self.G.tetangga(v):
                if lapis[x] == lapis[v] - 1:
                    self._gambar_jalur([x, v], WARNA["pohon"], 4, label=False)
                    break
        self._perbarui_penanda(nomor={v: str(i) for i, v in enumerate(urutan, 1)},
                               teks_tambahan={v: "(lapis {})".format(lapis[v]) for v in urutan})
        baris = ["[BFS dari {}]".format(n(s)), ""]
        for i, L in enumerate(langkah, 1):
            baris.append("{:>2}. dequeue {}  (lapis {})".format(i, n(L["dequeue"]), lapis[L["dequeue"]]))
            baris.append("    tetangga baru : " + (", ".join(n(x) for x in L["baru"]) or "-"))
            baris.append("    isi queue     : " + (", ".join(n(x) for x in L["queue"]) or "kosong"))
        baris += ["", "Urutan kunjungan: " + " > ".join(n(v) for v in urutan),
                  "Lapis = jumlah ruas minimum dari titik jemput (BFS tidak melihat bobot km)."]
        self._tulis(self.hasil_graf, "\n".join(baris))
        self._log("bfs", "traversal", ms, " > ".join(n(v) for v in urutan))

    def _dfs(self):
        s = self._awal_traversal("DFS")
        if s is None:
            return
        t0 = perf_counter()
        urutan, langkah = dfs_iteratif(self.G, s)
        ms = (perf_counter() - t0) * 1000
        sama = urutan == dfs_rekursif(self.G, s)
        n = self.G.nama
        for i in range(1, len(urutan)):   # garis ke simpul sebelumnya yang bertetangga
            v = urutan[i]
            for j in range(i - 1, -1, -1):
                if self.G.bobot(urutan[j], v) is not None:
                    self._gambar_jalur([urutan[j], v], WARNA["pohon"], 4, label=False)
                    break
        self._perbarui_penanda(nomor={v: str(i) for i, v in enumerate(urutan, 1)})
        baris = ["[DFS dari {}] (stack eksplisit, puncak stack di kanan)".format(n(s)), ""]
        for i, L in enumerate(langkah, 1):
            baris.append("{:>2}. pop {}".format(i, n(L["pop"])))
            baris.append("    isi stack : " + (", ".join(n(x) for x in L["stack"]) or "kosong"))
        baris += ["", "Urutan kunjungan: " + " > ".join(n(v) for v in urutan),
                  "Sama dengan versi rekursif: {}".format("ya" if sama else "tidak")]
        self._tulis(self.hasil_graf, "\n".join(baris))
        self._log("dfs", "traversal", ms, " > ".join(n(v) for v in urutan))

    def _prim(self):
        s = self._awal_traversal("MST")
        if s is None:
            return
        t0 = perf_counter()
        mst, total = prim(self.G, s)
        ms = (perf_counter() - t0) * 1000
        n = self.G.nama
        for u, v, _ in mst:
            self._gambar_jalur([u, v], WARNA["mst"], 6, label=True)
        self._perbarui_penanda(nomor={})
        semua = sum(w for _, _, w in self.G.semua_sisi())
        baris = ["[MST Prim dari {}]".format(n(s)), "",
                 "{:<4}{:<40}{:>8}{:>10}".format("#", "sisi dipilih", "km", "total")]
        jalan = 0.0
        for i, (u, v, w) in enumerate(mst, 1):
            jalan += w
            baris.append("{:<4}{:<40}{:>8.2f}{:>10.2f}".format(i, n(u) + " - " + n(v), w, jalan))
        baris += ["", "{} sisi (= V - 1), total {:.2f} km dari {:.2f} km seluruh jalan.".format(
            len(mst), total, semua),
            "MST meminimalkan total jaringan, BUKAN jarak dari satu sumber (beda dengan Dijkstra)."]
        self._tulis(self.hasil_graf, "\n".join(baris))
        self._log("prim", "traversal", ms, "total MST {:.2f} km".format(total))

    def _info_graf(self):
        G, n = self.G, self.G.nama
        baris = ["[ADJACENCY LIST]  V = {}, E = {}".format(G.jumlah_simpul(), G.jumlah_sisi()), ""]
        for u in G.simpul():
            baris.append("{} ({}):".format(n(u), len(G.tetangga(u))))
            baris.append("    " + ", ".join("{} {:.2f}".format(n(v), w) for v, w in G.tetangga(u)))
        self._tulis(self.hasil_graf, "\n".join(baris))

    # ===================================================== util
    def _tulis(self, widget, teks):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        for i, baris in enumerate(teks.split("\n")):
            tag = ()
            if i == 0 and baris.startswith("["):
                tag = ("judul",)
            elif baris.startswith("JARAK TOTAL"):
                tag = ("total",)
            widget.insert("end", baris + "\n", tag)
        widget.configure(state="disabled")

    def _log(self, perintah, modul, ms, pesan):
        waktu = "" if ms is None else "{:.2f} ms".format(ms)
        teks = "> {:<18} {:<60} [{}] {}\n".format(perintah, pesan, modul, waktu)
        self.log.configure(state="normal")
        self.log.insert("end", teks)
        self.log.see("end")
        self.log.configure(state="disabled")
