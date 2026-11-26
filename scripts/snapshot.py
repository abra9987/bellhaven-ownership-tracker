"""Read-only snapshot of the CRM (accounts, contacts) into data/raw/api/. Run before any write."""
import json, os, sys, time
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()
BASE = os.environ["CRM_API_BASE"]
HEAD = {"Authorization": f"Bearer {os.environ['CRM_API_TOKEN']}"}
label = sys.argv[1] if len(sys.argv) > 1 else time.strftime("%Y%m%d_%H%M%S")
out = Path("data/raw/api") / label
out.mkdir(parents=True, exist_ok=True)

def fetch_all(path):
    items, page = [], 1
    first = None
    while True:
        r = requests.get(f"{BASE}/{path}", headers=HEAD, params={"page": page, "page_size": 100}, timeout=30)
        r.raise_for_status()
        data = r.json()
        if first is None:
            first = data if not isinstance(data, list) else {"list": True}
            print(path, "envelope keys:", list(data.keys()) if isinstance(data, dict) else "list")
        rows = data if isinstance(data, list) else next(v for v in data.values() if isinstance(v, list))
        items += rows
        if not rows or (isinstance(data, dict) and len(items) >= data.get("total", 10**9)):
            break
        page += 1
        if page > 50: break
    return items, first

me = requests.get(f"{BASE}/me", headers=HEAD, timeout=30).json()
(out / "me.json").write_text(json.dumps(me, indent=1))
for name in ("accounts", "contacts"):
    items, first = fetch_all(name)
    (out / f"{name}.json").write_text(json.dumps(items, indent=1))
    print(name, len(items), {k: v for k, v in first.items() if not isinstance(v, list)})
print("me keys:", list(me.keys()))
