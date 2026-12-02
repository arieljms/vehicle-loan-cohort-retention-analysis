WITH cohort AS (
    SELECT
        strftime('%Y-%m', disbursal_date)     AS cohort,
        COUNT(*)                              AS pinjaman,
        SUM(loan_default)                     AS default_akun,
        SUM(disbursed_amount)                 AS nilai,
        SUM(disbursed_amount * loan_default)  AS nilai_default
    FROM loans
    GROUP BY strftime('%Y-%m', disbursal_date)
),
tingkat AS (
    SELECT
        *,
        100.0 * default_akun / pinjaman          AS default_persen,
        100.0 - 100.0 * default_akun / pinjaman  AS retensi_persen
    FROM cohort
)
SELECT
    cohort,
    pinjaman,
    default_akun,
    ROUND(default_persen, 2)                                              AS default_persen,
    ROUND(retensi_persen, 2)                                              AS retensi_persen,
    ROUND(retensi_persen - LAG(retensi_persen) OVER (ORDER BY cohort), 2) AS perubahan_retensi_pp,
    ROUND(100.0 * pinjaman / SUM(pinjaman) OVER (), 1)                    AS porsi_pinjaman_persen,
    ROUND(100.0 * default_akun / SUM(default_akun) OVER (), 1)            AS porsi_default_persen,
    ROUND(100.0 * nilai_default / nilai, 2)                               AS default_nilai_persen
FROM tingkat
ORDER BY cohort;
