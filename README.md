# debt-review-analytics

dbt project answering *"Should we fund a retention team?"* for a (fictional)
debt-counselling business. Brief: `docs/business_brief.md`. Answer:
`docs/recommendation.md`. Write-up with the dashboard:
[devonallies.co.za/projects/debt-review-retention](https://devonallies.co.za/projects/debt-review-retention/).

The team-lead dashboard (`docs/retention_dashboard.html`) is generated, not
committed, because it lists every client on the month's call list. Build it
with the steps below.

## Run it locally (DuckDB)

```bash
uv pip install --python .venv/bin/python dbt-duckdb   # once
source .venv/bin/activate
dbt build                                             # seeds, models, tests -> target/debt_review.duckdb
python scripts/build_dashboard.py                     # build docs/retention_dashboard.html (with the call list)
python scripts/build_portfolio.py                     # refresh docs/portfolio.html (case study, totals only)
```

The `local` target in `~/.dbt/profiles.yml` is the default. Raw CSVs are read
from `data/raw/` (var `local_landing_path`). Regenerate them with
`python scripts/simulate_debt_review.py`.

The same models also run on Databricks (`dbt build --target dev`, needs
`DBT_DATABRICKS_TOKEN`). SQL that differs between the two engines lives in
`macros/cross_db.sql`, dispatched per adapter: reading landing files, parsing
dates, `add_months`, and number series.

## Layers

| Layer | Models | What happens |
|---|---|---|
| bronze | `raw_*` | Landing CSVs as text, plus source file and load time |
| staging | `stg_*` | Dedupe, parse mixed date formats and rand amounts, standardise values |
| intermediate | `int_client_plan`, `int_plan_versions`, `int_payments_monthly` | One row per plan, instalment per version, net paid per month |
| marts | `fct_client_month` | One row per client per month on plan: due, paid, missed, missed in a row, arrears, drops out within 3 months |
| marts | `mart_retention_monthly`, `mart_call_list`, `mart_dropout_curve` | What the dashboard shows |
