"""Write one approved proposal to the CRM, verify it, and add it to the change log.

Safety steps for every write:
  1. Read the account again. If the fields changed since the proposal was made, stop ("stale").
  2. Before creating an account, look for an existing one at the same address under the same parent.
  3. After the write, read the account again and check that the new values are there.
"""
import csv
from datetime import datetime
from pathlib import Path

import config
from ownership.normalize import norm_street

LOG_COLUMNS = ["timestamp", "proposal_key", "action", "account_id", "account_name", "field",
               "old_value", "new_value", "source", "reason", "confidence"]


class StaleProposal(Exception):
    pass


def log_change(p: dict, account: dict, field: str, old, new):
    path = Path(config.CHANGE_LOG_PATH)
    is_new_file = not path.exists()
    with path.open("a", newline="") as f:
        writer = csv.writer(f)
        if is_new_file:
            writer.writerow(LOG_COLUMNS)
        source = (p["evidence"].get("site") or {}).get("url", "CRM comparison")
        writer.writerow([datetime.now().isoformat(timespec="seconds"), p["key"], p["action"],
                         account["account_id"], account["name"], field, old, new, source,
                         p["reason"], p["confidence"]])


def with_note(current_note: str, new_line: str) -> str:
    if not new_line or new_line in (current_note or ""):
        return current_note or ""
    return f"{current_note}\n{new_line}".strip()


def check_not_stale(current: dict, old_values: dict):
    for field, expected in old_values.items():
        if current[field] != expected:
            raise StaleProposal(f"{field} is now '{current[field]}', the proposal expected '{expected}'. "
                                f"Run the pipeline again.")


def find_existing_account(crm, fields: dict) -> dict | None:
    """An account at the same address under the same parent (so a retry never creates a second copy)."""
    for a in crm.list_accounts(parent_id=fields["parent_id"]):
        if norm_street(a["billing_street"]) == norm_street(fields["billing_street"]) \
                and a["billing_zip"] == fields["billing_zip"] and not a["duplicate_of_account"]:
            return a
    return None


def update_fields(crm, p: dict, account_id: str, fields: dict, note: str = "") -> dict:
    current = crm.get_account(account_id)
    changes = dict(fields)
    if note:
        changes["note"] = with_note(current["note"], note)
    crm.update_account(account_id, changes)
    after = crm.get_account(account_id)
    for field, value in changes.items():
        if after[field] != value:
            raise RuntimeError(f"Verification failed: {field} is '{after[field]}' after the write.")
        if current[field] != value:
            log_change(p, after, field, current[field], value)
    return after


def create_account(crm, p: dict, fields: dict, note: str) -> dict:
    existing = find_existing_account(crm, fields)
    if existing:
        return existing
    created = crm.create_account({**fields, "note": note})
    after = crm.get_account(created["account_id"])
    for field, value in fields.items():
        if after[field] != value:
            raise RuntimeError(f"Verification failed: new account {field} is '{after[field]}'.")
        log_change(p, after, field, "", value)
    return after


def apply_proposal(crm, p: dict) -> dict:
    """Returns a short result dict. Raises StaleProposal or RuntimeError when nothing should be trusted."""
    if p["action"] == "create":
        account = create_account(crm, p, p["new_values"], p["note"])
        return {"created_account_id": account["account_id"]}

    old = crm.get_account(p["account_id"])
    check_not_stale(old, p["old_values"])

    if p["action"] == "chow":
        # SOP: the old account stays as it is. Only chow_current_account is set on it, with no note.
        new_account = create_account(crm, p, p["new_values"], p["note"])
        update_fields(crm, p, old["account_id"], {"chow_current_account": new_account["account_id"]})
        return {"created_account_id": new_account["account_id"], "old_account_id": old["account_id"]}

    update_fields(crm, p, p["account_id"], p["new_values"], p["note"])
    return {"updated_account_id": p["account_id"]}
