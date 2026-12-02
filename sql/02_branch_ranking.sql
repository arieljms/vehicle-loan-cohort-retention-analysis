WITH cabang AS (
    SELECT branch_id, COUNT(*) AS pinjaman, SUM(loan_default) AS default_akun
    FROM loans
    GROUP BY branch_id
),
total AS (
    SELECT 1.0 * SUM(loan_default) / COUNT(*) AS p
    FROM loans
),
hitung AS (
    SELECT
        c.branch_id,
        c.pinjaman,
        c.default_akun,
        t.p,
        1.0 * c.default_akun / c.pinjaman   AS rasio,
        c.default_akun - c.pinjaman * t.p   AS kelebihan,
        (1.0 * c.default_akun / c.pinjaman - t.p)
            / SQRT(t.p * (1 - t.p) / c.pinjaman)  AS z
    FROM cabang AS c
    CROSS JOIN total AS t
)
SELECT
    RANK() OVER (ORDER BY rasio DESC)      AS peringkat_tingkat,
    RANK() OVER (ORDER BY kelebihan DESC)  AS peringkat_kelebihan,
    branch_id,
    pinjaman,
    default_akun,
    ROUND(100 * rasio, 2)                  AS default_persen,
    ROUND(100 * (rasio - p), 2)            AS selisih_rata2_pp,
    ROUND(kelebihan, 1)                    AS kelebihan_default,
    ROUND(z, 1)                            AS z,
    CASE
        WHEN z > 3  THEN 'Di atas batas wajar'
        WHEN z < -3 THEN 'Di bawah batas wajar'
        ELSE 'Wajar'
    END                                    AS status
FROM hitung
ORDER BY peringkat_tingkat, branch_id;
