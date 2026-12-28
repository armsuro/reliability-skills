import { db } from './db.js';

export async function audit(accountId: string, action: string): Promise<void> {
  await db.query('INSERT INTO audit (account_id, action) VALUES ($1, $2)', [accountId, action]);
}
