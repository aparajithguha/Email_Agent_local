import re
import json

from graph import graph
from nodes.triage import GROUP_METADATA
from services.email_service import create_folder, move_emails_to_folder
from services.ollama_service import llm


def print_separator(title):
    print(f"\n{title}")
    print("=" * 60)


def print_groups(groups):
    print_separator("HIGHLIGHTED GROUPS")

    if not groups:
        print("No grouped emails found.")
        return

    for group in groups:
        print(
            f"{group['id']} | {group['title']} | "
            f"priority={group['priority']} | emails={group['email_count']}"
        )
        print(f"  Reason: {group['reason']}")
        print(f"  Email IDs: {group['email_ids']}")
        print(f"  Top subjects: {group['subjects']}")
        print()


def print_emails(inbox):
    print_separator("RECENT EMAILS")

    if not inbox:
        print("No emails available.")
        return

    for email_record in inbox:
        unread_marker = "UNREAD" if email_record["unread"] else "READ"
        print(
            f"{email_record['id']} | {unread_marker} | "
            f"{email_record['sender']} | {email_record['subject']}"
        )
        print(f"  Category: {email_record['category']} | Score: {email_record['importance_score']}")
        print(f"  Unsubscribe: {email_record['supports_unsubscribe']}")
        print(f"  Snippet: {email_record['snippet']}")
        print()


def print_selected_emails(emails, title):
    print_separator(title)

    if not emails:
        print("No matching emails found.")
        return

    for email_record in emails:
        unread_marker = "UNREAD" if email_record["unread"] else "READ"
        print(
            f"{email_record['id']} | {unread_marker} | "
            f"{email_record['sender']} | {email_record['subject']}"
        )
        print(f"  Category: {email_record['category']} | Score: {email_record['importance_score']}")
        print(f"  Unsubscribe: {email_record['supports_unsubscribe']}")
        print(f"  Snippet: {email_record['snippet']}")
        print()


def print_action_outputs(result):
    print_separator("ACTION RESULT")
    print(result["action_result"])

    if result.get("prep_context"):
        print_separator("PREP CONTEXT")
        print(result["prep_context"])

    if result.get("reply_drafts"):
        print_separator("REPLY DRAFTS")
        for draft in result["reply_drafts"]:
            print(draft)
            print("-" * 60)


def print_help():
    print_separator("EXAMPLES")
    print("You can type naturally, for example:")
    print("- refresh the inbox")
    print("- show me the low priority emails")
    print("- group the emails by meetings")
    print("- summarize the urgent emails")
    print("- create a folder called Mynthra and move matching emails into it")
    print("- read email 12345")
    print("- reply to email 12345")
    print("- unsubscribe from the newsletter emails")
    print("- unsubscribe email 12345")
    print("- delete the follow up emails")
    print("- delete the low priority group")
    print("- prepare context for the finance emails")
    print("- list the inbox again")
    print("- quit")


def run_graph(requested_action=None):
    payload = {}
    if requested_action:
        payload["requested_action"] = requested_action
    return graph.invoke(payload)


