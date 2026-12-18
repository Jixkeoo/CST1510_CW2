"""
mailer.py - send the login code by email through Gmail's SMTP server.

Gmail needs an "app password" (not your normal password). The address and the app password
are read from the secrets, never written in the code.
"""

import smtplib
from email.message import EmailMessage


class EmailSender:
    """Sends emails from one Gmail address."""

    HOST = "smtp.gmail.com"
    PORT = 465                # SMTP over SSL: the connection is encrypted from the start

    def __init__(self, address, app_password, smtp_class=smtplib.SMTP_SSL):
        self.address = address
        self.app_password = app_password
        self.smtp_class = smtp_class          # the tests pass a fake class here, so no real email is sent

    def send_code(self, to, code, minutes):
        """Email a login code. Raises smtplib.SMTPException or OSError if sending fails."""
        message = EmailMessage()
        message["Subject"] = "Your COVID Explorer login code"
        message["From"] = self.address
        message["To"] = to
        message.set_content(
            f"Your login code is: {code}\n\n"
            f"It expires in {minutes} minutes.\n"
            "If you did not try to log in, ignore this email and change your password."
        )
        with self.smtp_class(self.HOST, self.PORT, timeout=15) as smtp:
            smtp.login(self.address, self.app_password)
            smtp.send_message(message)

    @staticmethod
    def mask(email):
        """Hide most of an address before showing it on screen: gaston@gmail.com -> g*****@gmail.com"""
        name, _, domain = email.partition("@")
        return f"{name[:1]}{'*' * max(len(name) - 1, 1)}@{domain}"