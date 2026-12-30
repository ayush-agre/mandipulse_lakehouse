from datetime import date
import time 
import json
from pathlib import Path
import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DATA_GOV_API_KEY")
if not api_key:
    raise SystemExit("DATA_GOV_API_KEY not found in .env")

url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

limit = 100
offset = 0
max_pages = 50
all_records = []

with requests.Session() as session:
    headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
    }

    session.headers.update(headers)

    for page in range(1, max_pages+1):
        params = {
            "api-key": api_key,
            "format": "json",
            "limit": limit,
            "offset": offset,
            "filters[state]": "Maharashtra",
        }
        RETRY_STATUSES = {429, 500, 502, 503, 504}
        max_retries = 3
        response = None

        for attempt in range(1, max_retries+1):
            try:
                response = session.get(url, params=params, timeout=15)
                if response.status_code == 200:
                    break
                if response.status_code not in RETRY_STATUSES or attempt == max_retries:
                    raise SystemExit(f"Page {page} failed with HTTP {response.status_code}")
                print(f"Page {page} got HTTP {response.status_code} (attempt {attempt}/{max_retries}); retrying . . .")
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as err:
                if attempt == max_retries:
                    raise SystemExit(f"Page {page} failed wilth HTTP {response.status_code}")
                print(f"Page {page} timed out (attempt {attempt}/{max_retries}); retrying . . .")
            time.sleep(2**attempt)

        payload = response.json()
        records = payload.get("records", [])
        total = int(payload.get("total") or 0)
        print(f"Page = {page} | offset = {offset} | fetched = {len(records)} | total = {total}")

        if not records:
            break
        all_records.extend(records)
        offset = offset + len(records)

        if offset >= total:
            break

        time.sleep(0.5)

    if total and offset < total:
        raise SystemExit(f"Incomplete fetch: got {offset} of {total} rows")

    if all_records:
        out_path = Path(f"data/mandi_{date.today().isoformat()}_v2.jsonl")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as f:
            for row in all_records:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"Saved {len(all_records)} rows -> {out_path}")
    else:
        print("No records returned today; no file written")
