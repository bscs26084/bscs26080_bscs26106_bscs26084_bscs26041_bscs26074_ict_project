"""Gmail API OAuth helpers for the local GuardianAI classroom demo.

The app requests only the gmail.send scope. OAuth client credentials and user
refresh tokens are local secrets; never include credentials.json or token.json
in a shared ZIP or commit them to source control.
"""
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parent
CLIENT_FILE = ROOT / "credentials.json"
TOKEN_FILE = ROOT / "token.json"
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
RECIPIENT_FILE = ROOT / "recipient.local.txt"
RECIPIENT = os.environ.get("GUARDIANAI_RECIPIENT", "").strip()
if not RECIPIENT and RECIPIENT_FILE.is_file():
    RECIPIENT = RECIPIENT_FILE.read_text(encoding="utf-8").strip()


def get_credentials(interactive: bool = False):
    """Load or refresh a locally-authorized token; interactive consent is separate."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not TOKEN_FILE.is_file():
        raise RuntimeError("Gmail is not authorized yet. Run START_GMAIL_OAUTH.bat first.")

    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError("Gmail authorization has expired or been revoked. Run START_GMAIL_OAUTH.bat again.")
        raise RuntimeError("Please run START_GMAIL_OAUTH.bat to authorize Gmail again.")
    return creds


def authorize_gmail():
    """Run the Google Desktop OAuth consent flow and write token.json locally."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not CLIENT_FILE.is_file():
        raise FileNotFoundError(
            "credentials.json is missing. Download an OAuth Desktop app JSON "
            "from Google Cloud Console and place it in the GuardianAI project folder."
        )

    creds = None
    if TOKEN_FILE.is_file():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            if creds.scopes and not set(SCOPES).issubset(set(creds.scopes)):
                creds = None
        except Exception:
            creds = None

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES)
        creds = flow.run_local_server(
            host="localhost",
            port=0,
            open_browser=True,
            authorization_prompt_message="Authorize GuardianAI in the browser that opens.",
            success_message="GuardianAI Gmail authorization completed. You may close this browser tab.",
        )

    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    try:
        TOKEN_FILE.chmod(0o600)
    except OSError:
        pass
    print("Gmail authorization saved locally in token.json.")
    print("The permission requested is send email only; GuardianAI does not read your inbox.")
    return True


def _send_message(subject: str, body: str, timestamp: str):
    """Send a plain-text message to the locally configured project recipient."""
    import base64
    from email.message import EmailMessage
    try:
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        creds = get_credentials()
    except ImportError as exc:
        raise RuntimeError("Gmail API packages are missing. Run START_GMAIL_OAUTH.bat to install them.") from exc
    if not RECIPIENT or "@" not in RECIPIENT or RECIPIENT.endswith("@example.com"):
        raise RuntimeError(
            "SOS recipient is not configured. Create recipient.local.txt beside app.py "
            "with the recipient email address, or set GUARDIANAI_RECIPIENT."
        )
    message = EmailMessage()
    message["To"] = RECIPIENT
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)
    try:
        result = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    except HttpError as exc:
        status = getattr(getattr(exc, "resp", None), "status", "unknown")
        raise RuntimeError(f"Gmail API rejected the send request (HTTP {status}). Check OAuth access and Gmail API setup.") from exc
    if not result.get("id"):
        raise RuntimeError("Gmail API did not confirm the message ID.")
    return {"sent": True, "recipient": RECIPIENT, "message_id": result["id"], "time": timestamp}


def send_sos_email(timestamp: str):
    """Send a generic classroom-demo SOS notice to the fixed recipient."""
    body = (
        "A user triggered the SOS control in the GuardianAI classroom prototype.\n\n"
        f"Time: {timestamp}\n"
        "This is a demonstration notification only. It is not a verified emergency "
        "or an emergency-services dispatch. Follow school/family safety procedures "
        "and contact local emergency services directly when needed.\n"
    )
    return _send_message("GuardianAI classroom demo — SOS signal", body, timestamp)


def send_exit_review_email(timestamp: str, reason: str):
    """Notify the fixed recipient that a possible demo exit event needs human review."""
    body = (
        "GuardianAI detected a possible crossing of the configured demo exit line.\n\n"
        f"Time: {timestamp}\n"
        f"Decision explanation: {reason}\n\n"
        "This is only a staff-review notification from a classroom prototype. "
        "It does not identify a person, establish intent, or prove that a crime occurred. "
        "An authorized human must verify the situation and follow the institution's "
        "safeguarding procedures. No camera image is attached to this email.\n"
    )
    return _send_message("GuardianAI — possible exit event needs review", body, timestamp)
