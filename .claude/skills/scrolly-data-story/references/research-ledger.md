# Researching context: the source ledger

Adapted from interactivedatastory `references/research-protocol.md` (MIT). Applies only to context. The story's core
numbers come from the pipeline's data files, never from this research.

## Search order

1. Search for the **newest** events first. A dated search for the last 14 days has to come back empty before the
   famous older event becomes the story's example.
2. Then the primary sources: statistics offices, agencies, papers, the data publisher's own documentation.
3. Then reporting that cites them. Use a secondary source only for a fact no primary source gives, and say so.

## One source object per fact

Keep a ledger (`story/sources.json`, or a block in the data file):

```json
{ "id": "short-stable-id",
  "claim": "The text the page will say, in your own words",
  "value": 0, "unit": "people", "denominator": "whole country",
  "title": "Source title as published", "publisher": "…", "url": "…",
  "published": "YYYY-MM-DD", "read_on": "YYYY-MM-DD",
  "via": "fetch | search snippet", "notes": "what it does and does not count" }
```

- Every sentence of context in the story points to a ledger id. A sentence with no id is cut.
- Mark figures read from a search snippet rather than the page (`"via": "search snippet"`). Confirm them from a
  second source when you can.
- Record the denominator: whole country or one province, people affected or displaced, gross or net.

## Blocked fetches

News and agency sites are often blocked. When a fetch fails:

1. Tell the user which host and page, before doing work that depends on it.
2. Name the hosts that would need allowlisting.
3. Fall back to search snippets and to outlets that report the same figure, and mark each one.

## Before writing

- Reconcile figures that disagree. Keep the better-sourced one and note the other.
- Keep the newest count of anything that changes (casualties, totals) and record its date.
- Design around what you could source. Leave unsourced comparisons out of the figures entirely.
