"""Tiga cara menyusun rute multi tujuan.

1. Sesuai Urutan   : tujuan dikunjungi persis sesuai urutan klik pengguna.
2. Greedy          : dari posisi sekarang selalu ke tujuan TERDEKAT (jarak
                     jalan hasil Dijkstra, bukan garis lurus), ulangi sampai
                     semua tujuan terkunjungi.
3. Optimal (KREASI): brute force semua permutasi urutan tujuan, ambil total
                     terkecil. Dipakai sebagai pembanding untuk membuktikan
                     bahwa greedy tidak selalu optimal.

Di ketiga cara, jalan antara dua titik berurutan SELALU dicari dengan
Dijkstra. Yang berbeda hanya URUTAN kunjungannya.
"""

from backend.dijkstra import dijkstra, bangun_jalur, INF

BATAS_BRUTE_FORCE = 8   # 8! = 40.320 permutasi, masih instan


class HasilRute:
    def __init__(self, mode, awal):
        self.mode = mode
        self.awal = awal
        self.urutan = [awal]   # titik jemput + tujuan sesuai urutan kunjungan
        self.segmen = []       # tiap segmen: {"dari", "ke", "jalur", "km"}
        self.total = 0.0
        self.catatan = []      # penjelasan keputusan (dipakai greedy/optimal)

    def tambah_segmen(self, dari, ke, jalur, km):
        self.segmen.append({"dari": dari, "ke": ke, "jalur": jalur, "km": km})
        self.urutan.append(ke)
        self.total += km

    def jalur_lengkap(self):
        """Gabungan seluruh jalur segmen tanpa simpul ganda di sambungan."""
        hasil = []
        for s in self.segmen:
            if hasil:
                hasil.extend(s["jalur"][1:])
            else:
                hasil.extend(s["jalur"])
        return hasil


def _cek_input(G, awal, tujuan):
    if awal not in G.adj:
        raise ValueError("Titik jemput tidak dikenal: {}".format(awal))
    if len(tujuan) == 0:
        raise ValueError("Pilih minimal satu titik antar.")
    for t in tujuan:
        if t not in G.adj:
            raise ValueError("Titik antar tidak dikenal: {}".format(t))
        if t == awal:
            raise ValueError("Titik antar tidak boleh sama dengan titik jemput.")


def rute_sesuai_urutan(G, awal, tujuan):
    _cek_input(G, awal, tujuan)
    hasil = HasilRute("Sesuai Urutan", awal)
    posisi = awal
    for t in tujuan:
        jarak, parent, _ = dijkstra(G, posisi)
        if jarak[t] == INF:
            raise ValueError("{} tidak terjangkau dari {}".format(t, posisi))
        hasil.tambah_segmen(posisi, t, bangun_jalur(parent, t), jarak[t])
        posisi = t
    return hasil


def rute_greedy(G, awal, tujuan):
    """Greedy nearest neighbour.

    Setiap langkah: jalankan Dijkstra dari posisi sekarang (sekali jalan
    sudah memberi jarak ke SEMUA simpul), lalu pilih tujuan belum dikunjungi
    yang jaraknya paling kecil. Bila seri, menang yang lebih dulu diklik.
    """
    _cek_input(G, awal, tujuan)
    hasil = HasilRute("Greedy", awal)
    sisa = list(tujuan)
    posisi = awal
    while sisa:
        jarak, parent, _ = dijkstra(G, posisi)
        terpilih = None
        for t in sisa:
            if terpilih is None or jarak[t] < jarak[terpilih]:
                terpilih = t
        if jarak[terpilih] == INF:
            raise ValueError("{} tidak terjangkau dari {}".format(terpilih, posisi))

        kandidat = ", ".join("{} {:.2f} km".format(G.nama(t), jarak[t]) for t in sisa)
        hasil.catatan.append("Dari {}: {} -> pilih {}".format(
            G.nama(posisi), kandidat, G.nama(terpilih)))

        hasil.tambah_segmen(posisi, terpilih, bangun_jalur(parent, terpilih),
                            jarak[terpilih])
        sisa.remove(terpilih)
        posisi = terpilih
    return hasil


def rute_optimal(G, awal, tujuan):
    """Brute force: coba semua permutasi urutan tujuan (k! kemungkinan).

    Supaya cepat, Dijkstra dijalankan sekali dari awal dan dari tiap tujuan
    (k+1 kali), hasilnya disimpan sebagai tabel jarak antar titik penting.
    Permutasi dibangkitkan dengan rekursi + backtracking (pilih, telusuri, batalkan).
    """
    _cek_input(G, awal, tujuan)
    if len(tujuan) > BATAS_BRUTE_FORCE:
        raise ValueError("Brute force dibatasi {} tujuan ({}! permutasi).".format(
            BATAS_BRUTE_FORCE, BATAS_BRUTE_FORCE))

    titik = [awal] + list(tujuan)
    tabel = {}                      # sumber -> (jarak, parent)
    for p in titik:
        jarak, parent, _ = dijkstra(G, p)
        tabel[p] = (jarak, parent)

    terbaik = {"total": INF, "urutan": None}
    dicoba = [0]
    dipakai = [False] * len(tujuan)
    urutan = []

    def coba(posisi, total):
        if len(urutan) == len(tujuan):   # satu permutasi lengkap
            dicoba[0] += 1
            if total < terbaik["total"]:
                terbaik["total"] = total
                terbaik["urutan"] = list(urutan)
            return
        for i in range(len(tujuan)):
            if not dipakai[i]:
                t = tujuan[i]
                dipakai[i] = True
                urutan.append(t)
                coba(t, total + tabel[posisi][0][t])
                urutan.pop()        # backtrack
                dipakai[i] = False

    coba(awal, 0.0)
    if terbaik["urutan"] is None:
        raise ValueError("Ada tujuan yang tidak terjangkau.")

    hasil = HasilRute("Optimal (brute force)", awal)
    posisi = awal
    for t in terbaik["urutan"]:
        jarak, parent = tabel[posisi]
        hasil.tambah_segmen(posisi, t, bangun_jalur(parent, t), jarak[t])
        posisi = t
    hasil.catatan.append("{} permutasi dicoba ({}!), total terkecil dipilih.".format(
        dicoba[0], len(tujuan)))
    hasil.jumlah_permutasi = dicoba[0]
    return hasil
