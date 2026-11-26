# Bellhaven ownership tracker

A small system that keeps the CRM in line with the Bellhaven Senior Living website:
every facility should sit under the right parent company account.

It was built for the Clipboard Health analyst assessment. The task text is in [docs/00_task.md](docs/00_task.md).

## How it works

```
website  ->  scraper  \
                       ->  matcher  ->  review queue (SQLite)  ->  review app  ->  CRM API
CRM API  ->  accounts /                                            approve / reject
```

1. **Scraper** reads every community page on the website (35 locations).
2. **Matcher** compares each location with every CRM account and gives a score.
   Differences become proposals. The matcher is pure logic and never writes anything.
3. **Review queue** stores proposals and decisions. A decided proposal is never proposed again.
4. **Review app** shows each proposal with its evidence. Approve writes to the CRM and verifies the write.
   Reject writes nothing. Nothing reaches the CRM without a click.

## Run it

```bash
cp .env.example .env          # then put your CRM token in .env
uv sync                       # install dependencies
uv run python run_pipeline.py # scrape + match, fill the review queue (no CRM writes)
uv run python app.py          # review app at http://127.0.0.1:5000
```

Other commands:

```bash
uv run pytest -q                              # tests
uv run python run_pipeline.py --offline --list # dry run on the saved pages and the first CRM snapshot
uv run python scripts/snapshot.py some_label  # save a read-only copy of the CRM to data/raw/api/
uv run python scripts/verify_end_state.py     # diff the live CRM against the first snapshot
```

## Daily schedule

The pipeline is safe to run every day because it only proposes.
GitHub Actions version: [.github/workflows/daily.yml](.github/workflows/daily.yml). It needs the repository secrets
`CRM_API_BASE` and `CRM_API_TOKEN`. They are not set in this repo, so the scheduled run is expected to fail here.
It is included to show the configuration.
Cron version:

```
0 8 * * *  cd /path/to/repo && uv run python run_pipeline.py >> data/pipeline.log 2>&1
```

Re-run safety comes from the proposal key (action + account + location + new values).
The same finding always gets the same key, and the queue ignores keys it already knows.
After an approved change the CRM no longer differs, so the finding does not come back.
After a rejection the finding does come back, but its key is already marked rejected.

## Where things live

| Path | What it does |
|---|---|
| `config.py` | Every threshold, weight and mapping. The place to change a rule. |
| `ownership/scraper.py` | Website to list of locations. |
| `ownership/normalize.py` | Address and name cleanup, name similarity. |
| `ownership/matcher.py` | Scoring, classification, proposals. |
| `ownership/sop.py` | The billing SOP: re-parent or CHOW. |
| `ownership/store.py` | Review queue in SQLite. |
| `ownership/apply.py` | Writes one approved proposal, verifies it, logs it. |
| `ownership/crm.py` | CRM API client. |
| `run_pipeline.py` | The daily job. |
| `app.py`, `templates/` | Review app. |
| `tests/` | 25 tests: one per edge case, the SOP, writes, re-runs, real snapshot. |
| `data/raw/` | Raw website pages and the CRM snapshot taken before any write. |
| `data/change_log.csv` | Every field written to the CRM: old value, new value, source, reason, confidence. |
| `data/review_decisions.csv` | Export of the review queue: every proposal and its decision. |
| `data/end_state_diff.txt` | Field-by-field diff of the CRM, before against after. |

## Result

35 website locations, 121 CRM accounts. 32 proposals: 30 approved and written, 1 rejected, 1 made obsolete.
6 accounts created, 24 changed. After the review the CRM has 35 active accounts under Bellhaven for 35 website
locations, with equal names. A second run proposes nothing new. Numbers and checks: [docs/04_qa_and_verification.md](docs/04_qa_and_verification.md).

## Key decisions (short)

- Address is the main matching key, the name is a weak signal. Names change when a facility is sold, addresses do not. [Details](docs/02_decisions.md)
- The SOP is one small function with its own tests. A CHOW touches the old account in one field only. [Details](docs/03_edge_cases.md)
- Accounts for the same building under a previous owner are treated as duplicates of the Bellhaven account.
- Accounts under Bellhaven that left the website are set to `Needs Review` with a note. We do not guess the new owner.
  If another owner already has an account at that address, the SOP is applied instead.
- Every write is checked three times: stale check before, existing-account check before a create, read-back after.

## Documents

- [docs/00_task.md](docs/00_task.md): the task, verbatim
- [docs/01_api_and_data.md](docs/01_api_and_data.md): API endpoints, data model, oddities
- [docs/02_decisions.md](docs/02_decisions.md): decision log
- [docs/03_edge_cases.md](docs/03_edge_cases.md): every hard case and how it is handled
- [docs/04_qa_and_verification.md](docs/04_qa_and_verification.md): how the result was checked, with numbers
- [docs/05_worklog.md](docs/05_worklog.md): time log
- [docs/07_open_questions.md](docs/07_open_questions.md): assumptions and questions for the team
- [docs/writeup.md](docs/writeup.md): the submission writeup
