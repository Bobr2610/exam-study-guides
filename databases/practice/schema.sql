CREATE TABLE customer (
  customer_id integer PRIMARY KEY,
  name text NOT NULL
);
CREATE TABLE product (
  product_id integer PRIMARY KEY,
  name text NOT NULL,
  price numeric(12,2) NOT NULL CHECK (price >= 0),
  stock integer NOT NULL DEFAULT 0 CHECK (stock >= 0),
  attrs jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE TABLE orders (
  order_id integer PRIMARY KEY,
  customer_id integer NOT NULL REFERENCES customer,
  ordered_on date NOT NULL,
  status text NOT NULL CHECK (status IN ('NEW','PAID'))
);
CREATE TABLE order_item (
  order_id integer NOT NULL REFERENCES orders ON DELETE CASCADE,
  product_id integer NOT NULL REFERENCES product,
  qty integer NOT NULL CHECK (qty > 0),
  unit_price numeric(12,2) NOT NULL CHECK (unit_price >= 0),
  PRIMARY KEY (order_id, product_id)
);
INSERT INTO customer VALUES (1,'Анна'), (2,'Борис'), (3,'Вера');
INSERT INTO product VALUES
  (10,'Книга',550,8,'{"category":"books"}'),
  (20,'Ручка',110,20,'{"category":"office"}'),
  (30,'Лампа',800,1,'{"category":"home","power":12}');
INSERT INTO orders VALUES
  (101,1,DATE '2026-03-01','PAID'),
  (102,1,DATE '2026-03-02','PAID'),
  (103,2,DATE '2026-03-01','NEW'),
  (104,2,DATE '2026-03-03','PAID');
INSERT INTO order_item VALUES
  (101,10,2,500), (101,20,1,100),
  (102,20,3,100), (103,30,1,800), (104,10,1,450);

-- Вспомогательное дерево для рекурсивного запроса из темы 10.
CREATE TABLE category (id integer PRIMARY KEY, parent_id integer REFERENCES category);
INSERT INTO category VALUES (1,NULL),(2,1),(3,1),(4,2);
