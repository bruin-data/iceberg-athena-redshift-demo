# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pyiceberg[sql-sqlite,pyarrow]==0.10.0"]
# ///
"""Prepare a local Iceberg fixture and a DuckDB version of the repository mart."""
import json
import subprocess
from pathlib import Path

import pyarrow as pa
from pyiceberg.catalog.sql import SqlCatalog

root = Path(__file__).resolve().parents[2]
state = root / "examples/local/state"
state.mkdir(exist_ok=True)
catalog = SqlCatalog("local", uri=f"sqlite:///{state}/catalog.sqlite",
                     warehouse=str(state / "warehouse"))
catalog.create_namespace_if_not_exists("demo_shopify")

# Two products, observed in both months. Order 101 contains two items.
items = [(101, "1", "Mug", 4, 12), (101, "2", "Tote", 2, 20),
         (102, "3", "Mug", 6, 12), (102, "4", "Tote", 4, 20),
         (103, "5", "Mug", 7, 12), (103, "6", "Tote", 2, 20),
         (104, "7", "Mug", 8, 12), (104, "8", "Tote", 3, 20)]
columns = ["order_id", "line_item_id", "line_item_name", "line_item_quantity", "line_item_price"]
data = pa.Table.from_pylist([dict(zip(columns, row)) for row in items])
table = catalog.create_table_if_not_exists("demo_shopify.order_item_lines", schema=data.schema)
table.overwrite(data)
metadata = table.metadata_location.removeprefix("file://").replace("'", "''")
db = state / "shopify.duckdb"
sql = f"""
INSTALL iceberg; LOAD iceberg;
CREATE SCHEMA IF NOT EXISTS fixture;
CREATE OR REPLACE VIEW fixture.order_item_lines AS SELECT * FROM iceberg_scan('{metadata}');
CREATE OR REPLACE TABLE fixture.orders AS
SELECT * FROM (VALUES (101,1,DATE '2025-11-02'), (102,2,DATE '2025-11-15'),
                      (103,1,DATE '2025-12-03'), (104,2,DATE '2025-12-17'))
  AS orders(order_id, customer_id, order_created_at);
CREATE OR REPLACE TABLE fixture.customers AS
SELECT * FROM (VALUES (1), (2)) AS customers(customer_id);
"""
subprocess.run(["duckdb", "-bail", str(db)], input=sql, text=True, check=True)
# Keep the SQL body from the real Redshift asset and change only the execution engine.
asset = root / "demo-pipeline/assets/mart/shopify_order_lines.sql"
assets = state / "pipeline/assets"
assets.mkdir(parents=True, exist_ok=True)
mart = assets / "demo_mart" / asset.name
mart.parent.mkdir(exist_ok=True)
sql_asset = asset.read_text().replace("type: rs.sql", "type: duckdb.sql")
_, body = sql_asset.split("@bruin */", 1)
mart.write_text("/* @bruin\ntype: duckdb.sql\nmaterialization:\n  type: table\n@bruin */" + body)
legacy = assets / asset.name
if legacy.is_file() and legacy.read_text() == sql_asset:
    legacy.unlink()
for upstream in ["orders", "customers", "order_item_lines"]:
    (assets / f"{upstream}.sql").write_text(
        f"/* @bruin\nname: demo_shopify.{upstream}\ntype: duckdb.sql\n"
        f"materialization: {{type: view}}\n@bruin */\nSELECT * FROM fixture.{upstream}\n")
(state / "pipeline/pipeline.yml").write_text("name: local_shopify\ndefault_connections:\n  duckdb: redshift-default\n")
config = root / ".bruin-local.yml"
config.write_text("default_environment: default\nenvironments:\n  default:\n    connections:\n"
                  "      duckdb:\n        - name: redshift-default\n          path: " + json.dumps(str(db)) + "\n")
subprocess.run(["bruin", "patch", "fill-asset-dependencies", str(mart)], cwd=root, check=True)
print("Iceberg snapshot", table.current_snapshot().snapshot_id)
