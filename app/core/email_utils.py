# email_utils.py - sends an email with SMTP (settings come from .env).

import os
import smtplib
from email.message import EmailMessage


def send_email(to_address, subject, body):
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    if not host or not user or not password:
        raise ValueError("SMTP settings are missing in the .env file.")

    message = EmailMessage()
    message["From"] = user
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(host, port, timeout=10) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(message)
