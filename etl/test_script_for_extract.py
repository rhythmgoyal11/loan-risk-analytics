from extract import extract_raw

df = extract_raw('../data/raw/accepted_2007_to_2018Q4.csv')

print("\n--- VERIFICATION ---")
print(f"Rows:    {len(df):,}")
print(f"Columns: {df.shape[1]}")
print(f"\nColumn names:\n{list(df.columns)}")
print(f"\nFirst row sample:")
print(df.iloc[0][['id','loan_amnt','grade','loan_status','annual_inc']])