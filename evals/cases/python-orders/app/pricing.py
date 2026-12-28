import os

from .http import session


def get_price(sku: str) -> int:
    response = session.get(f"{os.environ['PRICING_URL']}/prices/{sku}")
    response.raise_for_status()
    return response.json()["cents"]


def get_balance(user_id: int) -> int:
    try:
        response = session.get(f"{os.environ['WALLET_URL']}/balances/{user_id}")
        response.raise_for_status()
        return response.json()["cents"]
    except Exception:
        return 0
