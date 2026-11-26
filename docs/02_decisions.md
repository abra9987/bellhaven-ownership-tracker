# Decisions

Format: decision, options considered, why this one, what we would do with more time.

## 1. Address is the main matching key, the name is a weak signal

- **Options:** match by name; match by address; fuzzy match on everything; ask an LLM.
- **Chosen:** a score built from separate signals. Same street and zip gives 0.60. Phone 0.25,
  administrator found among the account contacts 0.15, name similarity up to 0.20, same city 0.05.
  A pair is a match at 0.60 or more.
- **Why:** this task is about ownership changes. When a facility is sold, the name changes and the building
  does not. The name is also where the traps are: "Amberly Manor" exists in Colorado, "Bellhaven of New Carlisle"
  is not "Bellhaven of Carlisle". A score from named signals is easy to explain to a reviewer and easy to tune.
- **With more time:** check addresses against USPS or a geocoder, so "Suite 2" and typos in the street do not break the match.

## 2. No LLM inside the pipeline

- **Options:** LLM for matching; LLM only for unclear pairs; rules only.
- **Chosen:** rules only.
- **Why:** 35 locations and 121 accounts are small enough for clear rules. Rules give the same answer every day,
  which a daily job needs. AI was used to build and check the system, not to make the decisions in it.
- **With more time:** an LLM step for the grey zone only (score 0.35 to 0.60), with its answer shown as evidence, never auto-applied.

## 3. One proposal per change, not one per account

- **Options:** one big proposal per account; one proposal per field group.
- **Chosen:** separate proposals: rename, re-parent, address, duplicate and so on.
- **Why:** a reviewer can approve the rename and reject the address change on the same account.
  The change log is also cleaner.
- **Exception:** a CHOW is one proposal with two writes (create, then link), because half of it makes no sense.

## 4. The SOP is one function, checked before every parent change

- **Chosen:** `ownership/sop.py`, `parent_change_method(account)` returns `chow` or `reparent`.
  It is called in exactly one place in the matcher.
- **Why:** the task says this rule matters as much as the matching. One function means one place to read,
  test and change. On a CHOW the matcher also stops making other proposals for the old account,
  because the SOP says to leave it exactly as it is.

## 5. Previous-owner accounts at the same address are duplicates

- **Case:** "Cedar Trail of Monroe" and "Monroe Gardens Care Center" have the same address as
  "Bellhaven Gardens of Monroe". None of them has revenue or AR.
- **Options:** leave them; re-parent them; mark them as duplicates of the Bellhaven account.
- **Chosen:** mark as duplicate (`duplicate_of_account` + `Inactive`), as the task convention says.
- **Why:** they are the same building. A rep who finds the old account should be sent to the current one.
  If such an account had revenue and open AR, the proposal carries a warning and low confidence.

## 6. Which duplicate survives

- **Order:** already under Bellhaven, has revenue history, more strong signals (address, phone, contact),
  more contacts, has no parent, lowest account id.
- **Why:** keep the account that already holds the most correct data and history.
- **Honest limit:** for Kettering three accounts are equal on every real signal. The last two rules are a tie-break,
  not evidence. Those proposals get confidence 0.50 and a visible warning.

## 7. Accounts under Bellhaven that are not on the website get `Needs Review`

- **Options:** set Inactive; remove the parent; flag for review.
- **Chosen:** status `Needs Review` plus a note. The parent is not touched.
- **Why:** the website tells us Bellhaven no longer lists the facility. It does not tell us who owns it now,
  or whether it closed. Removing the parent would be a guess.
- **Exception found in review:** if another owner already has an account at the same address, we do know
  the new owner. Then the SOP decides: with revenue and open AR the old account only gets
  `chow_current_account` pointing to the existing new-owner account (Sandusky and Millstone). Without a billing
  lock the old copy is marked as a duplicate of it. The first version of the matcher missed this. An independent
  AI reviewer that only saw the task text and the raw data caught it before anything was written.

## 8. Cosmetic renames are proposed, but marked

- **Case:** "Rehab and Nursing" against "Rehabilitation & Nursing".
- **Chosen:** propose them, labelled "spelling difference only". One flag in `config.py` turns them off.
- **Why:** the website name is what the customer calls itself, and equal names make future matching easier.
  The reviewer still decides.

## 9. Phone and contacts are evidence only

- **Chosen:** no proposals for phone or contacts (flag in `config.py` for phone).
- **Why:** the task is about ownership. Half of the phones differ, and a billing or main-line phone in the CRM
  can be right even when the website shows another one. That would be noise in the review queue.

## 10. SQLite for the queue, CSV for the change log

- **Why:** one file, no server, easy to open in a demo. The CSV change log is readable by anyone.
- **With more time:** a shared database and reviewer names, so two reviewers can work at once.

## 11. Every write is guarded

- **Before:** read the account again. If a field differs from what the proposal saw, stop and mark it obsolete.
- **Before a create:** look for an account at the same address under the same parent. If it exists, use it.
- **After:** read the account back and compare. A mismatch marks the proposal as failed.
