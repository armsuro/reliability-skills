import json
import os

import pika
import psycopg


def handle(channel, method, properties, body):
    order = json.loads(body)
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as conn:
        conn.execute("UPDATE orders SET status = 'fulfilled' WHERE id = %s", (order["id"],))
        conn.execute(
            "INSERT INTO shipments (order_id) VALUES (%s) ON CONFLICT (order_id) DO NOTHING",
            (order["id"],),
        )


def main():
    connection = pika.BlockingConnection(pika.URLParameters(os.environ["AMQP_URL"]))
    channel = connection.channel()
    channel.queue_declare(queue="orders", durable=True)
    channel.basic_consume(queue="orders", on_message_callback=handle, auto_ack=True)
    channel.start_consuming()


if __name__ == "__main__":
    main()
