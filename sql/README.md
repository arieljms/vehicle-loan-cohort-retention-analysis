# Analisis SQL (SQLite)

Query di folder ini menjawab pertanyaan collection langsung dari database dan sekaligus menjadi **pemeriksaan silang** untuk hasil notebook Python.

**Menjalankan:** `python sql/run_queries.py`, setelah `notebooks/01_eda.ipynb` dan `notebooks/03_prioritization.ipynb` dijalankan. Skrip membangun `data/processed/vehicle_loan.db` (tidak masuk git), menjalankan semua query, lalu menulis hasilnya ke `outputs/04_*`. Gambar `.png` dirender oleh skrip dari hasil eksekusi.

| Berkas | Pertanyaan | Teknik |
|---|---|---|
| `00_schema.sql` | Struktur tabel `loans` dan `priority_list` | Constraint, foreign key, index |
| `01_cohort_retention.sql` | Cohort mana yang paling berisiko? | CTE, `LAG()`, `SUM() OVER ()` |
| `02_branch_ranking.sql` | Cabang mana yang perlu didahulukan? | `RANK()`, `CASE`, skor z |
| `03_running_total_trend.sql` | Bagaimana default menumpuk tiap minggu? | Running total, rata-rata bergerak, `WINDOW` |
| `04_priority_workload.sql` | Di cabang mana beban daftar prioritas? | `LEFT JOIN`, porsi kumulatif |

## Temuan

**1. Oktober adalah cohort dengan retensi cicilan pertama terendah: 76,49%.** Turun 4,33 pp dari September (80,81%). Cohort ini 42,2% pinjaman tetapi 45,7% akun default.
- *Batasan:* hanya tiga cohort dan satu hasil per pinjaman, jadi belum bisa disebut tren jangka panjang atau musiman.

![Retensi cohort](../outputs/04_01_cohort_retention.png)

**2. Peringkat persentase dan peringkat jumlah memberi daftar cabang yang berbeda.** Cabang 251 tertinggi menurut tingkat (34,39%), tetapi cabang 36 paling banyak menyumbang default berlebih (703,8 akun di atas harapan; tingkat 29,68%, peringkat 4). Cabang 97 peringkat 3 menurut tingkat, tetapi hanya peringkat 22 menurut jumlah karena cuma 389 pinjaman. Dari 82 cabang, 20 di atas batas wajar.
- *Batasan:* skor z membandingkan dengan rata-rata keseluruhan dan menganggap pinjaman dalam satu cabang saling bebas. Penyebab perbedaan cabang tidak tercatat.

![Peringkat cabang](../outputs/04_02_branch_ranking.png)

**3. Tingkat default naik di ujung periode.** Rata-rata 3 minggu naik dari 18,65% (minggu 17 September) ke 24,16% (minggu terakhir). Pencairan 22–31 Oktober saja menyumbang 28,1% dari seluruh default, dari 24,3% pinjaman.
- *Batasan:* minggu pertama (5 hari) dan terakhir (3 hari) tidak penuh. Notebook 02 menunjukkan tanggal pencairan berpola di dalam bulan, jadi kenaikan akhir Oktober tidak boleh langsung diteruskan ke November.

![Tren mingguan](../outputs/04_03_running_total_trend.png)

**4. Lima cabang menanggung 44,5% daftar prioritas.** Cabang 36, 16, 146, 251, dan 10. Cabang 36 memegang 11,4% daftar dari 3,5% pinjaman Oktober, dan 39,8% pinjamannya di daftar memang gagal bayar.
- *Batasan:* poin cabang ikut membentuk skor, jadi konsentrasi ini sebagian memang akibat rancangan. Ketepatan dihitung setelah hasil Oktober diketahui.

![Beban prioritas](../outputs/04_04_priority_workload.png)

## Pemeriksaan silang

Jumlah pinjaman dan default dari SQL sama persis dengan notebook: 3 cohort, 82 cabang (termasuk status batas wajar), dan 14 minggu (termasuk running total). Jumlah daftar prioritas per cabang juga sama dengan `priority_list.csv`. Persentase hanya berbeda karena pembulatan.
