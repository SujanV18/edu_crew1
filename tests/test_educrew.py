import json
import os

import httpx
import pytest
from fastapi.testclient import TestClient

from a2a_specialist import client as a2a_client
from a2a_specialist import server
from rag.rag import RAGStore, extract_pages
from workflow import graph as wf

PDF = os.path.join(os.path.dirname(__file__), "..", "sample_documents", "computer_networks_basics.pdf")
ROOT = os.path.dirname(os.path.dirname(__file__))


def test_pdf_extraction_keeps_pages():
    pages = extract_pages(PDF)
    assert len(pages) >= 2 and pages[0]["page"] == 1
    assert "TCP" in " ".join(p["text"] for p in pages)


def test_rag_retrieval_returns_cited_passages():
    store = RAGStore()
    store.add_pdf(PDF)
    hits = store.retrieve("What does DNS do?", k=3)
    assert hits and hits[0]["source"] == "computer_networks_basics.pdf" and hits[0]["page"] >= 1
    assert any("DNS" in h["text"] for h in hits)


@pytest.mark.skipif(not os.getenv("GROQ_API_KEY"), reason="needs GROQ_API_KEY")
def test_agent_execution_real_groq():
    from agents import crew_agents
    from rag.rag import format_passages
    store = RAGStore()
    store.add_pdf(PDF)
    text = format_passages(store.retrieve("key concepts", k=4))
    notes = crew_agents.content_analyst(text)
    qs = crew_agents.quiz_creator(text, notes)
    assert len(qs) == 5 and all(len(q["options"]) == 4 for q in qs)


def _a2a_test_client(monkeypatch):
    monkeypatch.setattr(server, "verify_concepts", lambda text: "Q1: CORRECT")
    monkeypatch.setitem(server.AGENT_CARD, "url", "http://testserver/")
    return TestClient(server.app)


def test_a2a_agent_card_and_message(monkeypatch):
    c = _a2a_test_client(monkeypatch)
    card = c.get("/.well-known/agent-card.json").json()
    assert card["name"] and card["skills"] and card["protocolVersion"]
    card, reply = a2a_client.send_message("http://testserver", "Q1: What is TCP?", client=c)
    assert reply == "Q1: CORRECT"
    bad = c.post("/", json={"jsonrpc": "2.0", "id": 1, "method": "nope"}).json()
    assert bad["error"]["code"] == -32601


QUESTIONS = [{"question": "Which layer does TCP work at?", "options": {"A": "Transport", "B": "Network", "C": "Link", "D": "App"},
              "answer": "B", "explanation": "x", "citation": "P1"},
             {"question": "What does DNS do?", "options": {"A": "Names to IPs", "B": "x", "C": "y", "D": "z"},
              "answer": "A", "explanation": "x", "citation": "P1"},
             {"question": "Who invented Wi-Fi?", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
              "answer": "C", "explanation": "x", "citation": "P1"}]
REVIEWS = [{"index": 0, "verdict": "CONTRADICTED", "document_answer": "A", "evidence": "TCP is a transport layer protocol", "citation": "P1"},
           {"index": 1, "verdict": "SUPPORTED", "document_answer": "A", "evidence": "DNS translates names", "citation": "P1"},
           {"index": 2, "verdict": "NO_EVIDENCE", "document_answer": "NONE", "evidence": "", "citation": ""}]
PASSAGES = [{"text": "TCP is a transport layer protocol. DNS translates names.", "source": "n.pdf", "page": 2}]


def test_conflict_detection_and_routing():
    out = wf.conflict_detection({"questions": QUESTIONS, "reviews": REVIEWS, "passages": PASSAGES,
                                 "specialist": {"response": "Q2: INCORRECT - wrong"}})
    types = [c["type"] for c in out["conflicts"]]
    assert "Answer contradicts document" in types and "A2A specialist disagrees with reviewer" in types
    assert out["conflicts"][0]["passage"].startswith("(n.pdf, page 2)")
    assert len(out["missing_evidence"]) == 1
    assert wf.route_after_conflicts(out) == "escalate"
    assert wf.route_after_conflicts({"conflicts": [], "missing_evidence": []}) == "ready"


