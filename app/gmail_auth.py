import urllib.parse
import requests
from fastapi import APIRouter
from app.google_oauth import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI
)

router = APIRouter(prefix="/auth/gmail", tags=["Gmail OAuth"])


@router.get("/login")
def gmail_login():
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "https://www.googleapis.com/auth/gmail.send",
        "access_type": "offline",
        "prompt": "consent"
    }

    url = "https://accounts.google.com/o/oauth2/auth?" + urllib.parse.urlencode(params)
    return {"auth_url": url}


@router.get("/callback")
def gmail_callback(code: str):
    token_data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code"
    }

    token_res = requests.post(
        "https://oauth2.googleapis.com/token",
        data=token_data
    ).json()

    return {
        "message": "Gmail connected successfully",
        "access_token": token_res.get("access_token"),
        "refresh_token": token_res.get("refresh_token")
    }
