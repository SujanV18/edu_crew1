"""A2A Technical Concept Specialist: a separate FastAPI process speaking A2A (JSON-RPC 2.0 over HTTP).

Run:  uvicorn a2a_specialist.server:app --port 8001
Agent Card: GET /.well-known/agent-card.json      Messages: POST /  (method "message/send")
"""
import os
import uuid

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request

from agents.demo_data import DEMO_SPECIALIST

load_dotenv()
BASE_URL = os.getenv("A2A_SPECIALIST_URL", "http://localhost:8001")
app = FastAPI(title="Crazy Study Guide A2A Technical Specialist")

AGENT_CARD = {
    "protocolVersion": "0.3.0",
    "name": "Technical Concept Specialist",
    "description": "Verifies technical concepts and answers in quiz questions.",
    "url": f"{BASE_URL}/",
    "preferredTransport": "JSONRPC",
    "version": "1.0.0",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "defaultInputModes": ["text/plain"],
    "defaultOutputModes": ["text/plain"],
    "skills": [{
        "id": "verify-technical-concepts",
        "name": "Verify technical concepts",
        "description": "Checks whether the marked answer of each MCQ is technically correct.",
        "tags": ["verification", "education"],
        "examples": ["Q1: What does CPU stand for? Answer: Central Processing Unit"],
    }],
}


@app.get("/.well-known/agent-card.json")
@app.get("/.well-known/agent.json")
def agent_card():
    return AGENT_CARD


def verify_concepts(text):
    """Ask the Groq LLM to verify the technical correctness of the questions."""
    key = os.getenv("GROQ_API_KEY")
    if text.startswith("DEMO_MODE") or not key:
        return DEMO_SPECIALIST
    r = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": "You are a technical concept specialist. For each question, "
                 "state 'Q<n>: CORRECT' or 'Q<n>: INCORRECT - <reason>' in one line. Be brief."},
                {"role": "user", "content": text},
            ],
        },
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


@app.post("/")
async def jsonrpc(request: Request):
    body = await request.json()
    rpc_id = body.get("id")
    if body.get("jsonrpc") != "2.0" or body.get("method") != "message/send":
        return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": "Method not found"}}
    msg = body.get("params", {}).get("message", {})
    text = "\n".join(p.get("text", "") for p in msg.get("parts", []) if p.get("kind") == "text")
    if not text:
        return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32602, "message": "Invalid params: no text part"}}
    try:
        answer = verify_concepts(text)
    except Exception as e:  # report failures through the protocol instead of crashing
        return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32603, "message": f"Internal error: {e}"}}
    return {
        "jsonrpc": "2.0",
        "id": rpc_id,
        "result": {
            "kind": "message",
            "messageId": str(uuid.uuid4()),
            "role": "agent",
            "contextId": msg.get("contextId") or str(uuid.uuid4()),
            "parts": [{"kind": "text", "text": answer}],
        },
    }
