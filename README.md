# BFSI Loan Portfolio Risk Analytics

End-to-end data engineering and credit risk ML pipeline built on 100,000 real loan records from the Lending Club dataset (2007–2018). Models NPA classification using RBI IRAC norms, trains a Probability of Default model, and surfaces insights through SQL analytics views and a Power BI dashboard.

---

## Architecture

```
Lending Club CSV (2.2M records)
        │
        ▼
┌─────────────────────────────┐
│   ETL Pipeline  (Python)    │
│  extract → transform → load │
│  chunk-based · 28 columns   │
│  feature engineering · logs │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│   MySQL Star Schema         │
│   fact_loan_performance     │
│   dim_borrower              │
│   dim_loan_product          │
│   dim_date                  │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│   SQL Analytics Views       │
│   vw_npa_by_grade           │
│   vw_monthly_default_trend  │
│   vw_borrower_risk_segment  │
│   vw_recovery_by_purpose    │
└─────────────┬───────────────┘
              │
        ┌─────┴──────┐
        ▼            ▼
┌──────────────┐  ┌─────────────────┐
│  PD Model    │  │  Power BI       │
│  Logistic    │  │  4-page live    │
│  Regression  │  │  dashboard      │
│  AUC: 0.6977 │  │  MySQL connect  │
└──────────────┘  └─────────────────┘
```

---

## Tech Stack

| Layer | Tools |
|-------|-------|
| Data Engineering | Python, Pandas, NumPy, SQLAlchemy, PyMySQL |
| Database | MySQL 8.0 — star schema |
| SQL Analytics | Joins, Window Functions (LAG, RANK, PARTITION BY), Views |
| Machine Learning | Scikit-learn — Logistic Regression, AUC-ROC evaluation |
| Visualisation | Power BI Desktop — live MySQL connection |
| Version Control | Git, GitHub |

---

## Key Results

| Metric | Value |
|--------|-------|
| Records processed | 100,000 |
| Source columns reduced | 151 → 28 |
| NPA rate (RBI IRAC) | 18.05% |
| Default rate | 17.60% |
| Unique dates in dim_date | 3 |
| PD model AUC-ROC | 0.6977 |
| emp_length nulls handled | 6,112 filled as Unknown |

---

## Project Structure

```
loan_risk_analytics/
├── data/
│   └── raw/                        ← Lending Club CSV (not tracked — 1.7GB)
├── etl/
│   ├── extract.py                  ← Chunk-based CSV extraction, 28-column selection
│   ├── transform.py                ← Cleaning, RBI IRAC risk mapping, feature engineering
│   ├── load.py                     ← MySQL dimension + fact table loaders via SQLAlchemy
│   └── pipeline.py                 ← Orchestrates full ETL: extract → transform → load
├── sql/
│   ├── schema.sql                  ← Star schema DDL: 1 fact + 3 dimension tables
│   └── views.sql                   ← 4 analytics views with window functions
├── models/
│   └── pd_model.py                 ← Logistic regression PD model, AUC evaluation
├── notebooks/
│   └── eda.ipynb                   ← Exploratory data analysis: nulls, distributions
└── README.md
```

---

## Feature Engineering

The transform layer engineers these columns from raw Lending Club data:

| Engineered Feature | Logic | Purpose |
|-------------------|-------|---------|
| `term_months` | Extract integer from `" 36 months"` | MySQL-compatible numeric |
| `fico_score` | Midpoint of `fico_range_low` and `fico_range_high` | Single credit score |
| `credit_score_band` | pd.cut into Poor / Fair / Good / Very Good / Exceptional | Borrower segmentation |
| `risk_band` | Map `loan_status` → Standard / Watch / Substandard / Doubtful / Loss | RBI IRAC classification |
| `npa_flag` | 1 if risk_band in Substandard, Doubtful, Loss | NPA indicator |
| `default_flag` | 1 if loan_status is Charged Off or Default | ML target variable |
| `recovery_rate` | recovery_amount / loan_amnt for defaulted loans | Recovery analysis |
| `issue_date_key` | YYYYMMDD integer from issue_date | dim_date foreign key |

---

## RBI IRAC Classification Mapping

The risk_band column mirrors Reserve Bank of India's Income Recognition and Asset Classification norms:

