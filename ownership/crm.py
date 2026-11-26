"""Small client for the CRM sandbox API."""
import os

import requests
from dotenv import load_dotenv

load_dotenv()


class CRM:
    def __init__(self):
        self.base = os.environ["CRM_API_BASE"]
        self.headers = {"Authorization": f"Bearer {os.environ['CRM_API_TOKEN']}"}

    def _request(self, method: str, path: str, **kwargs) -> dict:
        response = requests.request(method, f"{self.base}/{path}", headers=self.headers, timeout=30, **kwargs)
        if not response.ok:
            raise RuntimeError(f"CRM {method} {path} failed: {response.status_code} {response.text[:300]}")
        return response.json()

    def _list_all(self, path: str, **params) -> list[dict]:
        rows, page = [], 1
        while True:
            data = self._request("GET", path, params={**params, "page": page, "page_size": 100})
            rows += data["data"]
            if len(rows) >= data["total"] or not data["data"]:
                return rows
            page += 1

    def list_accounts(self, **filters) -> list[dict]:
        return self._list_all("accounts", **filters)

    def list_contacts(self) -> list[dict]:
        return self._list_all("contacts")

    def get_account(self, account_id: str) -> dict:
        return self._request("GET", f"accounts/{account_id}")

    def update_account(self, account_id: str, fields: dict) -> dict:
        return self._request("PATCH", f"accounts/{account_id}", json=fields)

    def create_account(self, fields: dict) -> dict:
        return self._request("POST", "accounts", json=fields)
