"""Regression test on the real data saved on day one (data/raw). Guards the expected shape of the result."""
import json

from ownership import matcher, scraper


def test_initial_snapshot_gives_the_expected_proposals():
    locations, _ = scraper.load_saved()
    accounts = json.load(open("data/raw/api/initial/accounts.json"))
    contacts = json.load(open("data/raw/api/initial/contacts.json"))
    proposals, summary = matcher.build_proposals(locations, accounts, contacts)
    assert len(locations) == 35
    assert summary["by_action"] == {"create": 4, "chow": 2, "reparent": 4, "mark_duplicate": 7,
                                    "rename": 9, "fix_address": 2, "off_website": 2, "chow_link": 1}
    assert summary["confident_no_change"] == 12
    chow_names = sorted(p["evidence"]["site"]["name"] for p in proposals if p["action"] == "chow")
    assert chow_names == ["Bellhaven of Marietta", "Bellhaven of Tiffin"]
    # accounts with revenue and open AR whose parent is already right must not get a parent proposal
    locked_ok = {"Bellhaven Terrace of Akron", "Bellhaven of Defiance", "Bellhaven of Meadville"}
    touched = {p["evidence"]["crm"]["name"] for p in proposals if p["action"] in ("chow", "reparent")}
    assert not locked_ok & touched
    link = next(p for p in proposals if p["action"] == "chow_link")
    assert link["evidence"]["crm"]["name"] == "Bellhaven of Sandusky"
    assert link["evidence"]["survivor"]["name"] == "Millstone Care of Sandusky"
