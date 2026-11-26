"""One test per case from docs/03_edge_cases.md."""
import config
from ownership import matcher, sop
from ownership.normalize import name_difference, norm_street
from tests.helpers import BELLHAVEN, OTHER_PARENT, account, location, parents

LOC = location("Bellhaven of Testville", "100 Main St", "Testville", "43000")


def run(locations, accounts, contacts=()):
    proposals, summary = matcher.build_proposals(locations, parents() + accounts, list(contacts))
    return proposals, summary


def actions(proposals):
    return sorted(p["action"] for p in proposals)


# ---------- normalization ----------

def test_street_abbreviations_compare_equal():
    assert norm_street("4850 Northwest Sylvania Avenue") == norm_street("4850 NW Sylvania Ave")
    assert norm_street("3313 Wilmington Pike") == norm_street("3313 Wilmington Pk")


def test_name_difference_levels():
    assert name_difference("Bellhaven of Goshen", "Bellhaven of Goshen") == "same"
    assert name_difference("Bellhaven Rehab and Nursing of Grove City",
                           "Bellhaven Rehabilitation & Nursing of Grove City") == "cosmetic"
    assert name_difference("Riverbend Manor Care Center", "Bellhaven of Chagrin Falls") == "different"


# ---------- SOP ----------

def test_sop_needs_both_revenue_and_open_ar():
    assert sop.parent_change_method({"lifetime_revenue": 84000, "outstanding_ar": 12400}) == "chow"
    assert sop.parent_change_method({"lifetime_revenue": 47000, "outstanding_ar": 0}) == "reparent"
    assert sop.parent_change_method({"lifetime_revenue": 0, "outstanding_ar": 500}) == "reparent"
    assert sop.parent_change_method({"lifetime_revenue": 0, "outstanding_ar": 0}) == "reparent"


# ---------- classification ----------

def test_confident_match_makes_no_proposal():
    proposals, summary = run([LOC], [account("A1", "Bellhaven of Testville", "100 Main Street", "Testville", zip_code="43000")])
    assert proposals == [] and summary["confident_no_change"] == 1


def test_billing_locked_account_with_right_parent_is_left_alone():
    proposals, _ = run([LOC], [account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000",
                                       lifetime_revenue=101000, outstanding_ar=9000)])
    assert proposals == []


def test_outdated_name_gives_rename():
    proposals, _ = run([LOC], [account("A1", "Sunny Acres Retirement Home", "100 Main St", "Testville", zip_code="43000")])
    assert actions(proposals) == ["rename"]
    assert proposals[0]["new_values"] == {"name": "Bellhaven of Testville"}


def test_wrong_parent_without_billing_lock_is_reparented():
    proposals, _ = run([LOC], [account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000",
                                       parent_id=OTHER_PARENT, lifetime_revenue=47000)])
    assert actions(proposals) == ["reparent"]
    assert proposals[0]["new_values"] == {"parent_id": BELLHAVEN}


