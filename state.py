from typing import Literal, NotRequired, TypedDict


ActionName = Literal[
    "triage",
    "read",
    "summarize",
    "reply",
    "delete",
    "prep",
    "unsubscribe",
]

ActionScope = Literal["group", "email"]


class EmailRecord(TypedDict):
    id: int
    subject: str
    sender: str
    date: str
    body: str
    snippet: str
    unread: bool
    importance_score: int
    labels: list[str]
    category: str
    unsubscribe_links: list[str]
    unsubscribe_mailto: list[str]
    supports_unsubscribe: bool


class EmailGroup(TypedDict):
    id: str
    title: str
    reason: str
    email_ids: list[int]
    priority: str
    email_count: int
    senders: list[str]
    subjects: list[str]


class EmailActionRequest(TypedDict):
    action: ActionName
    scope: ActionScope
    target_ids: list[int | str]


class EmailAgentState(TypedDict):
    inbox: list[EmailRecord]
    highlighted_groups: list[EmailGroup]
    triage_overview: str
    available_actions: list[str]
    fetch_error: str
    requested_action: NotRequired[EmailActionRequest]
    selected_emails: list[EmailRecord]
    action_result: str
    deleted_email_ids: list[int]
    prep_context: str
    reply_drafts: list[str]
