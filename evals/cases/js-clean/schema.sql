CREATE TABLE credits (user_id bigint PRIMARY KEY, balance int NOT NULL CHECK (balance >= 0));
CREATE TABLE processed_events (id text PRIMARY KEY, received_at timestamptz NOT NULL DEFAULT now());
