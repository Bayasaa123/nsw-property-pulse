# ADR-003: Orchestration

- Status: Accepted (updated 2026-12-02)
- Date: 2026-11-25

## Context
The pipeline has two parts: a Databricks notebook (landing -> bronze -> silver)
and a dbt project (silver -> staging -> marts). Both must run weekly, in order,
after the Valuer General publishes new files on Monday.

## Decision
- Databricks job `nsw-property-weekly-sales`: Tuesday 09:00 Australia/Sydney
  (`0 0 9 ? * Tue`), runs `notebooks/10_bronze_to_silver` from the `main`
  branch (Git source).
- dbt Cloud job `weekly-build` in the Production environment: Tuesday 01:00 UTC,
  which is 12:00 in Sydney summer (AEDT) and 11:00 in winter (AEST).
- The two jobs are linked by time, not by an explicit dependency.
- Notifications are sent on failure only, to avoid alert fatigue.

## Update 2026-12-02: schedule bug
dbt Cloud schedules are always in UTC; Databricks schedules have a time zone.
The original setup had dbt on Wednesday 09:00 UTC and Databricks on Thursday
07:00 Sydney, so dbt ran about 11 hours *before* new data reached silver.
Every run and test was green, but marts were always one week behind.
The new schedule keeps a gap of 2-3 hours in both summer and winter, because
the UTC offset of Sydney changes by one hour with daylight saving.

## Consequences
- Simple to set up, with no extra orchestration tool.
- Time-based dependencies fail silently, as the bug above showed. If the
  Databricks job fails or runs longer than the gap, dbt builds marts from
  stale silver data. Mitigations, in order of effort:
  1. dbt source freshness on silver (`_updated_at`) as the first job step.
  2. A file arrival trigger on the landing volume for the Databricks job.
  3. Trigger the dbt job from the end of the Databricks job via the dbt Cloud API.
  4. Move both into Airflow with an explicit dependency.
- Production credentials use a personal access token; a real deployment
  would use a service principal.
