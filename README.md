# NSW Property Pulse
Weekly ELT lakehouse on Databricks for NSW Property sales data.


## AI: Genie space

A Databricks Genie space answers natural-language questions over the marts
(`fact_property_sale`, `dim_suburb`, `dim_date`).

- Column descriptions are written once in dbt and pushed to Unity Catalog with `persist_docs`.
- Business rules (median not average, contract date, Australian financial year)
  are encoded in column descriptions and space instructions.
- Evaluated with 5 benchmark questions against hand-written ground-truth SQL:
  first run 4/5, then 5/5 after adding an instruction for single-item questions.
  The failing case returned a correct answer with extra rows, which showed that
  benchmark failures need human review.
