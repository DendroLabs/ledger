# Parts & orders

The parts ledger. Before ordering ANYTHING, grep this file: never re-order a line that is already
ORDERED, SHIPPED or ARRIVED. Every date absolute; update the `As of` line whenever you touch the
file so a stale ETA is visibly stale. An INSTALLED, RETURNED or ABANDONED line leaves this head and
goes verbatim to history/parts/<slug>.md. Budget 4 KB.

As of: YYYY-MM-DD

> Shape: `- YYYY-MM-DD [keyword] <qty>x <item> -- <vendor> <order#> -- ETA YYYY-MM-DD -- STATUS -- unblocks: <todo item>`
> STATUS = ORDERED | SHIPPED | ARRIVED | WRONG-PART | INSTALLED | RETURNED | ABANDONED

## On order

## On hand, not yet installed
