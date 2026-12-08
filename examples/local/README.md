# Reproduce the Shopify dashboard on a laptop

From the repository root, with uv, DuckDB, Bruin and DAC installed, run:

```sh
uv run --python 3.12 examples/local/prepare.py
local_state=examples/local/state
bruin run --config-file .bruin-local.yml "$local_state/pipeline"
bruin query --config-file .bruin-local.yml --pipeline demo-pipeline \
  --semantic-model shopify_sales --metric units_ordered --dimension product --dimension order_month
dac --config .bruin-local.yml check --dir dashboards
dac --config .bruin-local.yml serve --dir dashboards
```

The fixture contains eight synthetic line items and four orders. PyIceberg writes the line items to a local Iceberg table. DuckDB reads that snapshot, joins the orders and customers using the SQL from the repository's Redshift mart, and exposes the resulting table to the shared semantic model. The local config maps the model's connection name, `redshift-default`, to the local DuckDB file. The first run downloads Python packages and the DuckDB Iceberg extension. Data and generated assets stay in `examples/local/state/`. Connection settings are written to the ignored `.bruin-local.yml` in the repository root.

Try asking Claude Code: “Which product contributed most to the change in units ordered between November and December 2025? Read the metric definition, run the semantic query above and show the four product-month values.” Mugs go from 10 to 15 and totes from 6 to 5. The total rises from 16 to 20 units.

[Optional Trino writer SQL](trino_order_item_lines.sql) illustrates how to publish the same five order-line fields from nested Shopify JSON to a shared Iceberg catalog. The local walkthrough starts from a snapshot produced by PyIceberg.
