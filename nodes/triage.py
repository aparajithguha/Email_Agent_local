GROUP_METADATA = {
    "urgent_action": {
        "title": "Urgent Action",
        "reason": "These emails contain urgency or explicit action language.",
        "priority": "high",
    },
    "meetings": {
        "title": "Meetings",
        "reason": "These emails appear related to scheduling, calls, or calendar coordination.",
        "priority": "high",
    },
    "follow_ups": {
        "title": "Follow Ups",
        "reason": "These emails look like reminders or follow-up threads.",
        "priority": "medium",
    },
    "finance_ops": {
        "title": "Finance / Ops",
        "reason": "These emails appear related to invoices, payments, receipts, or operations.",
        "priority": "medium",
    },
    "general": {
        "title": "General",
        "reason": "These emails do not match a stronger category but may still matter.",
        "priority": "medium",
    },
    "low_priority": {
        "title": "Low Priority",
        "reason": "These emails look like newsletters, promos, or non-urgent updates.",
        "priority": "low",
    },
}


def _build_groups(inbox):
    grouped = {}
    for email_record in inbox:
        category = email_record["category"]
        grouped.setdefault(category, []).append(email_record)

    groups = []
    for category, emails in grouped.items():
        metadata = GROUP_METADATA.get(category, GROUP_METADATA["general"])
        sorted_emails = sorted(
            emails,
            key=lambda item: item["importance_score"],
            reverse=True,
        )
        groups.append(
            {
                "id": category,
                "title": metadata["title"],
                "reason": metadata["reason"],
                "email_ids": [item["id"] for item in sorted_emails],
                "priority": metadata["priority"],
                "email_count": len(sorted_emails),
                "senders": [item["sender"] for item in sorted_emails[:3]],
                "subjects": [item["subject"] for item in sorted_emails[:3]],
            }
        )

    return sorted(
        groups,
        key=lambda item: (
            {"high": 0, "medium": 1, "low": 2}.get(item["priority"], 3),
            -item["email_count"],
        ),
    )


def _build_overview(groups, inbox):
    unread_count = sum(1 for email_record in inbox if email_record["unread"])
    lines = [
        f"Inbox snapshot: {len(inbox)} recent emails, {unread_count} unread.",
        "Top groups:",
    ]

    if not groups:
        lines.append("- No emails found.")
        return "\n".join(lines)

    for group in groups[:4]:
        preview_subjects = "; ".join(group["subjects"])
        lines.append(
            (
                f"- [{group['priority'].upper()}] {group['title']} "
                f"({group['email_count']} emails) -> {preview_subjects}"
            )
        )

    lines.extend(
        [
            "",
            "Available actions:",
            "- `read` a group or one email",
            "- `summarize` a group or one email",
            "- `reply` to one email or draft replies for a group",
            "- `delete` one email or a whole group",
            "- `prep` a context pack before you work on it",
        ]
    )
    return "\n".join(lines)


def triage_inbox(state):
    inbox = state.get("inbox", [])
    groups = _build_groups(inbox)
    overview = _build_overview(groups, inbox)
    fetch_error = state.get("fetch_error", "")

    if fetch_error:
        overview = f"{fetch_error}\n\n{overview}"

    return {
        "highlighted_groups": groups,
        "triage_overview": overview,
        "available_actions": [
            "read",
            "summarize",
            "reply",
            "delete",
            "prep",
        ],
    }
