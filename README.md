# NSW Property Pulse

![CI](https://github.com/Bayasaa123/nsw-property-pulse/actions/workflows/ci.yml/badge.svg)

A weekly ELT lakehouse for NSW property sales: raw government files are ingested,
validated and modelled into a star schema, then served through a dashboard and an
AI assistant that answers questions in plain English.

Current data: 8 weeks of sales across all NSW districts (6,066 sales).

Built on **Databricks**, **dbt**, **Delta Lake** and **GitHub Actions**.

![Dashboard](docs/images/dashboards.png)

## Architecture

```mermaid
flowchart LR
    VG["NSW Valuer General<br/>weekly .DAT files"] -->|"upload (ADR-004)"| L["Landing volume"]
    L --> B["Bronze<br/>raw lines + file metadata"]
    B --> S["Silver<br/>parsed, validated,<br/>MERGE on business key"]
    B -.->|"bad rows"| Q["Quarantine"]
    S --> STG["dbt staging"]
    STG --> M["dbt marts<br/>star schema"]
    STG --> SNAP["dbt snapshot<br/>SCD Type 2"]
    SNAP --> M
    M --> D["AI/BI Dashboard"]
    M --> G["Genie (AI)"]
```

| Layer | Tool | What happens |
|---|---|---|
| Bronze | Databricks, PySpark | Raw lines loaded once per file (idempotent) |
| Silver | PySpark, Delta MERGE | Parse 5 record types, reconcile with file footer, data-quality flags, deduplicate, upsert with schema evolution |
| Staging | dbt (views) | Rename, standardise, classify property type (house, unit, vacant land, other) |
| Marts | dbt (tables) | `fact_property_sale`, `dim_suburb`, `dim_date` with Australian financial year |
| Snapshots | dbt snapshot | SCD Type 2 history of property attributes (`dim_property`) |
| Serving | Databricks AI/BI, Genie | Dashboard and natural-language Q&A |

## Engineering decisions

| ADR | Decision |
|---|---|
| [ADR-001](docs/adr/ADR-001-environments.md) | Separate dev and prod schemas on Databricks Free Edition today; AWS + S3 planned |
| [ADR-002](docs/adr/ADR-002-silver-merge-key.md) | MERGE on `property_id + dealing_number`, not a date window: a 2022 contract was reported in 2026 |
| [ADR-003](docs/adr/ADR-003-orchestration.md) | Time-linked Databricks and dbt Cloud jobs, with a path to explicit dependencies |
| [ADR-004](docs/adr/ADR-004-manual-file-landing.md) | Manual landing because the source blocks automated downloads |
| [ADR-005](docs/adr/ADR-005-scaling-data-quality.md) | Scaling to all districts exposed misclassified strata lots, multi-lot sales and missing addresses |

## Data quality and testing

- **File reconciliation:** every file's footer record counts are checked before parsing.
- **Row-level checks:** each sale gets a list of issues (`missing_price`, `settlement_before_contract`, ...); bad rows go to a quarantine table instead of being dropped.
- **Idempotency:** re-running any step on the same files changes nothing (verified with Delta `DESCRIBE HISTORY`).
- **dbt tests:** grain (`unique`, `not_null` on `sale_key`), referential integrity (`relationships`), `accepted_values`.
- **Unknown member:** sales with no address join to an `Unknown` suburb, so no fact row is lost.
- **Multi-lot sales:** lots of one property sold together are flagged (`is_multi_lot_sale`) and excluded from price statistics.
- **SCD Type 2:** a dbt snapshot (check strategy) keeps every version of a property's attributes; a singular test ensures each property has exactly one current version.
- **CI:** every pull request runs ruff and pytest (GitHub Actions) and a dbt Slim CI job (`dbt build --select state:modified+`, deferred to production, built in a temporary PR schema). Both are required checks on `main`.
- **Scaling test:** loading all districts made a `relationships` test fail; the root cause was 2,200 strata lots misclassified as houses (ADR-005).

## AI: Genie

A Genie space answers questions such as *"Compare median prices of houses and units."*

- Column descriptions are written once in dbt and pushed to Unity Catalog with `persist_docs`.
- Business rules (median not average, contract date, July–June financial year, exclude multi-lot sales from prices) live in descriptions and space instructions.
- Evaluated with 5 benchmark questions against hand-written SQL: **4/5 on the first run, 5/5** after one instruction fix. The failure was a correct answer with extra rows, which showed that benchmark failures need human review.
- Re-evaluated after scaling to 6,066 sales with updated rules: **5/5**.

![Genie answering a question](docs/images/genie.png)
![Genie benchmark 5/5](docs/images/genie-benchmark.png)

## dbt lineage

![Lineage](docs/images/lineage.png)

## Repository layout

```
notebooks/        exploration (0x) and production pipeline (10_bronze_to_silver)
src/nsw_property/ parser: .DAT parsing, footer reconciliation, quality flags
dbt/              dbt project: staging, intermediate, marts, snapshots, tests
tests/            pytest suite and a real weekly fixture file
docs/adr/         architecture decision records
.github/          CI workflow
```

## What I learned

- Real source data drives design: hectare areas, commercial sales and a four-year reporting lag each changed the model.
- Small samples hide problems: scaling from 23 to 6,066 sales exposed misclassified strata lots that a single district never showed.
- Keeping parsing in tested Python modules and modelling in dbt made each part easier to change; keeping raw data in bronze made silver rebuildable.
- AI answers are only as good as the metadata behind them, and they need to be measured.
- Time-based dependencies fail silently: a UTC vs Sydney time mix-up made dbt run before the Databricks job, with every check green but marts a week behind.

## Next steps

- Land values and RBA cash rate as extra sources
- dbt source freshness as the first step of the production job
- Production deployment on AWS with S3 and Databricks Asset Bundles

## Data source

NSW Valuer General, Bulk Property Sales Information. The data is published openly by the Valuer General.
