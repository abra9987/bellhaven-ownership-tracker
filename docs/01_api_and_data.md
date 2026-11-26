# API and data

The token is never written in this repo. Examples use `$CRM_API_TOKEN` from `.env`.

## Endpoints we used

Base: `https://analyst-assessment-production.up.railway.app/api/v1`
Spec: `/api/openapi.json` (saved in `data/raw/api/openapi.json`)

| Method | Path | Used for |
|---|---|---|
| GET | `/me` | Check the token. Returns candidate name and a message. |
| GET | `/accounts` | List accounts. Filters: `q`, `city`, `state`, `zip`, `street`, `parent_id`, `page`, `page_size`. |
| GET | `/accounts/{id}` | Read one account (stale check, read-back after a write). |
| PATCH | `/accounts/{id}` | Update fields of one account. |
| POST | `/accounts` | Create an account. Returns 201. |
| GET | `/contacts` | List contacts (read only, used as matching evidence). |

Not used: `POST /contacts`, `PATCH /contacts/{id}`, `GET /contacts/{id}`.

### Example: list

```bash
curl -H "Authorization: Bearer $CRM_API_TOKEN" "$CRM_API_BASE/accounts?page=1&page_size=100"
```

```json
{"data": [ { "account_id": "001UXEM0PCSUVRAYPF", "name": "Amberly Care Center", "...": "..." } ],
 "page": 1, "page_size": 100, "total": 121}
```

### Example: account

```json
{
  "account_id": "001UXEM0PCSUVRAYPF",
  "name": "Amberly Care Center",
  "parent_id": "00139TNDS8HNLUZ5A6",
  "parent_name": "Stonebridge Eldercare (Parent Account)",
  "billing_street": "9320 Cherry Blvd",
  "billing_city": "Grand Rapids",
  "billing_state": "MI",
  "billing_zip": "49503",
  "care_type": "Skilled Nursing",
  "status": "Active",
  "phone": "(734) 611-4393",
  "lifetime_revenue": 0,
  "outstanding_ar": 0,
  "chow_current_account": "",
  "duplicate_of_account": "",
  "note": "",
  "created_by_candidate": false,
  "updated_at": "2026-11-26 21:54:36Z"
}
```

### Example: contact

```json
{"contact_id": "00384R1NLSNHTY1Q5N", "account_id": "001LBTBSAQ54KNX4WG", "name": "Angela Barros",
 "title": "Executive Director", "email": "", "phone": "", "is_active": true,
 "created_by_candidate": false, "updated_at": "2026-11-26 21:54:36Z"}
```

## Data model

- **Parent company** = an account whose name ends with `(Parent Account)` and has no address.
  There are 6: Bellhaven, Juniper Point, Stonebridge, Harborview, Cedar Trail, Millstone.
- **Facility** = any other account. `parent_id` points to its parent company, or is empty (independent).
- **Contact** = a person on one account. We only read them.

Initial state (snapshot in `data/raw/api/initial/`): 121 accounts, 67 contacts.
29 accounts under the Bellhaven parent, 26 with no parent, 112 Active, 9 Inactive.
No account had a note, a `chow_current_account` or a `duplicate_of_account`.

## Website

- `/` home page, `/about`, `/communities` (3 pages, 16 per page), `/communities/{slug}` detail pages.
- Plain HTML, no JavaScript. Detail page fields: name, address, care offerings, administrator, phone.
- 35 locations in total.

## Oddities and limits we found

1. **One location is missing from the directory.** The directory says "34 communities listed", the home page says 35.
   Bellhaven Meadows of Findlay is linked only from a news box on the home page. The scraper follows every
   `/communities/...` link on the home page too, and reports the count difference in its run summary.
2. **The OpenAPI spec has no body schema** for POST and PATCH. Field names come from GET responses.
3. **Invalid `status` returns 422** with the allowed values. A non-object JSON body returns 500.
4. **No delete and no merge.** A test create would stay forever, so we never sent a probe create.
   The first create was a real, approved one.
5. **`page_size` is capped at 200.** The client pages with 100.
6. **Care names differ** between website and CRM: "Short-Term Rehabilitation & Nursing" is "Skilled Nursing",
   "Memory Support" is "Memory Care". The map is in `config.py`.
7. **A website location can list two care offerings**, the CRM has one `care_type`. We accept the CRM value if it is
   one of the website offerings.
8. **`billing_street` is a billing address.** One account has a PO Box there. That can be correct, so the address
   proposal for it has low confidence.
9. **The CRM browser URL contains the token.** It is built from `.env` at run time and never stored.
