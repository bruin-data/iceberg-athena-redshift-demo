/* @bruin
name: demo_shopify.order_item_lines
type: trino.sql
connection: trino-default
materialization:
  type: table
  strategy: create+replace
depends:
  - demo_raw.shopify_orders
@bruin */

SELECT
    o.id AS order_id,
    item.id AS line_item_id,
    item.name AS line_item_name,
    item.quantity AS line_item_quantity,
    CAST(item.price AS DECIMAL(18, 2)) AS line_item_price
FROM iceberg.demo_raw.shopify_orders AS o
CROSS JOIN UNNEST(CAST(json_parse(o.line_items) AS
    ARRAY(ROW(id VARCHAR, name VARCHAR, quantity INTEGER, price VARCHAR))
)) AS item(id, name, quantity, price)
