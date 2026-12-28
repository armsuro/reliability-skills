SET lock_timeout = '3s';
UPDATE orders SET source = 'web' WHERE source IS NULL;
