"""Minimal A2A client: discover the Agent Card, then send a message/send JSON-RPC request."""
import uuid

import httpx


def get_agent_card(base_url, client=None):
    c = client or httpx.Client(timeout=10)
    r = c.get(base_url.rstrip("/") + "/.well-known/agent-card.json")
    r.raise_for_status()
    return r.json()


def send_message(base_url, text, client=None):
    """Returns (agent_card, reply_text). Raises on protocol errors."""
    c = client or httpx.Client(timeout=90)
    card = get_agent_card(base_url, c)
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "message/send",
        "params": {"message": {
            "kind": "message", "role": "user", "messageId": str(uuid.uuid4()),
            "parts": [{"kind": "text", "text": text}],
        }},
    }
    r = c.post(card["url"], json=payload)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"A2A error {data['error']['code']}: {data['error']['message']}")
    parts = data["result"]["parts"]
    return card, "\n".join(p["text"] for p in parts if p.get("kind") == "text")
