# Proyek 2: Aplikasi Navigasi Multi Tujuan

**Struktur Data dan Analisa Algoritma (EC234303)**, Departemen Teknik Komputer ITS
Nama: Benjamin Sampurna · NRP: 5024251023

Satu kurir, satu titik jemput, beberapa titik antar. Aplikasi menjawab dua pertanyaan:
**lewat jalan mana**, dan **titik mana yang didatangi lebih dulu**. Mirip fitur multi tujuan di Grab/Gojek.

Peta memakai OpenStreetMap dan berisi 27 lokasi di Surabaya, dari kawasan ITS dan Keputih sampai Unair, RSUD Dr. Soetomo, Tunjungan Plaza, dan Kenjeran, yang terhubung 49 ruas jalan. MERR digambar sebagai ruas jalan panjang di selatan dengan dua titik (Semolowaru dan Medokan), karena berupa jalan, bukan satu tempat.

---

## 1. Cara menjalankan

Butuh Python 3.11+ dengan Tkinter (sudah termasuk di installer Python Windows/macOS).

```bash
pip install -r requirements.txt
python app.py
```

Jalankan pengujian logika tanpa membuka UI:

```bash
python -m unittest test_project.py -v
```

Peta latar (tile OSM) butuh internet. Tanpa internet, latar peta kosong, tetapi graf, rute, dan semua algoritma tetap berjalan.

## 2. Simulasi singkat

**Video contoh simulasi:** [Tonton di Google Drive](LINK_GOOGLE_DRIVE_DI_SINI)

Langkah yang ditunjukkan di video:

1. Klik **PENS** sebagai titik jemput, lalu klik **Asrama Haji**, **Hang Tuah**, **Term. Keputih** sebagai titik antar.
2. Tekan **Sesuai Urutan** (5,45 km), lalu **Otomatis (Greedy)** (7,15 km).
3. Tekan **Bandingkan**: ketiga rute digambar bersamaan, dan panel menjelaskan kenapa greedy kalah 1,70 km.
4. Buka tab **Dijkstra (langkah)** lalu tekan **Putar otomatis** untuk melihat simpul dikunci satu per satu.
5. Buka tab **Graph** lalu jalankan **BFS**, **DFS**, dan **MST (Prim)**.

