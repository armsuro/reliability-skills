import os

import psycopg
import requests
from fastapi import FastAPI

from .pricing import get_balance, get_price

app = FastAPI()


@app.get("/quote/{user_id}/{sku}")
def quote(user_id: int, sku: str):
    return {"price": get_price(sku), "balance": get_balance(user_id)}


@app.get("/rates")
async def rates():
    response = requests.get(os.environ["RATES_URL"], timeout=5)
    return response.json()


@app.get("/orders")
def list_orders(user_id: int | None = None):
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as conn:
        rows = conn.execute(
            "SELECT id, sku, status FROM orders WHERE %(u)s::bigint IS NULL OR user_id = %(u)s",
            {"u": user_id},
        ).fetchall()
    return [{"id": r[0], "sku": r[1], "status": r[2]} for r in rows]
