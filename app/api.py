"""Flask REST API for company profiles / master tickers."""
from __future__ import annotations

import json
from typing import Any, Dict

from flask import Flask, jsonify, request
from sqlalchemy import text

from app.db import SessionLocal

app = Flask(__name__)


def _parse_json_field(value, default):
    if value is None:
        return default
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default
    return value


def _ticker_row_to_dict(row) -> Dict[str, Any]:
    exchange = _parse_json_field(row.exchange, [])
    tickers = _parse_json_field(row.tickers, {})
    return {
        "ticker": row.stock_code,
        "exchange": exchange if isinstance(exchange, list) else [],
        "country": row.country,
        "company_name": row.company_name,
        "tickers": tickers if isinstance(tickers, dict) else {},
        "ISIN": row.isin,
        "website": row.website,
        "website_status": row.website_status,
        "yfinance_symbol": row.yfinance_symbol,
    }


@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.get("/api/tickers/meta")
def get_tickers_meta():
    db = SessionLocal()
    try:
        stats = db.execute(text("""
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (
                    WHERE website_status = 'found' AND website IS NOT NULL AND website != ''
                ) AS with_website
            FROM master_ticker_table
        """)).fetchone()
        countries = [
            r.country
            for r in db.execute(text("""
                SELECT country FROM master_ticker_table
                WHERE country IS NOT NULL AND country != ''
                GROUP BY country
                ORDER BY CASE country WHEN 'USA' THEN 0 WHEN 'India' THEN 1 ELSE 2 END, country
            """)).fetchall()
        ]
        exchanges = [
            r.elem
            for r in db.execute(text("""
                SELECT DISTINCT elem
                FROM master_ticker_table,
                     jsonb_array_elements_text(exchange) AS elem
                ORDER BY elem
            """)).fetchall()
        ]
        return jsonify({
            "stats": {
                "total": stats.total if stats else 0,
                "with_website": stats.with_website if stats else 0,
            },
            "countries": countries,
            "exchanges": exchanges,
        }), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


@app.get("/api/tickers")
def get_tickers():
    search = (request.args.get("search") or "").strip()
    country = (request.args.get("country") or "").strip()
    exchange = (request.args.get("exchange") or "").strip()
    website_status = (request.args.get("website_status") or "").strip()
    limit = min(max(int(request.args.get("limit", 25)), 1), 100)
    offset = max(int(request.args.get("offset", 0)), 0)

    db = SessionLocal()
    try:
        where = ["1=1"]
        params: Dict[str, Any] = {"limit": limit, "offset": offset}
        if search:
            where.append(
                "(stock_code ILIKE :search OR company_name ILIKE :search OR yfinance_symbol ILIKE :search)"
            )
            params["search"] = f"%{search}%"
        if country:
            where.append("country = :country")
            params["country"] = country
        if exchange:
            where.append("exchange @> CAST(:exchange_json AS jsonb)")
            params["exchange_json"] = json.dumps([exchange])
        if website_status:
            where.append("website_status = :website_status")
            params["website_status"] = website_status

        where_sql = " AND ".join(where)
        total = db.execute(
            text(f"SELECT COUNT(*) AS total FROM master_ticker_table WHERE {where_sql}"),
            {k: v for k, v in params.items() if k not in ("limit", "offset")},
        ).fetchone().total
        rows = db.execute(
            text(f"""
                SELECT
                    stock_code, company_name, country, exchange, tickers,
                    "ISIN" AS isin, website, website_status, yfinance_symbol
                FROM master_ticker_table
                WHERE {where_sql}
                ORDER BY
                    CASE WHEN website IS NOT NULL AND website != '' AND website_status = 'found'
                         THEN 0 ELSE 1 END,
                    CASE country WHEN 'USA' THEN 0 WHEN 'India' THEN 1 ELSE 2 END,
                    stock_code ASC
                LIMIT :limit OFFSET :offset
            """),
            params,
        ).fetchall()
        return jsonify({
            "tickers": [_ticker_row_to_dict(r) for r in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()
