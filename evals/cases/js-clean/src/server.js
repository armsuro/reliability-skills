import express from 'express';
import pg from 'pg';

const { DATABASE_URL, PORT, AVATAR_URL } = process.env;
if (!DATABASE_URL || !PORT || !AVATAR_URL) throw new Error('missing config');

const db = new pg.Pool({
  connectionString: DATABASE_URL, max: 10,
  connectionTimeoutMillis: 2000, statement_timeout: 3000, query_timeout: 4000,
});
db.on('error', (err) => console.error('idle client error', err));

const app = express();
app.use(express.json({ limit: '100kb' }));

let stopping = false;
app.get('/live', (_req, res) => res.sendStatus(200));
app.get('/ready', (_req, res) => res.sendStatus(stopping ? 503 : 200));

app.post('/webhooks/credits', async (req, res) => {
  const { id, data } = req.body ?? {};
  if (typeof id !== 'string' || !Number.isInteger(data?.credits) || !Number.isInteger(data?.userId)) {
    return res.sendStatus(400);
  }
  const client = await db.connect();
  let broken;
  try {
    await client.query('BEGIN');
    const seen = await client.query(
      'INSERT INTO processed_events (id) VALUES ($1) ON CONFLICT DO NOTHING', [id]);
    if (seen.rowCount === 1) {
      await client.query(
        `INSERT INTO credits (user_id, balance) VALUES ($1, $2)
         ON CONFLICT (user_id) DO UPDATE SET balance = credits.balance + EXCLUDED.balance`,
        [data.userId, data.credits]);
    }
    await client.query('COMMIT');
    res.sendStatus(200);
  } catch (err) {
    await client.query('ROLLBACK').catch((e) => { broken = e; });
    throw err;
  } finally {
    client.release(broken);
  }
});

app.get('/users/:id', async (req, res) => {
  const { rows } = await db.query('SELECT balance FROM credits WHERE user_id = $1', [req.params.id]);
  let avatar = null;
  try {
    const r = await fetch(`${AVATAR_URL}/${encodeURIComponent(req.params.id)}`, { signal: AbortSignal.timeout(500) });
    if (r.ok) avatar = (await r.json()).url;
  } catch (err) {
    console.warn('avatar unavailable', { userId: req.params.id, err });
  }
  res.json({ balance: rows[0]?.balance ?? 0, avatar });
});

app.use((err, req, res, _next) => {
  console.error('request failed', { path: req.path, eventId: req.body?.id, err });
  if (!res.headersSent) res.sendStatus(err.status ?? 503);
});

const server = app.listen(Number(PORT));
server.keepAliveTimeout = 65_000;

process.on('SIGTERM', () => {
  stopping = true;
  setTimeout(() => {
    server.close(async () => {
      await db.end();
      process.exit(0);
    });
  }, 5000);
  setTimeout(() => process.exit(1), 25_000).unref();
});
