-- no-transaction
SET lock_timeout = 0;
DROP INDEX CONCURRENTLY IF EXISTS events_order_id_idx;
CREATE INDEX CONCURRENTLY events_order_id_idx ON events (order_id);
