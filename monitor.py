from mistral_client import MistralAPIError, MistralClient
from models import build_rows


def collect_rows(client, max_messages_per_conv=5):
    try:
        agents = client.list_agents()
    except MistralAPIError as exc:
        raise MistralAPIError("appel /agents a échoué: %s" % exc) from exc
    if not agents:
        raise MistralAPIError(
            "aucun agent côté API publique (GET /v1/agents vide). "
            "Les agents créés dans Mistral Studio n'y sont pas visibles : crée un agent via console.mistral.ai ou POST /v1/agents."
        )
    conversations = client.list_conversations()
    recent_by_agent = {}
    for conv in conversations:
        agent_id = conv.get("agent_id") or ""
        recent_by_agent.setdefault(agent_id, []).append(conv)
    messages_by_conversation = {}
    for agent_id, convs in recent_by_agent.items():
        for conv in convs[:max_messages_per_conv]:
            try:
                messages_by_conversation[conv.get("id")] = client.get_conversation_messages(conv.get("id"))
            except Exception:
                messages_by_conversation[conv.get("id")] = []
    return build_rows(agents, conversations, messages_by_conversation)


def render_text(rows):
    if not rows:
        return "Aucun agent trouvé."
    header = ("AGENT", "MODELE", "TÂCHE", "DERNIER MESSAGE", "DURÉE", "STATUT", "MAJ")
    widths = [24, 22, 28, 40, 12, 10, 10]
    lines = [" | ".join(h.ljust(w) for h, w in zip(header, widths)), "-+-".join("-" * w for w in widths)]
    for row in rows:
        cells = (row.name, row.model, row.task, row.last_message, row.duration, row.status, row.updated)
        lines.append(" | ".join(str(c)[:w].ljust(w) for c, w in zip(cells, widths)))
    return "\n".join(lines)
