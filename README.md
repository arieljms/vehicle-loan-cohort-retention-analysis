# Prioritas Collection Pinjaman Kendaraan: Analisis Cohort & Retensi Pembayaran

Analisis 233.154 pinjaman kendaraan untuk menentukan **customer mana yang paling layak dihubungi duluan** oleh tim collection yang tenaganya terbatas.

## Business Problem

Lebih dari satu dari lima pinjaman gagal membayar cicilan pertama. Tim collection tidak bisa menghubungi semuanya. Project ini mencari cohort pencairan yang paling berisiko, lalu menyusun daftar prioritas yang menggabungkan **risiko gagal bayar** dan **nilai pinjaman**.

## Dataset & Tools

- **Data:** [L&T Vehicle Loan Default Prediction (Kaggle)](https://www.kaggle.com/datasets/mamtadhaker/lt-vehicle-loan-default-prediction), `train.csv`: 233.154 baris × 41 kolom, pinjaman cair Agustus–Oktober 2018, India (INR)
- **Tools:** Python (pandas, numpy, matplotlib), SQLite, Power BI Desktop

Tidak ada baris yang dibuang dan tidak ada nilai yang diisi tebakan. Data kosong (misalnya jenis pekerjaan) dijadikan kategori sendiri.

## Metodologi

| Tahap | Isi | Hasil |
|---|---|---|
| 1. Cleaning & EDA | Cek kualitas data, penanda risiko | [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb) |
| 2. Cohort analysis | Default dan retensi per bulan/minggu pencairan | [`notebooks/02_cohort_analysis.ipynb`](notebooks/02_cohort_analysis.ipynb) |
| 3. Prioritisasi | Skor = perkiraan risiko × nilai pinjaman, diuji di bulan yang belum dilihat | [`notebooks/03_prioritization.ipynb`](notebooks/03_prioritization.ipynb) |
| 4. SQL | Retensi cohort, peringkat cabang, running total | [`sql/`](sql/) |
| 5. Dashboard | KPI, Early Warning Score, filter cabang/cohort/pekerjaan | [`dashboard/`](dashboard/) |

**Definisi.** *Default* = gagal bayar cicilan pertama. *Retensi* = 100% − default. *Nilai* = nilai pencairan awal (`disbursed_amount`), karena data tidak memuat sisa hutang.

## Key Findings

1. **21,71% pinjaman gagal bayar cicilan pertama** (50.611 pinjaman, INR 2,85 miliar).
2. **Oktober 2018 adalah cohort paling berisiko.** Default 23,51% (retensi 76,49%), naik 4,33 pp dari September. Kenaikan ini tidak dijelaskan oleh LTV, harga kendaraan, atau jenis pekerjaan: setelah ketiganya disamakan, kenaikannya tetap.
3. **Cabang adalah pembeda terkuat.** 20 dari 82 cabang memegang 25,6% pinjaman tetapi 33,4% default. Jenis pekerjaan dan umur hanya pembeda lemah.
4. **Daftar prioritas 10% menjangkau 18,0% nilai default.** Skor dibangun dari data Agustus–September, lalu diuji pada 98.364 pinjaman Oktober. Default di daftar 36,8%, dibanding rata-rata 23,5%. *Lift* 1,8x dibanding menghubungi acak.
5. **Beban kerja menumpuk.** 5 cabang memegang 44,5% daftar prioritas, padahal hanya 11,2% pinjaman Oktober.

## Dashboard Preview

Tanpa filter:

![Dashboard tanpa filter](dashboard/dashboard_full.png)

Filter Oktober 2018 + Cabang 36: default 31,39% dan Early Warning Score 26,5, dibanding 23,51% dan 20,1 untuk seluruh Oktober.

![Dashboard dengan filter](dashboard/dashboard_filter_okt_cabang36.png)

**Early Warning Score (EWS)** = dari tiap 100 INR yang dicairkan, berapa INR yang diperkirakan berisiko. Rumusnya memakai cabang, LTV, skor biro, dan nilai pinjaman ([`measures.dax`](dashboard/measures.dax)).

## Business Recommendation

1. **Hubungi 10% teratas daftar prioritas sebelum cicilan pertama jatuh tempo**, mulai dari P1 (5% teratas).
2. **Atur kapasitas petugas per cabang**, terutama cabang 36, 16, 146, 251, dan 10, sebelum daftar dibagikan.
3. **Hitung ulang skor setiap bulan** dengan riwayat terbaru, karena cabang berisiko bisa berganti.
4. **Pantau cohort mingguan sebagai alarm.** Default naik ke 27,52% pada pencairan 29–31 Oktober.
5. **Uji hasilnya**: bandingkan tingkat bayar customer yang dihubungi dengan yang tidak, karena data ini belum memuat hasil penagihan.

## Limitations

- Hanya **cicilan pertama** yang tercatat, jadi tidak ada kurva retensi bulan ke-2, ke-3, dan seterusnya.
- **Nilai pinjaman adalah pencairan awal, bukan sisa hutang.**
- Hanya **3 bulan** data. Kenaikan Oktober belum tentu berulang.
- Skor bisa mengurutkan risiko (AUC 0,610), tetapi **tidak meramal tingkat default**: di Oktober, perkiraannya 2,9–4,8 pp terlalu rendah.
- Kapasitas 10% adalah asumsi; jumlah petugas tidak ada di data.
- Semua temuan adalah **hubungan, bukan sebab-akibat**. Penyebab perbedaan antar cabang tidak tercatat.

## Perbandingan ke Data OJK

OJK mencatat **NPF gross perusahaan pembiayaan di Indonesia 2,51% per Desember 2025**, dikutip dari [Kontan](https://keuangan.kontan.co.id/news/piutang-multifinance-tembus-rp-50827-triliun-npf-naik-pada-januari-2026). Angka 21,71% di project ini jauh lebih tinggi karena ukurannya berbeda: telat bayar cicilan *pertama* pada portofolio India 2018, bukan pembiayaan bermasalah (>90 hari) pada seluruh piutang. Keduanya tidak bisa dibandingkan langsung. Perbandingan ini menunjukkan bahwa telat cicilan pertama jauh lebih sering daripada kredit macet, sehingga follow-up dini punya ruang besar.

## Resume Bullet Point

> Membangun analisis cohort dan retensi pembayaran end-to-end untuk 233.154 pinjaman kendaraan dengan Python, SQL, dan Power BI: menemukan cohort pencairan paling berisiko (Oktober 2018, 23,51% gagal bayar cicilan pertama) dan menyusun skor prioritas collection yang 10% teratasnya menjangkau 18,0% nilai default pada uji out-of-time (lift 1,8x dibanding menghubungi acak).

## Cara Menjalankan Ulang

1. Unduh `train.csv`, `test.csv`, dan `data_dictionary.csv` dari Kaggle ke `data/raw/`.
2. Siapkan Python 3.14:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Jalankan notebook berurutan:
   ```bash
   jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb
   jupyter nbconvert --to notebook --execute --inplace notebooks/02_cohort_analysis.ipynb
   jupyter nbconvert --to notebook --execute --inplace notebooks/03_prioritization.ipynb
   ```
4. Jalankan SQL, lalu siapkan data dashboard:
   ```bash
   python sql/run_queries.py
   python dashboard/prepare_data.py
   ```
5. Buka `dashboard/cohort.pbix` di Power BI Desktop. Kalau lokasi folder berbeda, ubah query `FolderData` di Transform data, lalu **Refresh**.
