# v1.1 — improved null handling and audit logging for production ETL runs
import pandas as pd
import numpy as np

def transform(df):
    df = df.copy()
    log = []

    # --- Clean term column ---
    df['term_months'] = (
        df['term']
        .str.strip()
        .str.extract(r'(\d+)')
        .squeeze()
        .astype(int)
    )
    log.append("term: extracted numeric months from string")

    # --- Parse date columns ---
    df['issue_date'] = pd.to_datetime(
        df['issue_d'], format='%b-%Y', errors='coerce'
    )
    df['last_payment_date'] = pd.to_datetime(
        df['last_pymnt_d'], format='%b-%Y', errors='coerce'
    )
    log.append("dates: parsed issue_d and last_pymnt_d to datetime")

    # --- Handle emp_length nulls ---
    null_count = df['emp_length'].isnull().sum()
    df['emp_length'] = df['emp_length'].fillna('Unknown')
    log.append(f"emp_length: filled {null_count} nulls with 'Unknown'")

    # --- Feature engineering: FICO score ---
    df['fico_score'] = (
        (df['fico_range_low'] + df['fico_range_high']) / 2
    ).round(0)
    log.append("fico_score: computed midpoint of fico_range_low and fico_range_high")

    # --- Feature engineering: credit score band ---
    df['credit_score_band'] = pd.cut(
        df['fico_score'],
        bins=[0, 579, 669, 739, 799, 850],
        labels=['Poor', 'Fair', 'Good', 'Very Good', 'Exceptional']
    ).astype(str)
    log.append("credit_score_band: segmented fico_score into 5 bands")

    # --- Feature engineering: risk band (RBI IRAC-inspired) ---
    status_to_risk = {
        'Fully Paid':          'Closed',
        'Current':             'Standard',
        'In Grace Period':     'Watch',
        'Late (16-30 days)':   'Watch',
        'Late (31-120 days)':  'Substandard',
        'Default':             'Doubtful',
        'Charged Off':         'Loss',
        'Does not meet the credit policy. Status:Charged Off': 'Loss',
        'Does not meet the credit policy. Status:Fully Paid':  'Closed'
    }
    df['risk_band'] = df['loan_status'].map(status_to_risk).fillna('Standard')
    log.append("risk_band: mapped loan_status to RBI IRAC-inspired risk categories")

    # --- Feature engineering: NPA flag ---
    df['npa_flag'] = df['risk_band'].isin(
        ['Substandard', 'Doubtful', 'Loss']
    ).astype(int)
    log.append(f"npa_flag: flagged {df['npa_flag'].sum():,} loans as NPA")

    # --- Feature engineering: default flag ---
    df['default_flag'] = df['loan_status'].isin([
        'Charged Off',
        'Default',
        'Does not meet the credit policy. Status:Charged Off'
    ]).astype(int)
    log.append(f"default_flag: flagged {df['default_flag'].sum():,} loans as defaulted")

    # --- Feature engineering: recovery amount and rate ---
    df['recovery_amount'] = df['recoveries'].fillna(0)
    df['recovery_rate'] = np.where(
        df['default_flag'] == 1,
        df['recovery_amount'] / df['loan_amnt'].replace(0, np.nan),
        0.0
    ).round(4)
    log.append("recovery_rate: computed for defaulted loans only")

    # --- Generate date key for dim_date ---
    df['issue_date_key'] = (
        df['issue_date']
        .dt.strftime('%Y%m%d')
        .astype('Int64')
    )
    log.append("issue_date_key: generated YYYYMMDD integer from issue_date")

    # --- Print log and summary ---
    print("\n--- ETL Transform Log ---")
    for entry in log:
        print(f"  {entry}")
    print(f"\n  Total rows: {len(df):,}")
    print(f"  NPA rate:     {df['npa_flag'].mean()*100:.2f}%")
    print(f"  Default rate: {df['default_flag'].mean()*100:.2f}%")
    print(f"  New columns:  term_months, issue_date, last_payment_date,")
    print(f"                fico_score, credit_score_band, risk_band,")
    print(f"                npa_flag, default_flag, recovery_amount,")
    print(f"                recovery_rate, issue_date_key")

    return df