import os
import sys
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()


def build_gmail_service():
    creds = Credentials(
        token=None,
        refresh_token=os.environ["GMAIL_REFRESH_TOKEN"],
        client_id=os.environ["GMAIL_CLIENT_ID"],
        client_secret=os.environ["GMAIL_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/gmail.send"],
    )
    return build("gmail", "v1", credentials=creds)


def build_html_body(niche: str, date_str: str) -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ margin: 0; padding: 0; background-color: #f4f4f4; font-family: Arial, sans-serif; }}
    .wrapper {{ max-width: 600px; margin: 30px auto; background: #262262; border-radius: 8px; overflow: hidden; }}
    .header {{ background: #262262; padding: 30px 30px 20px; text-align: center; }}
    .header h1 {{ color: #2695A2; font-size: 26px; margin: 0 0 6px; }}
    .header p {{ color: #ffffff; font-size: 14px; margin: 0; }}
    .divider {{ height: 3px; background: #2695A2; }}
    .body {{ padding: 28px 30px; color: #ffffff; font-size: 15px; line-height: 1.7; }}
    .body h2 {{ color: #2695A2; font-size: 18px; margin-top: 0; }}
    .cta {{ display: inline-block; margin-top: 20px; padding: 12px 28px;
             background: #2695A2; color: #ffffff; text-decoration: none;
             border-radius: 5px; font-weight: bold; font-size: 14px; }}
    .footer {{ background: #1a1850; padding: 16px 30px; text-align: center;
               color: #959698; font-size: 12px; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="header">
      <h1>Profit+</h1>
      <p>YouTube Niche Intelligence</p>
    </div>
    <div class="divider"></div>
    <div class="body">
      <h2>Your report is ready!</h2>
      <p>Your YouTube niche analysis for <strong style="color:#2695A2">{niche.title()}</strong>
         is attached as a PowerPoint slide deck.</p>
      <p>Inside you'll find:</p>
      <ul>
        <li>Top 10 trending videos with engagement data</li>
        <li>Keyword frequency analysis</li>
        <li>Content format breakdown</li>
        <li>Top creator channels</li>
        <li>AI-generated opportunities &amp; action items</li>
      </ul>
      <p style="color:#959698; font-size:13px;">Generated on {date_str}</p>
    </div>
    <div class="divider"></div>
    <div class="footer">Profit+ &nbsp;|&nbsp; YouTube Niche Analyzer &nbsp;|&nbsp; Automated Report</div>
  </div>
</body>
</html>
"""


def send_report(pptx_path: str, recipient_email: str, niche: str):
    from datetime import datetime
    date_str = datetime.now().strftime("%B %d, %Y")
    sender = os.environ.get("GMAIL_SENDER", "me")

    msg = MIMEMultipart("mixed")
    msg["From"] = sender
    msg["To"] = recipient_email
    msg["Subject"] = f"Profit+ Report: {niche.title()} Niche Analysis — {date_str}"

    # HTML body
    html_part = MIMEText(build_html_body(niche, date_str), "html")
    msg.attach(html_part)

    # .pptx attachment
    with open(pptx_path, "rb") as f:
        attachment = MIMEBase("application",
                              "vnd.openxmlformats-officedocument.presentationml.presentation")
        attachment.set_payload(f.read())
    encoders.encode_base64(attachment)
    filename = os.path.basename(pptx_path)
    attachment.add_header("Content-Disposition", f'attachment; filename="{filename}"')
    msg.attach(attachment)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    service = build_gmail_service()
    result = service.users().messages().send(
        userId="me",
        body={"raw": raw},
    ).execute()

    print(f"Email sent to {recipient_email} (message id: {result['id']})")
    return result["id"]


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python send_email.py <pptx_path> <recipient_email> <niche>")
        sys.exit(1)

    pptx_path, recipient_email, niche = sys.argv[1], sys.argv[2], sys.argv[3]
    send_report(pptx_path, recipient_email, niche)
