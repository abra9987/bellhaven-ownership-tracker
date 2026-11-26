# Writeup

## Matching approach

I match on the building, not on the name. Names change when a facility is sold. The address stays.

Each website location is scored against every CRM account. Separate signals add up:
same street and zip 0.60, same phone 0.25, website administrator found among the account contacts 0.15,
name similarity up to 0.20, same city 0.05. A score of 0.60 or more is a match.
Addresses are normalized first ("Avenue" and "Ave", "Northwest" and "NW").
On the real data, true matches scored 0.65 or more and the best wrong candidate scored 0.20, so the threshold sits in a wide gap.

This handled the traps in the data: an "Amberly Manor" in Colorado, "Bellhaven of New Carlisle" in Ohio against
"Bellhaven of Carlisle" in Pennsylvania, and "Union Square Senior Living" in the same city at another address.
It also found Ashtabula, where the CRM address is a PO Box, through phone and administrator.

Every difference becomes a separate proposal with evidence: website data and CRM data side by side, the signals,
the score, and for new accounts the three closest candidates. Nothing is written without an approval through the review app.

The billing SOP is one small function, called before every parent change. Results:
- Tiffin and Marietta had the wrong parent, revenue and open AR. Each got a new account under Bellhaven, and the old
  account only got `chow_current_account`.
- Sandusky left the Bellhaven website and a Millstone account exists at the same address. It has revenue and open AR,
  so the old account only got `chow_current_account`, pointing to the existing Millstone account.
- Lima, Findlay, Zanesville and Kettering had no billing lock and were re-parented directly.
- Akron, Defiance and Meadville have revenue and open AR, but their parent was already right. They were not touched.

Other choices:
- Accounts for the same building under a previous owner (no billing lock) are marked as duplicates of the Bellhaven account.
- Alliance and Coldwater are under Bellhaven but not on the website, and nothing shows a new owner. They are set to
  `Needs Review` with a note. I did not guess.
- Kettering has three equal accounts. The system keeps one by a fixed rule and shows a warning with low confidence.
  I approved it, and I would ask the team what their rule is.
- I rejected one proposal: replacing the Ashtabula PO Box. The field is a billing address, so a PO Box can be right.

End state: 35 website locations, 35 active accounts under Bellhaven, names equal one to one. 30 changes approved,
1 rejected, 6 accounts created. A second pipeline run proposes nothing new.

## How I used AI tools

I worked with Claude Code. I set the rules and made the decisions: match on address, keep the SOP as one tested function,
no write without approval, snapshot before any write, no test creates because the API has no delete.
Claude wrote the code, the tests and the documents.

I did not trust the first result. Checks:
1. A read-only snapshot of the CRM and the website before any write, used as the baseline.
2. 25 tests, one per edge case, plus a regression test on the real data.
3. A second AI agent that only got the task text and the raw data, not my reasoning. It confirmed 30 proposals and
   found one real miss: Sandusky was flagged as "owner unknown", but a Millstone account had the same address.
   I fixed the rule before anything was written.
4. I went through the proposal list by type, with the evidence and the second reviewer's notes, and decided:
   approve 30, reject 1. Six decisions were clicked one by one in the review app (5 approvals, 1 rejection). The other 25 approvals were
   sent in one batch through the same app endpoint, with the same stale check and read-back on every write.
5. After the review, a field-by-field diff of the CRM against the first snapshot.

For the demo video I recorded the voice separately and it was edited onto the screen recording.

## What I would build next

1. A second source for ownership, such as CMS ownership data or state licensing records, so we do not depend on one website.
2. A guard for a broken scraper: if the number of locations drops sharply, stop and alert instead of proposing.
3. Address validation with USPS or a geocoder, to survive typos and suite numbers.
4. An LLM step only for unclear pairs (score between 0.35 and 0.60), shown as evidence, never applied automatically.
5. Moving contacts from a losing duplicate to the surviving account, and from the old CHOW account to the new one.
6. Reviewer names, a shared database and a Slack message with the daily summary.

Details are in the repo: `docs/02_decisions.md`, `docs/03_edge_cases.md`, `docs/04_qa_and_verification.md`.
