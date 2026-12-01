# ADR-005: Data-quality fixes found when scaling to all NSW districts

- Status: Accepted
- Date: 2026-12-02

## Context
The pipeline was built on one weekly file for one district (23 sales).
Loading eight weeks for all districts (6,066 sales) made the dbt
`relationships` test on `fact_property_sale.suburb_key` fail.

Investigating the 5 failing rows (property 6089160, district 220) showed:

| Finding | Evidence |
|---|---|
| Strata lots were classified as houses | Field 19 (strata lot number) was not parsed; units were detected only by unit number. 2,200 of 6,066 sales have a strata lot number. |
| Some lots of one property are sold together | Lots 9-13 of property 6089160: consecutive dealing numbers, same day, same price ($900,000), no address. The price may be the total for all lots. |
| Some sales have no address | The same 5 rows have no street, suburb or postcode. |

## Decision
1. Parse field 19 as `strata_lot_number`. A residential sale with a unit number
   or a strata lot number is a `unit`.
2. Add `is_multi_lot_sale` to `fact_property_sale` (same property, contract date
   and price). Keep the rows for sales counts; exclude them from price statistics.
3. Map missing suburbs to an `Unknown` member of `dim_suburb` (Kimball unknown
   member), so every fact row joins to the dimension.
4. Rebuild silver once from bronze with the new parser, and enable schema
   evolution (`MERGE WITH SCHEMA EVOLUTION`, `overwriteSchema`) for future columns.
5. Restart the SCD2 property snapshot. It was one day old, and the fix would
   otherwise have been recorded as thousands of false house-to-unit changes.

## Consequences
- 2,060 sales are now correctly classified as units (median $840,000 vs
  $1,100,000 for houses).
- 12 rows are flagged as multi-lot sales; median prices change little, but totals
  no longer double-count.
- Genie instructions and benchmark ground truth were updated; Genie scored 5/5
  on the full dataset.
- Lesson: a snapshot records corrections as changes, so data quality matters most
  before data enters a snapshot.
- Rebuilding silver needed no re-download, because bronze keeps every raw line.
