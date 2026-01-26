USE loan_risk_dw;

-- ─────────────────────────────────────────────
-- VIEW 1: NPA rate by grade and year
-- Used in: Portfolio overview + Risk heatmap pages
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_npa_by_grade AS
SELECT
    p.grade,
    d.year,
    d.quarter,
    COUNT(*)                                            AS total_loans,
    SUM(f.npa_flag)                                     AS npa_count,
    ROUND(SUM(f.npa_flag) * 100.0 / COUNT(*), 2)       AS npa_rate_pct,
    ROUND(AVG(b.fico_score), 0)                         AS avg_fico,
    ROUND(AVG(b.dti_ratio), 2)                          AS avg_dti,
    ROUND(AVG(p.int_rate), 2)                           AS avg_int_rate,
    ROUND(SUM(p.loan_amount), 0)                        AS total_loan_amt
FROM fact_loan_performance f
JOIN dim_loan_product p  ON f.product_key  = p.product_key
JOIN dim_borrower     b  ON f.borrower_key = b.borrower_key
JOIN dim_date         d  ON f.date_key     = d.date_key
GROUP BY p.grade, d.year, d.quarter
ORDER BY p.grade, d.year;


-- ─────────────────────────────────────────────
-- VIEW 2: Monthly default trend with rolling 3-month average
-- Window function: LAG + AVG OVER
-- Used in: Default & risk trends page
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_monthly_default_trend AS
SELECT
    year,
    month,
    month_name,
    total_loans,
    defaults,
    default_rate_pct,
    ROUND(
        AVG(default_rate_pct) OVER (
            ORDER BY year, month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS rolling_3m_default_rate
FROM (
    SELECT
        d.year,
        d.month,
        d.month_name,
        COUNT(*)                                            AS total_loans,
        SUM(f.default_flag)                                 AS defaults,
        ROUND(SUM(f.default_flag) * 100.0 / COUNT(*), 2)   AS default_rate_pct
    FROM fact_loan_performance f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year, d.month, d.month_name
) monthly_agg
ORDER BY year, month;


-- ─────────────────────────────────────────────
-- VIEW 3: Borrower risk segmentation
-- Window function: RANK + PARTITION BY
-- Used in: Borrower segmentation page
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_borrower_risk_segment AS
SELECT
    credit_score_band,
    home_ownership,
    purpose,
    loan_count,
    avg_dti,
    avg_fico,
    npa_rate_pct,
    total_exposure,
    RANK() OVER (
        PARTITION BY credit_score_band
        ORDER BY npa_rate_pct DESC
    ) AS risk_rank_in_band
FROM (
    SELECT
        b.credit_score_band,
        b.home_ownership,
        p.purpose,
        COUNT(*)                                            AS loan_count,
        ROUND(AVG(b.dti_ratio), 2)                         AS avg_dti,
        ROUND(AVG(b.fico_score), 0)                        AS avg_fico,
        ROUND(SUM(f.npa_flag) * 100.0 / COUNT(*), 2)       AS npa_rate_pct,
        ROUND(SUM(p.loan_amount), 0)                        AS total_exposure
    FROM fact_loan_performance f
    JOIN dim_borrower     b ON f.borrower_key = b.borrower_key
    JOIN dim_loan_product p ON f.product_key  = p.product_key
    GROUP BY b.credit_score_band, b.home_ownership, p.purpose
) segmented;


-- ─────────────────────────────────────────────
-- VIEW 4: Recovery analysis by loan purpose
-- Used in: Recovery analysis page
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_recovery_by_purpose AS
SELECT
    p.purpose,
    COUNT(*)                                            AS defaulted_loans,
    ROUND(SUM(p.loan_amount), 0)                        AS total_defaulted_principal,
    ROUND(SUM(f.recovery_amount), 0)                    AS total_recovered,
    ROUND(AVG(f.recovery_rate) * 100, 2)                AS avg_recovery_rate_pct,
    ROUND(
        SUM(f.recovery_amount) * 100.0 /
        NULLIF(SUM(p.loan_amount), 0)
    , 2)                                                AS portfolio_recovery_rate_pct
FROM fact_loan_performance f
JOIN dim_loan_product p ON f.product_key = p.product_key
WHERE f.default_flag = 1
GROUP BY p.purpose
ORDER BY total_defaulted_principal DESC;