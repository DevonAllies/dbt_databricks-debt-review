# Data dictionary: simulated debt-review data

All data is **simulated** by `scripts/simulate_debt_review.py`
(seed 42). People, companies and IDs are fictional. Data runs
from January 2024 to 30 November 2026.

The files are deliberately messy, like real source extracts.
Finding and handling the problems is part of the project.

## consultants.csv
Debt counsellors who handle clients.

| Column | Meaning |
|---|---|
| consultant_id | Consultant key, e.g. K001 |
| consultant_name | Full name |
| team | Team the consultant works in |
| start_date | Date the consultant joined |

## creditors.csv
Credit providers that clients owe money to.

| Column | Meaning |
|---|---|
| creditor_id | Creditor key, e.g. CR01 |
| creditor_name | Company name |
| creditor_type | bank, retailer, microlender, vehicle finance, telecoms |

## clients.csv
One row per applicant, showing their **current** state.

| Column | Meaning |
|---|---|
| client_id | Client key, e.g. C00001 |
| first_name, last_name, email, phone | Personal information (POPIA) |
| province | Province of residence |
| employment_status | employed, self-employed, contract, unemployed, pensioner |
| monthly_income | Declared monthly income (rand) |
| consultant_id | Assigned consultant |
| application_date | Date the application was received |
| signed_date | Date the client signed up for debt review (blank if never) |
| status | applied, signed, active, completed, dropped_out, withdrawn |

## client_events.csv
The client journey, one row per event.

| Column | Meaning |
|---|---|
| client_id | Client key |
| event_type | application_received, documents_complete, signed, proposal_sent, proposal_accepted, proposal_rejected, completed, dropped_out, withdrawn |
| event_date | When the event happened |
| recorded_at | When it was captured in the system |

## debts.csv
Each client's debts at the time they signed.

| Column | Meaning |
|---|---|
| debt_id | Debt key |
| client_id | Client key |
| creditor_id | Creditor key |
| debt_type | credit card, personal loan, overdraft, store account, short-term loan, vehicle finance, phone contract |
| balance_at_signing | Outstanding balance when the client signed (rand) |
| interest_rate_pct | Annual interest rate before debt review |
| instalment_before_review | Monthly instalment before debt review (rand) |

## payment_plans.csv
Restructured repayment plans. A client can have more than one
version if the plan was restructured.

| Column | Meaning |
|---|---|
| plan_id | Plan key |
| client_id | Client key |
| version | 1 = original plan, 2 = restructured |
| monthly_instalment | Agreed monthly payment (rand) |
| proposed_on | Date the proposal was sent |
| accepted_on | Date credit providers accepted it |
| plan_status | accepted |

## payments/payments_YYYY_MM.csv
Client payments, one file per **load month** (the month the
record arrived in the system, not the month it was paid).

| Column | Meaning |
|---|---|
| payment_id | Payment key |
| client_id | Client key |
| paid_on | Date of the payment |
| amount | Amount (rand); negative for reversals |
| payment_method | debit order, EFT, cash deposit |
| payment_type | payment or reversal |
| reversal_of | For a reversal, the payment_id it reverses |
| loaded_at | When the record was loaded |
