# ADR-004: Manual file landing

- Status: Accepted
- Date: 2026-12-01

## Context
The Valuer General publishes a new zip every Monday at
`https://www.valuergeneral.nsw.gov.au/__psi/weekly/YYYYMMDD.zip`.
Automated downloads were tested from two places:

| From | Result |
|---|---|
| Databricks Free Edition (Python, browser User-Agent) | HTTP 403 |
| GitHub Actions (curl, browser User-Agent and Referer) | HTTP 403 |
| Personal browser | Works |

The source deliberately blocks automated requests from data-centre IP ranges.

## Decision
Land files manually: each Monday, download the zip in a browser, unzip it and
upload the `.DAT` files to `/Volumes/workspace/nsw_property/landing/sales/`.
Everything downstream (bronze, silver, dbt, dashboard, Genie) runs on schedule.

We do not work around the block with proxies or spoofed traffic. The source
owner's choice is respected.

## Consequences
- About two minutes of manual work per week.
- Bronze skips files already loaded, so uploading the same file twice is safe.
- If a week is missed, dbt source freshness (planned) would flag stale silver data.
- Next step: ask the Valuer General (valuationenquiry@property.nsw.gov.au)
  about approved automated access.
