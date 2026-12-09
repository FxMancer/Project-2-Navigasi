"""Graf berbobot tak berarah dengan adjacency list (materi pertemuan 12).

Representasi sama seperti slide:
    G = {"A": [("B", 4), ("C", 2)], ...}
Setiap simpul menyimpan daftar pasangan (tetangga, bobot).
Memori O(V + E), cocok untuk graf jarang seperti peta jalan.
"""

import csv


class Graf:
    def __init__(self):
        self.adj = {}      # id simpul -> list of (tetangga, km)
        self.info = {}     # id simpul -> (nama, lat, lon)

    # ---------- membangun graf ----------
    def tambah_simpul(self, sid, nama, lat, lon):
        if sid not in self.adj:
            self.adj[sid] = []
        self.info[sid] = (nama, lat, lon)

    def tambah_sisi(self, u, v, km):
        # tak berarah: sisi dicatat di kedua arah
        self.adj[u].append((v, km))
        self.adj[v].append((u, km))

    # ---------- akses ----------
    def simpul(self):
        return list(self.adj.keys())

    def tetangga(self, u):
        return self.adj[u]

    def nama(self, sid):
        return self.info[sid][0]

    def koordinat(self, sid):
        return self.info[sid][1], self.info[sid][2]

    def bobot(self, u, v):
        for x, w in self.adj[u]:
            if x == v:
                return w
        return None

    def semua_sisi(self):
        """Setiap sisi sekali saja (u, v, km)."""
        hasil = []
        sudah = set()
        for u in self.adj:
            for v, w in self.adj[u]:
                kunci = (u, v) if u < v else (v, u)
                if kunci not in sudah:
                    sudah.add(kunci)
                    hasil.append((u, v, w))
        return hasil

    def jumlah_simpul(self):
        return len(self.adj)

    def jumlah_sisi(self):
        return len(self.semua_sisi())


def muat_graf(path_lokasi, path_jalan):
    g = Graf()
    with open(path_lokasi, newline="", encoding="utf-8") as f:
        for baris in csv.DictReader(f):
            g.tambah_simpul(baris["id"], baris["nama"],
                            float(baris["lat"]), float(baris["lon"]))
    with open(path_jalan, newline="", encoding="utf-8") as f:
        for baris in csv.DictReader(f):
            g.tambah_sisi(baris["dari"], baris["ke"], float(baris["km"]))
    return g
