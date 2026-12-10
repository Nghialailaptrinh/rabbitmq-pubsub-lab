import os
import json
import pika

CASE = os.getenv("LAB_CASE", "normal")
EXCHANGE = f"registration.{CASE}"


def connect():
    credentials = pika.PlainCredentials(
        "lab", "labpass"
    )

    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host="rabbitmq",
            credentials=credentials,
            connection_attempts=30,
            retry_delay=2
        )
    )

    channel = connection.channel()

    channel.exchange_declare(
        exchange=EXCHANGE,
        exchange_type="fanout",
        durable=True
    )

    return connection, channel


def subscribe(service_name, handler, temporary=False):
    connection, channel = connect()

    if temporary:
        result = channel.queue_declare(
            queue="",
            durable=False,
            exclusive=True,
            auto_delete=True
        )

        queue_name = result.method.queue

    else:
        if CASE == "shared":
            queue_name = "shared.queue"
        else:
            queue_name = f"{CASE}.{service_name}.queue"

        channel.queue_declare(
            queue=queue_name,
            durable=True,
            auto_delete=False
        )

    channel.queue_bind(
        exchange=EXCHANGE,
        queue=queue_name
    )

    channel.basic_qos(prefetch_count=1)

    def callback(ch, method, properties, body):
        event = json.loads(body)

        print(f"[RECEIVED] {event}")

        handler(event)

        ch.basic_ack(
            delivery_tag=method.delivery_tag
        )

        print(f"[ACK] {event['event_id']}")

    channel.basic_consume(
        queue=queue_name,
        on_message_callback=callback,
        auto_ack=False
    )

    print(f"[READY] Service: {service_name}")
    print(f"[READY] Exchange: {EXCHANGE}")
    print(f"[READY] Queue: {queue_name}")

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        channel.stop_consuming()
    finally:
        if connection.is_open:
            connection.close()