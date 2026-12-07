# Retention team: recommendation

**To:** Head of Client Success · **From:** Devon, Data Analyst · **For:** January budget meeting
*Data: all clients whose plans were accepted from January 2024 to 30 November 2026 (simulated data).*

## Recommendation

**Fund two retention callers for a six-month pilot, starting February.** They call every client who
misses **two payments in a row**. Clients who miss their first payment get an automatic SMS reminder.
At the six-month review we keep the team if dropouts among called clients have fallen by about
**10 a month**. That is the point where the team pays for itself.

## 1. How big is the problem?

- **752 of 5,412 clients** whose plans were accepted have dropped out so far. That is about
  **37 a month** over the last year, and the number grows as the client book grows.
- **About 1 in 9 clients drop out within their first year** on a plan, and **about 1 in 5 within two years**.
- Dropouts come early. Hardly anyone leaves in the first three months, then it picks up: **6 in 10
  dropouts happen in the first year**, typically around **month 10**.

## 2. Are there warning signs?

Yes, and it is a simple one: **missing payments in a row**.

| Payments missed in a row | Share who drop out within the next 3 months |
|---|---|
| None (paid this month) | 0.2% |
| 1 | 5% |
| **2** | **19%** (about 1 in 5) |
| 3 or more | 53% (about 1 in 2) |

- **749 of the 752 dropouts** missed at least two payments in a row before they left.
- Two missed payments still leaves time to act. From the day the list is produced to the day the
  client drops out averages **about 8 weeks**, and is at least 6 weeks for three quarters of them.
- Being behind on payments overall is a weak sign, because many clients who still pay carry old
  arrears. Bounced debit orders matter only because they turn into missed payments.

## 3. Who would the team call?

| Group | Clients a month (last 12 months) | Action |
|---|---|---|
| 1 missed payment | about 750 | Automatic SMS reminder (too many to call) |
| **2 missed in a row (new)** | **about 210** | **Call** |
| 3+ missed in a row (follow-up) | about 80 | Call again |

That is **about 290 cases a month, or about 7 per caller per working day**. Two people can cope, with
time for repeat attempts and follow-ups. The list grows with the business (about 5% of clients on a
plan reach two missed payments each month), so we should look at capacity again at about 6,000 clients.

## 4. Is it worth it?

Two callers cost **R50,000 a month**, the same as the fees from **125 client-months**
(R50,000 ÷ R400). How many dropouts the team must prevent depends on how long a rescued client stays:

| If a rescued client stays another… | Dropouts to prevent each month | Share of expected dropouts from the call list* |
|---|---|---|
| 6 months | 21 | 55% |
| **12 months** | **10** | **28%, about 1 in 4** |
| 24 months | 5 | 14%, about 1 in 7 |

\*Of the ~210 clients a month who reach two missed payments, about 38 would normally drop out within 3 months.

Clients who drop out are typically a year into a plan. Most plans are sized to clear their debts over
**2 to 5 years**, so 12 extra months is a cautious middle case. **On that basis, the team pays for itself if it keeps about 10 clients a
month, about 1 in 4 of the clients on its list who would otherwise drop out.** Each one is also a
client who keeps getting help with their debt.

## What to watch, and the caveats

- **The dashboard** (`docs/retention_dashboard.html`) shows team leads the monthly call list, dropouts,
  and how often clients on the list go on to drop out (18% before any calls).
  **The pilot's target is to bring that figure down to about 13%.**
- **We don't yet know how many clients a call will save**. The data can't tell us that, and it is
  what the pilot tests. The cleanest way to measure it is to leave a random 1 in 5 flagged clients
  uncalled during the pilot and compare the two groups. This is your call to make.
- R400 per client and R25,000 per caller are Finance's working assumptions. About 2% of payments
  reach our system late, so callers should check the latest payment before phoning.
