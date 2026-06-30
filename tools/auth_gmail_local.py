"""
One-time local script to get Gmail OAuth2 refresh token.

Run this ONCE on your local machine:
    python tools/auth_gmail_local.py

It will open a browser for you to consent to Gmail send permission.
After consent, it prints your refresh_token, client_id, and client_secret.
Copy those three values into your GitHub repository secrets.

Prerequisites:
  1. Google Cloud Console → create OAuth 2.0 credentials (Desktop app type)
  2. Download the credentials JSON file and save it as credentials.json
     in the project root, OR set GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET in .env
  3. Enable the Gmail API for your Google Cloud project
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"


def main():
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = None

    # Try loading existing token first
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                print(f"ERROR: {CREDENTIALS_FILE} not found.")
                print("Download it from Google Cloud Console -> APIs & Services -> Credentials")
                print("Create an OAuth 2.0 Client ID (Desktop app type), then download the JSON.")
                return

            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    token_data = json.loads(creds.to_json())

    print("\n" + "=" * 60)
    print("SUCCESS! Copy these values into your GitHub repository secrets:")
    print("=" * 60)
    print(f"\nGMAIL_CLIENT_ID     = {token_data.get('client_id', 'NOT FOUND')}")
    print(f"GMAIL_CLIENT_SECRET = {token_data.get('client_secret', 'NOT FOUND')}")
    print(f"GMAIL_REFRESH_TOKEN = {token_data.get('refresh_token', 'NOT FOUND')}")
    print(f"GMAIL_SENDER        = your-gmail@gmail.com")
    print("\n" + "=" * 60)
    print("Also saved to token.json (gitignored — do not commit this file)")


if __name__ == "__main__":
    main()
