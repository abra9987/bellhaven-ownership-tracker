"""Local review app. A reviewer sees each proposal with its evidence and approves or rejects it.

    uv run python app.py     then open http://127.0.0.1:5000

Approve = write to the CRM now (through the API) and verify. Reject = remember the decision, write nothing.
"""
import os

from flask import Flask, redirect, render_template, request, url_for

import config
import run_pipeline
from ownership import apply, store
from ownership.crm import CRM

app = Flask(__name__)
ACTION_ORDER = ["chow", "chow_link", "reparent", "create", "mark_duplicate", "rename", "fix_address",
                "fix_care_type", "reactivate", "fix_phone", "off_website"]
ACTION_LABELS = {
    "chow": "Change of ownership (billing SOP: new account + link)",
    "chow_link": "Sold away from Bellhaven (billing SOP: link to the new owner account)",
    "reparent": "Move to the Bellhaven parent",
    "create": "Location has no CRM account",
    "mark_duplicate": "Duplicate accounts",
    "rename": "Outdated name",
    "fix_address": "Address differs",
    "fix_care_type": "Care type differs",
    "reactivate": "Listed on website but not Active",
    "fix_phone": "Phone differs",
    "off_website": "Under Bellhaven but not on the website",
}


def crm_browser_url(account_id: str = "") -> str:
    base = f"{config.SITE_BASE}/crm/{os.environ['CRM_API_TOKEN']}/accounts"
    return f"{base}/{account_id}" if account_id else base


@app.get("/")
def queue():
    status = request.args.get("status", "pending")
    proposals = store.list_proposals(status)
    groups = [(ACTION_LABELS[a], [p for p in proposals if p["action"] == a]) for a in ACTION_ORDER]
    return render_template("queue.html", groups=[g for g in groups if g[1]], status=status,
                           counts=store.counts(), message=request.args.get("message", ""),
                           crm_url=crm_browser_url)


@app.post("/run")
def run_now():
    queue_stats = run_pipeline.run()["summary"]["queue"]
    message = (f"Pipeline finished: {queue_stats['found']} findings, {queue_stats['new_in_queue']} new, "
               f"{queue_stats['already_known']} already decided or waiting.")
    return redirect(url_for("queue", message=message))


@app.post("/proposals/<key>/approve")
def approve(key):
    p = store.get_proposal(key)
    if p["status"] not in ("pending", "failed"):
        return redirect(url_for("queue", message="This proposal was already decided."))
    try:
        result = apply.apply_proposal(CRM(), p)
        store.set_status(key, "applied", result)
        message = f"Applied and verified in the CRM: {p['title']}"
    except apply.StaleProposal as error:
        store.set_status(key, "obsolete", {"error": str(error)})
        message = f"Not applied, the CRM changed: {error}"
    except Exception as error:  # show the problem to the reviewer, keep the proposal for a retry
        store.set_status(key, "failed", {"error": str(error)})
        message = f"FAILED, nothing more was written: {error}"
    return redirect(url_for("queue", message=message))


@app.post("/proposals/<key>/reject")
def reject(key):
    p = store.get_proposal(key)
    if p["status"] in ("pending", "failed"):
        store.set_status(key, "rejected", {"reviewer_comment": request.form.get("comment", "")})
    return redirect(url_for("queue", message=f"Rejected, nothing written: {p['title']}"))


if __name__ == "__main__":
    app.run(debug=False, port=5000)
