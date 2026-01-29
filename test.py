import smtplib

from email.mime.text import MIMEText
 
SMTP_SERVER = "smtp.office365.com"

SMTP_PORT = 587

SMTP_USERNAME = "hello@jobhuntersa.co.za"

SMTP_PASSWORD = "Mitchley123!"  # अगर ये real password है तो काम नहीं करेगा
 
msg = MIMEText("SMTP Test Email — If you receive this, SMTP is working.")

msg["Subject"] = "SMTP Test"

msg["From"] = SMTP_USERNAME

msg["To"] = SMTP_USERNAME
 
try:

    server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)

    server.starttls()

    server.login(SMTP_USERNAME, SMTP_PASSWORD)

    server.sendmail(SMTP_USERNAME, SMTP_USERNAME, msg.as_string())

    server.quit()

    print("SUCCESS: Email sent successfully!")

except Exception as e:

    print("FAILED:", e)

 