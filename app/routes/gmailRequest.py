from fastapi import APIRouter
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from email.mime.text import MIMEText
import base64

router = APIRouter(tags=["Gmail"])

CLIENT_ID = "260710677147-rqdfpjduvdhor2qke7jh59thbhpsdpau.apps.googleusercontent.com"
CLIENT_SECRET = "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"
REDIRECT_URI = "http://localhost:8000/api/gmail/callback"

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

# ⚠️ testing only
GMAIL_CREDS = None


@router.get("/gmail/connect")
def connect_gmail():
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
    )

    auth_url, _ = flow.authorization_url(
        access_type="offline",
        prompt="consent"
    )
    return RedirectResponse(auth_url)


@router.get("/gmail/callback")
def gmail_callback(code: str):
    global GMAIL_CREDS

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI,
    )

    flow.fetch_token(code=code)
    GMAIL_CREDS = flow.credentials

    return {"status": "Gmail connected"}


@router.get("/gmail/send-test")
def send_test_email():
    if not GMAIL_CREDS:
        return {"error": "Gmail not connected"}

    service = build("gmail", "v1", credentials=GMAIL_CREDS)

    msg = MIMEText("Hello 👋 Gmail API working")
    msg["to"] = "receiver_email@gmail.com"
    msg["subject"] = "Gmail Test"

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": raw}
    ).execute()

    return {"status": "Email sent"}
