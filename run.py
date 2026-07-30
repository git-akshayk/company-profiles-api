#!/usr/bin/env python3
import os

from dotenv import load_dotenv

load_dotenv()

from app.api import app

if __name__ == "__main__":
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "5001"))
    app.run(host=host, port=port, debug=False)
