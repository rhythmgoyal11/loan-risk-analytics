import sys
sys.path.append('etl')

from extract   import extract_raw
from transform import transform
from load      import get_engine, build_dim_date, build_dim_borrower, \
                      build_dim_loan_product, build_fact


def run_pipeline(password):
    print("=" * 45)
    print("   LOAN RISK ETL PIPELINE")
    print("=" * 45)

    print("\n[EXTRACT]")
    df_raw = extract_raw('data/raw/accepted_2007_to_2018Q4.csv')

    print("\n[TRANSFORM]")
    df_clean = transform(df_raw)

    print("\n[LOAD]")
    engine = get_engine(password)
    build_dim_date(df_clean, engine)
    build_dim_borrower(df_clean, engine)
    build_dim_loan_product(df_clean, engine)
    build_fact(df_clean, engine)

    print("\n" + "=" * 45)
    print("   PIPELINE COMPLETE")
    print("=" * 45)


if __name__ == '__main__':
    db_password = input("Enter your MySQL root password: ")
    run_pipeline(db_password)