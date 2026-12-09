"""Proyek 2 - Aplikasi Navigasi Multi Tujuan.

Jalankan:  python app.py
"""
import os

from backend.graf import muat_graf
from frontend.ui import Aplikasi

FOLDER = os.path.dirname(os.path.abspath(__file__))


def main():
    G = muat_graf(os.path.join(FOLDER, "data", "lokasi.csv"),
                  os.path.join(FOLDER, "data", "jalan.csv"))
    Aplikasi(G).mainloop()


if __name__ == "__main__":
    main()
