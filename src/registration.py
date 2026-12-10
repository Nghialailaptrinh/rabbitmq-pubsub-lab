import argparse
import json
import uuid
from pathlib import Path

import pika
from common import connect, EXCHANGE

HISTORY = Path("/data/events.jsonl")


def save_event(event):
    with HISTORY.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")


def load_events():
    if not HISTORY.exists():
        return []

    with HISTORY.open(encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def publish(event):
    connection, channel = connect()

    try:
        channel.confirm_delivery()

        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key="",
            body=json.dumps(event).encode("utf-8"),
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json",
                message_id=event["event_id"]
            ),
            mandatory=True
        )

        print(f"[PUBLISHED] {event}")

    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser()

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    register = commands.add_parser("register")
    register.add_argument("student_id")
    register.add_argument("course_id")
    register.add_argument("credits", type=int)

    resend = commands.add_parser("resend")
    resend.add_argument("event_id")

    commands.add_parser("resend-last")

    args = parser.parse_args()

    if args.command == "register":
        if args.credits <= 0:
            parser.error("Credits must be positive")

        event = {
            "event_id": str(uuid.uuid4()),
            "student_id": args.student_id,
            "course_id": args.course_id,
            "credits": args.credits
        }

        save_event(event)
        publish(event)

    else:
        events = load_events()

        if args.command == "resend-last":
            event = events[-1] if events else None
        else:
            event = next(
                (e for e in events
                 if e["event_id"] == args.event_id),
                None
            )

        if event is None:
            raise SystemExit("Event not found")

        print("[RESEND]")
        publish(event)


if __name__ == "__main__":
    main()