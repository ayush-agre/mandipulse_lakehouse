import json
from pathlib import Path
import requests

url = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": 18.5204,
    "longitude": 73.8567,
    "daily": "temperature_2m_max,temperature_2m_min,rain_sum",
    "past_days": 7,
    "forecast_days": 1,
    "timezone": "Asia/Kolkata",
}

response = requests.get(url, params=params, timeout=15)
print("Status:", response.status_code)
response.raise_for_status()
data = response.json()
daily = data["daily"]

out_path = Path("data/weather_test.jsonl")
out_path.parent.mkdir(exist_ok=True)

with out_path.open("w", encoding="utf-8") as f:
    for i in range(len(daily["time"])):
        row = {
            "district": "Pune",
            "weather_date": daily["time"][i],
            "temp_max_c": daily["temperature_2m_max"][i],
            "temp_min_c": daily["temperature_2m_min"][i],
            "rain_mm": daily["rain_sum"][i],
        }
        f.write(json.dumps(row) + "\n")

print("Saved rows:", len(daily["time"]), "->", out_path)