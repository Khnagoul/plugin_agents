import json
import os
import urllib.error
import urllib.request

BASE_URL = "https://api.mistral.ai/v1"


class MistralAPIError(Exception):
    pass


def http_get_json(url, api_key, opener=None, timeout=15):
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "Bearer " + api_key,
            "Accept": "application/json",
        },
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise MistralAPIError("HTTP %s: %s" % (exc.code, body)) from exc
    except urllib.error.URLError as exc:
        raise MistralAPIError("connexion impossible: %s" % exc.reason) from exc


class MistralClient:
    def __init__(self, api_key=None, base_url=BASE_URL, opener=None):
        self.api_key = api_key if api_key is not None else os.environ.get("MISTRAL_API_KEY", "")
        self.base_url = base_url.rstrip("/")
        self._opener = opener

    def _get(self, path, params=None):
        url = self.base_url + path
        if params:
            from urllib.parse import urlencode

            url += "?" + urlencode(params)
        if not self.api_key:
            raise MistralAPIError("MISTRAL_API_KEY manquante")
        return http_get_json(url, self.api_key, self._opener)

    def check_key(self):
        return self._get("/models", {"page_size": 1})

    def list_agents(self):
        try:
            return self._list_agents_paginated()
        except MistralAPIError as exc:
            if "404" in str(exc):
                return self._list_agents_legacy()
            raise

    def _list_agents_paginated(self):
        agents = []
        cursor = None
        for _ in range(50):
            params = {"page_size": 100}
            if cursor:
                params["cursor"] = cursor
            payload = self._get("/agents/pages", params)
            agents.extend(payload.get("data", []))
            cursor = payload.get("next_cursor") or payload.get("cursor")
            if not cursor or not payload.get("data"):
                break
        return agents

    def _list_agents_legacy(self):
        agents = []
        page = 0
        for _ in range(50):
            payload = self._get("/agents", {"page": page, "page_size": 100})
            data = payload.get("data", [])
            agents.extend(data)
            if len(data) < 100:
                break
            page += 1
        return agents

    def list_conversations(self, page_size=50):
        conversations = []
        page = 0
        for _ in range(50):
            payload = self._get(
                "/conversations",
                {"page": page, "page_size": page_size, "order": "desc"},
            )
            data = payload.get("data", [])
            conversations.extend(data)
            if len(data) < page_size:
                break
            page += 1
        return conversations

    def get_conversation_messages(self, conversation_id):
        payload = self._get("/conversations/%s/messages" % conversation_id)
        return payload.get("data", [])
