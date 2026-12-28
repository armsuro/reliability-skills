import json
import os

import psycopg


def handler(event, context):
    for record in event["Records"]:
        payout = json.loads(record["body"])
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as conn:
            conn.execute(
                "INSERT INTO payouts (id, account_id, cents) VALUES (%s, %s, %s) ON CONFLICT (id) DO NOTHING",
                (payout["id"], payout["account_id"], payout["cents"]),
            )
