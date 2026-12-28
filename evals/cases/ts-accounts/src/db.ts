import pg from 'pg';

export const db = new pg.Pool({
  connectionString: process.env.DATABASE_URL, max: 10,
  connectionTimeoutMillis: 2000, statement_timeout: 3000,
});
db.on('error', (err) => console.error('idle client error', err));
