"""
Simulate a messy debt-review business for the
debt-review-analytics dbt project.

All data is simulated. Names, IDs and companies are
fictional. Re-running with the same SEED gives
identical files.

Output (data/raw/):
  consultants.csv       consultants and teams
  creditors.csv         credit providers
  clients.csv           one row per applicant (current state)
  client_events.csv     journey events (applied -> outcome)
  debts.csv             each client's debts at signing
  payment_plans.csv     restructured plans, with versions
  payments/payments_YYYY_MM.csv
                        payments, one file per load month
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_APPLICANTS = 8000
START = pd.Timestamp("2024-01-01")
AS_OF = pd.Timestamp("2026-11-30")
OUT = Path("data/raw")

rng = np.random.default_rng(SEED)


def pick(options, size, p=None):
    return rng.choice(options, size=size, p=p)


# ------------------------------------------------ consultants
teams = ["Pinelands A", "Pinelands B", "Durban",
         "Johannesburg", "Remote"]
n_cons = 40
first = ["Thandi", "Johan", "Aisha", "Sipho", "Lerato",
         "Pieter", "Nomsa", "Ruan", "Zanele", "Kagiso",
         "Fatima", "Bongani", "Chantal", "Lindiwe", "Werner",
         "Ayanda", "Megan", "Tshepo", "Naledi", "Riaan",
         "Palesa", "Ethan", "Zinhle", "Mohammed", "Karabo",
         "Anika", "Siyabonga", "Liezl", "Mpho", "Darren"]
last = ["Mokoena", "van Wyk", "Patel", "Dlamini", "Khumalo",
        "Botha", "Nkosi", "Pretorius", "Ndlovu", "Naidoo",
        "Smith", "Mahlangu", "Jacobs", "Fourie", "Mthembu",
        "Petersen", "Molefe", "Adams", "Zulu", "Coetzee",
        "Sithole", "Williams", "Govender", "Maseko", "Daniels"]

consultants = pd.DataFrame({
    "consultant_id": [f"K{i:03d}" for i in range(1, n_cons + 1)],
    "consultant_name": [
        f"{a} {b}" for a, b in zip(
            pick(first, n_cons), pick(last, n_cons))
    ],
    "team": pick(teams, n_cons, p=[.3, .3, .15, .15, .1]),
    "start_date": (
        pd.Timestamp("2018-01-01") + pd.to_timedelta(
            rng.integers(0, 2900, n_cons), unit="D")
    ).strftime("%Y-%m-%d"),
})
# one consultant moved team: same ID appears twice
moved = consultants.iloc[[4]].copy()
moved["team"] = "Remote"
consultants = pd.concat([consultants, moved], ignore_index=True)

# ------------------------------------------------ creditors
creditors = pd.DataFrame([
    ("CR01", "Mzansi National Bank", "bank"),
    ("CR02", "Karoo Commercial Bank", "bank"),
    ("CR03", "Table Bay Bank", "bank"),
    ("CR04", "Highveld Savings Bank", "bank"),
    ("CR05", "Indaba Bank", "bank"),
    ("CR06", "Fynbos Fashion Stores", "retailer"),
    ("CR07", "Protea Home & Furniture", "retailer"),
    ("CR08", "Baobab Electronics", "retailer"),
    ("CR09", "Kudu Clothing", "retailer"),
    ("CR10", "Ubuntu Cash Loans", "microlender"),
    ("CR11", "QuickRand Finance", "microlender"),
    ("CR12", "Lekker Loans", "microlender"),
    ("CR13", "Springbok Vehicle Finance", "vehicle finance"),
    ("CR14", "Drakensberg Auto Finance", "vehicle finance"),
    ("CR15", "Umoya Mobile", "telecoms"),
], columns=["creditor_id", "creditor_name", "creditor_type"])
creditors.loc[8, "creditor_type"] = "Retailer "   # messy

# ------------------------------------------------ clients
provinces = ["Western Cape", "Gauteng", "KwaZulu-Natal",
             "Eastern Cape", "Free State", "Limpopo",
             "Mpumalanga", "North West", "Northern Cape"]
prov_p = [.14, .33, .18, .11, .05, .07, .06, .04, .02]

n = N_APPLICANTS
app_days = rng.integers(0, (AS_OF - START).days - 60, n)
applied = START + pd.to_timedelta(np.sort(app_days), unit="D")

clients = pd.DataFrame({
    "client_id": [f"C{i:05d}" for i in range(1, n + 1)],
    "first_name": pick(first, n),
    "last_name": pick(last, n),
    "province": pick(provinces, n, p=prov_p),
    "employment_status": pick(
        ["employed", "self-employed", "contract",
         "unemployed", "pensioner"], n,
        p=[.72, .1, .1, .04, .04]),
    "monthly_income": rng.lognormal(9.6, 0.4, n).round(-2),
    "consultant_id": pick(consultants["consultant_id"]
                          .unique(), n),
    "application_date": applied,
})
clients["email"] = (
    clients["first_name"].str.lower() + "."
    + clients["last_name"].str.lower().str.replace(" ", "")
    + rng.integers(1, 999, n).astype(str) + "@example.com"
)
clients["phone"] = [
    f"+27 6{rng.integers(0, 10)} {rng.integers(100, 999)} "
    f"{rng.integers(1000, 9999)}" for _ in range(n)
]
reliability = rng.beta(6, 2, n)      # hidden: chance of paying

# journey ----------------------------------------------------
events = []
signed_at = pd.Series(pd.NaT, index=clients.index)
accepted_at = pd.Series(pd.NaT, index=clients.index)
status = pd.Series("applied", index=clients.index)


def add_event(cid, etype, when, delay_max=2):
    recorded = when + pd.Timedelta(
        days=int(rng.integers(0, delay_max + 1)))
    events.append((cid, etype, when, recorded))


for i, row in clients.iterrows():
    cid, app = row["client_id"], row["application_date"]
    add_event(cid, "application_received", app)
    if rng.random() < 0.25:                    # never signs
        wd = app + pd.Timedelta(days=int(rng.integers(3, 30)))
        if wd <= AS_OF:
            add_event(cid, "withdrawn", wd)
            status[i] = "withdrawn"
        continue
    docs = app + pd.Timedelta(days=int(rng.integers(1, 10)))
    sign = docs + pd.Timedelta(days=int(rng.integers(1, 12)))
    if sign > AS_OF:
        continue
    add_event(cid, "documents_complete", docs)
    add_event(cid, "signed", sign)
    signed_at[i] = sign
    status[i] = "signed"
    prop = sign + pd.Timedelta(days=int(rng.integers(5, 21)))
    if prop > AS_OF:
        continue
    add_event(cid, "proposal_sent", prop)
    if rng.random() < 0.08:                    # rejected
        rj = prop + pd.Timedelta(days=int(rng.integers(20, 60)))
        if rj <= AS_OF:
            add_event(cid, "proposal_rejected", rj)
            status[i] = "withdrawn"
        continue
    acc = prop + pd.Timedelta(days=int(rng.integers(14, 75)))
    if acc > AS_OF:
        continue
    # some acceptances are recorded very late
    add_event(cid, "proposal_accepted", acc,
              delay_max=45 if rng.random() < 0.05 else 3)
    accepted_at[i] = acc
    status[i] = "active"

clients["signed_date"] = signed_at

# ------------------------------------------------ debts
debt_types = {
    "credit card": ("bank", (8_000, 60_000), (19, 24)),
    "personal loan": ("bank", (15_000, 150_000), (18, 28)),
    "overdraft": ("bank", (3_000, 30_000), (19, 23)),
    "store account": ("retailer", (2_000, 25_000), (20, 24)),
    "short-term loan": ("microlender", (1_000, 8_000), (25, 28)),
    "vehicle finance": ("vehicle finance",
                        (60_000, 350_000), (11, 16)),
    "phone contract": ("telecoms", (2_000, 15_000), (0, 0)),
}
type_names = list(debt_types)
type_p = [.22, .24, .1, .22, .12, .04, .06]
cred_by_type = creditors.assign(
    t=creditors["creditor_type"].str.strip().str.lower()
).groupby("t")["creditor_id"].apply(list).to_dict()

debts = []
d_id = 1
for i in clients.index[signed_at.notna()]:
    for _ in range(int(rng.integers(2, 7))):
        dt = pick(type_names, 1, p=type_p)[0]
        ctype, (lo, hi), (rlo, rhi) = debt_types[dt]
        bal = round(float(rng.uniform(lo, hi)), -1)
        rate = round(float(rng.uniform(rlo, rhi)), 1)
        term = 60 if dt == "vehicle finance" else 36
        inst = round(bal / term * (1 + rate / 100), 2)
        debts.append((
            f"D{d_id:06d}", clients.at[i, "client_id"],
            pick(cred_by_type[ctype], 1)[0], dt,
            bal, rate, inst))
        d_id += 1
debts = pd.DataFrame(debts, columns=[
    "debt_id", "client_id", "creditor_id", "debt_type",
    "balance_at_signing", "interest_rate_pct",
    "instalment_before_review"])

per_client = debts.groupby("client_id").agg(
    total_balance=("balance_at_signing", "sum"),
    total_instalment=("instalment_before_review", "sum"))

# ------------------------------------------------ plans + payments
plans, payments = [], []
p_id = 1
pay_seq = 1


def new_payment_id():
    global pay_seq
    pid = f"P{pay_seq:07d}"
    pay_seq += 1
    return pid


for i in clients.index[accepted_at.notna()]:
    cid = clients.at[i, "client_id"]
    acc = accepted_at[i]
    tot_bal = per_client.at[cid, "total_balance"]
    tot_inst = per_client.at[cid, "total_instalment"]
    repayable = tot_bal * rng.uniform(1.03, 1.12)
    term = int(rng.integers(18, 73))       # plan length, months
    inst = round(max(repayable / term,
                     tot_inst * 0.35), -1)
    # affordability: at most 55% of income
    inst = min(inst, round(
        clients.at[i, "monthly_income"] * 0.55, -1))
    plans.append((f"PL{p_id:06d}", cid, 1, inst,
                  signed_at[i] + pd.Timedelta(days=10),
                  acc, "accepted"))
    p_id += 1
    restructure_at = None
    if rng.random() < 0.18:
        restructure_at = acc + pd.Timedelta(
            days=int(rng.integers(120, 600)))
        if restructure_at > AS_OF:
            restructure_at = None
    pay_day = int(pick([1, 15, 25, 25, 25], 1)[0])
    method = pick(["debit order", "EFT", "cash deposit"], 1,
                  p=[.75, .2, .05])[0]
    rel = reliability[i]
    paid_total, misses = 0.0, 0
    month = (acc + pd.offsets.MonthBegin(1)).normalize()
    outcome = None
    while month <= AS_OF:
        if restructure_at is not None and month >= restructure_at:
            inst = round(inst * rng.uniform(0.7, 0.9), -1)
            plans.append((f"PL{p_id:06d}", cid, 2, inst,
                          restructure_at, restructure_at
                          + pd.Timedelta(days=int(
                              rng.integers(10, 40))),
                          "accepted"))
            p_id += 1
            restructure_at = None
        due = month + pd.Timedelta(days=pay_day - 1)
        if due > AS_OF:
            break
        if rng.random() < rel:
            misses = 0
            r = rng.random()
            amt = inst if r < 0.9 else (
                round(inst * rng.uniform(0.4, 0.9), -1)
                if r < 0.97 else inst * 2)
            paid_on = due + pd.Timedelta(
                days=int(rng.integers(-2, 5)))
            late = rng.random() < 0.02
            loaded = paid_on + pd.Timedelta(
                days=int(rng.integers(5, 35)) if late else 1)
            pid = new_payment_id()
            payments.append((pid, cid, paid_on, amt, method,
                             "payment", "", loaded))
            paid_total += amt
            if method == "debit order" and rng.random() < 0.04:
                rv_on = paid_on + pd.Timedelta(
                    days=int(rng.integers(3, 8)))
                payments.append((
                    new_payment_id(), cid, rv_on, -amt, method,
                    "reversal" if rng.random() < 0.7 else "",
                    pid, rv_on + pd.Timedelta(days=1)))
                paid_total -= amt
                misses += 1
        else:
            misses += 1
        if paid_total >= repayable:
            outcome = ("completed", due)
            break
        if misses >= 3 and rng.random() < 0.5:
            outcome = ("dropped_out",
                       due + pd.Timedelta(days=30))
            break
        month = month + pd.offsets.MonthBegin(1)
    if outcome and outcome[1] <= AS_OF:
        add_event(cid, outcome[0], outcome[1], delay_max=10)
        status[i] = outcome[0]

plans = pd.DataFrame(plans, columns=[
    "plan_id", "client_id", "version", "monthly_instalment",
    "proposed_on", "accepted_on", "plan_status"])
payments = pd.DataFrame(payments, columns=[
    "payment_id", "client_id", "paid_on", "amount",
    "payment_method", "payment_type", "reversal_of",
    "loaded_at"])
payments = payments[payments["loaded_at"] <= AS_OF + pd.Timedelta(
    days=1)].reset_index(drop=True)

clients["status"] = status
events = pd.DataFrame(events, columns=[
    "client_id", "event_type", "event_date", "recorded_at"])
events = events[events["event_date"] <= AS_OF]

# ================================================= add mess
# clients: status casing, province case/spaces, missing income,
# mixed date formats, exact duplicate rows
k = len(clients)
idx = rng.choice(k, k // 12, replace=False)
clients.loc[idx, "status"] = clients.loc[idx, "status"].map(
    lambda s: pick([s.upper(), s.title(), s + " "], 1)[0])
idx = rng.choice(k, k // 20, replace=False)
clients.loc[idx, "province"] = clients.loc[idx, "province"].str.lower()
idx = rng.choice(k, k // 50, replace=False)
clients.loc[idx, "province"] = " " + clients.loc[idx, "province"] + " "
idx = rng.choice(k, k // 12, replace=False)
clients.loc[idx, "monthly_income"] = np.nan
for col in ["application_date", "signed_date"]:
    s = clients[col]
    out = s.dt.strftime("%Y-%m-%d")
    fmt = rng.random(k)
    out[fmt > 0.92] = s[fmt > 0.92].dt.strftime("%d/%m/%Y")
    out[fmt > 0.98] = s[fmt > 0.98].dt.strftime("%Y/%m/%d")
    clients[col] = out
clients = pd.concat(
    [clients, clients.sample(40, random_state=SEED)],
    ignore_index=True)

# payments: rand-formatted amounts, mixed dates, orphans,
# re-sent duplicates
pay = payments.copy()
amt = pay["amount"].map(lambda a: f"{a:.2f}")
cash = (pay["payment_method"] == "cash deposit") & (
    rng.random(len(pay)) < 0.6)
amt[cash] = pay.loc[cash, "amount"].map(
    lambda a: ("-" if a < 0 else "") + "R"
    + f"{abs(a):,.2f}".replace(",", " ").replace(".", ","))
pay["amount"] = amt
pd_str = pay["paid_on"].dt.strftime("%Y-%m-%d")
odd = rng.random(len(pay)) < 0.03
pd_str[odd] = pay.loc[odd, "paid_on"].dt.strftime("%d/%m/%Y")
pay["paid_on"] = pd_str
orph = rng.choice(len(pay), 18, replace=False)
pay.loc[orph, "client_id"] = [
    f"C{x:05d}" for x in rng.integers(90000, 99999, 18)]
dup = pay.sample(frac=0.004, random_state=SEED).copy()
dup["loaded_at"] = dup["loaded_at"] + pd.Timedelta(days=3)
pay = pd.concat([pay, dup], ignore_index=True)

# ================================================= write
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "payments").mkdir(exist_ok=True)
consultants.to_csv(OUT / "consultants.csv", index=False)
creditors.to_csv(OUT / "creditors.csv", index=False)
clients.drop(columns=[]).to_csv(OUT / "clients.csv", index=False)
events.assign(
    event_date=events["event_date"].dt.strftime("%Y-%m-%d"),
    recorded_at=events["recorded_at"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"),
).to_csv(OUT / "client_events.csv", index=False)
debts.to_csv(OUT / "debts.csv", index=False)
plans.assign(
    proposed_on=plans["proposed_on"].dt.strftime("%Y-%m-%d"),
    accepted_on=plans["accepted_on"].dt.strftime("%Y-%m-%d"),
).to_csv(OUT / "payment_plans.csv", index=False)

pay["load_month"] = pay["loaded_at"].dt.strftime("%Y_%m")
pay["loaded_at"] = pay["loaded_at"].dt.strftime(
    "%Y-%m-%d %H:%M:%S")
for m, part in pay.groupby("load_month"):
    part.drop(columns="load_month").to_csv(
        OUT / "payments" / f"payments_{m}.csv", index=False)

print("consultants  ", len(consultants))
print("creditors    ", len(creditors))
print("clients      ", len(clients))
print("client_events", len(events))
print("debts        ", len(debts))
print("payment_plans", len(plans))
print("payments     ", len(pay),
      f"in {pay['load_month'].nunique()} monthly files")
