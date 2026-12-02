import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
DATA_DIR = AKAR / "dashboard" / "data"
KOMPONEN = {"branch_id": 1.0, "kelompok_ltv": 1.0, "kelompok_skor": 1.0, "jendela": 0.25}
PENARIK = 300
KAPASITAS = 0.10
NAMA_COHORT = {201808: "Agu 2018", 201809: "Sep 2018", 201810: "Okt 2018"}
BAND = [
    (1, "P1 - hubungi dulu", "5% teratas skor prioritas di cohort-nya"),
    (2, "P2 - hubungi berikutnya", "Peringkat 5-10% di cohort-nya"),
    (3, "Pantau", "Risiko di atas rata-rata riwayat, tetapi di luar 10% teratas"),
    (4, "Rutin", "Risiko di bawah atau sama dengan rata-rata riwayat"),
    (5, "Belum diskor", "Cohort Agustus: belum ada riwayat untuk menghitung skor"),
]
METRIK = ["pinjaman", "default_akun", "nilai_inr", "nilai_default_inr", "ltv_x100_total", "nilai_terskor_inr", "nilai_berisiko_inr"]


def logit(p):
    return np.log(p / (1 - p))


def muat():
    df = pd.read_csv(AKAR / "data" / "processed" / "loans_clean.csv", parse_dates=["disbursal_date"],
                     usecols=["unique_id", "disbursal_date", "branch_id", "employment_type", "disbursed_amount", "ltv",
                              "perform_cns_score", "cns_score_status", "loan_default"])
    df["cohort_key"] = df["disbursal_date"].dt.year * 100 + df["disbursal_date"].dt.month
    df["jendela"] = pd.cut(df["disbursal_date"].dt.day, [0, 10, 20, 31], labels=False)
    df["kelompok_ltv"] = pd.cut(df["ltv"], [0, 60, 70, 75, 80, 85, 100], labels=False)
    pita = pd.cut(df["perform_cns_score"], [299, 300, 520, 600, 650, 705, 890], labels=False).astype(object)
    df["kelompok_skor"] = pita.where(df["cns_score_status"] == "Scored", df["cns_score_status"]).astype(str)
    return df