Hasil tiap langkah ada di bagian [Tangkapan layar](#6-tangkapan-layar).

## 3. Struktur folder

```text
navigasi/
├── app.py                 # titik masuk: muat graf, buka jendela
├── requirements.txt       # tkintermapview, Pillow
├── test_project.py        # 11 uji, sebagian dicocokkan dengan tabel di slide
├── data/
│   ├── lokasi.csv         # id, nama, lat, lon   (27 simpul)
│   └── jalan.csv          # dari, ke, km         (49 sisi tak berarah)
├── backend/
│   ├── graf.py            # kelas Graf (adjacency list) + pemuat CSV
│   ├── dijkstra.py        # Dijkstra + rekonstruksi jalur + log per iterasi
│   ├── rute.py            # Sesuai Urutan, Greedy, Optimal (brute force)
│   └── traversal.py       # BFS, DFS (iteratif & rekursif), MST Prim
├── frontend/
│   └── ui.py              # Tkinter + tkintermapview
└── docs/                  # tangkapan layar
```

Backend tidak mengimpor apa pun dari frontend, jadi semua algoritma bisa diuji tanpa UI.

## 4. Arsitektur

```mermaid
flowchart LR
    CSV[(lokasi.csv<br/>jalan.csv)] --> G[Graf<br/>adjacency list]
    G --> D[dijkstra.py]
    D --> R[rute.py<br/>Urutan / Greedy / Optimal]
    G --> T[traversal.py<br/>BFS / DFS / Prim]
    R --> UI[ui.py<br/>peta + panel]
    T --> UI
    D --> UI
    UI -->|klik penanda| R
```

Alur satu kali "Jalankan":

```mermaid
sequenceDiagram
    participant P as Pengguna
    participant UI as ui.py
    participant R as rute.py
    participant D as dijkstra.py
    P->>UI: klik titik jemput + 2..6 titik antar
    P->>UI: tombol Sesuai Urutan / Greedy / Optimal
    UI->>R: rute_xxx(G, jemput, antar)
    loop tiap segmen
        R->>D: dijkstra(G, posisi)
        D-->>R: jarak{}, parent{}
    end
    R-->>UI: HasilRute (urutan, segmen, total)
    UI->>P: garis rute, nomor kunjungan, km tiap ruas, total
```

## 5. Fitur

### Fitur wajib

| Ketentuan | Implementasi |
|---|---|
| Pilih satu titik awal dan lebih dari satu tujuan | Klik penanda: klik pertama jadi titik jemput **J**, klik berikutnya jadi titik antar **1, 2, 3, …** (maks. 6). Klik lagi titik antar untuk membatalkannya. |
| Mode **Sesuai Urutan** | `rute_sesuai_urutan`: tujuan dikunjungi persis sesuai urutan klik. |
| Mode **Otomatis (Greedy)** | `rute_greedy`: dari posisi sekarang selalu ke tujuan terdekat, lalu ulangi. |
| Garis rute di peta | Biru (Sesuai Urutan), oranye (Greedy), hijau (Optimal). |
| Urutan kunjungan | Nomor di dalam penanda + daftar di panel hasil. |
| Jarak tiap ruas dan total | Label km di tengah setiap ruas yang dilewati, rincian per ruas, dan JARAK TOTAL di panel. |

### Kreasi

1. **Optimal (Brute Force) + Bandingkan.** Mencoba semua *k!* urutan tujuan untuk mendapatkan rute terpendek sebenarnya. Tombol **Bandingkan** menggambar ketiga rute sekaligus dan menghitung selisih Sesuai Urutan dan Greedy terhadap optimal. Fitur ini menunjukkan secara konkret bahwa **greedy tidak selalu optimal**.
2. **Animasi langkah Dijkstra.** Tab *Dijkstra (langkah)* menampilkan tabel jarak per iterasi seperti slide pertemuan 13: simpul yang dikunci, relaksasi yang terjadi, lalu tabel akhir jarak, parent, dan jalur. Di peta, simpul berubah hijau saat dikunci dan pohon jalur terpendek tumbuh satu sisi per iterasi.
3. **BFS, DFS, dan MST di graf yang sama.** Tab *Graph* menjalankan BFS (tabel isi queue + lapis), DFS (tabel isi stack, dicek sama dengan versi rekursif), dan MST Prim (sisi terpilih + total). Ada juga tombol *Info graf* yang menampilkan adjacency list.

Panel **COMMAND** di bawah mencatat setiap perintah, modul, dan waktu eksekusinya, sama seperti Project 1.

## 6. Screenshot

Tangkapan layar di bawah diambil tanpa koneksi internet, jadi latar petanya kosong. Screenshot contoh simulasi kasus 

| Sesuai Urutan | Greedy |
|---|---|
| ![](docs/2_urutan.png) | ![](docs/3_greedy.png) |

| Bandingkan | Animasi Dijkstra |
|---|---|
| ![](docs/4_bandingkan.png) | ![](docs/5_dijkstra.png) |

| BFS | MST Prim |
|---|---|
| ![](docs/7_bfs.png) | ![](docs/6_prim.png) |

## 7. Penjelasan algoritma

### 7.1 Representasi graf: adjacency list

```python
G.adj = {"pens": [("mulyosari", 1.12), ("bundaran-its", 0.57), ...], ...}
```

Peta jalan adalah **graf jarang** (rata-rata 3,6 tetangga per simpul), jadi adjacency list (memori O(V + E)) lebih hemat daripada adjacency matrix (O(V²)). Graf **tak berarah**: setiap ruas dicatat di kedua arah (`tambah_sisi`).

### 7.2 Dijkstra, jalan antara dua titik (`backend/dijkstra.py`)

```text
jarak[v] <- inf ; jarak[s] <- 0 ; pq <- {(0, s)}
selama pq tidak kosong:
    (d, u) <- ambil_min(pq)
    jika d > jarak[u]: lewati                 # entri usang
    untuk setiap (v, w) tetangga u:
        jika jarak[u] + w < jarak[v]:         # relaksasi
            jarak[v] <- jarak[u] + w ; parent[v] <- u ; push (jarak[v], v)
```

* Priority queue memakai **min-heap** (`heapq`), sehingga kompleksitasnya **O((V + E) log V)**.
* Jalur direkonstruksi dengan menelusuri `parent` mundur dari tujuan, lalu dibalik.
* Syarat bobot ≥ 0 terpenuhi karena bobotnya jarak.
* Sudah diuji dengan graf contoh slide 13: urutan kunci A, C, B, D, E dan jalur A→C→B→D→E = 10.

### 7.3 Sesuai Urutan

Untuk setiap pasangan berurutan (jemput→T1, T1→T2, …) jalankan Dijkstra dan sambungkan jalurnya. Untuk *k* tujuan, Dijkstra dijalankan *k* kali, jadi **O(k·(V + E) log V)**.

### 7.4 Greedy (nearest neighbour)

```text
posisi <- jemput ; sisa <- semua tujuan
selama sisa tidak kosong:
    jarak <- dijkstra(G, posisi)                  # satu kali, jarak ke SEMUA simpul
    t <- tujuan di sisa dengan jarak[t] terkecil  # pilihan lokal termurah
    tambahkan jalur posisi -> t ; posisi <- t ; hapus t dari sisa
```

* "Terdekat" diukur dengan **jarak jalan hasil Dijkstra, bukan garis lurus**. Garis lurus bisa salah karena dua titik yang berdekatan di peta belum tentu terhubung jalan langsung.
* Satu Dijkstra dari posisi sekarang sudah memberi jarak ke semua tujuan, jadi tiap langkah cukup satu Dijkstra. Totalnya **O(k·(V + E) log V)**.

### 7.5 Optimal dengan brute force (kreasi)

Coba semua permutasi urutan tujuan dengan **rekursi + backtracking**, lalu ambil yang total jaraknya terkecil. Dijkstra dijalankan sekali dari jemput dan dari tiap tujuan (*k*+1 kali), hasilnya disimpan sebagai tabel jarak, sehingga tiap permutasi hanya menjumlahkan *k* angka. Kompleksitasnya **O(k!·k)**, jadi dibatasi 8 tujuan (8! = 40.320).

### 7.6 Kasus greedy gagal

Jemput **PENS**, antar **Asrama Haji, Hang Tuah, Term. Keputih**:

| Cara | Urutan | Total |
|---|---|---|
| Sesuai Urutan | Asrama Haji → Hang Tuah → Term. Keputih | **5,45 km** |
| Greedy | Hang Tuah → Asrama Haji → Term. Keputih | 7,15 km |
| Optimal | Asrama Haji → Hang Tuah → Term. Keputih | **5,45 km** |

Dari PENS, Hang Tuah (1,93 km) hanya **10 meter** lebih dekat daripada Asrama Haji (1,94 km), jadi greedy memilih Hang Tuah. Akibatnya kurir harus bolak-balik ke Asrama Haji di barat, lalu menempuh 3,51 km ke Term. Keputih di timur, sehingga totalnya 1,70 km (31%) lebih panjang. Greedy hanya melihat langkah berikutnya, tidak melihat sisa perjalanan.

### 7.7 BFS, DFS, MST (kreasi)

| | BFS | DFS | Prim |
|---|---|---|---|
| Struktur bantu | queue (`deque`) | stack / rekursi | min-heap |
| Urutan | selapis demi selapis | sedalam mungkin lalu mundur | sisi termurah ke luar pohon |
| Hasil di aplikasi | urutan + lapis (jumlah ruas minimum) | urutan + isi stack tiap langkah | 26 sisi (V−1), total km |
| Kompleksitas | O(V + E) | O(V + E) | O(E log V) |

BFS memberi jalur dengan **jumlah ruas** paling sedikit, bukan km paling pendek. Itulah alasan navigasi memakai Dijkstra. MST meminimalkan **total panjang jaringan**, bukan jarak dari satu sumber, sehingga pohonnya berbeda dari pohon Dijkstra.

## 8. Catatan penting

* **Data peta.** Koordinat 27 lokasi adalah perkiraan. Bobot ruas (`km` di `jalan.csv`) dihitung dari jarak garis lurus (haversine) antara dua lokasi yang dianggap terhubung jalan, karena garis yang digambar juga lurus. Lokasi atau jalan bisa ditambah lewat CSV tanpa mengubah kode.
* **Kenapa memakai `dict`, `heapq`, dan `deque`.** Project 2 membebaskan stack, dan kode di slide pertemuan 12–13 juga memakai ketiganya. Logika algoritmanya (relaksasi, rekonstruksi jalur, greedy, backtracking, BFS/DFS, Prim) tetap ditulis sendiri.
* **Seri jarak di greedy.** Bila dua tujuan sama dekat, yang dipilih adalah yang lebih dulu diklik.
* **Batas tujuan.** UI membatasi 6 titik antar (6! = 720 permutasi untuk brute force), sedangkan backend sanggup sampai 8.

## 9. Kaitan dengan materi EAS

| Materi | Di mana dipakai |
|---|---|
| Graph | `backend/graf.py`, adjacency list berbobot tak berarah |
| Tree | pohon jalur terpendek (parent Dijkstra), pohon BFS/DFS, MST |
| BFS | `traversal.bfs`, tab Graph |
| DFS | `traversal.dfs_iteratif` / `dfs_rekursif`, tab Graph |
| Greedy | `rute.rute_greedy`; Dijkstra dan Prim juga termasuk keluarga greedy |
| Dijkstra | `backend/dijkstra.py`, tab Dijkstra (langkah) |
