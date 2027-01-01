from dataclasses import dataclass
from datetime import datetime, timezone


def parse_timestamp(value):
    if not value:
        return None
    text = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def format_duration(seconds):
    if seconds is None:
        return "-"
    seconds = int(round(seconds))
    if seconds < 0:
        return "-"
    if seconds < 60:
        return "%d s" % seconds
    minutes, sec = divmod(seconds, 60)
    if minutes < 60:
        return "%d min %d s" % (minutes, sec)
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return "%d h %d min" % (hours, minutes)
    days, hours = divmod(hours, 24)
    return "%d j %d h" % (days, hours)


def format_clock(dt):
    if dt is None:
        return "-"
    return dt.astimezone().strftime("%H:%M:%S")


@dataclass
class AgentRow:
    agent_id: str
    name: str
    model: str
    task: str
    last_message: str
    duration: str
    status: str
    updated: str


def _preview(text, limit=80):
    if not text:
        return ""
    text = " ".join(str(text).split())
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def build_rows(agents, conversations, messages_by_conversation):
    conversations_by_agent = {}
    for conv in conversations:
        agent_id = conv.get("agent_id") or ""
        created = parse_timestamp(conv.get("created_at"))
        existing = conversations_by_agent.get(agent_id)
        if existing is None or (created and created > existing[0]):
            conversations_by_agent[agent_id] = (created or datetime.min.replace(tzinfo=timezone.utc), conv)

    rows = []
    for agent in agents:
        agent_id = agent.get("id", "")
        name = agent.get("name") or agent_id
        model = agent.get("model") or "-"
        conv = conversations_by_agent.get(agent_id, (None, None))[1]
        task = conv.get("name") if conv and conv.get("name") else "(conversation sans nom)"
        updated = parse_timestamp(conv.get("updated_at")) if conv else None
        duration = None
        status = "inactif"
        last_message = ""
        if conv:
            messages = messages_by_conversation.get(conv.get("id"), [])
            entries = [m for m in messages if isinstance(m, dict)]
            last = entries[-1] if entries else None
            if last is not None:
                content = last.get("content")
                if isinstance(content, list):
                    parts = [p.get("text", "") for p in content if isinstance(p, dict)]
                    content = " ".join(parts)
                last_message = _preview(content)
                started = parse_timestamp(last.get("created_at"))
                completed = parse_timestamp(last.get("completed_at"))
                if completed and started:
                    duration = (completed - started).total_seconds()
                    status = "terminé"
                elif started:
                    duration = (datetime.now(timezone.utc) - started).total_seconds()
                    status = "en cours"
        rows.append(
            AgentRow(
                agent_id=agent_id,
                name=name,
                model=model,
                task=task if conv else "aucune conversation",
                last_message=last_message,
                duration=format_duration(duration),
                status=status if conv else "inactif",
                updated=format_clock(updated) if conv else "-",
            )
        )
    rows.sort(key=lambda r: r.updated, reverse=True)
    return rows
