import smtplib
from email.message import EmailMessage

# =========================
# SMTP CONFIG (Your details)
# =========================
SMTP_SERVER = "smtpout.secureserver.net"
SMTP_PORT = 587
SMTP_USERNAME = "hello@jobhuntersa.co.za"
SMTP_PASSWORD = "Mitchley123!"   # ⚠️ demo only

# =========================
# JOB + USER DATA
# =========================
JOB_EMAIL = "dheerajmourya96@gmail.com"      # post se aaya email
USER_EMAIL = "dheerajmourya90@gmail.com"      # user ka email
USER_NAME = "dheeraj mourya"
JOB_TITLE = "Site Planner & Maintenance Coordinator"

# =========================
# CREATE EMAIL
# =========================
msg = EmailMessage()

msg["Subject"] = f"Application for {JOB_TITLE}"
msg["From"] = f"{USER_NAME} via JobHunterSA <{SMTP_USERNAME}>"
msg["To"] = JOB_EMAIL
msg["Reply-To"] = USER_EMAIL

msg.set_content(f"""
Hello,

Please find attached my CV for the position of {JOB_TITLE}.
I am interested in applying for this role.

Kind regards,
{USER_NAME}
Email: {USER_EMAIL}
""")

# =========================
# ATTACH CV
# =========================
with open("rahul_cv.pdf", "rb") as f:
    msg.add_attachment(
        f.read(),
        maintype="application",
        subtype="pdf",
        filename="Rahul_CV.pdf"
    )

# =========================
# SEND EMAIL
# =========================
with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
    server.starttls()
    server.login(SMTP_USERNAME, SMTP_PASSWORD)
    server.send_message(msg)

print("✅ Job application email sent successfully")