def test_missing_parent_is_reparented():
    proposals, _ = run([LOC], [account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000", parent_id="")])
    assert actions(proposals) == ["reparent"]


def test_wrong_parent_with_billing_lock_is_chow_and_nothing_else():
    old = account("A1", "Old Name Care Center", "100 Main St", "Testville", zip_code="43000",
                  parent_id=OTHER_PARENT, lifetime_revenue=84000, outstanding_ar=12400)
    proposals, _ = run([LOC], [old])
    assert actions(proposals) == ["chow"]          # no rename for the old account: it must stay as it is
    assert proposals[0]["new_values"]["parent_id"] == BELLHAVEN
    assert proposals[0]["new_values"]["name"] == "Bellhaven of Testville"


def test_location_without_account_gives_create_and_ignores_decoys():
    decoy_same_name_other_state = account("D1", "Bellhaven of Testville", "918 S Nevada Ave", "Colorado Springs", state="CO", zip_code="80903", parent_id=OTHER_PARENT)
    decoy_same_city = account("D2", "Testville Senior Care Center", "431 Market St", "Testville", zip_code="43000", parent_id=OTHER_PARENT)
    proposals, _ = run([LOC], [decoy_same_name_other_state, decoy_same_city])
    assert actions(proposals) == ["create"]
    assert len(proposals[0]["evidence"]["closest_accounts"]) == 2


def test_duplicates_keep_the_bellhaven_account():
    good = account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000")
    prior_owner_copy = account("A2", "Cedar Trail of Testville", "100 Main Street", "Testville", zip_code="43000", parent_id=OTHER_PARENT)
    proposals, _ = run([LOC], [prior_owner_copy, good])
    assert actions(proposals) == ["mark_duplicate"]
    assert proposals[0]["account_id"] == "A2"
    assert proposals[0]["new_values"] == {"duplicate_of_account": "A1", "status": "Inactive"}


def test_equal_duplicates_use_tie_break_and_low_confidence():
    a = account("A2", "Testville Care Centre", "100 Main St", "Testville", zip_code="43000", parent_id=OTHER_PARENT)
    b = account("A3", "Testville Nursing", "100 Main St", "Testville", zip_code="43000", parent_id="")
    proposals, _ = run([LOC], [a, b])
    assert actions(proposals) == ["mark_duplicate", "rename", "reparent"]
    assert {p["account_id"] for p in proposals if p["action"] != "mark_duplicate"} == {"A3"}   # no parent wins
    assert all(p["confidence"] == 0.5 and "tie_break" in p["evidence"] for p in proposals)


def test_account_under_bellhaven_but_not_on_website_is_flagged_only():
    gone = account("A9", "Bellhaven of Elsewhere", "9 Far Rd", "Elsewhere", zip_code="49000")
    proposals, _ = run([LOC], [account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000"), gone])
    assert actions(proposals) == ["off_website"]
    assert proposals[0]["new_values"] == {"status": config.OFF_WEBSITE_STATUS}   # parent is not touched


def test_po_box_account_is_matched_by_phone_and_contact():
    acct = account("A1", "Bellhaven of Testville", "PO Box 517", "Testville", zip_code="43000", phone="(614) 555-0100")
    contacts = [{"account_id": "A1", "name": "Pat Example", "is_active": True}]
    proposals, _ = run([LOC], [acct], contacts)
    assert actions(proposals) == ["fix_address"]       # matched, not created
    assert proposals[0]["confidence"] == 0.4            # low: a PO Box can be a correct billing address


def test_zip_typo_still_matches_and_proposes_fix():
    acct = account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43009", phone="(614) 555-0100")
    proposals, _ = run([LOC], [acct])
    assert actions(proposals) == ["fix_address"]
    assert proposals[0]["new_values"]["billing_zip"] == "43000"


def test_resolved_accounts_are_ignored_on_the_next_run():
    old = account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000", parent_id=OTHER_PARENT,
                  lifetime_revenue=84000, outstanding_ar=12400, chow_current_account="A5")
    new = account("A5", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000")
    loser = account("A6", "Bellhaven of Testville", "100 Main Street", "Testville", zip_code="43000", duplicate_of_account="A5", status="Inactive")
    proposals, _ = run([LOC], [old, new, loser])
    assert proposals == []


def test_sold_away_with_billing_lock_links_to_the_new_owner_account():
    sold = account("A9", "Bellhaven of Elsewhere", "9 Far Rd", "Elsewhere", zip_code="49000", lifetime_revenue=130000, outstanding_ar=5200)
    new_owner = account("B1", "Cedar Trail of Elsewhere", "9 Far Road", "Elsewhere", zip_code="49000", parent_id=OTHER_PARENT)
    proposals, _ = run([], [sold, new_owner])
    assert actions(proposals) == ["chow_link"]
    assert proposals[0]["account_id"] == "A9"
    assert proposals[0]["new_values"] == {"chow_current_account": "B1"}    # one field, nothing created
    assert proposals[0]["note"] == ""                                       # the old account stays as it is


def test_sold_away_without_billing_lock_is_duplicate_of_new_owner_account():
    sold = account("A9", "Bellhaven of Elsewhere", "9 Far Rd", "Elsewhere", zip_code="49000")
    new_owner = account("B1", "Cedar Trail of Elsewhere", "9 Far Road", "Elsewhere", zip_code="49000", parent_id=OTHER_PARENT)
    proposals, _ = run([], [sold, new_owner])
    assert actions(proposals) == ["mark_duplicate"]
    assert proposals[0]["new_values"] == {"duplicate_of_account": "B1", "status": "Inactive"}