def _normalize_text(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def _extract_email_id(text):
    match = re.search(r"\bemail\s+(\d+)\b", text)
    if match:
        return int(match.group(1))

    match = re.search(r"\b(\d{3,})\b", text)
    if match:
        return int(match.group(1))

    return None


def _group_aliases():
    aliases = {}
    for group_id, metadata in GROUP_METADATA.items():
        aliases[group_id] = group_id
        aliases[group_id.replace("_", " ")] = group_id
        aliases[metadata["title"].lower()] = group_id
        aliases[f"{metadata['title'].lower()} emails"] = group_id

    aliases["urgent"] = "urgent_action"
    aliases["urgent emails"] = "urgent_action"
    aliases["important"] = "urgent_action"
    aliases["important emails"] = "urgent_action"
    aliases["low priority"] = "low_priority"
    aliases["low priority emails"] = "low_priority"
    aliases["low-priority"] = "low_priority"
    aliases["follow ups"] = "follow_ups"
    aliases["follow up"] = "follow_ups"
    aliases["follow-up"] = "follow_ups"
    aliases["finance"] = "finance_ops"
    aliases["finance emails"] = "finance_ops"
    aliases["ops"] = "finance_ops"
    aliases["meeting"] = "meetings"
    aliases["meeting emails"] = "meetings"
    return aliases


GROUP_ALIASES = _group_aliases()


def _extract_group_id(text):
    for alias, group_id in sorted(GROUP_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if alias in text:
            return group_id
    return None


def _select_group_emails(result, group_id):
    group = next((group for group in result["highlighted_groups"] if group["id"] == group_id), None)
    if not group:
        return []

    inbox_map = {email_record["id"]: email_record for email_record in result["inbox"]}
    return [inbox_map[email_id] for email_id in group["email_ids"] if email_id in inbox_map]


def _extract_folder_name(command):
    patterns = [
        r"(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?folder\s+(?:as|called|named)\s+([a-zA-Z0-9 _-]+?)(?:\s+and\b|$)",
        r"folder\s+(?:as|called|named)\s+([a-zA-Z0-9 _-]+?)(?:\s+and\b|$)",
        r"(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?(?:category|group)\s+(?:as|called|named)\s+([a-zA-Z0-9 _-]+?)(?:\s+and\b|$)",
        r"(?:category|group)\s+(?:as|called|named)\s+([a-zA-Z0-9 _-]+?)(?:\s+and\b|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, command, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def _build_email_selection_context(result):
    return [
        {
            "id": email_record["id"],
            "sender": email_record["sender"],
            "subject": email_record["subject"],
            "snippet": email_record["snippet"],
            "category": email_record["category"],
            "supports_unsubscribe": email_record["supports_unsubscribe"],
        }
        for email_record in result.get("inbox", [])
    ]


def _extract_json_from_response(response_text):
    """
    Extract JSON from LLM response, handling markdown code blocks and other formatting.
    """
    if not response_text or not response_text.strip():
        raise ValueError("Empty response from LLM")
    
    text = response_text.strip()
    
    # Try to extract JSON from markdown code blocks
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1).strip()
    
    # Try to find JSON object in the text (look for opening brace)
    json_start = text.find('{')
    if json_start != -1:
        # Try to find matching closing brace
        brace_count = 0
        json_end = -1
        for i in range(json_start, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    json_end = i + 1
                    break
        
        if json_end != -1:
            text = text[json_start:json_end]
    
    return json.loads(text)


def _create_folder_plan(command, result):
    inbox_context = _build_email_selection_context(result)
    prompt = f"""
You are planning a Yahoo Mail folder operation from a user request.

Return JSON only with this shape:
{{
  "folder_name": "Mynthra",
  "reason": "short reason",
  "email_ids": [123, 456]
}}

Rules:
- The folder_name should be user-friendly.
- Use only email ids from the provided inbox context.
- If the request names a folder like "Mynthra", infer which emails belong based on subject, sender, snippet, and relevance to the request.
- If no emails clearly match, return an empty email_ids list.

Inbox context:
{json.dumps(inbox_context, ensure_ascii=True)}

User request:
{command}
"""
    response = llm.invoke(prompt)
    
    try:
        parsed = _extract_json_from_response(response.content)
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[ERROR] Failed to parse LLM response as JSON: {e}")
        print(f"[DEBUG] Response content: {response.content[:200]}")
        # Fallback to extracting folder name from command
        parsed = {
            "folder_name": _extract_folder_name(command) or "New Folder",
            "reason": "Fallback: could not parse LLM response",
            "email_ids": [],
        }

    folder_name = str(parsed.get("folder_name") or "")
    reason = str(parsed.get("reason") or "Folder created from your request.")
    raw_email_ids = parsed.get("email_ids", [])

    if not folder_name:
        folder_name = _extract_folder_name(command) or "New Folder"

    inbox_map = {email_record["id"]: email_record for email_record in result.get("inbox", [])}
    email_ids = []
    for email_id in raw_email_ids:
        try:
            normalized_id = int(email_id)
        except (TypeError, ValueError):
            continue
        if normalized_id in inbox_map:
            email_ids.append(normalized_id)

    return {
        "folder_name": folder_name,
        "reason": reason,
        "email_ids": email_ids,
        "email_count": len(email_ids),
    }


def _build_parser_context(result):
    groups = [
        {
            "id": group["id"],
            "title": group["title"],
            "priority": group["priority"],
            "email_count": group["email_count"],
        }
        for group in result.get("highlighted_groups", [])
    ]
    emails = [
        {
            "id": email_record["id"],
            "sender": email_record["sender"],
            "subject": email_record["subject"],
            "category": email_record["category"],
            "supports_unsubscribe": email_record["supports_unsubscribe"],
        }
        for email_record in result.get("inbox", [])[:10]
    ]
    return {"groups": groups, "emails": emails}


def _fallback_parse_command(command):
    text = _normalize_text(command)
    if not text:
        return None

    if text in {"quit", "exit"}:
        return {"type": "quit"}

    if "help" in text:
        return {"type": "help"}

    if any(phrase in text for phrase in {"refresh", "reload", "sync inbox", "update inbox"}):
        return {"type": "refresh"}

    if any(phrase in text for phrase in {"list", "show inbox", "show all emails", "show the inbox"}):
        return {"type": "list"}

    folder_name = _extract_folder_name(command)
    if folder_name:
        return {
            "type": "create_folder",
            "folder_name": folder_name,
        }

    email_id = _extract_email_id(text)
    group_id = _extract_group_id(text)

    action_aliases = {
        "read": {"read", "open", "show"},
        "summarize": {"summarize", "summary", "summarise"},
        "reply": {"reply", "draft reply", "respond"},
        "delete": {"delete", "remove", "trash"},
        "prep": {"prep", "prepare", "prepare context", "context", "brief"},
        "unsubscribe": {"unsubscribe", "stop these emails", "stop these messages", "opt out"},
    }

    action = None
    for action_name, aliases in action_aliases.items():
        if any(alias in text for alias in aliases):
            action = action_name
            break

    if any(phrase in text for phrase in {"group", "bucket", "category", "categorize"}) and group_id:
        return {
            "type": "show_group",
            "group_id": group_id,
        }

    if email_id is not None:
        if action is None:
            action = "read"
        return {
            "type": "action",
            "requested_action": {
                "action": action,
                "scope": "email",
                "target_ids": [email_id],
            },
        }

    if group_id is not None:
        if action is None:
            return {
                "type": "show_group",
                "group_id": group_id,
            }
        return {
            "type": "action",
            "requested_action": {
                "action": action,
                "scope": "group",
                "target_ids": [group_id],
            },
        }

    return {
        "type": "invalid",
        "message": (
            "I couldn't map that request yet. Try something like "
            "`show me the low priority emails` or `summarize the urgent emails`."
        ),
    }


def _normalize_llm_parse(parsed):
    request_type = parsed.get("type")

    if request_type in {"quit", "help", "list", "refresh"}:
        return {"type": request_type}

    if request_type == "create_folder":
        folder_name = parsed.get("folder_name")
        if folder_name:
            return {
                "type": "create_folder",
                "folder_name": str(folder_name),
            }

    if request_type == "show_group":
        group_id = parsed.get("group_id")
        if group_id:
            return {"type": "show_group", "group_id": group_id}

    if request_type == "action":
        action = parsed.get("action")
        scope = parsed.get("scope")
        target_ids = parsed.get("target_ids", [])

        if action not in {"read", "summarize", "reply", "delete", "prep", "unsubscribe"}:
            return None

        if scope not in {"group", "email"}:
            return None

        normalized_targets = []
        for target in target_ids:
            if scope == "email":
                try:
                    normalized_targets.append(int(target))
                except (TypeError, ValueError):
                    return None
            else:
                normalized_targets.append(str(target))

        if not normalized_targets:
            return None

        return {
            "type": "action",
            "requested_action": {
                "action": action,
                "scope": scope,
                "target_ids": normalized_targets,
            },
        }

    if request_type == "invalid":
        return {
            "type": "invalid",
            "message": parsed.get("message")
            or "I couldn't map that request yet.",
        }

    return None


def _parse_with_llm(command, result):
    parser_context = _build_parser_context(result)
    prompt = f"""
You are an intent parser for a terminal email agent.

Convert the user request into a JSON object only.
Do not include markdown fences or any extra commentary.

Available output shapes:
{{"type":"quit"}}
{{"type":"help"}}
{{"type":"list"}}
{{"type":"refresh"}}
{{"type":"create_folder","folder_name":"Mynthra"}}
{{"type":"show_group","group_id":"low_priority"}}
{{"type":"action","action":"summarize","scope":"group","target_ids":["urgent_action"]}}
{{"type":"action","action":"read","scope":"email","target_ids":[12345]}}
{{"type":"action","action":"unsubscribe","scope":"group","target_ids":["low_priority"]}}
{{"type":"invalid","message":"short explanation"}}

Rules:
- Valid actions: read, summarize, reply, delete, prep, unsubscribe
- Valid scopes: group, email
- Use "show_group" when the user mainly wants to view a bucket/group rather than perform an action.
- If the user asks to create a folder and move matching emails into it, use "create_folder".
- If the user says category or group in Yahoo Mail, interpret that as a folder request.
- If the user says "group the emails by low priority", interpret that as showing the low_priority group.
- If the user asks to stop newsletters or unsubscribe, use action unsubscribe.
- If the user refers to a known group, use one of the provided group ids exactly.
- If the user refers to a visible email id, use it as an integer.
- If the user asks to exit, return quit.
- If the request is unclear, return invalid.

Current agent context:
{json.dumps(parser_context, ensure_ascii=True)}

User request:
{command}
"""

    response = llm.invoke(prompt)
    try:
        parsed = _extract_json_from_response(response.content)
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[ERROR] Failed to parse command response as JSON: {e}")
        print(f"[DEBUG] Response content: {response.content[:200]}")
        return {"type": "invalid", "message": "Could not parse command"}
    
    return _normalize_llm_parse(parsed)


def parse_command(command, result):
    text = _normalize_text(command)
    if not text:
        return None

    try:
        parsed = _parse_with_llm(command, result)
        if parsed is not None:
            return parsed
    except Exception:
        pass

    return _fallback_parse_command(command)


def refresh_inbox():
    return run_graph()


def _select_emails_by_ids(result, email_ids):
    inbox_map = {email_record["id"]: email_record for email_record in result.get("inbox", [])}
    return [inbox_map[email_id] for email_id in email_ids if email_id in inbox_map]


def _create_folder_and_move_emails(command, result):
    folder_plan = _create_folder_plan(command, result)
    folder_name = folder_plan["folder_name"]
    email_ids = folder_plan["email_ids"]

    create_folder(folder_name)
    moved_ids = move_emails_to_folder(email_ids, folder_name)

    return {
        "folder_name": folder_name,
        "reason": folder_plan["reason"],
        "moved_ids": moved_ids,
        "email_count": len(moved_ids),
    }


def main():
    print_separator("EMAIL AGENT")
    print("Loading triage...")

    result = refresh_inbox()
    print_separator("TRIAGE OVERVIEW")
    print(result["triage_overview"])
    print_groups(result["highlighted_groups"])
    print_emails(result["inbox"])
    print_help()

    while True:
        try:
            command = input("\nemail-agent> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting email agent.")
            break

        parsed = parse_command(command, result)
        if parsed is None:
            continue

        if parsed["type"] == "quit":
            print("Exiting email agent.")
            break

        if parsed["type"] == "help":
            print_help()
            continue

        if parsed["type"] == "list":
            print_separator("TRIAGE OVERVIEW")
            print(result["triage_overview"])
            print_groups(result["highlighted_groups"])
            print_emails(result["inbox"])
            continue

        if parsed["type"] == "create_folder":
            moved = _create_folder_and_move_emails(command, result)
            moved_emails = _select_emails_by_ids(result, moved["moved_ids"])
            print_separator("FOLDER CREATED")
            print(f"{moved['folder_name']} -> moved {moved['email_count']} email(s)")
            print(moved["reason"])
            print_selected_emails(moved_emails, f"MOVED TO FOLDER: {moved['folder_name']}")
            print("\nRefreshing inbox after folder move...")
            result = refresh_inbox()
            print_separator("TRIAGE OVERVIEW")
            print(result["triage_overview"])
            print_groups(result["highlighted_groups"])
            print_emails(result["inbox"])
            continue

        if parsed["type"] == "show_group":
            emails = _select_group_emails(result, parsed["group_id"])
            group = next(
                (group for group in result["highlighted_groups"] if group["id"] == parsed["group_id"]),
                None,
            )
            title = f"GROUP: {group['title']}" if group else f"GROUP: {parsed['group_id']}"
            print_selected_emails(emails, title)
            continue

        if parsed["type"] == "refresh":
            result = refresh_inbox()
            print_separator("TRIAGE OVERVIEW")
            print(result["triage_overview"])
            print_groups(result["highlighted_groups"])
            print_emails(result["inbox"])
            continue

        if parsed["type"] == "invalid":
            print(parsed["message"])
            print("Type `help` to see the available commands.")
            continue

        result = run_graph(parsed["requested_action"])
        print_action_outputs(result)

        if parsed["requested_action"]["action"] in {"delete", "unsubscribe"}:
            print("\nRefreshing inbox after action...")
            result = refresh_inbox()
            print_separator("TRIAGE OVERVIEW")
            print(result["triage_overview"])
            print_groups(result["highlighted_groups"])
            print_emails(result["inbox"])


if __name__ == "__main__":
    main()
