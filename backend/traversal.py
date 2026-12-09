"""BFS, DFS (pertemuan 12) dan MST Prim (pertemuan 13) untuk fitur KREASI.

Urutan tetangga mengikuti urutan sisi di jalan.csv, jadi hasilnya
deterministik dan bisa ditrace manual saat demo.
"""

import heapq
from collections import deque


def bfs(G, s):
    """Selapis demi selapis dengan queue.

    Tandai saat MASUK queue (bukan saat keluar) supaya tidak masuk dua kali.
    Mengembalikan (urutan, lapis, langkah). lapis[v] = jumlah sisi minimum
    dari s; langkah = isi queue tiap dequeue (untuk tabel seperti slide).
    """
    dikunjungi = {s}
    lapis = {s: 0}
    q = deque([s])
    urutan = []
    langkah = []
    while q:
        u = q.popleft()
        urutan.append(u)
        baru = []
        for v, _ in G.tetangga(u):
            if v not in dikunjungi:
                dikunjungi.add(v)
                lapis[v] = lapis[u] + 1
                q.append(v)
                baru.append(v)
        langkah.append({"dequeue": u, "baru": baru, "queue": list(q)})
    return urutan, lapis, langkah


def dfs_rekursif(G, s):
    """Sedalam mungkin lalu mundur (backtrack lewat call stack)."""
    dikunjungi = set()
    urutan = []

    def kunjungi(u):
        dikunjungi.add(u)
        urutan.append(u)
        for v, _ in G.tetangga(u):
            if v not in dikunjungi:
                kunjungi(v)

    kunjungi(s)
    return urutan


def dfs_iteratif(G, s):
    """Versi stack eksplisit. Tetangga di-push terbalik agar urutannya sama
    dengan versi rekursif. langkah = isi stack setiap kali pop."""
    dikunjungi = set()
    urutan = []
    langkah = []
    stack = [s]
    while stack:
        u = stack.pop()
        if u in dikunjungi:
            continue
        dikunjungi.add(u)
        urutan.append(u)
        tetangga = G.tetangga(u)
        for i in range(len(tetangga) - 1, -1, -1):
            v = tetangga[i][0]
            if v not in dikunjungi:
                stack.append(v)
        langkah.append({"pop": u, "stack": list(stack)})
    return urutan, langkah


def prim(G, s):
    """MST Prim: tumbuh dari s, selalu ambil sisi termurah ke luar pohon.

    Sangat mirip Dijkstra, bedanya kunci heap = bobot SISI, bukan jarak
    total dari sumber. O(E log V).
    """
    dalam = {s}
    pq = [(w, s, v) for v, w in G.tetangga(s)]
    heapq.heapify(pq)
    mst, total = [], 0.0
    while pq:
        w, u, v = heapq.heappop(pq)
        if v in dalam:
            continue                       # sisi ini akan membuat siklus
        dalam.add(v)
        mst.append((u, v, w))
        total += w
        for x, w2 in G.tetangga(v):
            if x not in dalam:
                heapq.heappush(pq, (w2, v, x))
    return mst, total
