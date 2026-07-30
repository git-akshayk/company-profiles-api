#!/usr/bin/env python3
"""Enrich ticker JSON with websites via yfinance (optional demo job)."""
from __future__ import annotations

import argparse
import json
import time
from typing import Any, Dict, List

import yfinance as yf


def lookup_website(symbol: str) -> str | None:
    try:
        info = yf.Ticker(symbol).info or {}
        site = info.get("website") or info.get("url")
        if site and isinstance(site, str) and site.strip():
            return site.strip()
    except Exception as exc:  # noqa: BLE001
        print(f"  skip {symbol}: {exc}")
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    parser.add_argument("--out", default=None, help="Output JSON path (default: overwrite input)")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    with open(args.file, encoding="utf-8") as f:
        records: List[Dict[str, Any]] = json.load(f)

    if args.limit > 0:
        records = records[: args.limit]

    updated = 0
    for entry in records:
        symbol = entry.get("yfinance_symbol") or entry.get("ticker")
        if not symbol:
            continue
        if entry.get("website") and entry.get("website_status") == "found":
            continue
        print(f"Looking up {symbol}...")
        site = lookup_website(symbol)
        if site:
            entry["website"] = site
            entry["website_status"] = "found"
            entry["yfinance_symbol"] = symbol
            updated += 1
        else:
            entry["website_status"] = "not_found"
        time.sleep(0.4)

    out = args.out or args.file
    with open(out, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    print(f"Updated {updated} websites → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
