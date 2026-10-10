# Spend

The spend ledger. Before renting, training, or buying anything, grep this file: never start a
second run while a line is RUNNING or BILLING. A STOPPED or PAID line leaves this head and goes
verbatim to history/spend/<slug>.md. Budget 4 KB. Every date absolute; update `As of` on touch.

As of: YYYY-MM-DD

> Shape: `- YYYY-MM-DD [keyword] <what> -- <vendor/account> -- ceiling: $<n> -- spent $<n> as of YYYY-MM-DD -- STATUS -- <terminate-by / how to verify>`
> STATUS = RUNNING | BILLING | STOPPED | PAID

## In flight
