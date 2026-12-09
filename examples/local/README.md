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

The model also exposes `average_basket_size` (units per distinct order) and a `customer` dimension. With the local fixture, grouping by order month gives 8 units per order in November and 10 in December.

The [optional Bruin Trino asset](../trino/assets/demo_shopify/order_item_lines.sql) replaces the Athena order-item asset in a copy of the AWS pipeline. Copy it to `assets/demo_shopify/order_item_lines.sql`, remove the original `assets/shopify/order_item_lines.sql` from that copy, and set `default_connections.trino: trino-default` in its pipeline YAML. Bruin infers the asset name from the file path. Configure `trino-default` with the Iceberg catalog as its default catalog, the existing raw table and a writable `demo_shopify` schema. From the pipeline directory, run `bruin patch fill-asset-dependencies assets/demo_shopify/order_item_lines.sql` to write the source dependency from the SQL. The local setup runs the same command on the DuckDB mart to record its three inputs before execution. The create+replace strategy rebuilds the output. The local walkthrough supplies the input snapshot with PyIceberg.
