WITH oktober AS (
    SELECT
        l.branch_id,
        COUNT(*)                                           AS pinjaman_okt,
        COUNT(p.unique_id)                                 AS di_daftar,
        SUM(CASE WHEN p.tingkat = 'P1' THEN 1 ELSE 0 END)  AS di_daftar_p1,
        SUM(CASE WHEN p.unique_id IS NOT NULL
                 THEN l.loan_default ELSE 0 END)           AS default_di_daftar,
        COALESCE(SUM(p.nilai_berisiko_inr), 0)             AS nilai_berisiko
    FROM loans AS l
    LEFT JOIN priority_list AS p ON p.unique_id = l.unique_id
    WHERE l.disbursal_date >= '2018-10-01'
      AND l.disbursal_date <  '2018-11-01'
    GROUP BY l.branch_id
)
SELECT
    ROW_NUMBER() OVER urut                                         AS no,
    branch_id,
    pinjaman_okt,
    di_daftar,
    di_daftar_p1,
    ROUND(100.0 * pinjaman_okt / SUM(pinjaman_okt) OVER (), 1)     AS porsi_pinjaman_persen,
    ROUND(100.0 * di_daftar / SUM(di_daftar) OVER (), 1)           AS porsi_daftar_persen,
    ROUND(100.0 * SUM(di_daftar) OVER urut
        / SUM(di_daftar) OVER (), 1)                               AS porsi_daftar_kumulatif_persen,
    ROUND(100.0 * default_di_daftar / NULLIF(di_daftar, 0), 1)     AS default_di_daftar_persen,
    ROUND(nilai_berisiko / 1e6, 2)                                 AS nilai_berisiko_juta_inr
FROM oktober
WINDOW urut AS (
    ORDER BY di_daftar DESC, branch_id
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
)
ORDER BY no;
