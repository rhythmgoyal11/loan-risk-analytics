import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix
)
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')


def run_pd_model(password):
    print("=" * 45)
    print("   PROBABILITY OF DEFAULT MODEL")
    print("=" * 45)

    # ── Step 1: Pull data from MySQL ──
    print("\n[1/5] Loading data from MySQL...")
    engine = create_engine(
        f"mysql+pymysql://root:{password}@localhost:3306/loan_risk_dw",
        echo=False
    )

    query = """
        SELECT
            f.default_flag,
            f.npa_flag,
            b.fico_score,
            b.dti_ratio,
            b.annual_income,
            b.credit_score_band,
            b.home_ownership,
            b.emp_length,
            p.int_rate,
            p.term_months,
            p.loan_amount,
            p.grade,
            p.purpose
        FROM fact_loan_performance f
        JOIN dim_borrower     b ON f.borrower_key = b.borrower_key
        JOIN dim_loan_product p ON f.product_key  = p.product_key
    """
    df = pd.read_sql(query, engine)
    print(f"    loaded {len(df):,} rows, {df.shape[1]} features")

    # ── Step 2: Prepare features ──
    print("\n[2/5] Preparing features...")

    # Encode categorical columns as numbers
    cat_cols = ['credit_score_band', 'home_ownership',
                'emp_length', 'grade', 'purpose']
    encoders = {}
    for col in cat_cols:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col].astype(str))
        encoders[col] = le

    features = [
        'fico_score', 'dti_ratio', 'annual_income',
        'int_rate', 'term_months', 'loan_amount',
        'credit_score_band', 'home_ownership',
        'emp_length', 'grade', 'purpose'
    ]

    X = df[features].fillna(0)
    y = df['default_flag']

    print(f"    features: {features}")
    print(f"    default rate in dataset: {y.mean()*100:.2f}%")
    print(f"    class balance — non-default: {(y==0).sum():,} | default: {(y==1).sum():,}")

    # ── Step 3: Train / test split ──
    print("\n[3/5] Splitting and training...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y      # preserves default rate in both splits
    )

    # class_weight='balanced' compensates for imbalanced data
    # (17% default vs 83% non-default)
    model = LogisticRegression(
        max_iter=1000,
        class_weight='balanced',
        random_state=42
    )
    model.fit(X_train, y_train)
    print("    model trained")

    # ── Step 4: Evaluate ──
    print("\n[4/5] Evaluating model...")
    y_prob = model.predict_proba(X_test)[:, 1]
    y_pred = model.predict(X_test)

    auc = roc_auc_score(y_test, y_prob)
    print(f"\n    AUC-ROC Score: {auc:.4f}")
    print(f"\n    Classification Report:")
    print(classification_report(y_test, y_pred,
                                target_names=['Non-Default', 'Default']))

    cm = confusion_matrix(y_test, y_pred)
    print(f"    Confusion Matrix:")
    print(f"    TN={cm[0,0]:,}  FP={cm[0,1]:,}")
    print(f"    FN={cm[1,0]:,}  TP={cm[1,1]:,}")

    # Feature importance (log-odds coefficients)
    print(f"\n    Feature Importance (coefficients):")
    coef_df = pd.DataFrame({
        'feature': features,
        'coefficient': model.coef_[0]
    }).sort_values('coefficient', ascending=False)
    print(coef_df.to_string(index=False))

    # ── Step 5: Write predicted PD back to MySQL ──
    print("\n[5/5] Writing predicted PD scores to MySQL...")
    df['predicted_pd'] = model.predict_proba(X)[:, 1]

    pd_scores = df[['predicted_pd']].copy()
    pd_scores['loan_id'] = pd.read_sql(
        "SELECT loan_id FROM fact_loan_performance", engine
    )['loan_id'].values

    pd_scores[['loan_id', 'predicted_pd']].to_sql(
        'pd_scores', engine,
        if_exists='replace',
        index=False,
        method='multi',
        chunksize=500
    )
    print(f"    written {len(pd_scores):,} PD scores to table 'pd_scores'")

    print("\n" + "=" * 45)
    print("   MODEL COMPLETE")
    print("=" * 45)

    return model, auc


if __name__ == '__main__':
    password = input("Enter your MySQL root password: ")
    run_pd_model(password)