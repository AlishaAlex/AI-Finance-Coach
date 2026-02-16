"""
ingestion.py
------------
Pandas-based ingestion pipeline for loading transaction CSV files
into PostgreSQL. Triggered by S3 uploads via AWS Lambda.

Pipeline steps:
  1. Read CSV from S3 (or local path for dev)
  2. Validate and clean with Pandas
  3. Map categories via lookup
  4. Bulk insert into transactions table
  5. Update account balances
"""

import boto3
import pandas as pd
from io import StringIO
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.database import SessionLocal
from app.models.schema import Transaction, Account, Category


# ---------- S3 Loader ----------

def load_csv_from_s3(bucket: str, key: str) -> pd.DataFrame:
    """Download a CSV from S3 and return as a DataFrame."""
    s3 = boto3.client("s3")
    obj = s3.get_object(Bucket=bucket, Key=key)
    csv_content = obj["Body"].read().decode("utf-8")
    return pd.read_csv(StringIO(csv_content))


# ---------- Validation & Cleaning ----------

REQUIRED_COLUMNS = {"date", "amount", "description", "account_id"}

def validate_and_clean(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validates required columns, cleans data types, removes duplicates.
    Raises ValueError if data is malformed.
    """
    missing = REQUIRED_COLUMNS - set(df.columns.str.lower())
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df.columns = df.columns.str.lower().str.strip()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

    # Drop rows with nulls in critical fields
    before = len(df)
    df = df.dropna(subset=["date", "amount", "account_id"])
    dropped = before - len(df)
    if dropped > 0:
        print(f"[ingestion] Dropped {dropped} rows with missing critical fields.")

    df = df.drop_duplicates(subset=["date", "amount", "description", "account_id"])
    df["description"] = df["description"].str.strip().str[:255]

    return df


# ---------- Category Mapping ----------

CATEGORY_KEYWORD_MAP = {
    "groceries": ["grocery", "supermarket", "whole foods", "trader joe"],
    "dining": ["restaurant", "cafe", "coffee", "mcdonald", "starbucks"],
    "transport": ["uber", "lyft", "gas", "parking", "transit"],
    "utilities": ["electric", "water", "internet", "phone", "utility"],
    "entertainment": ["netflix", "spotify", "hulu", "cinema", "amazon prime"],
}

def map_category(description: str, category_lookup: dict) -> int | None:
    """Map a transaction description to a category ID via keyword matching."""
    desc_lower = description.lower()
    for cat_name, keywords in CATEGORY_KEYWORD_MAP.items():
        if any(kw in desc_lower for kw in keywords):
            return category_lookup.get(cat_name)
    return None


# ---------- DB Insert ----------

def insert_transactions(df: pd.DataFrame, db: Session) -> int:
    """Bulk insert cleaned transactions into PostgreSQL."""
    category_lookup = {
        c.name.lower(): c.id for c in db.query(Category).all()
    }

    records = []
    for _, row in df.iterrows():
        category_id = map_category(str(row.get("description", "")), category_lookup)
        records.append(Transaction(
            account_id=int(row["account_id"]),
            category_id=category_id,
            amount=float(row["amount"]),
            description=str(row.get("description", "")),
            transaction_date=row["date"],
            transaction_type="debit" if row["amount"] < 0 else "credit",
            is_recurring=False,
            created_at=datetime.utcnow(),
        ))

    db.bulk_save_objects(records)
    db.commit()
    return len(records)


# ---------- Main Entry Point ----------

def run_ingestion(bucket: str, key: str) -> dict:
    """
    Full pipeline: S3 → validate → clean → insert.
    Returns a summary dict for Lambda response.
    """
    print(f"[ingestion] Starting pipeline for s3://{bucket}/{key}")

    df = load_csv_from_s3(bucket, key)
    df = validate_and_clean(df)

    db: Session = SessionLocal()
    try:
        inserted = insert_transactions(df, db)
    finally:
        db.close()

    print(f"[ingestion] Pipeline complete. Inserted {inserted} transactions.")
    return {"status": "success", "rows_inserted": inserted, "source": f"s3://{bucket}/{key}"}
