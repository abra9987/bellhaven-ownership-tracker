# QA and verification

## Numbers

| What | Count |
|---|---|
| Website locations scraped | 35 (34 in the directory + 1 linked only from the home page) |
| CRM accounts read | 121 |
| CRM contacts read (evidence only) | 67 |
| Locations that matched with nothing to fix | 12 |
| Proposals created | 32 (31 in the first run, 1 added after the independent review) |
| Approved and written | 30 |
| Rejected | 1 (Ashtabula: overwrite a PO Box billing address) |
| Made obsolete by the pipeline itself | 1 (first Sandusky proposal, replaced by a better one) |
| Fields written to the CRM | 112 rows in `data/change_log.csv` |
| Accounts created | 6 |
| Existing accounts changed | 24 |
| CRM accounts after | 127 |
| Automated tests | 25, all pass |

### Approved changes by type

| Type | Count | Accounts |
|---|---|---|
| CHOW: new account + link (billing SOP) | 2 | Tiffin, Marietta |
| Sold away: link to the new owner account (billing SOP) | 1 | Sandusky to Millstone Care of Sandusky |
| Re-parent to Bellhaven | 4 | Lima, Findlay, Zanesville, Kettering |
| Create account | 4 | Amberly Manor, Union Square, Batavia, Carlisle |
| Rename | 9 | Chagrin Falls, Chesterton, Willow Creek, Zanesville, Kettering, Sycamore Ridge, Ashland, Grove City, Arbors Dayton |
| Mark duplicate + Inactive | 7 | Owosso, Monroe x2, Port Clinton, Erie, Kettering x2 |
| Fix address | 1 | Portsmouth zip 45626 to 45662 |
| Not on website: Needs Review | 2 | Alliance, Coldwater |

## End state checks (run after the last approval)

1. **Website against CRM.** 35 website locations. 35 active accounts under the Bellhaven parent that are not
   marked as duplicate or CHOW. The two name lists are equal, one to one.
2. **New accounts.** Exactly 6 accounts have `created_by_candidate = true`: 4 new locations and 2 CHOW accounts.
3. **SOP.** 5 accounts with revenue and open AR were involved:
   - Tiffin and Marietta (wrong parent): old account unchanged except `chow_current_account`. Checked field by field
     in `data/end_state_diff.txt`.
   - Sandusky (sold away): unchanged except `chow_current_account`, which points to the existing Millstone account.
   - Akron, Defiance, Meadville (parent already right): no parent change. Not in the diff at all.
4. **Duplicates.** 7 accounts have `duplicate_of_account` set and status `Inactive`. Each points to an active account.
5. **Re-run.** A full pipeline run after the review found 1 difference (Ashtabula address), already rejected.
   New proposals in the queue: 0.
6. **Diff against the first snapshot.** `scripts/verify_end_state.py` compares the live CRM with
   `data/raw/api/initial/`. Result: 6 new accounts, 24 changed accounts, and every changed field is one we proposed.
   Full output: `data/end_state_diff.txt`. Final snapshot: `data/raw/api/final/`.

## How the result was checked

1. **Snapshot before any write.** All accounts, contacts and website pages were saved first (`data/raw/`).
   This is the baseline for every later check and for the offline dry run.
2. **Dry run first.** `run_pipeline.py --offline --list` shows all proposals without touching the CRM.
3. **Tests.** 25 tests: normalization, the SOP function, one test per edge case, the write step with a fake CRM
   (stale check, no double create, CHOW touches one field), re-run safety, and one regression test on the real snapshot.
4. **Independent second review.** A second AI agent got only the task text, the raw data and the proposal list.
   It did not see the code reasoning. It rebuilt the expected result on its own and compared.
   It confirmed 30 of 31 proposals and found one real miss (Sandusky, see below).
5. **Human review.** The proposal list was reviewed by type, with the evidence and the notes of the second review.
   Five decisions were clicked one by one in the review app (4 approvals, 1 rejection). The other 25 approvals were
   sent in one batch through the same app endpoint, so every write still passed the stale check and the read-back.
6. **Guards on every write.** Stale check before, existing-account check before a create, read-back after.
7. **No probe writes.** The API has no delete, so nothing was created "to test". The first create was a real, approved one.

## What went wrong and how it was caught

- **Sandusky.** The first version said "under Bellhaven, not on the website, owner unknown" and proposed
  `Needs Review`. But "Millstone Care of Sandusky" has the same address, so the facility was sold, and the account
  has revenue and open AR. The SOP applies. The independent review caught it before any write.
  Fix: a new rule and two tests. The old proposal became obsolete automatically on the next run.
- **Demo recording.** The first screen recording captured another browser tab with the same title, so the first
  three decisions (Tiffin, Amberly Manor, Ashtabula) are not on video. The CRM writes were correct.
  The demo was recorded again with Marietta and Carlisle. The Ashtabula rejection was a local queue state only
  (a rejection writes nothing), so it was returned to pending and rejected again on camera.

## Known limits of the checks

- The Kettering survivor is a rule-based choice between three equal accounts. It is correct by our rule,
  but only the team can say if it is the account they would keep.
- Website names are trusted as correct. Nothing checks the website against a second source.
