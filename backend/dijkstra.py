"""Dijkstra: jalur terpendek berbobot dari satu sumber (materi pertemuan 13).

Mengikuti pseudocode slide:
    1 jarak[v] <- inf ; jarak[s] <- 0
    2 pq <- priority queue berisi (0, s)
    3 selama pq tidak kosong:
    4     (d, u) <- ambil_min(pq)
    5     jika d > jarak[u]: lewati          # entri usang
    6     untuk setiap (v, w) tetangga u:
    7         jika jarak[u] + w < jarak[v]:  # relaksasi
    8             jarak[v] <- jarak[u] + w
    9             parent[v] <- u
   10             sisipkan (jarak[v], v) ke pq

Kompleksitas O((V + E) log V) dengan min-heap. Syarat: bobot >= 0.
"""

import heapq

INF = float("inf")


def dijkstra(G, s, catat_langkah=False):
    """Kembalikan (jarak, parent, langkah).

    langkah hanya diisi bila catat_langkah=True. Isinya satu entri per
    simpul yang DIKUNCI (diambil dari heap dan bukan entri usang):
        {"iterasi", "kunci", "d", "jarak" (salinan), "relaksasi" (list tuple)}
    Ini sama dengan "Tabel Jarak per Iterasi" di slide 13.
    """
    jarak = {v: INF for v in G.simpul()}
    jarak[s] = 0
    parent = {s: None}
    pq = [(0, s)]
    langkah = []
    terkunci = set()
    iterasi = 0

    while pq:
        d, u = heapq.heappop(pq)
        if d > jarak[u]:
            continue                      # entri usang, sudah ada yang lebih baik
        if u in terkunci:
            continue
        terkunci.add(u)
        iterasi += 1

        relaksasi = []
        for v, w in G.tetangga(u):
            if d + w < jarak[v]:
                lama = jarak[v]
                jarak[v] = d + w
                parent[v] = u
                heapq.heappush(pq, (jarak[v], v))
                if catat_langkah:
                    # (simpul, jarak[u], bobot, jarak baru, jarak lama)
                    relaksasi.append((v, d, w, jarak[v], lama))

        if catat_langkah:
            langkah.append({
                "iterasi": iterasi,
                "kunci": u,
                "d": d,
                "jarak": dict(jarak),
                "relaksasi": relaksasi,
            })

    return jarak, parent, langkah


def bangun_jalur(parent, tujuan):
    """Rekonstruksi jalur: telusuri parent mundur dari tujuan, lalu balik."""
    if tujuan not in parent:
        return []                         # tidak terjangkau
    jalur = []
    x = tujuan
    while x is not None:
        jalur.append(x)
        x = parent[x]
    jalur.reverse()
    return jalur


def jalur_terpendek(G, a, b):
    """Jalur terpendek a -> b dan panjangnya (km)."""
    jarak, parent, _ = dijkstra(G, a)
    return bangun_jalur(parent, b), jarak[b]
