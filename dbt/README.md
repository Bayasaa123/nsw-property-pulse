# dbt project: nsw_property_pulse

Transforms the silver table produced by Databricks into a star schema for the
dashboard and Genie.

| Layer | Folder | Materialisation | Schema (dev / prod) |
|---|---|---|---|
| Staging | `models/staging` | view | `dbt_<user>_staging` / `analytics_staging` |
| Intermediate | `models/intermediate` | view | `dbt_<user>_intermediate` / `analytics_intermediate` |
| Snapshots | `snapshots` | SCD Type 2 | `dbt_<user>_snapshots` / `analytics_snapshots` |
| Marts | `models/marts` | table | `dbt_<user>_marts` / `analytics_marts` |

## Run

```bash
dbt build        # models, snapshots and tests in dependency order
```

Production runs weekly as the dbt Cloud job `weekly-build` (see ADR-003).

## Notes

- Never drop or full-refresh `snap_property` in production: snapshot history
  cannot be rebuilt (see ADR-005).
- Column descriptions in the YAML files are pushed to Unity Catalog with
  `persist_docs` and are read by Genie, so keep them accurate.