def beri_skor(riwayat, target):
    dasar = riwayat["loan_default"].mean()
    z = pd.Series(logit(dasar), index=target.index)
    for kolom, bobot in KOMPONEN.items():
        g = riwayat.groupby(kolom)["loan_default"].agg(["sum", "size"])
        poin = logit((g["sum"] + PENARIK * dasar) / (g["size"] + PENARIK)) - logit(dasar)
        z = z + bobot * target[kolom].map(poin).fillna(0)
    h = target[["unique_id", "disbursed_amount"]].copy()
    h["peluang"] = 1 / (1 + np.exp(-z))
    h["nilai_berisiko"] = h["peluang"] * h["disbursed_amount"]
    h["berisiko"] = h["peluang"] > dasar
    urut = h.sort_values(["berisiko", "nilai_berisiko", "unique_id"], ascending=[False, False, True]).index
    h["peringkat"] = pd.Series(np.arange(1, len(h) + 1), index=urut)
    n = int(len(h) * KAPASITAS)
    h["band_key"] = np.select([h["peringkat"] <= n // 2, h["peringkat"] <= n, h["berisiko"]], [1, 2, 3], default=4)
    return h


def susun_fakta():
    df = muat()
    df["band_key"], df["nilai_berisiko_inr"] = 5, 0.0
    for bulan in (201809, 201810):
        h = beri_skor(df[df["cohort_key"] < bulan], df[df["cohort_key"] == bulan])
        df.loc[h.index, "band_key"] = h["band_key"]
        df.loc[h.index, "nilai_berisiko_inr"] = h["nilai_berisiko"]
        if bulan == 201810:
            resmi = pd.read_csv(AKAR / "outputs" / "priority_list.csv")
            hitung = h[h["band_key"] <= 2].sort_values("peringkat")
            if hitung["unique_id"].tolist() != resmi["unique_id"].tolist() or ("P" + hitung["band_key"].astype(str)).tolist() != resmi["tingkat"].tolist():
                sys.exit("Skor Oktober tidak sama dengan outputs/priority_list.csv: jalankan ulang notebook 03.")
            print("Skor Oktober sama persis dengan priority_list.csv (urutan dan tingkat)")
    df["pinjaman"] = 1
    df["default_akun"] = df["loan_default"]
    df["nilai_inr"] = df["disbursed_amount"]
    df["nilai_default_inr"] = df["disbursed_amount"] * df["loan_default"]
    df["ltv_x100_total"] = (df["ltv"] * 100).round().astype("int64")
    df["nilai_terskor_inr"] = df["disbursed_amount"].where(df["band_key"] < 5, 0)
    fakta = df.groupby(["cohort_key", "branch_id", "employment_type", "band_key"])[METRIK].sum().round().astype("int64").reset_index()
    if (fakta["pinjaman"].sum(), fakta["default_akun"].sum()) != (len(df), df["loan_default"].sum()):
        sys.exit("Total agregat tidak sama dengan data bersih.")
    return fakta


def susun_dimensi(fakta):
    status = pd.read_csv(AKAR / "outputs" / "04_02_branch_ranking.csv").set_index("branch_id")["status"]
    cabang = pd.DataFrame({"branch_id": sorted(fakta["branch_id"].unique())})
    cabang["cabang"] = "Cabang " + cabang["branch_id"].astype(str)
    cabang["status_cabang"] = cabang["branch_id"].map(status)
    cohort = pd.DataFrame([(k, v) for k, v in NAMA_COHORT.items()], columns=["cohort_key", "cohort"])
    band = pd.DataFrame(BAND, columns=["band_key", "band", "keterangan"])
    pekerjaan = pd.DataFrame({"employment_type": ["Salaried", "Self employed", "Unknown"],
                              "pekerjaan": ["Karyawan", "Wiraswasta", "Tidak diketahui"], "urutan": [1, 2, 3]})
    assert set(fakta["employment_type"]) == set(pekerjaan["employment_type"]) and cabang.notna().all().all()
    return {"dim_cohort": cohort, "dim_cabang": cabang, "dim_band": band, "dim_pekerjaan": pekerjaan}


def ukuran(d, semua):
    terskor = d[d["band_key"] < 5]
    daftar = d[d["band_key"] <= 2]
    bagi = lambda a, b, k=1: round(float(a) / float(b) * k, 2) if b else None
    ews = bagi(d["nilai_berisiko_inr"].sum(), d["nilai_terskor_inr"].sum(), 100)
    ews_semua = float(semua["nilai_berisiko_inr"].sum()) / float(semua["nilai_terskor_inr"].sum()) * 100 if semua["nilai_terskor_inr"].sum() else None
    ews_penuh = float(d["nilai_berisiko_inr"].sum()) / float(d["nilai_terskor_inr"].sum()) * 100 if d["nilai_terskor_inr"].sum() else None
    return {
        "Jumlah Pinjaman": int(d["pinjaman"].sum()), "Jumlah Default": int(d["default_akun"].sum()),
        "Default Rate (%)": bagi(d["default_akun"].sum(), d["pinjaman"].sum(), 100),
        "Retensi Cicilan Pertama (%)": bagi(d["pinjaman"].sum() - d["default_akun"].sum(), d["pinjaman"].sum(), 100),
        "Jumlah Cohort": int(d["cohort_key"].nunique()),
        "Rata-rata LTV (%)": bagi(d["ltv_x100_total"].sum(), d["pinjaman"].sum(), 0.01),
        "Early Warning Score": ews, "EWS Indeks": bagi(ews_penuh, ews_semua, 100) if ews_penuh else None,
        "Default Aktual per 100 INR": bagi(terskor["nilai_default_inr"].sum(), terskor["nilai_inr"].sum(), 100),
        "Pinjaman Prioritas": int(daftar["pinjaman"].sum()) if len(daftar) else None,
        "Default di Daftar (%)": bagi(daftar["default_akun"].sum(), daftar["pinjaman"].sum(), 100),
        "Nilai Default Tertangkap (%)": bagi(daftar["nilai_default_inr"].sum(), terskor["nilai_default_inr"].sum(), 100),
        "Nilai Berisiko (juta INR)": bagi(d["nilai_berisiko_inr"].sum(), 1e6) if len(terskor) else None,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fakta = susun_fakta()
    tabel = {"fact_portofolio": fakta, **susun_dimensi(fakta)}
    for nama, t in tabel.items():
        t.to_csv(DATA_DIR / f"{nama}.csv", index=False, encoding="utf-8")
        print(f"Tersimpan: dashboard/data/{nama}.csv ({len(t)} baris)")
    okt = fakta[fakta["cohort_key"] == 201810]
    skenario = {
        "Tanpa filter": (fakta, fakta),
        "Cohort Agu 2018": (fakta[fakta["cohort_key"] == 201808],) * 2,
        "Cohort Sep 2018": (fakta[fakta["cohort_key"] == 201809],) * 2,
        "Cohort Okt 2018": (okt, okt),
        "Cohort Okt 2018 + Cabang 36": (okt[okt["branch_id"] == 36], okt),
        "Cohort Okt 2018 + Cabang 36 + Wiraswasta": (okt[(okt["branch_id"] == 36) & (okt["employment_type"] == "Self employed")], okt),
    }
    cek = pd.DataFrame({k: pd.Series(ukuran(d, s), dtype=object) for k, (d, s) in skenario.items()})
    cek.index.name = "measure"
    cek.where(cek.notna(), "(kosong)").to_csv(AKAR / "dashboard" / "expected_values.csv", encoding="utf-8")
    print("\n" + cek.to_string())


if __name__ == "__main__":
    main()
