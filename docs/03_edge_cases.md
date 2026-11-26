# Edge cases

Each case has a real example from the data and a test in `tests/`.

| # | Case | Real example | What the system does | Test |
|---|---|---|---|---|
| 1 | Confident match, nothing to fix | Bellhaven of Goshen ("College Avenue" against "College Ave") | No proposal. Counted as "confident, no change". | `test_confident_match_makes_no_proposal` |
| 2 | Outdated name | Riverbend Manor Care Center is now Bellhaven of Chagrin Falls | `rename` proposal. Matched by address, not by name. | `test_outdated_name_gives_rename` |
| 3 | Spelling-only name difference | "Rehab and Nursing" against "Rehabilitation & Nursing" | `rename` proposal marked as cosmetic. Can be switched off. | `test_name_difference_levels` |
| 4 | Wrong parent, no billing lock | Bellhaven Crossings of Lima under Harborview, revenue 47,000, AR 0 | `reparent`: change `parent_id`. | `test_wrong_parent_without_billing_lock_is_reparented` |
| 5 | No parent at all | Bellhaven Meadows of Findlay | `reparent` from empty to Bellhaven. | `test_missing_parent_is_reparented` |
| 6 | Wrong parent WITH revenue and open AR | Bellhaven of Tiffin (84,000 / 12,400), Bellhaven of Marietta (51,250 / 3,800) | `chow`: create a new account under Bellhaven, set `chow_current_account` on the old one. No other change to the old one. | `test_wrong_parent_with_billing_lock_is_chow_and_nothing_else`, `test_chow_creates_new_account_and_only_links_the_old_one` |
| 7 | Revenue and open AR, parent already right | Akron, Defiance, Meadville | The SOP is not triggered. No parent proposal. | `test_billing_locked_account_with_right_parent_is_left_alone` |
| 8 | Location has no CRM account | Bellhaven of Batavia | `create` proposal. Evidence shows the 3 closest accounts and their scores. | `test_location_without_account_gives_create_and_ignores_decoys` |
| 9 | Decoy: same name, other place | "Amberly Manor" in Colorado Springs against Amberly Manor in Hudson, OH | Not matched. Name alone gives at most 0.20. | same test |
| 10 | Decoy: same city, other facility | Union Square Senior Living, Maplewood Senior Care Center | Not matched. City alone gives 0.05. | same test |
| 11 | Decoy: similar name | Bellhaven of New Carlisle (OH) against Bellhaven of Carlisle (PA) | Not matched. A new account is proposed for Carlisle. | `test_initial_snapshot_gives_the_expected_proposals` |
| 12 | True duplicate | Bellhaven of Owosso exists twice | Keep the one with phone and administrator match. Other: `duplicate_of_account` + `Inactive`. | `test_duplicates_keep_the_bellhaven_account` |
| 13 | Previous-owner copy at the same address | Harborview Shores of Erie, Cedar Trail of Monroe | Marked as duplicate of the Bellhaven account. | same test |
| 14 | Several equal candidates | Three Kettering accounts, none under Bellhaven | Survivor picked by tie-break rule. All related proposals get confidence 0.50 and a warning. | `test_equal_duplicates_use_tie_break_and_low_confidence` |
| 15 | Under Bellhaven, not on the website, no trace of a new owner | Alliance, Coldwater | `off_website`: status `Needs Review` and a note. Parent untouched. | `test_account_under_bellhaven_but_not_on_website_is_flagged_only` |
| 15a | Sold away from Bellhaven, WITH revenue and open AR | Bellhaven of Sandusky (130,000 / 5,200). "Millstone Care of Sandusky" has the same address. | `chow_link`: the SOP applies in the other direction. The old account stays as it is, and `chow_current_account` points to the new owner account that already exists. Nothing is created. | `test_sold_away_with_billing_lock_links_to_the_new_owner_account` |
| 15b | Sold away from Bellhaven, no billing lock | no real example | The old Bellhaven copy is marked as a duplicate of the new owner account. | `test_sold_away_without_billing_lock_is_duplicate_of_new_owner_account` |
| 16 | Address is a PO Box | Bellhaven of Ashtabula | Matched by phone, administrator and name. Address proposal has confidence 0.40: a billing PO Box can be right. | `test_po_box_account_is_matched_by_phone_and_contact` |
| 17 | Zip typo | Portsmouth 45626 against 45662 | Matched on street and city. `fix_address` proposal. | `test_zip_typo_still_matches_and_proposes_fix` |
| 18 | Location hidden from the directory | Findlay is only on the home page | The scraper also follows home page links. | checked in the run summary |
| 19 | Second run | any | Decided proposals are not proposed again. Resolved accounts (`chow_current_account` or `duplicate_of_account` set) are skipped. | `test_rerun_does_not_repropose_decided_items`, `test_resolved_accounts_are_ignored_on_the_next_run` |
| 20 | CRM changed after the proposal was made | any | Stale check stops the write. Proposal becomes obsolete. | `test_stale_proposal_is_not_written` |
| 21 | Create is clicked twice or retried | any | The existing account at that address is reused. No second create. | `test_create_is_not_repeated_on_retry` |
| 22 | Finding disappears before review | any | The pending proposal becomes obsolete. | `test_pending_proposal_becomes_obsolete_when_the_finding_disappears` |

## Cases we do not handle yet

- A facility that moved to a new address and was renamed at the same time. It would look like one closed and one new.
- Two different facilities at the same street address (a campus). They would be seen as duplicates.
- A sold facility that the new owner lists on another website. We only read the Bellhaven site.
- Contacts on a losing duplicate are not moved to the survivor.
