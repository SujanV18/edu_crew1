"""LangGraph workflow with shared state, conditional routing and a human-approval interrupt."""
import copy
import json
import os
import re
from datetime import datetime
from typing import TypedDict

import httpx
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from a2a_specialist import client as a2a
from agents import crew_agents, demo_data
from n8n import demo as n8n_demo
from rag.rag import RAGStore, format_passages

APPROVAL_LOG = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "approvals.jsonl")


class State(TypedDict, total=False):
    pdf_path: str
    filename: str
    topic: str
    demo: bool
    num_pages: int
    num_chunks: int
    passages: list
    passages_text: str
    notes: str
    questions: list
    specialist: dict
    reviews: list
    conflicts: list
    missing_evidence: list
    escalated: bool
    escalation_reason: str
    approval_decision: str
    approval: dict
    n8n: dict
    log: list


def _log(state, msg):
    return state.get("log", []) + [f"{datetime.now():%H:%M:%S} {msg}"]


def build_graph(store=None):
    store = store or RAGStore()

    def process_document(s):
        pages, chunks = store.add_pdf(s["pdf_path"], s["filename"])
        return {"num_pages": len(pages), "num_chunks": len(chunks),
                "log": _log(s, f"Document processed: {len(pages)} pages, {len(chunks)} chunks")}

    def rag_retrieval(s):
        passages = store.retrieve(s.get("topic") or "main concepts, definitions and key facts", k=6)
        return {"passages": passages, "passages_text": format_passages(passages),
                "log": _log(s, f"RAG retrieved {len(passages)} passages")}

    def content_analyst(s):
        if s.get("demo"):
            return {"notes": demo_data.DEMO_NOTES, "log": _log(s, "Content Analyst: DEMO notes (no LLM)")}
        return {"notes": crew_agents.content_analyst(s["passages_text"]),
                "log": _log(s, "Content Analyst: notes generated")}

    def quiz_creator(s):
        if s.get("demo"):
            qs = copy.deepcopy(demo_data.DEMO_QUESTIONS)
            return {"questions": qs, "log": _log(s, "Quiz Creator: 5 DEMO questions (no LLM)")}
        qs = crew_agents.quiz_creator(s["passages_text"], s["notes"])[:5]
        return {"questions": qs, "log": _log(s, f"Quiz Creator: {len(qs)} questions")}

    def a2a_specialist(s):
        url = os.getenv("A2A_SPECIALIST_URL", "http://localhost:8001")
        text = "\n".join(f"Q{i+1}: {q['question']} Marked answer: {q['answer']}) {q['options'].get(q['answer'], '')}"
                         for i, q in enumerate(s["questions"]))
        if s.get("demo"):
            text = "DEMO_MODE\n" + text  # tells the specialist to reply without calling the LLM
        try:
            card, reply = a2a.send_message(url, text)
            res = {"agent": card["name"], "response": reply, "ok": True}
        except Exception as e:
            res = {"agent": "Technical Concept Specialist", "response": f"A2A call failed: {e}", "ok": False}
        return {"specialist": res, "log": _log(s, f"A2A specialist: {'ok' if res['ok'] else 'failed'}")}

    def accuracy_reviewer(s):
        if s.get("demo"):
            qs = copy.deepcopy(s["questions"])
            reviews = demo_data.demo_review(qs, s["passages"])
            return {"questions": qs, "reviews": reviews,
                    "log": _log(s, "Accuracy Reviewer: DEMO rule-based check against retrieved passages")}
        reviews = crew_agents.accuracy_reviewer(s["passages_text"], s["questions"], s["specialist"]["response"])
        return {"reviews": reviews, "log": _log(s, "Accuracy Reviewer: review complete")}

    def human_approval(s):
        decision = s.get("approval_decision", "REJECTED")
        approval = {"decision": decision, "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "escalated": s.get("escalated", False), "document": s.get("filename")}
        os.makedirs(os.path.dirname(APPROVAL_LOG), exist_ok=True)
        with open(APPROVAL_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(approval) + "\n")
        return {"approval": approval, "log": _log(s, f"Human decision: {decision}")}

    g = StateGraph(State)
    for name, fn in [("process_document", process_document), ("rag_retrieval", rag_retrieval),
                     ("content_analyst", content_analyst), ("quiz_creator", quiz_creator),
                     ("a2a_specialist", a2a_specialist), ("accuracy_reviewer", accuracy_reviewer),
                     ("conflict_detection", conflict_detection), ("escalate", escalate),
                     ("ready_for_review", ready_for_review), ("human_approval", human_approval),
                     ("n8n_automation", n8n_automation)]:
        g.add_node(name, fn)
    chain = ["process_document", "rag_retrieval", "content_analyst", "quiz_creator",
             "a2a_specialist", "accuracy_reviewer", "conflict_detection"]
    g.add_edge(START, chain[0])
    for a, b in zip(chain, chain[1:]):
        g.add_edge(a, b)
    g.add_conditional_edges("conflict_detection", route_after_conflicts,
                            {"escalate": "escalate", "ready": "ready_for_review"})
    g.add_edge("escalate", "human_approval")
    g.add_edge("ready_for_review", "human_approval")
    g.add_edge("human_approval", "n8n_automation")
    g.add_edge("n8n_automation", END)
    # Pause before human approval; the Streamlit UI resumes the graph with the decision.
    return g.compile(checkpointer=MemorySaver(), interrupt_before=["human_approval"])


def conflict_detection(s):
    """Flag answers the document contradicts, answers with no evidence, and reviewer/specialist disagreements."""
    qs, passages = s.get("questions", []), s.get("passages", [])
    incorrect = {int(n) - 1 for n in re.findall(r"Q(\d+)\s*:\s*INCORRECT", s.get("specialist", {}).get("response", ""), re.I)}
    conflicts, missing = [], []
    for r in s.get("reviews", []):
        i = int(r.get("index", -1))
        if not 0 <= i < len(qs):
            continue
        q, verdict = qs[i], str(r.get("verdict", "")).upper()
        doc_ans = str(r.get("document_answer", "NONE")).upper()
        m = re.search(r"P(\d+)", str(r.get("citation", "")))
        passage = passages[int(m.group(1)) - 1] if m and 0 < int(m.group(1)) <= len(passages) else None
        item = {"index": i, "question": q["question"], "generated_answer": f"{q['answer']}) {q['options'].get(q['answer'], '')}",
                "document_answer": doc_ans, "evidence": r.get("evidence", ""), "correction": r.get("correction", ""),
                "passage": f"({passage['source']}, page {passage['page']}): {passage['text']}" if passage else "No passage cited",
                "reviewer_decision": verdict}
        if verdict == "NO_EVIDENCE":
            missing.append(item)
        elif verdict == "CONTRADICTED" or doc_ans not in (q["answer"].upper(), "NONE"):
            conflicts.append({**item, "type": "Answer contradicts document"})
        elif i in incorrect:
            conflicts.append({**item, "type": "A2A specialist disagrees with reviewer"})
    return {"conflicts": conflicts, "missing_evidence": missing,
            "log": s.get("log", []) + [f"{datetime.now():%H:%M:%S} Conflict detection: {len(conflicts)} conflicts, {len(missing)} missing evidence"]}


def route_after_conflicts(s):
    return "escalate" if s.get("conflicts") or s.get("missing_evidence") else "ready"


def escalate(s):
    reason = f"{len(s.get('conflicts', []))} unresolved conflict(s), {len(s.get('missing_evidence', []))} question(s) without evidence"
    return {"escalated": True, "escalation_reason": reason, "log": _log(s, f"ESCALATED to human: {reason}")}


def ready_for_review(s):
    return {"escalated": False, "escalation_reason": "", "log": _log(s, "No conflicts: ready for human review")}


def n8n_automation(s):
    url = os.getenv("N8N_WEBHOOK_URL")
    payload = {"document": s.get("filename"), "approval": s["approval"], "notes": s.get("notes"),
               "questions": s.get("questions"), "reviews": s.get("reviews"), "conflicts": s.get("conflicts"),
               "missing_evidence": s.get("missing_evidence"), "test_email": os.getenv("TEST_EMAIL", ""),
               "student": n8n_demo.DEMO_STUDENT}
    if not url:  # no real n8n: clearly labelled simulation, nothing is sent
        res = n8n_demo.simulate(payload)
        return {"n8n": res, "log": _log(s, "n8n DEMO simulation (no webhook configured)")}
    try:
        r = httpx.post(url, json=payload, timeout=30)
        body = r.json() if "json" in r.headers.get("content-type", "") else {"raw": r.text}
        res = {"mode": "ACTUAL", "status": f"ACTUAL n8n call: HTTP {r.status_code}", "response": body,
               "email_status": body.get("email_status", "UNKNOWN"), "steps": body.get("steps", [])}
    except Exception as e:
        res = {"mode": "ACTUAL", "status": f"ACTUAL n8n call failed: {e}", "email_status": "NOT_SENT", "steps": []}
    return {"n8n": res, "log": _log(s, f"n8n: {res['status']}")}
