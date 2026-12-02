DROP TABLE IF EXISTS priority_list;
DROP TABLE IF EXISTS loans;

CREATE TABLE loans (
    unique_id         INTEGER PRIMARY KEY,
    disbursal_date    TEXT    NOT NULL CHECK (disbursal_date = date(disbursal_date)),
    branch_id         INTEGER NOT NULL,
    employment_type   TEXT    NOT NULL,
    disbursed_amount  INTEGER NOT NULL CHECK (disbursed_amount > 0),
    asset_cost        INTEGER NOT NULL CHECK (asset_cost > 0),
    ltv               REAL    NOT NULL,
    cns_score_status  TEXT    NOT NULL,
    loan_default      INTEGER NOT NULL CHECK (loan_default IN (0, 1))
);

CREATE TABLE priority_list (
    unique_id                 INTEGER PRIMARY KEY REFERENCES loans (unique_id),
    peringkat                 INTEGER NOT NULL UNIQUE,
    tingkat                   TEXT    NOT NULL CHECK (tingkat IN ('P1', 'P2')),
    peluang_perkiraan_persen  REAL    NOT NULL,
    nilai_berisiko_inr        INTEGER NOT NULL
);

CREATE INDEX idx_loans_branch ON loans (branch_id);
CREATE INDEX idx_loans_date   ON loans (disbursal_date);
