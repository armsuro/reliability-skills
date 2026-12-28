import axios from 'axios';

const api = axios.create({ baseURL: process.env.PAYMENTS_URL });

export async function charge(userId, amount) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const { data } = await api.post('/charges', { userId, amount });
      return data.id;
    } catch (err) {
      if (attempt === 3) throw err;
    }
  }
}
