"""Match website locations to CRM accounts and turn the differences into proposals.

This module is pure logic: it takes lists of dicts and returns lists of dicts.
It never calls the website or the CRM, so it is easy to test.
"""
from datetime import date

import config
from ownership import sop
from ownership.normalize import (is_po_box, name_difference, name_similarity,
                                 norm_phone, norm_street)


# ---------- scoring ----------

def score_pair(location: dict, account: dict, contact_names: set[str]) -> dict:
    """Compare one website location with one CRM account. Returns the signals and the score."""
    same_street = bool(norm_street(account["billing_street"])) and \
        norm_street(account["billing_street"]) == norm_street(location["street"])
    same_zip = account["billing_zip"] == location["zip"]
    same_city = (account["billing_city"].lower(), account["billing_state"]) == \
        (location["city"].lower(), location["state"])
    signals = {
        "address_full": same_street and same_zip,
        "address_no_zip": same_street and same_city and not same_zip,
        "phone": bool(norm_phone(location["phone"])) and norm_phone(location["phone"]) == norm_phone(account["phone"]),
        "admin_contact": location["administrator"].lower() in contact_names,
        "city_state": same_city,
        "name": name_similarity(account["name"], location["name"]),
    }
    score = sum(config.WEIGHTS[k] for k in signals if k != "name" and signals[k])
    score += config.WEIGHTS["name"] * signals["name"]
    return {"signals": signals, "score": round(min(score, 1.0), 2)}


def strong_signal_count(signals: dict) -> int:
    return sum(bool(signals[k]) for k in ("address_full", "address_no_zip", "phone", "admin_contact"))


def pick_survivor(matches: list[dict], bellhaven_id: str) -> tuple[dict, bool]:
    """When several accounts match one location, choose the one to keep.

    Order of preference: already under Bellhaven, has billing history, more strong
    signals, more contacts, has no parent at all, then the lowest account id.
    Returns the survivor and True if only the last two tie-break rules decided it.
    """
    def evidence_rank(m):
        a = m["account"]
        return (a["parent_id"] == bellhaven_id, (a["lifetime_revenue"] or 0) > 0,
                strong_signal_count(m["signals"]), m["contact_count"])

    def full_rank(m):
        return evidence_rank(m) + (m["account"]["parent_id"] == "",)

    ordered = sorted(matches, key=lambda m: m["account"]["account_id"])
    ordered = sorted(ordered, key=full_rank, reverse=True)
    survivor = ordered[0]
    tie_broken = len(ordered) > 1 and evidence_rank(ordered[0]) == evidence_rank(ordered[1])
    return survivor, tie_broken


# ---------- helpers ----------

def site_care_types(location: dict) -> list[str]:
    return [config.CARE_TYPE_MAP.get(c, c) for c in location["care_offerings"]]


def account_summary(account: dict) -> dict:
    keys = ("account_id", "name", "parent_name", "billing_street", "billing_city", "billing_state",
            "billing_zip", "care_type", "status", "phone", "lifetime_revenue", "outstanding_ar")
    return {k: account[k] for k in keys}


def new_account_fields(location: dict, bellhaven_id: str) -> dict:
    return {
        "name": location["name"],
        "parent_id": bellhaven_id,
        "billing_street": location["street"],
        "billing_city": location["city"],
        "billing_state": location["state"],
        "billing_zip": location["zip"],
        "care_type": site_care_types(location)[0],
        "status": "Active",
        "phone": location["phone"],
    }


def confidence_label(confidence: float) -> str:
    if confidence >= config.CONFIDENT_THRESHOLD:
        return "high"
    return "medium" if confidence >= config.MATCH_THRESHOLD else "low"


def proposal(action, title, reason, confidence, evidence, account=None, location=None,
             old_values=None, new_values=None, note=""):
    return {
        "action": action,
        "account_id": account["account_id"] if account else "",
        "location_slug": location["slug"] if location else "",
        "title": title,
        "reason": reason,
        "confidence": confidence,
        "old_values": old_values or {},
        "new_values": new_values or {},
        "note": note,
        "evidence": evidence,
    }


