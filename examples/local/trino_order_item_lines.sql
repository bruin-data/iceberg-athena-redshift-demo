-- Optional upstream writer. Assumes an Iceberg catalog and an orders table
-- whose line_items column is Shopify JSON text. Run once to create the table.
CREATE TABLE iceberg.demo_shopify.order_item_lines AS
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
