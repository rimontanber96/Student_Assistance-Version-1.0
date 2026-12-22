# notifications.py - deadline reminders shown inside the app (+ optional email).

from smtplib import SMTPException

from app.core.db_connection import fetch_all
from app.core.email_utils import send_email
from app.core.ui_helpers import confirm, handle_errors, show_error, show_info


@handle_errors
def get_notifications(user_id):
    """Return a list of reminder sentences for this user."""
    messages = []
    overdue = fetch_all("SELECT title, due_date FROM assignments WHERE user_id = %s "
                        "AND status <> 'Done' AND due_date < CURDATE()", (user_id,))
    for r in overdue:
        messages.append(f"OVERDUE assignment: {r['title']} (was due {r['due_date']})")

    soon = fetch_all("SELECT title, due_date FROM assignments WHERE user_id = %s AND status <> 'Done' "
                     "AND due_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 2 DAY)", (user_id,))
    for r in soon:
        messages.append(f"Due soon: {r['title']} on {r['due_date']}")

    exams = fetch_all("SELECT c.course_code, e.exam_type, e.exam_date FROM exams e "
                      "JOIN courses c ON c.id = e.course_id WHERE e.user_id = %s "
                      "AND e.exam_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)", (user_id,))
    for r in exams:
        messages.append(f"Exam this week: {r['course_code']} {r['exam_type']} on {r['exam_date']}")

    requests = fetch_all("SELECT g.name, COUNT(*) AS n FROM group_requests gr "
                         "JOIN study_groups g ON g.id = gr.group_id WHERE g.created_by = %s "
                         "GROUP BY g.id, g.name", (user_id,))
    for r in requests:
        messages.append(f"{r['n']} student(s) asked to join your group '{r['name']}'")
    return messages or []


def show_notifications(user):
    messages = get_notifications(user["id"]) or []
    if not messages:
        show_info("No new reminders. You are all caught up!")
        return
    text = "\n".join("• " + m for m in messages)
    if confirm(text + "\n\nDo you want to email these reminders to yourself?"):
        try:
            send_email(user["email"], "Your study reminders", text)
            show_info("Email sent.")
        except (ValueError, OSError, SMTPException) as error:
            show_error(f"Could not send email: {error}")
