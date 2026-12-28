SET lock_timeout = '3s';
CREATE INDEX orders_source_idx ON orders (source);
