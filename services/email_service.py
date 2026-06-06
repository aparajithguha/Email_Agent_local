import email
from email.message import Message
from email.message import EmailMessage
import smtplib
from urllib.parse import parse_qs, urlparse

from imapclient import IMAPClient
import requests

from config import YAHOO_APP_PASSWORD, YAHOO_EMAIL

IMAP_SERVER = "imap.mail.yahoo.com"
DEFAULT_INBOX_LIMIT = 12
SMTP_SERVER = "smtp.mail.yahoo.com"
SMTP_PORT = 465

IMPORTANT_KEYWORDS = {
    "urgent",
    "asap",
    "important",
    "deadline",
    "action required",
    "approval",
    "payment",
    "invoice",
    "meeting",
    "interview",
    "follow up",
    "follow-up",
    "contract",
    "review",
    "blocked",
}


def _decode_payload(msg: Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = part.get("Content-Disposition", "")
            if content_type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode(errors="ignore").strip()
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            return payload.decode(errors="ignore").strip()
    return ""


def _build_snippet(body: str, limit: int = 180) -> str:
    compact = " ".join(body.split())
    if len(compact) <= limit:
        return compact
    return f"{compact[: limit - 3]}..."


def _parse_list_unsubscribe(msg: Message) -> tuple[list[str], list[str]]:
    header = msg.get("List-Unsubscribe", "")
    if not header:
        return [], []

    parts = [part.strip() for part in header.split(",") if part.strip()]
    links: list[str] = []
    mailto_links: list[str] = []

    for part in parts:
        cleaned = part.strip("<> ")
        if cleaned.startswith(("http://", "https://")):
            links.append(cleaned)
        elif cleaned.startswith("mailto:"):
            mailto_links.append(cleaned)

    return links, mailto_links


def _categorize_email(subject: str, body: str) -> tuple[str, list[str], int]:
    text = f"{subject}\n{body}".lower()
    labels: list[str] = []
    score = 0

    for keyword in IMPORTANT_KEYWORDS:
        if keyword in text:
            labels.append(keyword)
            score += 2

    if any(word in text for word in ("meeting", "calendar", "schedule", "zoom")):
        return "meetings", labels or ["meeting"], score + 2

    if any(word in text for word in ("invoice", "payment", "receipt", "bill")):
        return "finance_ops", labels or ["finance"], score + 2

    if any(word in text for word in ("follow up", "follow-up", "checking in", "reminder")):
        return "follow_ups", labels or ["follow-up"], score + 1

    if any(word in text for word in ("newsletter", "unsubscribe", "digest", "sale")):
        return "low_priority", labels or ["newsletter"], max(score - 1, 0)

    if score >= 4:
        return "urgent_action", labels, score + 1

    return "general", labels, score


def _normalize_email(uid: int, msg: Message, flags: tuple[bytes, ...]) -> dict:
    subject = msg.get("Subject", "No Subject")
    sender = msg.get("From", "Unknown Sender")
    date = msg.get("Date", "Unknown Date")
    body = _decode_payload(msg)
    unsubscribe_links, unsubscribe_mailto = _parse_list_unsubscribe(msg)
    category, labels, score = _categorize_email(subject, body)

    unread = b"\\Seen" not in flags
    if unread:
        score += 2

    if category == "urgent_action":
        score += 2

    return {
        "id": uid,
        "subject": subject,
        "sender": sender,
        "date": date,
        "body": body,
        "snippet": _build_snippet(body),
        "unread": unread,
        "importance_score": score,
        "labels": labels,
        "category": category,
        "unsubscribe_links": unsubscribe_links,
        "unsubscribe_mailto": unsubscribe_mailto,
        "supports_unsubscribe": bool(unsubscribe_links or unsubscribe_mailto),
    }


def list_recent_emails(limit: int = DEFAULT_INBOX_LIMIT) -> list[dict]:
    with IMAPClient(IMAP_SERVER, ssl=True, timeout=10) as server:
        server.login(YAHOO_EMAIL, YAHOO_APP_PASSWORD)
        server.select_folder("INBOX")
        messages = server.search()

        if not messages:
            return []

        target_ids = messages[-limit:]
        fetched = server.fetch(target_ids, ["RFC822", "FLAGS"])

        emails = []
        for uid in reversed(target_ids):
            raw_message = fetched[uid][b"RFC822"]
            flags = fetched[uid].get(b"FLAGS", tuple())
            msg = email.message_from_bytes(raw_message)
            emails.append(_normalize_email(uid, msg, flags))

        return emails


def get_emails_by_ids(email_ids: list[int], limit: int = DEFAULT_INBOX_LIMIT) -> list[dict]:
    emails = list_recent_emails(limit=limit)
    email_map = {email_record["id"]: email_record for email_record in emails}
    return [email_map[email_id] for email_id in email_ids if email_id in email_map]


def delete_emails(email_ids: list[int]) -> list[int]:
    if not email_ids:
        return []

    # Move emails to Trash folder instead of using delete flags
    # Yahoo Mail IMAP folder for trash
    return move_emails_to_folder(email_ids, "Trash")


def create_folder(folder_name: str) -> str:
    if not folder_name.strip():
        raise ValueError("Folder name cannot be empty.")

    with IMAPClient(IMAP_SERVER, ssl=True, timeout=10) as server:
        server.login(YAHOO_EMAIL, YAHOO_APP_PASSWORD)
        existing_folders = {folder_info[-1] for folder_info in server.list_folders()}
        if folder_name not in existing_folders:
            server.create_folder(folder_name)

    return folder_name


def move_emails_to_folder(email_ids: list[int], folder_name: str) -> list[int]:
    if not email_ids:
        return []

    with IMAPClient(IMAP_SERVER, ssl=True, timeout=10) as server:
        server.login(YAHOO_EMAIL, YAHOO_APP_PASSWORD)
        server.select_folder("INBOX")
        
        # IMAPClient works with UIDs by default in search/fetch, 
        # so we can copy/delete using the UIDs directly
        for email_id in email_ids:
            try:
                server.copy([email_id], folder_name)
                server.delete_messages([email_id])
            except Exception as e:
                print(f"[ERROR] Failed to move email {email_id}: {e}")
                continue
        
        server.expunge()

    return email_ids


def _unsubscribe_via_http(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme.startswith("http"):
        raise ValueError(f"Unsupported unsubscribe URL: {url}")

    # Try one-click POST first for providers that expect it, then fall back to GET.
    response = requests.post(
        url,
        headers={"List-Unsubscribe": "One-Click"},
        timeout=15,
        allow_redirects=True,
    )
    if response.ok:
        return f"Unsubscribed via POST {url}"

    response = requests.get(url, timeout=15, allow_redirects=True)
    response.raise_for_status()
    return f"Unsubscribed via GET {url}"


def _unsubscribe_via_mailto(mailto_url: str) -> str:
    parsed = urlparse(mailto_url)
    recipient = parsed.path
    if not recipient:
        raise ValueError(f"Invalid mailto unsubscribe link: {mailto_url}")

    query = parse_qs(parsed.query)
    subject = query.get("subject", ["Unsubscribe"])[0]
    body = query.get("body", ["Please unsubscribe this address from future mailings."])[0]

    message = EmailMessage()
    message["From"] = YAHOO_EMAIL
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, timeout=15) as smtp:
        smtp.login(YAHOO_EMAIL, YAHOO_APP_PASSWORD)
        smtp.send_message(message)

    return f"Sent unsubscribe email to {recipient}"


def unsubscribe_email_record(email_record: dict) -> str:
    links = email_record.get("unsubscribe_links", [])
    mailto_links = email_record.get("unsubscribe_mailto", [])

    if links:
        return _unsubscribe_via_http(links[0])

    if mailto_links:
        return _unsubscribe_via_mailto(mailto_links[0])

    raise ValueError(
        f"Email {email_record.get('id')} does not expose a supported unsubscribe method."
    )
