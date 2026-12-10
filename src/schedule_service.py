from common import subscribe

schedules = {}


def handle(event):
    student_id = event["student_id"]
    course_id = event["course_id"]

    if student_id not in schedules:
        schedules[student_id] = set()

    schedules[student_id].add(course_id)

    courses = sorted(schedules[student_id])

    print(f"[SCHEDULE] SV {student_id}")
    print(f"[COURSES] {courses}")


if __name__ == "__main__":
    subscribe("schedule", handle)