from datetime import date, timedelta
import json 
from pathlib import Path
import time 
import requests

url = "https://api.open-meteo.com/v1/forecast"

DISTRICTS = {
    "Ahilyanagar": (19.09, 74.75),
    "Akola": (20.70, 77.01),
    "Amravati": (20.93, 77.75),
    "Beed": (18.99, 75.76),
    "Bhandara": (21.17, 79.65),
    "Buldhana": (20.53, 76.18),
    "Chandrapur": (19.96, 79.30),
    "Chhatrapati Sambhajinagar": (19.88, 75.34),
    "Dharashiv": (18.19, 76.04),
    "Dhule": (20.90, 74.77),
    "Gadchiroli": (20.18, 80.00),
    "Gondiya": (21.46, 80.20),
    "Hingoli": (19.72, 77.15),
    "Jalgaon": (21.01, 75.56),
    "Jalna": (19.83, 75.88),
    "Kolhapur": (16.71, 74.24),
    "Latur": (18.41, 76.56),
    "Mumbai": (19.08, 72.88),
    "Nagpur": (21.15, 79.09),
    "Nanded": (19.14, 77.32),
    "Nandurbar": (21.37, 74.24),
    "Nashik": (20.00, 73.79),
    "Palghar": (19.70, 72.77),
    "Parbhani": (19.26, 76.77),
    "Pune": (18.52, 73.86),
    "Raigad": (18.64, 72.87),
    "Ratnagiri": (16.99, 73.31),
    "Sangli": (16.85, 74.58),
    "Satara": (17.68, 74.02),
    "Sindhudurg": (16.12, 73.70),
    "Solapur": (17.66, 75.91),
    "Thane": (19.22, 72.98),
    "Wardha": (20.75, 78.60),
    "Washim": (20.11, 77.13),
    "Yavatmal": (20.39, 78.13),
}

RETRY_STATUSES = {429, 500, 502, 503, 504}
today = date.today()
start_date = (today - timedelta(days=7)).isoformat()
end_date = (today - timedelta(days=1)).isoformat()

all_rows = []
null_rows = 0

with requests.Session() as session:
    for idx, (district, (lat, lon)) in enumerate(DISTRICTS.items(), start=1):
        params = {
            "latitude": lat,
            "longitude": lon,
            "daily": "temperature_2m_max,temperature_2m_min,rain_sum",
            "timezone": "Asia/Kolkata",
            "start_date": start_date,
            "end_date": end_date,
        }

        response = None
        for attempt in range(1, 4):
            try:
                response = session.get(url, params=params, timeout=(10, 30))
                if response.status_code == 200:
                    break
                if response.status_code not in RETRY_STATUSES or attempt == 3:
                    raise SystemExit(
                        f"{district} failed with HTTP {response.status_code}: {response.text}"
                    )
                print(
                    f"{district}: HTTP {response.status_code} "
                    f"(attempt {attempt}/3), retrying..."
                )
            except(requests.exceptions.Timeout, requests.exceptions.ConnectionError) as err:
                if attempt == 3:
                    raise SystemExit(f"{district} failed after 3 attempts: {err}")
                print(f"{district}: {err} (attempt {attempt}/3), retrying . . .")
            time.sleep(2**attempt)

        daily = response.json()["daily"]
        times = daily["time"]
        t_max = daily["temperature_2m_max"]
        t_min = daily["temperature_2m_min"]
        rain = daily["rain_sum"]

        for i in range(len(times)):
            row = {
                "district": district,
                "weather_date": times[i],
                "temp_max_c": t_max[i],
                "temp_min_c": t_min[i],
                "rain_mm": rain[i],
            }
            if any(row[k] is None for k in ("temp_max_c", "temp_min_c", "rain_mm")):
                null_rows += 1
            all_rows.append(row)

        print(f"[{idx}/{len(DISTRICTS)}] {district}: {len(times)} days")
        time.sleep(0.25)

if all_rows:
    out_path = Path(f"data/weather_{today.isoformat()}.jsonl")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for row in all_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(
        f"Saved {len(all_rows)} rows ({null_rows} with nulls) "
        f"for {start_date}..{end_date} -> {out_path}"
    )
else:
    print("No weather rows returned; no file written.")