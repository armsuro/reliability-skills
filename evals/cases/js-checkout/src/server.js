import express from 'express';
import pg from 'pg';
import { charge } from './payments.js';

const db = new pg.Pool({ connectionString: process.env.DATABASE_URL });
db.on('error', (err) => console.error('idle client error', err));

const app = express();
app.use(express.json());

const wrap = (fn) => (req, res, next) => fn(req, res).catch(next);

app.post('/orders', wrap(async (req, res) => {
  const { userId, productId, amount } = req.body;

  const { rows } = await db.query('SELECT stock FROM products WHERE id = $1', [productId]);
  if (!rows[0] || rows[0].stock < 1) return res.status(409).json({ error: 'sold out' });
  await db.query('UPDATE products SET stock = $1 WHERE id = $2', [rows[0].stock - 1, productId]);

  const chargeId = await charge(userId, amount);
  const order = await db.query(
    `INSERT INTO orders (user_id, product_id, amount, status, charge_id)
     VALUES ($1, $2, $3, 'paid', $4) RETURNING id`,
    [userId, productId, amount, chargeId],
  );
  res.status(201).json({ id: order.rows[0].id });
}));

app.post('/webhooks/credits', wrap(async (req, res) => {
  const { userId, credits } = req.body.data;
  await db.query('UPDATE credits SET balance = balance + $1 WHERE user_id = $2', [credits, userId]);
  res.sendStatus(200);
}));

app.listen(process.env.PORT);
