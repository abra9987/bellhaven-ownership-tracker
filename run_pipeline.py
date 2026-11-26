"""Daily job: scrape the website, read the CRM, build proposals, save new ones to the review queue.

It never writes to the CRM. Writes happen only when a reviewer approves a proposal in the app.

    uv run python run_pipeline.py            # live run
    uv run python run_pipeline.py --offline  # use the saved pages and the initial CRM snapshot
"""
import json
import sys

from ownership import matcher, scraper, store


def run(offline: bool = False) -> dict:
    if offline:
        locations, scrape_stats = scraper.load_saved()
        accounts = json.load(open("data/raw/api/initial/accounts.json"))
        contacts = json.load(open("data/raw/api/initial/contacts.json"))
    else:
        from ownership.crm import CRM
        crm = CRM()
        locations, scrape_stats = scraper.scrape()
        accounts, contacts = crm.list_accounts(), crm.list_contacts()
    proposals, summary = matcher.build_proposals(locations, accounts, contacts)
    summary["scrape"] = scrape_stats
    summary["crm_accounts"] = len(accounts)
    if not offline:
        summary["queue"] = store.save_proposals(proposals)
    return {"summary": summary, "proposals": proposals}


if __name__ == "__main__":
    result = run(offline="--offline" in sys.argv)
    print(json.dumps(result["summary"], indent=2))
    if "--list" in sys.argv:
        for p in result["proposals"]:
            print(f"{p['action']:14} {p['confidence']:.2f} {p['title']}")
