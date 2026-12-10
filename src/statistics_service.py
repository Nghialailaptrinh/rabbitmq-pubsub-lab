from common import subscribe

statistics = {}


def handle(event):
    course_id = event["course_id"]
    student_id = event["student_id"]

    if course_id not in statistics:
        statistics[course_id] = set()

    statistics[course_id].add(student_id)

    count = len(statistics[course_id])

    print(
        f"[STATISTICS] Mon {course_id}: "
        f"{count} sinh vien"
    )


if __name__ == "__main__":
    subscribe("statistics", handle)