import base64
from email.message import EmailMessage
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

def send_email_via_gmail(
    access_token: str,
    to_email: str,
    subject: str,
    body: str,
    attachment_path: str,
    attachment_name: str
):
    creds = Credentials(token=access_token)
    service = build("gmail", "v1", credentials=creds)

    message = EmailMessage()
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)

    with open(attachment_path, "rb") as f:
        message.add_attachment(
            f.read(),
            maintype="application",
            subtype="pdf",
            filename=attachment_name
        )

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": encoded_message}
    ).execute()
