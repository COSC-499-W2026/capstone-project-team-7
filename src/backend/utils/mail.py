"""Send account emails through Gmail using an App Password."""

import logging
import os
import smtplib
import ssl
from email.message import EmailMessage


def send_account_link(recipient: str, subject: str, path: str, text: str, failure: str):
    try:
        username = os.environ["SMTP_USERNAME"]
        password = os.environ["SMTP_APP_PASSWORD"]
        message = EmailMessage()
        message["From"], message["To"] = username, recipient
        message["Subject"] = subject
        link = f"{os.environ['FRONTEND_URL'].rstrip('/')}{path}"
        message.set_content(text.format(link=link))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10,
                              context=ssl.create_default_context()) as smtp:
            smtp.login(username, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, KeyError, ValueError):
        logging.getLogger(__name__).warning(failure)


def send_reset_email(recipient: str, token: str):
    send_account_link(recipient, "Reset your Lost In Translation password", f"/reset-password?token={token}",
                      "Reset your password: {link}\n\nThis link expires in 30 minutes. "
                      "If you did not request it, ignore this email.", "Password reset email could not be sent")


def send_teacher_verification_email(recipient: str, token: str):
    send_account_link(recipient, "Verify your Lost In Translation teacher email", f"/verify-teacher-email#token={token}",
                      "Verify your teacher email: {link}\n\nThis link expires in 24 hours. "
                      "If you did not create this account, ignore this email.",
                      "Teacher verification email could not be sent")
