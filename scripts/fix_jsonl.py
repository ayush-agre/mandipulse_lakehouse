import json
from pathlib import Path

src = Path("data/mandi_2026-12-29.jsonl")
dst = Path("data/mandi_2026-12-29_v2.jsonl")

text = src.read_text(encoding="utf-8")
decoder = json.JSONDecoder()
pos = 0
records = []

while pos < len(text):
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos >= len(text):
        break
    obj, pos = decoder.raw_decode(text, pos)
    records.append(obj)

with dst.open("w", encoding="utf-8") as f:
    for row in records:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

print(f"Converted {len(records)} rows -> {dst}")