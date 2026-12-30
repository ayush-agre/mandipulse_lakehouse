import json
from pathlib import Path
import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DATA_GOV_API_KEY")
if not api_key:
    raise SystemExit("Missing DATA_GOV_API_KEY from .env")

url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
params = {
    "api-key": api_key,
    "format": "json",
    "limit": 20,
    "filters[state]": "Maharashtra",
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
}

response = requests.get(url, params=params, headers=headers, timeout=15)
print("Status:", response.status_code)
if response.status_code != 200:
    raise SystemExit(f"Request failed with HTTP {response.status_code}")

payload = response.json()
records = payload.get("records", [])
print("Total available:", payload.get("total"))
print("Rows returned", len(records))

if records:
    print("Districts:", sorted({r["district"] for r in records}))
    print(records[0])

    out_path = Path("data/mandi_test.jsonl")
    out_path.parent.mkdir(exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for row in records:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("Saved ->", out_path) 