# ---------- main ----------

def build_proposals(locations: list[dict], accounts: list[dict], contacts: list[dict]) -> tuple[list[dict], dict]:
    today = date.today().isoformat()
    bellhaven = next(a for a in accounts if a["name"] == config.PARENT_ACCOUNT_NAME)
    bellhaven_id = bellhaven["account_id"]

    contact_names, contact_count = {}, {}
    for c in contacts:
        if c["is_active"]:
            contact_names.setdefault(c["account_id"], set()).add(c["name"].lower())
            contact_count[c["account_id"]] = contact_count.get(c["account_id"], 0) + 1

    # Accounts we never match: parent companies and accounts already resolved by an earlier run.
    candidates = [a for a in accounts
                  if not a["name"].endswith("(Parent Account)")
                  and not a["duplicate_of_account"] and not a["chow_current_account"]]

    proposals, matched_ids = [], set()
    summary = {"locations": len(locations), "confident_no_change": 0}

    for loc in locations:
        scored = []
        for a in candidates:
            result = score_pair(loc, a, contact_names.get(a["account_id"], set()))
            scored.append({"account": a, "contact_count": contact_count.get(a["account_id"], 0), **result})
        scored.sort(key=lambda m: m["score"], reverse=True)
        matches = [m for m in scored if m["score"] >= config.MATCH_THRESHOLD]
        site = {k: loc[k] for k in ("name", "street", "city", "state", "zip", "care_offerings",
                                    "administrator", "phone", "url")}

        # --- no CRM account for this location ---
        if not matches:
            nearest = [{"score": m["score"], **account_summary(m["account"])} for m in scored[:3]]
            proposals.append(proposal(
                "create", f"Create account: {loc['name']}",
                f"The website lists this location, but no CRM account reaches the match threshold "
                f"({config.MATCH_THRESHOLD}). The closest accounts are shown as evidence.",
                1 - scored[0]["score"] if scored else 1.0,
                {"site": site, "closest_accounts": nearest}, location=loc,
                new_values=new_account_fields(loc, bellhaven_id),
                note=f"[{today}] Created from the Bellhaven website listing {loc['url']}."))
            continue

        survivor, tie_broken = pick_survivor(matches, bellhaven_id)
        acct = survivor["account"]
        matched_ids.update(m["account"]["account_id"] for m in matches)
        confidence = 0.5 if tie_broken else survivor["score"]
        evidence = {"site": site, "crm": account_summary(acct), "signals": survivor["signals"],
                    "match_score": survivor["score"]}
        if tie_broken:
            evidence["tie_break"] = ("Several accounts match this location equally well. The survivor was "
                                     "picked by rule: no parent first, then lowest account id.")
        before = len(proposals)

        # --- other accounts for the same location are duplicates ---
        for m in matches:
            other = m["account"]
            if other is acct:
                continue
            warning = " It has revenue and open AR, check with billing before approving." \
                if sop.has_billing_lock(other) else ""
            proposals.append(proposal(
                "mark_duplicate", f"Duplicate: {other['name']} -> {acct['name']}",
                f"Same location as account {acct['account_id']} ({acct['name']}). "
                f"This copy is under '{other['parent_name'] or 'no parent'}'.{warning}",
                0.5 if (tie_broken or warning) else m["score"],
                {"site": site, "crm": account_summary(other), "survivor": account_summary(acct),
                 "signals": m["signals"], "match_score": m["score"], **({"tie_break": evidence["tie_break"]} if tie_broken else {})},
                account=other, location=loc,
                old_values={"duplicate_of_account": other["duplicate_of_account"], "status": other["status"]},
                new_values={"duplicate_of_account": acct["account_id"], "status": config.DUPLICATE_STATUS},
                note=f"[{today}] Duplicate of {acct['account_id']} ({loc['name']}): same address. Set Inactive."))

        # --- wrong parent: follow the billing SOP ---
        if acct["parent_id"] != bellhaven_id:
            old_parent = acct["parent_name"] or "no parent"
            if sop.parent_change_method(acct) == "chow":
                proposals.append(proposal(
                    "chow", f"Change of ownership: {loc['name']}",
                    f"The website lists this location as Bellhaven, but the CRM parent is '{old_parent}'. "
                    f"The account has revenue (${acct['lifetime_revenue']:,}) AND open AR "
                    f"(${acct['outstanding_ar']:,}), so the SOP says: do not change it. Create a new account "
                    f"under Bellhaven and set chow_current_account on the old one.",
                    confidence, evidence, account=acct, location=loc,
                    old_values={"parent_id": acct["parent_id"], "chow_current_account": acct["chow_current_account"]},
                    new_values=new_account_fields(loc, bellhaven_id),
                    note=f"[{today}] Created by change of ownership (CHOW). Previous account: "
                         f"{acct['account_id']} under '{old_parent}'."))
                continue  # the old account must stay exactly as it is: no other proposals for it
            proposals.append(proposal(
                "reparent", f"Move to Bellhaven: {acct['name']}",
                f"The website lists this location as Bellhaven, but the CRM parent is '{old_parent}'. "
                f"SOP check: revenue ${acct['lifetime_revenue']:,}, open AR ${acct['outstanding_ar']:,}. "
                f"Not both above zero, so the parent is changed directly.",
                confidence, evidence, account=acct, location=loc,
                old_values={"parent_id": acct["parent_id"]}, new_values={"parent_id": bellhaven_id},
                note=f"[{today}] Parent changed from '{old_parent}' to Bellhaven Senior Living (website listing)."))

        # --- outdated name ---
        difference = name_difference(acct["name"], loc["name"])
        if difference == "different" or (difference == "cosmetic" and config.PROPOSE_COSMETIC_RENAMES):
            kind = "The CRM name is outdated." if difference == "different" else \
                "Spelling difference only (same words after normalization)."
            proposals.append(proposal(
                "rename", f"Rename: {acct['name']} -> {loc['name']}",
                f"The website name is '{loc['name']}'. {kind}",
                confidence, {**evidence, "name_difference": difference}, account=acct, location=loc,
                old_values={"name": acct["name"]}, new_values={"name": loc["name"]},
                note=f"[{today}] Renamed from '{acct['name']}' to match the Bellhaven website."))

        # --- address differs (after normalization) ---
        if norm_street(acct["billing_street"]) != norm_street(loc["street"]) or acct["billing_zip"] != loc["zip"] \
                or acct["billing_city"].lower() != loc["city"].lower() or acct["billing_state"] != loc["state"]:
            po_box = is_po_box(acct["billing_street"])
            reason = "The CRM address differs from the website address."
            if po_box:
                reason += (" The CRM value is a PO Box. This field is a BILLING address, so a PO Box can be "
                           "correct. Reject unless billing confirms the street address.")
            proposals.append(proposal(
                "fix_address", f"Fix address: {acct['name']}", reason,
                0.4 if po_box else confidence, evidence, account=acct, location=loc,
                old_values={k: acct[k] for k in ("billing_street", "billing_city", "billing_state", "billing_zip")},
                new_values={"billing_street": loc["street"], "billing_city": loc["city"],
                            "billing_state": loc["state"], "billing_zip": loc["zip"]},
                note=f"[{today}] Address corrected to match the Bellhaven website."))

        # --- care type not among the website offerings ---
        if config.PROPOSE_CARE_TYPE_FIXES and acct["care_type"] not in site_care_types(loc):
            proposals.append(proposal(
                "fix_care_type", f"Fix care type: {acct['name']}",
                f"CRM care type is '{acct['care_type'] or 'empty'}', the website lists {loc['care_offerings']}.",
                confidence, evidence, account=acct, location=loc,
                old_values={"care_type": acct["care_type"]}, new_values={"care_type": site_care_types(loc)[0]},
                note=f"[{today}] Care type set from the Bellhaven website."))

        # --- listed on the website but not Active in the CRM ---
        if acct["status"] != "Active":
            proposals.append(proposal(
                "reactivate", f"Set Active: {acct['name']}",
                f"The location is listed on the website, but the CRM status is '{acct['status']}'.",
                confidence, evidence, account=acct, location=loc,
                old_values={"status": acct["status"]}, new_values={"status": "Active"},
                note=f"[{today}] Set Active: listed on the Bellhaven website."))

        if config.PROPOSE_PHONE_UPDATES and norm_phone(acct["phone"]) != norm_phone(loc["phone"]):
            proposals.append(proposal(
                "fix_phone", f"Fix phone: {acct['name']}", "The CRM phone differs from the website phone.",
                confidence, evidence, account=acct, location=loc,
                old_values={"phone": acct["phone"]}, new_values={"phone": loc["phone"]},
                note=f"[{today}] Phone set from the Bellhaven website."))

        if len(proposals) == before:
            summary["confident_no_change"] += 1

    # --- accounts under Bellhaven that the website no longer lists ---
    for a in candidates:
        if a["parent_id"] != bellhaven_id or a["account_id"] in matched_ids:
            continue
        # Is there an account for the same building under another owner? Then the facility was sold.
        new_owner = next((o for o in candidates if o is not a and o["parent_id"] not in ("", bellhaven_id)
                          and norm_street(o["billing_street"]) == norm_street(a["billing_street"])
                          and o["billing_zip"] == a["billing_zip"]), None)
        if new_owner:
            evidence = {"crm": account_summary(a), "survivor": account_summary(new_owner), "site": None}
            sold = (f"Not on the Bellhaven website, and account {new_owner['account_id']} ({new_owner['name']}) "
                    f"under '{new_owner['parent_name']}' has the same address. The facility was sold. ")
            if sop.has_billing_lock(a):
                proposals.append(proposal(
                    "chow_link", f"Sold to another owner: {a['name']}",
                    sold + f"This account has revenue (${a['lifetime_revenue']:,}) AND open AR "
                    f"(${a['outstanding_ar']:,}), so the SOP says: leave it as it is. The new owner's account "
                    f"already exists, so we only set chow_current_account to it. Nothing is created.",
                    0.85, evidence, account=a,
                    old_values={"chow_current_account": a["chow_current_account"]},
                    new_values={"chow_current_account": new_owner["account_id"]}))
            else:
                proposals.append(proposal(
                    "mark_duplicate", f"Sold, duplicate: {a['name']} -> {new_owner['name']}",
                    sold + "No revenue with open AR, so this old copy is marked as a duplicate of the new owner's account.",
                    0.75, evidence, account=a,
                    old_values={"duplicate_of_account": a["duplicate_of_account"], "status": a["status"]},
                    new_values={"duplicate_of_account": new_owner["account_id"], "status": config.DUPLICATE_STATUS},
                    note=f"[{today}] Facility now under '{new_owner['parent_name']}'. Duplicate of {new_owner['account_id']}."))
            continue
        if a["status"] != config.OFF_WEBSITE_STATUS:
            proposals.append(proposal(
                "off_website", f"Not on website: {a['name']}",
                "This account is under the Bellhaven parent, but no website location matches it and no other "
                "account has its address. It may be sold or closed. We do not know the new owner, so we only "
                "flag it for review. The parent is not changed.",
                0.7, {"crm": account_summary(a), "site": None}, account=a,
                old_values={"status": a["status"]}, new_values={"status": config.OFF_WEBSITE_STATUS},
                note=f"[{today}] Not listed on the Bellhaven website. Verify current owner before outreach."))

    for p in proposals:
        p["confidence"] = round(p["confidence"], 2)
        p["confidence_label"] = confidence_label(p["confidence"])
    summary["proposals"] = len(proposals)
    summary["by_action"] = {}
    for p in proposals:
        summary["by_action"][p["action"]] = summary["by_action"].get(p["action"], 0) + 1
    return proposals, summary
