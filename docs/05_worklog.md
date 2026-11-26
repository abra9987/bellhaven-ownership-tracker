# Worklog (append only)

- 2026-11-26 14:50: project scaffold created (git, uv, requests, pytest). Task not yet received.
- 2026-11-26 14:55: user registered. Workspace created 14:54 GMT-7 on 2026-11-26, deadline 14:54 GMT-7 on 2026-11-28. Task saved to docs/00_task.md, token saved to .env (git-ignored).
- 2026-11-26 15:09: read-only recon done. Saved 121 accounts, 67 contacts (data/raw/api/initial) and 35 website pages (data/raw/site). Learned: the directory lists 34, Findlay is only on the home page; no delete in the API, so no probe creates.
- 2026-11-26 15:09: built scraper, normalizer, matcher, SOP function, SQLite review queue, apply step with stale check and read-back, Flask review app. 23 tests pass.
- 2026-11-26 15:09: first live pipeline run: 31 proposals (4 create, 2 CHOW, 4 re-parent, 7 duplicate, 9 rename, 2 address, 3 off-website), 12 locations need no change. Second run added 0. Nothing written to the CRM yet.
- 2026-11-26 15:09: started an independent review of the proposal list by a second AI agent that only gets the task text and raw data.
- 2026-11-26 15:12: independent review finished. It confirmed 30 of 31 proposals and found one miss: Bellhaven of Sandusky was flagged "not on website, owner unknown", but "Millstone Care of Sandusky" has the same address. Added the sold-away rule (chow_link) and 2 tests. 25 tests pass. Third pipeline run: 1 new proposal, the old Sandusky proposal became obsolete automatically. Still nothing written to the CRM.
- 2026-11-26 15:38: first approvals through the review app: Batavia (create), Tiffin (CHOW), Amberly Manor (create). One rejection: Ashtabula address. Verified against the first snapshot: 3 new accounts, 1 changed field (chow_current_account on the old Tiffin account). What went wrong: the screen recording for the demo captured a different browser tab with the same title, so those clicks are not on video. The demo is re-recorded with Marietta and Carlisle.
