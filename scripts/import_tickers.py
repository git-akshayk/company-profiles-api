#!/usr/bin/env python3
"""Import ticker JSON into master_ticker_table."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from sqlalchemy import text

load_dotenv()

from app.db import SessionLocal

UPSERT_SQL = text("""
    INSERT INTO master_ticker_table (
        company_name, country, exchange, tickers, stock_code, "ISIN",
        website, website_status, yfinance_symbol, updated_at
    ) VALUES (
        :company_name, :country, :exchange, :tickers, :stock_code, :ISIN,
        :website, :website_status, :yfinance_symbol, :updated_at
    )
    ON CONFLICT (stock_code, country) DO UPDATE SET
        company_name = EXCLUDED.company_name,
        exchange = EXCLUDED.exchange,
        tickers = EXCLUDED.tickers,
        "ISIN" = EXCLUDED."ISIN",
        website = EXCLUDED.website,
        website_status = EXCLUDED.website_status,
        yfinance_symbol = EXCLUDED.yfinance_symbol,
        updated_at = EXCLUDED.updated_at
""")


def entry_to_row(entry: dict, now: datetime) -> Optional[dict]:
    stock_code = entry.get("ticker") or entry.get("stock_code")
    company_name = entry.get("company_name")
    country = entry.get("country")
    if not stock_code or not company_name or not country:
        return None
    return {
        "company_name": company_name,
        "country": country,
        "exchange": json.dumps(entry.get("exchange", [])),
        "tickers": json.dumps(entry.get("tickers", {})),
        "stock_code": stock_code,
        "ISIN": entry.get("ISIN"),
        "website": entry.get("website"),
        "website_status": entry.get("website_status"),
        "yfinance_symbol": entry.get("yfinance_symbol"),
        "updated_at": now,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="Path to tickers JSON")
    args = parser.parse_args()

    with open(args.file, encoding="utf-8") as f:
        records = json.load(f)

    now = datetime.utcnow()
    db = SessionLocal()
    try:
        count = 0
        for entry in records:
            row = entry_to_row(entry, now)
            if not row:
                continue
            db.execute(UPSERT_SQL, row)
            count += 1
        db.commit()
        print(f"Upserted {count} tickers.")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
