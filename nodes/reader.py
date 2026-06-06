from config import INBOX_FETCH_LIMIT
from services.email_service import get_emails_by_ids, list_recent_emails


def read_email(state):
    try:
        inbox = list_recent_emails(limit=INBOX_FETCH_LIMIT)
        fetch_error = ""
    except Exception as exc:
        inbox = []
        fetch_error = f"Inbox fetch failed: {exc}"

    requested_action = state.get("requested_action")
    selected_ids = requested_action["target_ids"] if requested_action else []
    try:
        selected_emails = (
            get_emails_by_ids(selected_ids, limit=INBOX_FETCH_LIMIT)
            if selected_ids and not fetch_error
            else []
        )
    except Exception:
        selected_emails = []

    return {
        "inbox": inbox,
        "fetch_error": fetch_error,
        "selected_emails": selected_emails,
        "deleted_email_ids": [],
        "reply_drafts": [],
        "prep_context": "",
        "action_result": fetch_error,
    }
