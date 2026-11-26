"""Small builders for test data and a fake CRM that lives in memory."""
import copy

BELLHAVEN = "P_BELL"
OTHER_PARENT = "P_OTHER"


def account(account_id, name, street="", city="", state="OH", zip_code="", parent_id=BELLHAVEN, **extra):
    parent_names = {BELLHAVEN: "Bellhaven Senior Living (Parent Account)", OTHER_PARENT: "Cedar Trail Communities (Parent Account)", "": ""}
    base = {
        "account_id": account_id, "name": name, "parent_id": parent_id, "parent_name": parent_names[parent_id],
        "billing_street": street, "billing_city": city, "billing_state": state, "billing_zip": zip_code,
        "care_type": "Assisted Living", "status": "Active", "phone": "", "lifetime_revenue": 0,
        "outstanding_ar": 0, "chow_current_account": "", "duplicate_of_account": "", "note": "",
        "created_by_candidate": False,
    }
    return {**base, **extra}


def parents():
    return [account(BELLHAVEN, "Bellhaven Senior Living (Parent Account)", parent_id=""),
            account(OTHER_PARENT, "Cedar Trail Communities (Parent Account)", parent_id="")]


def location(name, street, city, zip_code, state="OH", phone="(614) 555-0100", administrator="Pat Example",
             care=("Assisted Living",)):
    slug = name.lower().replace(" ", "-")
    return {"slug": slug, "url": f"https://example.test/communities/{slug}", "name": name, "street": street,
            "city": city, "state": state, "zip": zip_code, "care_offerings": list(care),
            "administrator": administrator, "phone": phone}


class FakeCRM:
    def __init__(self, accounts):
        self.accounts = {a["account_id"]: copy.deepcopy(a) for a in accounts}
        self.writes = []

    def list_accounts(self, **filters):
        rows = list(self.accounts.values())
        if "parent_id" in filters:
            rows = [a for a in rows if a["parent_id"] == filters["parent_id"]]
        return copy.deepcopy(rows)

    def list_contacts(self):
        return []

    def get_account(self, account_id):
        return copy.deepcopy(self.accounts[account_id])

    def update_account(self, account_id, fields):
        self.writes.append(("PATCH", account_id, fields))
        self.accounts[account_id].update(fields)
        return self.get_account(account_id)

    def create_account(self, fields):
        new_id = f"NEW{len(self.accounts)}"
        self.writes.append(("POST", new_id, fields))
        self.accounts[new_id] = account(new_id, fields["name"], parent_id="")
        self.accounts[new_id].update({**fields, "created_by_candidate": True, "parent_name": ""})
        return self.get_account(new_id)
