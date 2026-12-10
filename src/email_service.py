from common import subscribe


def handle(event):
    student_id = event["student_id"]
    course_id = event["course_id"]

    print(
        f"[EMAIL] Da gui email cho SV {student_id}: "
        f"Dang ky thanh cong mon {course_id}"
    )


if __name__ == "__main__":
    subscribe("email", handle)