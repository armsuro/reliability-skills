import express from 'express';
import { z } from 'zod';
import { Account } from './account.js';
import { audit } from './audit.js';
import { db } from './db.js';

type Adjustment = { accountId: string; cents: number };

const OpenAccount = z.object({ id: z.string().uuid(), kind: z.enum(['basic', 'savings']) });

const app = express();
app.use(express.json({ limit: '50kb' }));

app.post('/accounts', async (req, res) => {
  const input = OpenAccount.parse(req.body);
  const account = Account.open(input.kind, input.id);
  await db.query('INSERT INTO accounts (id, cents) VALUES ($1, $2) ON CONFLICT (id) DO NOTHING', [account.id, account.cents]);
  audit(account.id, 'opened');
  res.status(201).json(account);
});

app.put('/accounts/:id/limit', async (req, res) => {
  const adjustment = req.body as Adjustment;
  const limit = adjustment.cents + 500;
  await db.query('UPDATE accounts SET limit_cents = $1 WHERE id = $2', [limit, req.params.id]);
  res.json({ limit });
});

process.on('uncaughtException', (err) => console.error('unexpected', err));
process.on('unhandledRejection', (err) => console.error('unexpected', err));

const server = app.listen(Number(process.env.PORT));
server.keepAliveTimeout = 65_000;
process.on('SIGTERM', () => server.close(() => db.end().then(() => process.exit(0))));
