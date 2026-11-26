"""Writes: SOP steps, stale check, no double create. Queue: decided items never come back."""
import pytest

import config
from ownership import apply, matcher, store
from tests.helpers import BELLHAVEN, OTHER_PARENT, FakeCRM, account, location, parents

LOC = location("Bellhaven of Testville", "100 Main St", "Testville", "43000")


@pytest.fixture(autouse=True)
def temp_files(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "proposals.db"))
    monkeypatch.setattr(config, "CHANGE_LOG_PATH", str(tmp_path / "change_log.csv"))


def queue_for(accounts):
    proposals, _ = matcher.build_proposals([LOC], parents() + accounts, [])
    stats = store.save_proposals(proposals)
    return store.list_proposals("pending"), stats


def test_chow_creates_new_account_and_only_links_the_old_one():
    old = account("A1", "Bellhaven of Testville", "100 Main St", "Testville", zip_code="43000",
                  parent_id=OTHER_PARENT, lifetime_revenue=84000, outstanding_ar=12400)
    crm = FakeCRM(parents() + [old])
    pending, _ = queue_for([old])
    result = apply.apply_proposal(crm, pending[0])
    new_id = result["created_account_id"]
    assert crm.accounts[new_id]["parent_id"] == BELLHAVEN
    changed = {k for k in old if crm.accounts["A1"][k] != old[k]}
    assert changed == {"chow_current_account"}                     # everything else is untouched
    assert crm.accounts["A1"]["chow_current_account"] == new_id


def test_create_is_not_repeated_on_retry():
    crm = FakeCRM(parents())
    pending, _ = queue_for([])
    first = apply.apply_proposal(crm, pending[0])
    second = apply.apply_proposal(crm, pending[0])
    assert first == second
    assert [w[0] for w in crm.writes].count("POST") == 1


def test_stale_proposal_is_not_written():
    acct = account("A1", "Old Name", "100 Main St", "Testville", zip_code="43000")
    crm = FakeCRM(parents() + [acct])
    pending, _ = queue_for([acct])
    crm.accounts["A1"]["name"] = "Changed By Someone Else"
    with pytest.raises(apply.StaleProposal):
        apply.apply_proposal(crm, pending[0])
    assert crm.writes == []


def test_update_writes_note_and_change_log():
    acct = account("A1", "Old Name", "100 Main St", "Testville", zip_code="43000")
    crm = FakeCRM(parents() + [acct])
    pending, _ = queue_for([acct])
    apply.apply_proposal(crm, pending[0])
    assert crm.accounts["A1"]["name"] == "Bellhaven of Testville"
    assert "Renamed from 'Old Name'" in crm.accounts["A1"]["note"]
    log = open(config.CHANGE_LOG_PATH).read()
    assert "Old Name" in log and "Bellhaven of Testville" in log


def test_rerun_does_not_repropose_decided_items():
    acct = account("A1", "Old Name", "100 Main St", "Testville", zip_code="43000")
    pending, first = queue_for([acct])
    assert first["new_in_queue"] == 1
    store.set_status(pending[0]["key"], "rejected")
    pending_again, second = queue_for([acct])                      # same CRM state, second run
    assert second["new_in_queue"] == 0 and pending_again == []
    assert store.counts() == {"rejected": 1}


def test_pending_proposal_becomes_obsolete_when_the_finding_disappears():
    acct = account("A1", "Old Name", "100 Main St", "Testville", zip_code="43000")
    queue_for([acct])
    fixed = dict(acct, name="Bellhaven of Testville")
    _, stats = queue_for([fixed])
    assert stats["pending_made_obsolete"] == 1 and store.counts() == {"obsolete": 1}
