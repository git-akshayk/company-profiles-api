# company-profiles-api

PostgreSQL-backed company master for US and Indian exchanges, with scheduled website enrichment and a searchable REST API.

## Stack

- **Python** · Flask · SQLAlchemy · PostgreSQL  
- **Data jobs** · JSON import + optional yfinance website enrichment  
- **API** · `GET /api/tickers`, `GET /api/tickers/meta`

## Architecture

```
Exchange listings JSON ──► import ──► master_ticker_table
                                         │
                         enrichment job ─┘  (optional websites)
                                         │
                                         └──► Flask search API
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
psql "$DATABASE_URL" -f schema.sql

# Load sample data
python scripts/import_tickers.py --file data/sample_tickers.json

# Optional: enrich websites via yfinance (needs network)
python scripts/enrich_websites.py --file data/sample_tickers.json --limit 20

python run.py
```

API: `http://localhost:5001`

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/tickers` | Paginated search (`search`, `country`, `exchange`, `website_status`) |
| GET | `/api/tickers/meta` | Totals + filter facets |
| GET | `/health` | Liveness |

## Sample response

```json
{
  "tickers": [
    {
      "ticker": "AAPL",
      "company_name": "Apple Inc.",
      "country": "USA",
      "exchange": ["NASDAQ"],
      "website": "https://www.apple.com"
    }
  ],
  "total": 1,
  "limit": 25,
  "offset": 0
}
```

## Project layout

```
company-profiles-api/
├── app/
│   ├── api.py
│   └── db.py
├── scripts/
│   ├── import_tickers.py
│   └── enrich_websites.py
├── data/sample_tickers.json
├── schema.sql
├── run.py
└── .env.example
```

## Notes

- Do not commit full production ticker dumps — ship a small `data/sample_tickers.json`.
- Proxy credentials for bulk yfinance runs are optional via env; never hard-code them.
- Production demo: [Company Profiles](https://akshaykhomane.site/projects/company-profiles)

## License

MIT
