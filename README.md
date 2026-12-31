# MandiPulse Lakehouse

A Medallion (`Bronze -> Silver -> Gold`) lakehouse pipeline combining daily Maharashtra APMC mandi commodity prices (AGMARKNET) and district weather readings (Open-Meteo) on **Databricks Unity Catalog** and **dbt** (`dbt 1.12.8`, `dbt-databricks 1.13.2`).

Originally prototyped as Databricks notebooks (`workspace.silver`, `workspace.gold`), the reference lookup table, Silver transformations, Gold mart, and data quality checks were migrated into version-controlled dbt models (`workspace.silver_dbt`, `workspace.gold_dbt`) while keeping the original notebook tables intact for parity verification.

## Architecture & Lineage

```text
workspace.bronze.mandi_raw    (source) ─────────────────────────┐
                                                                ├──► silver_dbt.mandi_prices  (incremental MERGE) ──┐
seeds/district_mapping.csv    (dbt seed) ──┬────────────────────┘                                                   │
                                           └────────────────────┐                                                   ├──► gold_dbt.mandi_weather_daily (table)
workspace.bronze.weather_raw  (source) ─────────────────────────┴──► silver_dbt.weather_daily (incremental MERGE) ──┘
```

- **Sources (`models/source.yml`):** Declares `workspace.bronze.mandi_raw` and `workspace.bronze.weather_raw`. The temporary `silver_ref` pointer to the legacy notebook table was removed once the seed was wired via `ref()`.
- **Reference Seed (`seeds/district_mapping.csv`):** Version-controlled lookup table mapping raw district spellings to standardized names, referenced by both `mandi_prices` and `weather_daily`.
- **Silver (`models/silver/`):**
  - `mandi_prices.sql`: Incremental `MERGE` keyed on the 7 business-key columns (`arrival_date`, `state`, `district`, `market`, `commodity`, `variety`, `grade`). Parses dates via `TRY_TO_DATE(..., 'dd/MM/yyyy')`, casts prices to `DECIMAL(12, 2)`, normalizes `'Chattrapati' -> 'Chhatrapati'` market spellings, and left-joins `district_mapping` so unseen spellings are preserved rather than dropped.
  - `weather_daily.sql`: Incremental `MERGE` keyed on `(district, weather_date)`. Parses ISO dates via `TRY_TO_DATE(..., 'yyyy-MM-dd')`, casts temperatures to `DECIMAL(5, 2)` and rainfall to `DECIMAL(6, 2)`, left-joins `district_mapping` for defensive spelling alignment, and breaks duplicate ties with `_rescued_data IS NULL` followed by `rain_mm DESC`.
- **Gold (`models/gold/`):**
  - `mandi_weather_daily.sql`: Materialized as `table` via `dbt_project.yml` so late weather updates cleanly refresh the `LEFT JOIN` on `(district, arrival_date = weather_date)`. Computes `price_spread` (`max_price - min_price`) and a boolean `has_weather` flag.
- **Custom Schema Macro (`macros/generate_schema_name.sql`):** Overrides dbt's default `<target_schema>_<custom_schema>` concatenation so Gold models build in `workspace.gold_dbt` instead of `workspace.silver_dbt_gold_dbt`, while models/seeds without a custom schema stay in `workspace.silver_dbt`.

## Project Structure

```text
mandipulse-lakehouse/
├── data/
├── scripts/
├── src/
└── dbt_mandipulse/
    ├── dbt_project.yml
    ├── macros/
    │   └── generate_schema_name.sql
    ├── seeds/
    │   ├── district_mapping.csv
    │   └── schema.yml
    ├── models/
    │   ├── source.yml
    │   ├── silver/
    │   │   ├── mandi_prices.sql
    │   │   ├── weather_daily.sql
    │   │   └── schema.yml
    │   └── gold/
    │       ├── mandi_weather_daily.sql
    │       └── schema.yml
    └── tests/
        ├── assert_weather_daily_unique_key.sql
        ├── assert_weather_daily_valid_bounds.sql
        ├── assert_mandi_prices_unique_key.sql
        ├── assert_mandi_prices_valid_bounds.sql
        ├── assert_mandi_prices_no_future_date.sql
        ├── assert_gold_mandi_weather_daily_row_count.sql
        └── assert_gold_mandi_weather_daily_has_weather.sql
```

## Data Quality & Parity Verification

**37 unique dbt data tests** cover the seed, Silver, and Gold layers (in the dbt lineage UI, `mandi_prices` shows `14` attached tests because the cross-table row-count parity test references both `mandi_prices` and `mandi_weather_daily`):

