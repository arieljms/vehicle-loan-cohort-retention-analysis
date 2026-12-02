import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
SQL_DIR, OUTPUT_DIR, PROCESSED_DIR = AKAR / "sql", AKAR / "outputs", AKAR / "data" / "processed"
DB = PROCESSED_DIR / "vehicle_loan.db"
KOLOM_LOANS = ["unique_id", "disbursal_date", "branch_id", "employment_type", "disbursed_amount", "asset_cost",
               "ltv", "cns_score_status", "loan_default"]
KOLOM_PRIORITAS = ["unique_id", "peringkat", "tingkat", "peluang_perkiraan_persen", "nilai_berisiko_inr"]
JUDUL = {
    "01_cohort_retention": "01. Retensi cohort per bulan",
    "02_branch_ranking": "02. Peringkat cabang menurut tingkat default",
    "03_running_total_trend": "03. Running total dan tren mingguan",
    "04_priority_workload": "04. Beban daftar prioritas per cabang",
}
BARIS_GAMBAR = 14
BIRU, TINTA, ABU = "#257de0", "#1a1a1a", "#8c8c8c"


def bangun_database(kon):
    for file in (PROCESSED_DIR / "loans_clean.csv", OUTPUT_DIR / "priority_list.csv"):
        if not file.exists():
            sys.exit(f"{file.name} belum ada: jalankan notebooks/01_eda.ipynb lalu notebooks/03_prioritization.ipynb.")
    loans = pd.read_csv(PROCESSED_DIR / "loans_clean.csv", usecols=KOLOM_LOANS)[KOLOM_LOANS]
    prioritas = pd.read_csv(OUTPUT_DIR / "priority_list.csv", usecols=KOLOM_PRIORITAS)[KOLOM_PRIORITAS]
    kon.executescript((SQL_DIR / "00_schema.sql").read_text(encoding="utf-8"))
    with kon:
        loans.to_sql("loans", kon, if_exists="append", index=False)
        prioritas.to_sql("priority_list", kon, if_exists="append", index=False)
    n, gagal = kon.execute("SELECT COUNT(*), SUM(loan_default) FROM loans").fetchone()
    m = kon.execute("SELECT COUNT(*) FROM priority_list").fetchone()[0]
    if (n, gagal, m) != (len(loans), int(loans["loan_default"].sum()), len(prioritas)):
        sys.exit("Jumlah baris di SQLite tidak cocok dengan file sumber.")
    if kon.execute("PRAGMA foreign_key_check").fetchall():
        sys.exit("Ada pinjaman prioritas yang tidak ada di tabel loans.")
    print(f"Database: {n} pinjaman ({gagal} default), {m} pinjaman prioritas")


def teks(nilai):
    if pd.isna(nilai):
        return "NULL"
    return f"{nilai:g}" if isinstance(nilai, float) else str(nilai)


def gambar(nama, query, hasil):
    baris_query = query.strip().split("\n")
    tampil = hasil.head(BARIS_GAMBAR)
    sel = [list(hasil.columns)] + [[teks(v) for v in baris] for baris in tampil.itertuples(index=False)]
    lebar = [max(len(baris[i]) for baris in sel) for i in range(len(hasil.columns))]
    angka = [pd.api.types.is_numeric_dtype(t) for t in hasil.dtypes]

    def susun(baris):
        return "  ".join(v.rjust(w) if a else v.ljust(w) for v, w, a in zip(baris, lebar, angka))

    tabel = [susun(sel[0]), "  ".join("-" * w for w in lebar)] + [susun(baris) for baris in sel[1:]]
    ket = f"{len(hasil)} baris"
    if len(hasil) > len(tampil):
        ket += f", ditampilkan {len(tampil)} pertama (lengkap di outputs/04_{nama}.csv)"
    isi = [("judul", JUDUL[nama]), ("ket", f"sql/{nama}.sql  |  SQLite {sqlite3.sqlite_version}"), ("kode", "")]
    isi += [("kode", b) for b in baris_query]
    isi += [("kode", ""), ("subjudul", "Hasil")] + [("hasil", b) for b in tabel] + [("ket", ket)]

    gaya = {"judul": (13, TINTA, "bold"), "subjudul": (11, BIRU, "bold"), "ket": (9, ABU, "normal"),
            "kode": (9, "#4a4a4a", "normal"), "hasil": (9, TINTA, "normal")}
    tinggi_baris = 0.19
    lebar_fig = max(max(len(b) for _, b in isi) * 0.0762 + 0.6, 8)
    tinggi_fig = len(isi) * tinggi_baris + 0.55
    fig = plt.figure(figsize=(lebar_fig, tinggi_fig), facecolor="white")
    for i, (jenis, b) in enumerate(isi):
        ukuran, warna, tebal = gaya[jenis]
        huruf = "DejaVu Sans Mono" if jenis in ("kode", "hasil") else "DejaVu Sans"
        fig.text(0.3 / lebar_fig, 1 - (0.4 + i * tinggi_baris) / tinggi_fig, b, fontsize=ukuran, color=warna,
                 weight=tebal, family=huruf, parse_math=False)
    fig.savefig(OUTPUT_DIR / f"04_{nama}.png", dpi=130)
    plt.close(fig)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    DB.unlink(missing_ok=True)
    kon = sqlite3.connect(DB)
    try:
        bangun_database(kon)
        for file in sorted(SQL_DIR.glob("0[1-9]_*.sql")):
            query = file.read_text(encoding="utf-8")
            hasil = pd.read_sql_query(query, kon)
            hasil.to_csv(OUTPUT_DIR / f"04_{file.stem}.csv", index=False, encoding="utf-8")
            gambar(file.stem, query, hasil)
            print(f"\n== {file.name}: {len(hasil)} baris ==\n{hasil.head(20).to_string(index=False)}")
    finally:
        kon.close()


if __name__ == "__main__":
    main()
