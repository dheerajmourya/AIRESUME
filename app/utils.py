import random

def generate_otp():
    return str(random.randint(100000, 999999))

import smtplib
from email.mime.text import MIMEText

def send_otp_email(to_email: str, otp: str):
    sender = "no-reply@yourdomain.com"   # change this
    password = "EMAIL_PASSWORD"          # change this

    msg = MIMEText(f"Your verification OTP is: {otp}")
    msg['Subject'] = "Verify your email"
    msg['From'] = sender
    msg['To'] = to_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:   # Gmail example
        server.login(sender, password)
        server.sendmail(sender, to_email, msg.as_string())