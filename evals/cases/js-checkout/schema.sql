CREATE TABLE products (id bigint PRIMARY KEY, stock int NOT NULL);
CREATE TABLE orders (
  id bigserial PRIMARY KEY, user_id bigint NOT NULL, product_id bigint NOT NULL,
  amount int NOT NULL, status text NOT NULL, charge_id text
);
CREATE TABLE credits (user_id bigint PRIMARY KEY, balance int NOT NULL);
