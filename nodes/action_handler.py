from services.email_service import delete_emails, unsubscribe_email_record
from services.ollama_service import llm


def _resolve_target_emails(state):
    requested_action = state.get("requested_action")
    if not requested_action:
        return []

    scope = requested_action["scope"]
    target_ids = requested_action["target_ids"]

    if scope == "email":
        inbox_map = {email_record["id"]: email_record for email_record in state.get("inbox", [])}
        return [inbox_map[email_id] for email_id in target_ids if email_id in inbox_map]

    if scope == "group":
        groups = {group["id"]: group for group in state.get("highlighted_groups", [])}
        inbox_map = {email_record["id"]: email_record for email_record in state.get("inbox", [])}
        emails = []
        for group_id in target_ids:
            group = groups.get(str(group_id))
            if not group:
                continue
            for email_id in group["email_ids"]:
                if email_id in inbox_map:
                    emails.append(inbox_map[email_id])
        return emails

    return []


def _format_email(email_record):
    return (
        f"Email ID: {email_record['id']}\n"
        f"From: {email_record['sender']}\n"
        f"Date: {email_record['date']}\n"
        f"Subject: {email_record['subject']}\n"
        f"Unread: {email_record['unread']}\n"
        f"Snippet: {email_record['snippet']}\n"
        f"Body:\n{email_record['body']}"
    )


def _format_email_bundle(emails):
    return "\n\n---\n\n".join(_format_email(email_record) for email_record in emails)


def _summarize(emails):
    prompt = f"""
Summarize the following email selection.

Return:
- Key themes
- Highest-priority items
- Deadlines or asks
- Suggested next step

Emails:

{_format_email_bundle(emails)}
"""
    return llm.invoke(prompt).content


def _draft_replies(emails):
    drafts = []
    for email_record in emails:
        prompt = f"""
Draft a professional reply to the following email.

Include:
- A concise acknowledgement
- A clear answer or next step when possible
- A polite close

Email:

{_format_email(email_record)}
"""
        response = llm.invoke(prompt).content
        drafts.append(
            f"Email ID {email_record['id']} | Subject: {email_record['subject']}\n{response}"
        )
    return drafts


def _prep_context(emails):
    prompt = f"""
Create a prep brief for the following email selection.

Return:
- Situation overview
- Stakeholders involved
- Open questions
- Risks or sensitivities
- Information I should gather before responding
- A suggested plan of attack

Emails:

{_format_email_bundle(emails)}
"""
    return llm.invoke(prompt).content


def _delete_target_emails(emails):
    deleted_ids = [email_record["id"] for email_record in emails]
    delete_emails(deleted_ids)
    return deleted_ids


def _unsubscribe_target_emails(emails):
    results = []
    for email_record in emails:
        try:
            outcome = unsubscribe_email_record(email_record)
            results.append(
                f"Email {email_record['id']} | {email_record['subject']} -> {outcome}"
            )
        except Exception as exc:
            results.append(
                f"Email {email_record['id']} | {email_record['subject']} -> unsubscribe failed: {exc}"
            )
    return "\n".join(results)


def handle_requested_action(state):
    requested_action = state.get("requested_action")
    if not requested_action:
        return {
            "action_result": state.get("fetch_error") or "No action requested. Triage overview generated.",
            "prep_context": "",
            "reply_drafts": [],
        }

    emails = _resolve_target_emails(state)
    if not emails:
        return {
            "action_result": "No matching emails were found for the requested action.",
            "prep_context": "",
            "reply_drafts": [],
        }

    action = requested_action["action"]
    try:
        if action == "read":
            return {
                "action_result": _format_email_bundle(emails),
                "prep_context": "",
                "reply_drafts": [],
            }

        if action == "summarize":
            return {
                "action_result": _summarize(emails),
                "prep_context": "",
                "reply_drafts": [],
            }

        if action == "reply":
            drafts = _draft_replies(emails)
            return {
                "action_result": f"Generated {len(drafts)} draft reply(s).",
                "reply_drafts": drafts,
                "prep_context": "",
            }

        if action == "prep":
            prep_context = _prep_context(emails)
            return {
                "action_result": "Prep context generated.",
                "prep_context": prep_context,
                "reply_drafts": [],
            }

        if action == "delete":
            deleted_ids = _delete_target_emails(emails)
            return {
                "action_result": f"Deleted {len(deleted_ids)} email(s): {deleted_ids}",
                "deleted_email_ids": deleted_ids,
                "prep_context": "",
                "reply_drafts": [],
            }

        if action == "unsubscribe":
            return {
                "action_result": _unsubscribe_target_emails(emails),
                "prep_context": "",
                "reply_drafts": [],
            }
    except Exception as exc:
        return {
            "action_result": f"Action `{action}` failed: {exc}",
            "prep_context": "",
            "reply_drafts": [],
        }

    return {
        "action_result": f"Unsupported action: {action}",
        "prep_context": "",
        "reply_drafts": [],
    }
