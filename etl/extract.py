import pandas as pd

COLS_TO_KEEP = [
    'id', 'loan_amnt', 'funded_amnt', 'term', 'int_rate', 'installment',
    'grade', 'emp_length', 'home_ownership', 'annual_inc', 'purpose',
    'addr_state', 'dti', 'delinq_2yrs', 'fico_range_low', 'fico_range_high',
    'inq_last_6mths', 'open_acc', 'revol_util', 'issue_d', 'loan_status',
    'last_pymnt_d', 'last_pymnt_amnt', 'recoveries', 'total_rec_prncp',
    'total_rec_int', 'total_pymnt', 'out_prncp'
]

def extract_raw(filepath, sample_size=100000):
    chunks = []
    total = 0
    print("Reading file in chunks...")

    for chunk in pd.read_csv('data/raw/accepted_2007_to_2018Q4.csv', usecols=COLS_TO_KEEP,
                              chunksize=50000, low_memory=False,
                              on_bad_lines='skip'):
        chunks.append(chunk)
        total += len(chunk)
        print(f"  Loaded {total:,} rows so far...")
        if total >= sample_size:
            break

    df = pd.concat(chunks).head(sample_size)
    print(f"\nExtraction complete: {len(df):,} rows, {df.shape[1]} columns")
    return df