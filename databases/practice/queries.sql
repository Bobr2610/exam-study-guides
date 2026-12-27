-- Тема 7. Отбор и порядок
SELECT name, price
FROM product
WHERE stock > 0
ORDER BY price, product_id;

-- Тема 8. SUM/GROUP BY/HAVING
SELECT order_id, SUM(qty * unit_price) AS total
FROM order_item
GROUP BY order_id
HAVING SUM(qty * unit_price) > 400
ORDER BY total DESC, order_id;

-- Тема 9. LEFT JOIN + COUNT
SELECT c.customer_id, COUNT(o.order_id) AS paid_orders
FROM customer AS c
LEFT JOIN orders AS o
  ON o.customer_id = c.customer_id AND o.status = 'PAID'
GROUP BY c.customer_id
ORDER BY c.customer_id;

-- Тема 10. NOT EXISTS
SELECT c.name
FROM customer AS c
WHERE NOT EXISTS (
  SELECT 1 FROM orders AS o
  WHERE o.customer_id = c.customer_id
);

-- Тема 11. ROW_NUMBER
WITH paid_totals AS (
  SELECT o.customer_id, o.order_id, SUM(i.qty*i.unit_price) AS total
  FROM orders o JOIN order_item i USING (order_id)
  WHERE o.status = 'PAID'
  GROUP BY o.customer_id, o.order_id
)
SELECT customer_id, order_id, total,
       ROW_NUMBER() OVER (
         PARTITION BY customer_id ORDER BY total DESC, order_id
       ) AS rn
FROM paid_totals
ORDER BY customer_id, rn;

-- Тема 10. Рекурсивный CTE
WITH RECURSIVE tree(id, depth, path) AS (
  SELECT id, 0, ARRAY[id] FROM category WHERE id = 1
  UNION ALL
  SELECT cat.id, tr.depth+1, tr.path || cat.id
  FROM tree tr JOIN category cat ON cat.parent_id = tr.id
  WHERE NOT cat.id = ANY(tr.path)
)
SELECT id, depth FROM tree ORDER BY depth, id;

-- Тема 13. JSONB
SELECT product_id, (attrs->>'power')::integer AS watts
FROM product
WHERE attrs @> '{"category":"home"}'::jsonb;

-- А1. Все клиенты и оплаченные заказы
WITH paid_totals AS (
  SELECT o.order_id, o.customer_id,
         COALESCE(SUM(i.qty*i.unit_price),0) AS total
  FROM orders o LEFT JOIN order_item i USING (order_id)
  WHERE o.status = 'PAID'
  GROUP BY o.order_id, o.customer_id
)
SELECT c.customer_id, COUNT(tot.order_id) AS paid_orders,
       COALESCE(SUM(tot.total),0) AS revenue
FROM customer c LEFT JOIN paid_totals tot USING (customer_id)
GROUP BY c.customer_id
ORDER BY c.customer_id;

-- А2. Сумма больше средней
WITH paid_totals AS (
  SELECT o.order_id,
         COALESCE(SUM(i.qty*i.unit_price),0) AS total
  FROM orders o LEFT JOIN order_item i USING (order_id)
  WHERE o.status = 'PAID'
  GROUP BY o.order_id
)
SELECT order_id, total FROM paid_totals
WHERE total > (SELECT AVG(total) FROM paid_totals)
ORDER BY total DESC, order_id;

-- Б1. Товары без оплаченных позиций
SELECT p.product_id, p.name
FROM product p
WHERE NOT EXISTS (
  SELECT 1 FROM order_item i
  JOIN orders o USING (order_id)
  WHERE i.product_id = p.product_id AND o.status = 'PAID'
)
ORDER BY p.product_id;

-- Б2. Последний оплаченный заказ
WITH ranked AS (
  SELECT customer_id, order_id, ordered_on,
         ROW_NUMBER() OVER (
           PARTITION BY customer_id
           ORDER BY ordered_on DESC, order_id DESC
         ) AS rn
  FROM orders WHERE status = 'PAID'
)
SELECT c.customer_id, r.order_id, r.ordered_on
FROM customer c
LEFT JOIN ranked r ON r.customer_id = c.customer_id AND r.rn = 1
ORDER BY c.customer_id;

-- Тема 7: три команды на новом товаре; запускаются только на исходном учебном наборе.
INSERT INTO product (product_id,name,price) VALUES (40,'Тетрадь',25);
UPDATE product SET stock=2 WHERE product_id=40;
DELETE FROM product WHERE product_id=40;
-- Тема 8: разрешённое в PostgreSQL исключение для первичного ключа.
SELECT product_id,name,count(*) FROM product GROUP BY product_id ORDER BY product_id;
