# NSW Property Pulse

A weekly ELT lakehouse for NSW property sales: raw government files are ingested,
validated and modelled into a star schema, then served through a dashboard and an
AI assistant that answers questions in plain English.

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
    M --> D["AI/BI Dashboard"]
    M --> G["Genie (AI)"]
```

| Layer | Tool | What happens |
|---|---|---|
| Bronze | Databricks, PySpark | Raw lines loaded once per file (idempotent) |
| Silver | PySpark, Delta MERGE | Parse 5 record types, reconcile with file footer, data-quality flags, deduplicate, upsert |
| Staging | dbt (views) | Rename, standardise, classify property type |
| Marts | dbt (tables) | `fact_property_sale`, `dim_suburb`, `dim_date` with Australian financial year |
| Snapshots | dbt snapshot | SCD Type 2 history of property attributes (`dim_property`) |
| Serving | Databricks AI/BI, Genie | Dashboard and natural-language Q&A |

## Engineering decisions

| ADR | Decision |
|---|---|
| [ADR-001](docs/adr/ADR-001-environments.md) | One codebase, dev (Free Edition) and prod (AWS + S3) environments |
| [ADR-002](docs/adr/ADR-002-silver-merge-key.md) | MERGE on `property_id + dealing_number`, not a date window: a 2022 contract was reported in 2026 |
| [ADR-003](docs/adr/ADR-003-orchestration.md) | Time-linked Databricks and dbt Cloud jobs, with a path to explicit dependencies |
| [ADR-004](docs/adr/ADR-004-manual-file-landing.md) | Manual landing because the source blocks automated downloads |

## Data quality and testing

- **File reconciliation:** every file's footer record counts are checked before parsing.
- **Row-level checks:** each sale gets a list of issues (`missing_price`, `settlement_before_contract`, ...); bad rows go to a quarantine table instead of being dropped.
- **Idempotency:** re-running any step on the same files changes nothing (verified with Delta `DESCRIBE HISTORY`).
- **dbt tests:** grain (`unique`, `not_null` on `sale_key`), referential integrity (`relationships`), `accepted_values`.
- **CI:** pytest runs the parser against a real weekly file on every pull request; `main` is protected and requires passing checks.
- **SCD Type 2:** a dbt snapshot (check strategy) keeps every version of a property's attributes; a singular test ensures each property has exactly one current version.

## AI: Genie

A Genie space answers questions such as *"Compare median prices of houses and units."*

- Column descriptions are written once in dbt and pushed to Unity Catalog with `persist_docs`.
- Business rules (median not average, contract date, July–June financial year) live in descriptions and space instructions.
- Evaluated with 5 benchmark questions against hand-written SQL: **4/5 on the first run, 5/5** after one instruction fix. The failure was a correct answer with extra rows, which showed that benchmark failures need human review.

![Genie answering a question](docs/images/genie.png)
![Genie benchmark 5/5](docs/images/genie-benchmark.png)

## dbt lineage

![Lineage](docs/images/lineage.png)

## Repository layout

```
notebooks/        exploration (0x) and production pipeline (10_bronze_to_silver)
src/nsw_property/ parser: .DAT parsing, footer reconciliation, quality flags
dbt/              dbt project: staging and marts models, tests, docs
tests/            pytest suite and a real weekly fixture file
docs/adr/         architecture decision records
.github/          CI workflow
```

## What I learned

- Real source data drives design: hectare areas, commercial sales and a four-year reporting lag each changed the model.
- Keeping parsing in tested Python modules and modelling in dbt made each part easier to change.
- AI answers are only as good as the metadata behind them, and they need to be measured.

## Next steps
- Land values and RBA cash rate as extra sources
- dbt source freshness and a dbt CI job on pull requests
- Production deployment on AWS with S3 and Databricks Asset Bundles

## Data source

NSW Valuer General, Bulk Property Sales Information. Public suburb-level aggregates only.
