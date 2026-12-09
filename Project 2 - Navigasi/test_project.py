"""Uji logika tanpa membuka UI:  python -m unittest test_project.py -v

Graf uji diambil dari slide pertemuan 12 & 13 supaya hasilnya bisa
dicocokkan langsung dengan tabel di slide.
"""
import os
import unittest

from backend.graf import Graf, muat_graf
from backend.dijkstra import dijkstra, bangun_jalur, jalur_terpendek
from backend.rute import rute_sesuai_urutan, rute_greedy, rute_optimal
from backend.traversal import bfs, dfs_iteratif, dfs_rekursif, prim

FOLDER = os.path.dirname(os.path.abspath(__file__))


def graf_slide13():
    """A-B 4, A-C 2, B-C 1, B-D 5, C-D 8, C-E 11, D-E 2."""
    g = Graf()
    for s in "ABCDE":
        g.tambah_simpul(s, s, 0, 0)
    for u, v, w in (("A", "B", 4), ("A", "C", 2), ("B", "C", 1), ("B", "D", 5),
                    ("C", "D", 8), ("C", "E", 11), ("D", "E", 2)):
        g.tambah_sisi(u, v, w)
    return g


def graf_slide12():
    """Tak berbobot: A-B, A-C, B-D, C-D, C-E, D-E (bobot 1)."""
    g = Graf()
    for s in "ABCDE":
        g.tambah_simpul(s, s, 0, 0)
    for u, v in (("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("C", "E"), ("D", "E")):
        g.tambah_sisi(u, v, 1)
    return g


class TesDijkstra(unittest.TestCase):
    def test_tabel_slide13(self):
        jarak, parent, langkah = dijkstra(graf_slide13(), "A", catat_langkah=True)
        self.assertEqual(jarak, {"A": 0, "B": 3, "C": 2, "D": 8, "E": 10})
        # urutan kunci sama dengan slide: A(0), C(2), B(3), D(8), E(10)
        self.assertEqual([L["kunci"] for L in langkah], ["A", "C", "B", "D", "E"])

    def test_rekonstruksi_jalur(self):
        jalur, km = jalur_terpendek(graf_slide13(), "A", "E")
        self.assertEqual(jalur, ["A", "C", "B", "D", "E"])
        self.assertEqual(km, 10)

    def test_tak_terjangkau(self):
        g = graf_slide13()
        g.tambah_simpul("Z", "Z", 0, 0)
        jarak, parent, _ = dijkstra(g, "A")
        self.assertEqual(jarak["Z"], float("inf"))
        self.assertEqual(bangun_jalur(parent, "Z"), [])


class TesTraversal(unittest.TestCase):
    def test_bfs_slide12(self):
        urutan, lapis, _ = bfs(graf_slide12(), "A")
        self.assertEqual(urutan, ["A", "B", "C", "D", "E"])
        self.assertEqual(lapis, {"A": 0, "B": 1, "C": 1, "D": 2, "E": 2})

    def test_dfs_slide12(self):
        g = graf_slide12()
        self.assertEqual(dfs_rekursif(g, "A"), ["A", "B", "D", "C", "E"])
        self.assertEqual(dfs_iteratif(g, "A")[0], ["A", "B", "D", "C", "E"])

    def test_prim_slide13(self):
        mst, total = prim(graf_slide13(), "A")
        self.assertEqual(total, 10)
        self.assertEqual(len(mst), 4)          # V - 1


class TesRute(unittest.TestCase):
    def setUp(self):
        self.G = muat_graf(os.path.join(FOLDER, "data", "lokasi.csv"),
                           os.path.join(FOLDER, "data", "jalan.csv"))

    def test_sesuai_urutan_mengikuti_klik(self):
        tujuan = ["term-keputih", "galaxy", "pakuwon"]
        h = rute_sesuai_urutan(self.G, "pens", tujuan)
        self.assertEqual(h.urutan, ["pens"] + tujuan)
        self.assertAlmostEqual(h.total, sum(s["km"] for s in h.segmen))

    def test_greedy_selalu_ke_terdekat(self):
        h = rute_greedy(self.G, "pens", ["asrama-haji", "hang-tuah", "term-keputih"])
        posisi = "pens"
        sisa = ["asrama-haji", "hang-tuah", "term-keputih"]
        for s in h.segmen:
            jarak, _, _ = dijkstra(self.G, posisi)
            self.assertEqual(s["ke"], min(sisa, key=lambda t: jarak[t]))
            sisa.remove(s["ke"])
            posisi = s["ke"]

    def test_greedy_tidak_selalu_optimal(self):
        tujuan = ["asrama-haji", "hang-tuah", "term-keputih"]
        g = rute_greedy(self.G, "pens", tujuan)
        o = rute_optimal(self.G, "pens", tujuan)
        self.assertGreater(g.total, o.total + 1.0)

    def test_optimal_tidak_pernah_kalah(self):
        tujuan = ["unair-c", "pakuwon", "hang-tuah", "galaxy"]
        o = rute_optimal(self.G, "pens", tujuan)
        self.assertEqual(o.jumlah_permutasi, 24)
        for f in (rute_sesuai_urutan, rute_greedy):
            self.assertLessEqual(o.total, f(self.G, "pens", tujuan).total + 1e-9)

    def test_input_salah(self):
        with self.assertRaises(ValueError):
            rute_greedy(self.G, "pens", [])
        with self.assertRaises(ValueError):
            rute_greedy(self.G, "pens", ["pens"])


if __name__ == "__main__":
    unittest.main()