@pytest.mark.parametrize("decision", ["APPROVED", "REJECTED"])
def test_full_graph_human_approval_and_n8n_webhook(monkeypatch, tmp_path, decision):
    """Runs the real LangGraph graph with stubbed LLM agents, a real in-process A2A server and a fake n8n webhook."""
    from agents import crew_agents
    monkeypatch.setattr(crew_agents, "content_analyst", lambda t: "- notes (P1)")
    monkeypatch.setattr(crew_agents, "quiz_creator", lambda t, n: QUESTIONS)
    monkeypatch.setattr(crew_agents, "accuracy_reviewer", lambda t, q, s: REVIEWS)
    c = _a2a_test_client(monkeypatch)
    real_send = a2a_client.send_message
    monkeypatch.setattr(wf.a2a, "send_message", lambda url, text: real_send("http://testserver", text, client=c))
    monkeypatch.setattr(wf, "APPROVAL_LOG", str(tmp_path / "approvals.jsonl"))
    sent = {}

    def fake_post(url, json, timeout):
        sent.update(json)
        emailed = json["approval"]["decision"] == "APPROVED"
        return httpx.Response(200, json={"email_status": "ACCEPTED_BY_SMTP_SERVER" if emailed else "NOT_SENT"})

    monkeypatch.setattr(wf.httpx, "post", fake_post)
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.local/webhook/educrew")

    g, cfg = wf.build_graph(), {"configurable": {"thread_id": decision}}
    g.invoke({"pdf_path": PDF, "filename": "computer_networks_basics.pdf", "log": []}, cfg)
    state = g.get_state(cfg)
    assert state.next == ("human_approval",)  # paused for the human
    assert state.values["escalated"] is True and state.values["specialist"]["ok"]
    assert not sent  # nothing reaches n8n before approval

    g.update_state(cfg, {"approval_decision": decision})
    final = g.invoke(None, cfg)
    assert final["approval"]["decision"] == decision and final["approval"]["timestamp"]
    assert json.loads((tmp_path / "approvals.jsonl").read_text().strip())["decision"] == decision
    assert sent["approval"]["decision"] == decision
    expected = "ACCEPTED_BY_SMTP_SERVER" if decision == "APPROVED" else "NOT_SENT"
    assert final["n8n"]["response"]["email_status"] == expected


def test_n8n_workflow_json_is_valid():
    wfj = json.load(open(os.path.join(ROOT, "n8n", "educrew_workflow.json"), encoding="utf-8"))
    names = {n["name"] for n in wfj["nodes"]}
    assert {"Application Trigger", "Record Result", "Check Approval", "Email Action", "Execution Status"} <= names
    for src, conn in wfj["connections"].items():
        assert src in names
        for branch in conn["main"]:
            assert all(t["node"] in names for t in branch)


def test_demo_mode_runs_without_groq(monkeypatch, tmp_path):
    """Demo mode on the DBMS sample: no LLM, real RAG + A2A HTTP (in-process) + conflict detection."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("N8N_WEBHOOK_URL", raising=False)
    monkeypatch.setitem(server.AGENT_CARD, "url", "http://testserver/")
    c = TestClient(server.app)
    real_send = a2a_client.send_message
    monkeypatch.setattr(wf.a2a, "send_message", lambda url, text: real_send("http://testserver", text, client=c))
    monkeypatch.setattr(wf, "APPROVAL_LOG", str(tmp_path / "approvals.jsonl"))
    dbms = os.path.join(ROOT, "sample_documents", "dbms_basics.pdf")
    g, cfg = wf.build_graph(), {"configurable": {"thread_id": "demo"}}
    s = g.invoke({"pdf_path": dbms, "filename": "dbms_basics.pdf", "demo": True, "log": []}, cfg)
    assert len(s["questions"]) == 5 and "DEMO MODE" in s["specialist"]["response"]
    assert [v["verdict"] for v in s["reviews"]] == ["SUPPORTED"] * 4 + ["CONTRADICTED"]
    assert s["escalated"] and s["conflicts"][0]["index"] == 4
    g.update_state(cfg, {"approval_decision": "APPROVED"})
    final = g.invoke(None, cfg)
    assert final["n8n"]["mode"] == "DEMO" and final["n8n"]["email_status"] == "SIMULATED_NOT_SENT"
    assert [st["node"] for st in final["n8n"]["steps"]] == ["Application Trigger", "Record Result", "Check Approval", "Email Action", "Execution Status"]
