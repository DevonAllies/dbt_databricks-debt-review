"""Build the portfolio case-study page (with the team-lead dashboard) from the dbt marts.

Usage (from the project root, after `dbt build`):
    .venv/bin/python scripts/build_portfolio.py
Reads target/debt_review.duckdb, writes docs/portfolio.html.
The page holds aggregates only: no client-level rows.
"""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect(str(ROOT / "target" / "debt_review.duckdb"), read_only=True)


def rows(sql):
    rel = con.sql(sql)
    return [dict(zip(rel.columns, r)) for r in rel.fetchall()]


def one(sql):
    return con.sql(sql).fetchall()[0][0]


D = {
    "monthly": rows("""
        select strftime(month_start, '%Y-%m') as m, clients_on_plan as onplan, dropouts as drop,
               watch_1_missed as watch, call_new_2_missed as nw, call_followup_3plus_missed as fu,
               case when outcome_window_complete then call_new_dropout_rate_3m end as rate
        from main.mart_retention_monthly where month_start >= date '2024-07-01' order by month_start"""),
    "curve": rows("""select month_on_plan as m, cumulative_dropout_rate as v, clients_at_risk as n
                     from main.mart_dropout_curve where clients_at_risk >= 300 order by 1"""),
    "signs": rows("""
        select least(consecutive_missed, 3) as k, count(*) as n,
               avg(case when drops_out_within_3m then 1 else 0 end) as v
        from main.fct_client_month
        where month_start <= (select max(month_start) from main.fct_client_month) - interval 3 month
        group by 1 order by 1"""),
    "call_mop": rows("""
        select case when month_on_plan <= 6 then '1–6' when month_on_plan <= 12 then '7–12'
                    when month_on_plan <= 24 then '13–24' else '25+' end as b, count(*) as n
        from main.mart_call_list group by 1 order by min(month_on_plan)"""),
    "call_behind": rows("""
        select case when instalments_behind < 2.5 then 'Up to 2' when instalments_behind < 4.5 then '3 to 4'
                    else '5 or more' end as b, count(*) as n
        from main.mart_call_list group by 1 order by min(instalments_behind)"""),
    "stats": {
        "plans": one("select count(*) from main.int_client_plan"),
        "dropped": one("select count(*) from main.int_client_plan where outcome = 'dropped_out'"),
        "flagged_before": one("""select count(*) filter (where m >= 2) from (
            select client_id, max_by(consecutive_missed, month_start) as m
            from main.fct_client_month where outcome = 'dropped_out' group by 1)"""),
        "median_drop_month": one("""select median(m) from (select max(month_on_plan) + 1 as m
            from main.fct_client_month where outcome = 'dropped_out' group by client_id)"""),
        "lead_days": one("""select round(avg(date_diff('day', flag_m + interval 1 month, d)))
            from (select client_id, max(month_start) filter (where consecutive_missed = 2) as flag_m,
                         any_value(outcome_on) as d
                  from main.fct_client_month where outcome = 'dropped_out' group by 1) where flag_m is not null"""),
        "fct_rows": one("select count(*) from main.fct_client_month"),
        "fct_clients": one("select count(distinct client_id) from main.fct_client_month"),
        "call_consultants": one("select count(distinct consultant_id) from main.mart_call_list"),
        "issues": {
            "dup_clients": one("select count(*) - count(distinct client_id) from main.raw_clients"),
            "resent": one("select count(*) - count(distinct payment_id) from main.raw_payments"),
            "rand": one("select count(*) from main.raw_payments where amount like '%R%'"),
            "dates": one("select count(*) from main.raw_payments where paid_on like '%/%'")
                     + one("select count(*) filter (where application_date like '%/%') + count(*) filter (where signed_date like '%/%') from main.raw_clients"),
            "rev_type": one("""select count(*) from main.stg_payments p join main.raw_payments r using (payment_id)
                               where p.payment_type = 'reversal' and coalesce(r.payment_type, '') <> 'reversal'"""),
            "orphans": one("select count(*) from main.stg_payments p left join main.stg_clients c using (client_id) where c.client_id is null"),
            "status": one("select count(*) from main.raw_clients where status <> lower(trim(status))"),
            "province": one("select count(*) from main.raw_clients where province not in (select province_name from main.provinces)"),
            "pre_due": one("""select count(distinct p.client_id) from main.stg_payments p
                              join main.int_client_plan c using (client_id) where p.paid_on < c.first_due_month"""),
            "false_miss": one("select sum((net_paid < amount_due * 0.5)::int) - sum(missed::int) from main.fct_client_month"),
            "late": one("select avg((date_diff('day', paid_on, cast(loaded_at as date)) > 4)::int) from main.stg_payments"),
            "v2": one("select count(*) from main.stg_payment_plans where plan_version = 2"),
        },
    },
}

TEMPLATE = (Path(__file__).with_name("portfolio_template.html")).read_text()
out = ROOT / "docs" / "portfolio.html"
out.write_text(TEMPLATE.replace("__DATA__", json.dumps(D, default=float)))
print(f"wrote {out.relative_to(ROOT)}")
