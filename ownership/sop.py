"""The billing SOP: how to move an account to a different parent."""


def has_billing_lock(account: dict) -> bool:
    """True when billing needs the old account preserved: revenue history AND open AR."""
    return (account.get("lifetime_revenue") or 0) > 0 and (account.get("outstanding_ar") or 0) > 0


def parent_change_method(account: dict) -> str:
    """'chow' = keep the old account, create a new one, link them. 'reparent' = change parent_id."""
    return "chow" if has_billing_lock(account) else "reparent"
