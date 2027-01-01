import io
import json
import sys
from datetime import datetime, timedelta, timezone

import main
from mistral_client import MistralClient
from monitor import collect_rows, render_text

NOW = datetime.now(timezone.utc)


def iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


AGENTS = {
    "data": [
        {"id": "ag_1", "name": "Veille-Web", "model": "mistral-medium-latest"},
        {"id": "ag_2", "name": "Redacteur", "model": "mistral-large-latest"},
    ],
    "next_cursor": None,
}

CONVERSATIONS = {
    "data": [
        {
            "id": "conv_1",
            "name": "Résumé actus IA",
            "agent_id": "ag_1",
            "created_at": iso(NOW - timedelta(hours=2)),
            "updated_at": iso(NOW - timedelta(minutes=3)),
        },
        {
            "id": "conv_2",
            "name": "Rapport hebdo",
            "agent_id": "ag_2",
            "created_at": iso(NOW - timedelta(minutes=40)),
            "updated_at": iso(NOW - timedelta(minutes=1)),
        },
    ]
}

MESSAGES = {
    "conv_1": {
        "data": [
            {
                "id": "msg_1",
                "role": "assistant",
                "content": [{"type": "text", "text": "Voici le résumé des actus IA du jour."}],
                "created_at": iso(NOW - timedelta(minutes=5)),
                "completed_at": iso(NOW - timedelta(minutes=3, seconds=42)),
            }
        ]
    },
    "conv_2": {
        "data": [
            {
                "id": "msg_2",
                "role": "assistant",
                "content": "Rédaction du rapport en cours…",
                "created_at": iso(NOW - timedelta(seconds=95)),
                "completed_at": None,
            }
        ]
    },
}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_opener(request, timeout=15):
    url = request.full_url
    if "/models" in url:
        return FakeResponse({"data": [{"id": "mistral-medium-latest"}]})
    if "/agents/pages" in url or "/agents?" in url or url.endswith("/agents"):
        return FakeResponse(AGENTS)
    if "/messages" in url:
        conv_id = url.split("/conversations/")[1].split("/")[0]
        return FakeResponse(MESSAGES[conv_id])
    if "/conversations" in url:
        return FakeResponse(CONVERSATIONS)
    raise AssertionError("URL inattendue: " + url)


def main_test():
    client = MistralClient(api_key="fake-key", opener=fake_opener)
    rows = collect_rows(client)
    assert len(rows) == 2, rows
    by_name = {r.name: r for r in rows}
    veille = by_name["Veille-Web"]
    redac = by_name["Redacteur"]
    assert veille.task == "Résumé actus IA"
    assert veille.status == "terminé"
    assert veille.duration == "1 min 18 s", veille.duration
    assert "résumé des actus" in veille.last_message
    assert redac.task == "Rapport hebdo"
    assert redac.status == "en cours"
    assert redac.duration in ("1 min 35 s", "1 min 34 s"), redac.duration
    text = render_text(rows)
    assert "Veille-Web" in text and "Rapport hebdo" in text and "DURÉE" in text
    print(text)
    print("---")
    print("Tous les tests headless passent.")

    original = main.MistralClient
    main.MistralClient = lambda: client
    try:
        code = main.main(["--headless", "--once"])
        assert code == 0
        print("main --headless --once: OK (exit 0)")
        code = main.main(["--check"])
        assert code == 0
        print("main --check (cle OK): OK (exit 0)")
        main.MistralClient = lambda: MistralClient(api_key="", opener=fake_opener)
        code = main.main(["--check"])
        assert code == 1
        print("main --check (cle vide): OK (exit 1)")
        empty = dict(AGENTS, data=[])
        def empty_opener(request, timeout=15):
            url = request.full_url
            if "/agents" in url:
                return FakeResponse(empty)
            return fake_opener(request, timeout)
        main.MistralClient = lambda: MistralClient(api_key="fake", opener=empty_opener)
        code = main.main(["--headless", "--once"])
        assert code == 1
        print("main --headless (0 agent API): OK (exit 1, message explicite)")
    finally:
        main.MistralClient = original


if __name__ == "__main__":
    sys.exit(main_test())
