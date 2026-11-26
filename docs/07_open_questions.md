# Assumptions and open questions

## Assumptions we made

1. The Bellhaven website is the source of truth for which facilities Bellhaven owns today.
2. The website name is the name the CRM should carry.
3. "Revenue history" means `lifetime_revenue > 0`.
4. A previous-owner account at the same address is a duplicate, when it has no billing lock.
5. `billing_street` can differ from the physical address on purpose (PO Box).
6. A facility that left the website is "unknown", not "closed". We flag it and do not guess.
7. Phone numbers and contacts are out of scope for writes.

## Questions for the team

1. **Kettering.** Three accounts share one address and nothing separates them. Is there a rule in production,
   for example "keep the oldest account" or "keep the one with activity history"?
2. **Previous-owner accounts.** Do you mark them as duplicates, or keep them as history with another status?
3. **CHOW accounts.** Should the new account get the contacts of the old one? Should the old one get a status change
   later, when the AR is paid?
4. **Off-website accounts.** Who owns the follow-up for `Needs Review`? Is there a source for the new owner,
   for example state licensing data or CMS ownership files?
5. **Losing duplicates with contacts.** Should contacts be moved to the surviving account?
6. **Cosmetic renames.** Is the exact website spelling wanted in the CRM, or is that noise for the sales team?
7. **Billing address.** Is there a separate field for the physical address in the real CRM?
8. **Sandusky contact.** The old Bellhaven of Sandusky account still has an active contact with a Bellhaven
   email address, while a Millstone account exists at the same address. We read this as a sale with a stale contact.
   Is there a rule for contacts after a change of ownership?
9. **Missing from the directory.** Findlay is only on the home page. In production, do you also watch news pages
   and press releases for acquisitions?
