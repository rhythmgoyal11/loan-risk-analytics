import pandas as pd
from sqlalchemy import create_engine, text


def get_engine(password):
    connection_string = (
        f"mysql+pymysql://root:{password}@localhost:3306/loan_risk_dw"
    )
    engine = create_engine(connection_string, echo=False)
    return engine


def build_dim_date(df, engine):
    print("[1/4] Loading dim_date...")

    dates = df['issue_date'].dropna().unique()

    rows = []
    for d in pd.to_datetime(dates):
        rows.append({
            'date_key':   int(d.strftime('%Y%m%d')),
            'full_date':  d.date(),
            'day':        int(d.day),
            'month':      int(d.month),
            'month_name': d.strftime('%B'),
            'quarter':    int(d.quarter),
            'year':       int(d.year)
        })

    dim_date = pd.DataFrame(rows).drop_duplicates('date_key')

    dim_date.to_sql('dim_date', engine,
                    if_exists='append', index=False,
                    method='multi', chunksize=500)

    print(f"    done — {len(dim_date)} unique dates loaded")


def build_dim_borrower(df, engine):
    print("[2/4] Loading dim_borrower...")

    dim = df[[
        'id', 'emp_length', 'home_ownership',
        'annual_inc', 'addr_state', 'fico_score',
        'credit_score_band', 'dti'
    ]].copy()

    dim.columns = [
        'loan_id', 'emp_length', 'home_ownership',
        'annual_income', 'addr_state', 'fico_score',
        'credit_score_band', 'dti_ratio'
    ]

    dim = dim.drop_duplicates('loan_id')
    dim['credit_score_band'] = dim['credit_score_band'].astype(str)

    dim.to_sql('dim_borrower', engine,
               if_exists='append', index=False,
               method='multi', chunksize=500)

    print(f"    done — {len(dim)} borrowers loaded")


def build_dim_loan_product(df, engine):
    print("[3/4] Loading dim_loan_product...")

    dim = df[[
        'id', 'purpose', 'grade',
        'term_months', 'int_rate', 'loan_amnt'
    ]].copy()

    dim.columns = [
        'loan_id', 'purpose', 'grade',
        'term_months', 'int_rate', 'loan_amount'
    ]

    dim = dim.drop_duplicates('loan_id')

    dim.to_sql('dim_loan_product', engine,
               if_exists='append', index=False,
               method='multi', chunksize=500)

    print(f"    done — {len(dim)} loan products loaded")


def build_fact(df, engine):
    print("[4/4] Loading fact_loan_performance...")

    # Read surrogate keys back from MySQL
    borrower_keys = pd.read_sql(
        "SELECT borrower_key, loan_id FROM dim_borrower", engine
    )
    product_keys = pd.read_sql(
        "SELECT product_key, loan_id FROM dim_loan_product", engine
    )

    borrower_keys['loan_id'] = borrower_keys['loan_id'].astype(str)
    product_keys['loan_id']  = product_keys['loan_id'].astype(str)

    fact = df[[
        'id', 'issue_date_key', 'installment', 'funded_amnt',
        'out_prncp', 'total_pymnt', 'total_rec_prncp',
        'total_rec_int', 'last_pymnt_amnt', 'loan_status',
        'risk_band', 'npa_flag', 'default_flag',
        'recovery_amount', 'recovery_rate'
    ]].copy()

    fact.columns = [
        'loan_id', 'date_key', 'installment', 'funded_amnt',
        'outstanding_prncp', 'total_pymnt', 'total_rec_prncp',
        'total_rec_int', 'last_pymnt_amnt', 'loan_status',
        'risk_band', 'npa_flag', 'default_flag',
        'recovery_amount', 'recovery_rate'
    ]

    fact['loan_id'] = fact['loan_id'].astype(str)

    # Join surrogate keys
    fact = fact.merge(borrower_keys, on='loan_id', how='left')
    fact = fact.merge(product_keys,  on='loan_id', how='left')

    # Drop rows where any key is missing
    before = len(fact)
    fact = fact.dropna(subset=['borrower_key', 'product_key', 'date_key'])
    dropped = before - len(fact)
    if dropped > 0:
        print(f"    warning: dropped {dropped} rows with missing keys")

    # Cast key columns to int for MySQL compatibility
    fact['npa_flag']     = fact['npa_flag'].astype(int)
    fact['default_flag'] = fact['default_flag'].astype(int)
    fact['date_key']     = fact['date_key'].astype(int)
    fact['borrower_key'] = fact['borrower_key'].astype(int)
    fact['product_key']  = fact['product_key'].astype(int)

    fact.to_sql('fact_loan_performance', engine,
                if_exists='append', index=False,
                method='multi', chunksize=500)

    print(f"    done — {len(fact)} fact rows loaded")