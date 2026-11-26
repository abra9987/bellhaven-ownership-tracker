"""After the review: compare the live CRM with the first snapshot and print every changed field.

    uv run python scripts/verify_end_state.py
"""
import json
import sys

sys.path.insert(0, ".")  # so the script can be run from the project folder
from ownership.crm import CRM

before = {a["account_id"]: a for a in json.load(open("data/raw/api/initial/accounts.json"))}
after = {a["account_id"]: a for a in CRM().list_accounts()}
IGNORED = {"updated_at", "parent_name"}

changed_accounts = 0
for account_id, now in sorted(after.items(), key=lambda kv: kv[1]["name"]):
    old = before.get(account_id)
    if old is None:
        print(f"NEW      {account_id} {now['name']} | parent: {now['parent_name']} | created_by_candidate={now['created_by_candidate']}")
        changed_accounts += 1
        continue
    diffs = {k: (old[k], now[k]) for k in now if k not in IGNORED and old.get(k) != now[k]}
    if diffs:
        changed_accounts += 1
        print(f"CHANGED  {account_id} {old['name']}")
        for field, (was, new) in diffs.items():
            print(f"           {field}: {was!r} -> {new!r}")
print(f"\nAccounts before: {len(before)}, now: {len(after)}, new: {len(after) - len(before)}, touched: {changed_accounts}")
