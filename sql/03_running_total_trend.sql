WITH minggu AS (
    SELECT
        date(disbursal_date, '-6 days', 'weekday 1')  AS minggu_mulai,
        COUNT(*)                                      AS pinjaman,
        SUM(loan_default)                             AS default_akun
    FROM loans
    GROUP BY date(disbursal_date, '-6 days', 'weekday 1')
),
batas AS (
    SELECT
        date(MIN(disbursal_date), 'start of month')                       AS awal,
        date(MAX(disbursal_date), 'start of month', '+1 month', '-1 day') AS akhir
    FROM loans
),
jendela AS (
    SELECT
        minggu_mulai,
        pinjaman,
        default_akun,
        100.0 * default_akun / pinjaman     AS tingkat,
        ROW_NUMBER() OVER urut              AS urutan,
        SUM(pinjaman)     OVER tiga         AS pinjaman_3,
        SUM(default_akun) OVER tiga         AS default_3,
        SUM(pinjaman)     OVER kumulatif    AS pinjaman_kum,
        SUM(default_akun) OVER kumulatif    AS default_kum,
        SUM(default_akun) OVER ()           AS default_total
    FROM minggu
    WINDOW
        urut      AS (ORDER BY minggu_mulai),
        tiga      AS (ORDER BY minggu_mulai ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),
        kumulatif AS (ORDER BY minggu_mulai ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
)
SELECT
    MAX(j.minggu_mulai, b.awal)                                         AS mulai,
    CAST(julianday(MIN(date(j.minggu_mulai, '+6 days'), b.akhir))
       - julianday(MAX(j.minggu_mulai, b.awal)) + 1 AS INTEGER)         AS hari_kalender,
    j.pinjaman,
    j.default_akun,
    ROUND(j.tingkat, 2)                                                 AS default_persen,
    ROUND(j.tingkat - LAG(j.tingkat) OVER (ORDER BY j.minggu_mulai), 2) AS perubahan_pp,
    CASE WHEN j.urutan >= 3
         THEN ROUND(100.0 * j.default_3 / j.pinjaman_3, 2) END          AS rata2_3_minggu_persen,
    j.default_kum                                                       AS default_kumulatif,
    ROUND(100.0 * j.default_kum / j.default_total, 1)                   AS porsi_kumulatif_persen,
    ROUND(100.0 * j.default_kum / j.pinjaman_kum, 2)                    AS default_kumulatif_persen
FROM jendela AS j
CROSS JOIN batas AS b
ORDER BY j.minggu_mulai;