```
Lending Club Status          →   Risk Band      →   NPA?
─────────────────────────────────────────────────────────
Current                      →   Standard       →   No
In Grace Period              →   Watch          →   No
Late (16–30 days)            →   Watch          →   No
Late (31–120 days)           →   Substandard    →   Yes
Default                      →   Doubtful       →   Yes
Charged Off                  →   Loss           →   Yes
Fully Paid                   →   Closed         →   No
```

---

## SQL Analytics Views

### `vw_npa_by_grade`
Multi-table join across all 3 dimensions. Aggregates NPA rate, average FICO, average DTI, and total loan amount by grade and year. Used in the Portfolio Overview page.

### `vw_monthly_default_trend`
Uses `AVG() OVER (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)` to compute a rolling 3-month default rate. Demonstrates nested aggregation with window functions.

### `vw_borrower_risk_segment`
Uses `RANK() OVER (PARTITION BY credit_score_band ORDER BY npa_rate_pct DESC)` to rank borrower segments by NPA rate independently within each credit score band.

### `vw_recovery_by_purpose`
Filtered to defaulted loans only. Computes total recovered vs principal, average recovery rate per purpose. Uses `NULLIF` to prevent division by zero.

---

## Probability of Default Model

```
Features used (11):
  fico_score, dti_ratio, annual_income, int_rate, term_months,
  loan_amount, credit_score_band, home_ownership, emp_length,
  grade, purpose

Model:
  Algorithm       : Logistic Regression
  Class weight    : Balanced (handles 18% default imbalance)
  Train/Test split: 80/20, stratified

Results:
  AUC-ROC         : 0.6977
  Default recall  : 0.63
  Non-default prec: 0.89

Why AUC-ROC and not accuracy:
  A model predicting "no default" for every loan achieves 82% accuracy
  but is completely useless for risk management. AUC-ROC measures the
  model's ability to rank defaulters above non-defaulters regardless of
  threshold — the correct metric for imbalanced credit data.
```

---

## How to Run

**Prerequisites:** Python 3.10+, MySQL 8.0, Power BI Desktop

```bash
# 1. Clone the repository
git clone https://github.com/rhythmgoyal11/loan-risk-analytics
cd loan-risk-analytics

# 2. Install dependencies
pip install pandas numpy sqlalchemy pymysql scikit-learn matplotlib seaborn jupyter

# 3. Download Lending Club dataset from Kaggle
#    kaggle.com/datasets/wordsforthewise/lending-club
#    Place accepted_2007_to_2018Q4.csv in data/raw/

# 4. Run schema in MySQL Workbench
#    Open sql/schema.sql and execute

# 5. Run the full ETL pipeline
python etl/pipeline.py
# Enter MySQL root password when prompted

# 6. Run SQL views in MySQL Workbench
#    Open sql/views.sql and execute

# 7. Train the PD model
python models/pd_model.py
# Enter MySQL root password when prompted

# 8. Open Power BI Desktop
#    Get Data → MySQL Database → localhost → loan_risk_dw
#    Load all tables and views, open Loan_Risk_Analytics_BI.pbix
```

---

## Financial Concepts Applied

- **RBI IRAC norms** — Income Recognition and Asset Classification framework used by Indian banks for NPA classification
- **Probability of Default (PD)** — core Basel II/III concept, quantifies likelihood a borrower defaults within a given period
- **Credit score banding** — maps continuous FICO scores to risk tiers, comparable to CIBIL bands used in Indian lending
- **Recovery rate** — measures how much principal is recovered post-default, key input to Loss Given Default (LGD)
- **Rolling default rate** — 3-month moving average smooths monthly volatility, standard in credit portfolio monitoring

---

## Data Source

Lending Club public loan data, 2007–2018.  
2,260,701 records · 151 columns · 1.7GB  
Available at: [kaggle.com/datasets/wordsforthewise/lending-club](https://www.kaggle.com/datasets/wordsforthewise/lending-club)

*Note: This project uses 100,000 records sampled from the full dataset. The ETL pipeline is chunk-based and scales to the full 2.2M records.*

---

## Author

**Rhythm Goyal**  
B.Tech, NIT Jalandhar · CFA Level I (Passed)  
[linkedin.com/in/rhythm-goyal-a14a53263](https://www.linkedin.com/in/rhythm-goyal-a14a53263/) · [github.com/rhythmgoyal11](https://github.com/rhythmgoyal11)


*Last updated: January 2026*