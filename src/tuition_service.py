import os
import sqlite3
from common import subscribe, CASE

PRICE_PER_CREDIT = 500_000

UNSAFE = os.getenv("TUITION_UNSAFE", "0") == "1"
TEMPORARY = os.getenv("TUITION_TEMPORARY", "0") == "1"

db = sqlite3.connect(f"/data/tuition-{CASE}.db")

db.execute("""
    CREATE TABLE IF NOT EXISTS tuition (
        student_id TEXT PRIMARY KEY,
        total INTEGER NOT NULL
    )
""")

db.execute("""
    CREATE TABLE IF NOT EXISTS processed_events (
        event_id TEXT PRIMARY KEY
    )
""")

db.commit()


def get_total(student_id):
    row = db.execute(
        "SELECT total FROM tuition WHERE student_id = ?",
        (student_id,)
    ).fetchone()

    return row[0] if row else 0


def handle(event):
    event_id = event["event_id"]
    student_id = event["student_id"]

    amount = event["credits"] * PRICE_PER_CREDIT

    duplicate = False

    with db:
        if not UNSAFE:
            result = db.execute("""
                INSERT OR IGNORE INTO processed_events
                (event_id) VALUES (?)
            """, (event_id,))

            duplicate = result.rowcount == 0

        if not duplicate:
            db.execute("""
                INSERT INTO tuition (student_id, total)
                VALUES (?, ?)
                ON CONFLICT(student_id)
                DO UPDATE SET total = total + excluded.total
            """, (student_id, amount))

    total = get_total(student_id)

    if duplicate:
        print(f"[DUPLICATE] Ignored event {event_id}")
    else:
        print(f"[TUITION] SV {student_id}: +{amount:,} VND")

    print(f"[TOTAL] SV {student_id}: {total:,} VND")


if __name__ == "__main__":
    print(f"[CONFIG] Unsafe mode: {UNSAFE}")
    print(f"[CONFIG] Temporary queue: {TEMPORARY}")

    subscribe(
        "tuition",
        handle,
        temporary=TEMPORARY
    )