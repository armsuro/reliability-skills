import { SavingsAccount } from './savings.js';

export class Account {
  constructor(readonly id: string, readonly cents: number) {}

  static open(kind: string, id: string): Account {
    return kind === 'savings' ? new SavingsAccount(id, 0) : new Account(id, 0);
  }
}
