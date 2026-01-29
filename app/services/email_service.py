import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings


def send_email(to_email: str, subject: str, message: str):
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.FROM_EMAIL
        msg["To"] = to_email

        msg.attach(MIMEText(message, "html"))

        print("SMTP USING:", settings.SMTP_SERVER, settings.SMTP_USERNAME)

        server = smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT)
        server.starttls()

        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)

        server.sendmail(settings.FROM_EMAIL, to_email, msg.as_string())
        server.quit()

        return True, "Email sent"

    except Exception as e:
        print("EMAIL ERROR:", e)
        return False, str(e)


def send_otp_email(email: str, otp: str):
    subject = "Your Verification OTP"

    html = f"""
    <h2>Your OTP</h2>
    <h1>{otp}</h1>
    <p>Valid for 5 minutes.</p>
    """

    return send_email(email, subject, html)