| Asset | Layer | Schema | Materialization | Tests | What Is Checked |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `district_mapping` | Seed | `workspace.silver_dbt` | `seed` | `3 / 3` | `not_null` (`raw_district`, `standard_district`), `unique` on `raw_district` |
| `weather_daily` | Silver | `workspace.silver_dbt` | `incremental` (`merge`) | `7 / 7` | `not_null` keys (`error`), `not_null` metrics (`warn`), `(district, weather_date)` uniqueness, physical bounds |
| `mandi_prices` | Silver | `workspace.silver_dbt` | `incremental` (`merge`) | `13 / 13` | `not_null` on 7 key + 3 price cols, 7-column composite uniqueness, positive prices & `min <= modal <= max`, no future dates |
| `mandi_weather_daily` | Gold | `workspace.gold_dbt` | `table` | `14 / 14` | `not_null` on 12 contract cols, Silver-to-Gold row-count parity (`error`), `has_weather = FALSE` coverage (`warn`) |

**Shadow parity verified (legacy notebooks vs. dbt):**
- `silver_dbt.mandi_prices` vs. `silver.mandi_prices`: `1,125` rows, `34` districts, `2026-12-27` to `2026-12-28`
- `gold_dbt.mandi_weather_daily` vs. `gold.mandi_weather_daily`: matching row counts, zero missing weather rows (`has_weather` check passed)

## Engineering Notes & Bugs Caught During Migration

- **Dead `MERGE` update branch in `03_silver_mandi`:** The notebook's `MERGE ON` clause included `min_price`, `max_price`, and `modal_price`, so price revisions for the same market listing would fail to match `WHEN MATCHED` and risk inserting duplicates. Fixed in dbt by putting only the 7 business-key columns in `unique_key`.
- **Missing upper price-bound check:** The notebook `WHERE` filter checked `modal_price >= min_price` and `max_price >= min_price` without checking `modal_price <= max_price`. Added to `tests/assert_mandi_prices_valid_bounds.sql`.
- **Lineage & type drift in `weather_daily.sql`:** Inspecting dbt's lineage graph against the `04_silver_weather` notebook revealed that the initial port omitted the `LEFT JOIN` to `district_mapping` and cast weather metrics as `DOUBLE` instead of `DECIMAL(5, 2)` / `DECIMAL(6, 2)`. Both were aligned to restore exact schema and DAG parity.
- **Rejected misleading deprecation hint:** `dbt 1.12.8` with `dbt-databricks 1.13.2` logs `CustomKeyInConfigDeprecation` suggesting `incremental_strategy` in `models/silver/weather_daily.sql` be moved into `config.meta`. Kept inside top-level `config(...)` because moving an execution config key into `meta` turns it into passive metadata.
- **Schema prefix trade-off:** `generate_schema_name` drops the `target.schema` prefix so dev tables land directly in `silver_dbt` and `gold_dbt`. In shared multi-engineer workspaces, this macro would typically drop the prefix only when `target.name == 'prod'` to isolate each developer's sandbox.

## Known Limitations

- **No `ingested_at` timestamp in Bronze yet:** Deduplication breaks ties using `_rescued_data IS NULL` and metric ordering (`modal_price DESC` / `rain_mm DESC`) rather than latest arrived file.
- **Manual execution:** Runs locally via `uv` against Databricks Free Edition; scheduled orchestration and automated token rotation are not yet configured.
- **Case-sensitive `unique` test in Spark SQL:** Keeping `raw_district` lowercase and trimmed inside `seeds/district_mapping.csv` prevents case-variant entries from passing `unique` while fanning out `LOWER(TRIM(...))` joins.
- **Small verified sample window:** Parity checks currently cover `2026-12-27` to `2026-12-28` (`1,125` mandi/Gold rows).

## Running Locally

Configure your Databricks workspace connection outside the repository at `~/.dbt/profiles.yml` using profile name `dbt_mandipulse`, then run:

```bash
cd dbt_mandipulse
uv run dbt debug

# Run once after schema changes (such as switching weather_daily from DOUBLE to DECIMAL)
uv run dbt run --select weather_daily --full-refresh

# Full DAG execution: seed -> silver -> gold + 37 data tests
uv run dbt build

# Generate and browse the interactive lineage graph
uv run dbt docs generate
uv run dbt docs serve
```

Before committing changes, keep `target/`, `logs/`, `dbt_packages/`, and any credentials or `.env` files excluded via `.gitignore`.
