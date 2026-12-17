"""EduCrew AI - Streamlit UI. Run: streamlit run app.py"""
import html
import os
import shutil
import tempfile
import uuid

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
from workflow.graph import build_graph  # noqa: E402

SAMPLES = os.path.join(os.path.dirname(__file__), "sample_documents")
A2A_URL = os.getenv("A2A_SPECIALIST_URL", "http://localhost:8001")
e = html.escape  # every piece of dynamic text shown inside HTML is escaped

st.set_page_config(page_title="EduCrew AI", page_icon="🎓", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input { font-family: 'Poppins', sans-serif; }
.stApp { background: linear-gradient(180deg, #f5f3ff 0%, #eef4ff 45%, #ffffff 100%); }
.block-container { padding-top: 2rem; max-width: 1200px; }
#MainMenu, footer { visibility: hidden; }

/* Sidebar */
section[data-testid="stSidebar"] { background: linear-gradient(180deg, #312e81 0%, #4c1d95 100%); }
section[data-testid="stSidebar"] *:not(.pill) { color: #ffffff !important; }
.side-logo { font-size: 1.5rem; font-weight: 700; margin-bottom: .2rem; }
.side-sub { font-size: .8rem; opacity: .8; margin-bottom: 1.2rem; }
.nav a { display: block; padding: .45rem .8rem; margin: .15rem 0; border-radius: 10px; text-decoration: none;
         font-size: .9rem; transition: background .2s; }
.nav a:hover { background: rgba(255,255,255,.15); }
.svc { display: flex; justify-content: space-between; align-items: center; padding: .45rem .7rem; margin: .3rem 0;
       background: rgba(255,255,255,.08); border-radius: 10px; font-size: .82rem; }

/* Hero */
.hero { background: linear-gradient(120deg, #2563eb 0%, #6d28d9 60%, #9333ea 100%); color: #fff; padding: 2rem 2.2rem;
        border-radius: 22px; box-shadow: 0 12px 30px rgba(79,70,229,.25); margin-bottom: 1.5rem; }
.hero h1 { color: #fff; font-size: 2.1rem; font-weight: 700; margin: 0; padding: 0; }
.hero p { margin: .4rem 0 0; opacity: .92; font-size: 1rem; }

/* Section headings */
.sec { display: flex; align-items: center; gap: .8rem; margin: 2.2rem 0 .9rem; scroll-margin-top: 4rem; }
.sec-icon { width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
            background: linear-gradient(135deg, #3b82f6, #8b5cf6); font-size: 1.3rem; box-shadow: 0 6px 14px rgba(99,102,241,.3); }
.sec-title { font-size: 1.35rem; font-weight: 600; color: #1e1b4b; line-height: 1.1; }
.sec-sub { font-size: .85rem; color: #6b7280; }

/* Cards */
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1rem; }
.qgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; }
.agrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; }
.card { background: #fff; border-radius: 18px; padding: 1.2rem 1.3rem; box-shadow: 0 4px 18px rgba(30,27,75,.07);
        border: 1px solid #ede9fe; transition: transform .2s, box-shadow .2s; }
.card:hover { transform: translateY(-3px); box-shadow: 0 10px 26px rgba(79,70,229,.15); }
.metric-label { font-size: .78rem; color: #6b7280; text-transform: uppercase; letter-spacing: .05em; }
.metric-value { font-size: 1.25rem; font-weight: 700; color: #312e81; margin-top: .2rem; overflow-wrap: anywhere; }
.agent { border-top: 5px solid var(--c); }
.agent-head { display: flex; align-items: center; gap: .7rem; margin-bottom: .6rem; }
.agent-icon { width: 44px; height: 44px; border-radius: 12px; background: var(--c); display: flex; align-items: center;
              justify-content: center; font-size: 1.4rem; }
.agent-name { font-weight: 600; color: #1e1b4b; }
.agent-role { font-size: .8rem; color: #6b7280; }
.agent-out { font-size: .82rem; color: #374151; margin-top: .6rem; white-space: pre-wrap; max-height: 150px; overflow-y: auto; }

/* Pills */
.pill { display: inline-block; padding: .18rem .7rem; border-radius: 999px; font-size: .74rem; font-weight: 600; }
.ok { background: #dcfce7; color: #166534 !important; }
.warn { background: #fef3c7; color: #92400e !important; }
.bad { background: #fee2e2; color: #991b1b !important; }
.wait { background: #e5e7eb; color: #374151 !important; }
.demo { background: #ede9fe; color: #5b21b6 !important; }
.real { background: #dbeafe; color: #1e40af !important; }

/* Quiz */
.q { margin-bottom: 1rem; }
.q-title { font-weight: 600; color: #1e1b4b; margin-bottom: .6rem; }
.opt { padding: .45rem .8rem; border-radius: 10px; background: #f5f3ff; margin: .25rem 0; font-size: .9rem; }
.opt.correct { background: linear-gradient(90deg, #dbeafe, #ede9fe); border-left: 4px solid #6d28d9; font-weight: 600; }
.q-foot { font-size: .82rem; color: #4b5563; margin-top: .6rem; }

/* Alerts */
.alert { padding: 1rem 1.2rem; border-radius: 14px; margin: .6rem 0; font-size: .92rem; }
.alert.warn { border-left: 5px solid #f59e0b; }
.alert.ok { border-left: 5px solid #22c55e; }
.alert.demo { border-left: 5px solid #8b5cf6; }
.alert.real { border-left: 5px solid #3b82f6; }
.conflict { border-left: 5px solid #ef4444; }

/* n8n pipeline */
.flow { display: flex; flex-wrap: wrap; align-items: stretch; gap: .5rem; }
.step { flex: 1 1 150px; background: #fff; border-radius: 14px; padding: .8rem; border: 2px solid var(--b);
        box-shadow: 0 3px 12px rgba(30,27,75,.06); }
.step-name { font-weight: 600; font-size: .88rem; color: #1e1b4b; }
.step-detail { font-size: .76rem; color: #4b5563; margin-top: .35rem; }
.arrow { align-self: center; color: #8b5cf6; font-size: 1.3rem; font-weight: 700; }

/* Buttons */
.stButton button { border-radius: 12px; padding: .6rem 1.4rem; font-weight: 600; border: none;
                   background: linear-gradient(120deg, #2563eb, #7c3aed); color: #fff;
                   box-shadow: 0 6px 16px rgba(79,70,229,.3); transition: transform .15s, box-shadow .15s; }
.stButton button:hover { transform: translateY(-2px); box-shadow: 0 10px 22px rgba(79,70,229,.4); color: #fff; }
.st-key-reject .stButton button { background: linear-gradient(120deg, #ef4444, #db2777); box-shadow: 0 6px 16px rgba(239,68,68,.3); }
.st-key-approve .stButton button { background: linear-gradient(120deg, #16a34a, #0d9488); box-shadow: 0 6px 16px rgba(22,163,74,.3); }
.st-key-notes, .st-key-upload { background: #fff; border-radius: 18px; padding: 1.2rem 1.4rem;
                                box-shadow: 0 4px 18px rgba(30,27,75,.07); border: 1px solid #ede9fe; }
</style>
""", unsafe_allow_html=True)


def section(anchor, icon, title, sub):
    st.markdown(f'<div class="sec" id="{anchor}"><div class="sec-icon">{icon}</div><div>'
                f'<div class="sec-title">{title}</div><div class="sec-sub">{sub}</div></div></div>',
                unsafe_allow_html=True)


def pill(text, kind):
    return f'<span class="pill {kind}">{e(text)}</span>'


def a2a_online():
    try:
        return httpx.get(A2A_URL + "/.well-known/agent-card.json", timeout=0.8).status_code == 200
    except Exception:
        return False


ss = st.session_state
ss.setdefault("result", None)
r = ss.result

# Sidebar
with st.sidebar:
    st.markdown('<div class="side-logo">🎓 EduCrew AI</div><div class="side-sub">Multi-Agent Study Material '
                '& Quiz Generator</div>', unsafe_allow_html=True)
    st.markdown('<div class="nav"><a href="#dashboard">📊 Dashboard</a><a href="#upload">📄 Document Upload</a>'
                '<a href="#agents">🤖 Agent Activity</a><a href="#notes">📘 Study Material</a>'
                '<a href="#quiz">📝 Quiz Generator</a><a href="#approval">✅ Human Approval</a>'
                '<a href="#n8n">📧 n8n / Email Status</a></div>', unsafe_allow_html=True)
    st.markdown("---")
    demo = st.toggle("Demo mode (no Groq key needed)", value=not os.getenv("GROQ_API_KEY"))
    st.markdown("**Service status**")
    online = a2a_online()
    n8n_real = bool(os.getenv("N8N_WEBHOOK_URL"))
    st.markdown(
        f'<div class="svc">A2A Specialist {pill("Online", "ok") if online else pill("Offline", "bad")}</div>'
        f'<div class="svc">Groq LLM {pill("Key set", "ok") if os.getenv("GROQ_API_KEY") else pill("No key", "wait")}</div>'
        f'<div class="svc">Agent output {pill("Demo data", "demo") if demo else pill("Live LLM", "real")}</div>'
        f'<div class="svc">n8n {pill("Real webhook", "real") if n8n_real else pill("Demo simulation", "demo")}</div>',
        unsafe_allow_html=True)
    if not online:
        st.caption("Start it with: uvicorn a2a_specialist.server:app --port 8001")

# Hero
st.markdown('<div class="hero"><h1>🎓 EduCrew AI</h1><p>Upload study material, let three AI agents create notes '
            'and a quiz from it, check every answer against the document, then approve and send.</p></div>',
            unsafe_allow_html=True)
if demo:
    st.markdown('<div class="alert demo card">🧪 <b>Demo mode:</b> PDF reading, RAG retrieval, the A2A HTTP call, '
                'conflict detection and approval run for real. The agents\' text comes from predefined DBMS '
                'sample data instead of the Groq LLM.</div>', unsafe_allow_html=True)

# Dashboard
section("dashboard", "📊", "Dashboard", "Overview of the current run")
decision = (r or {}).get("approval", {}).get("decision", "Pending") if r else "—"
conflicts = len((r or {}).get("conflicts", [])) + len((r or {}).get("missing_evidence", [])) if r else 0
pages_chunks = f"{r['num_pages']} / {r['num_chunks']}" if r else "—"
st.markdown(
    '<div class="grid">'
    f'<div class="card"><div class="metric-label">Document</div><div class="metric-value">{e(r["filename"]) if r else "None yet"}</div></div>'
    f'<div class="card"><div class="metric-label">Pages / chunks</div><div class="metric-value">{pages_chunks}</div></div>'
    f'<div class="card"><div class="metric-label">Quiz questions</div><div class="metric-value">{len(r["questions"]) if r else 0}</div></div>'
    f'<div class="card"><div class="metric-label">Issues flagged</div><div class="metric-value">{conflicts}</div></div>'
    f'<div class="card"><div class="metric-label">Decision</div><div class="metric-value">{e(decision)}</div></div>'
    '</div>', unsafe_allow_html=True)

# Document Upload
section("upload", "📄", "Document Upload", "Upload a PDF or pick a sample DBMS document")
with st.container(key="upload"):
    c1, c2 = st.columns(2)
    uploaded = c1.file_uploader("Upload a PDF", type="pdf")
    sample = c2.selectbox("Or pick a sample document",
                          sorted(f for f in os.listdir(SAMPLES) if f.endswith(".pdf")),
                          index=sorted(f for f in os.listdir(SAMPLES) if f.endswith(".pdf")).index("dbms_basics.pdf"))
    go = st.button("🚀 Generate Study Material & Quiz", type="primary")

if go:
    name = uploaded.name if uploaded else sample
    path = os.path.join(tempfile.gettempdir(), f"educrew_{uuid.uuid4().hex}.pdf")
    if uploaded:
        with open(path, "wb") as f:
            f.write(uploaded.getbuffer())
    else:
        shutil.copy(os.path.join(SAMPLES, sample), path)
    ss.graph, ss.config = build_graph(), {"configurable": {"thread_id": uuid.uuid4().hex}}
    with st.status("Running the multi-agent workflow...", expanded=True) as status:
        try:
            for step in ss.graph.stream({"pdf_path": path, "filename": name, "demo": demo, "log": []},
                                        ss.config, stream_mode="updates"):
                for node in step:
                    st.write(f"✅ {node.replace('_', ' ').title()}")
            ss.result = ss.graph.get_state(ss.config).values
            status.update(label="Workflow finished – waiting for your approval", state="complete")
            ok = True
        except Exception as ex:
            ss.result, ok = None, False
            status.update(label="Workflow failed", state="error")
            st.error(f"Error: {ex}")
    if ok:
        st.rerun()

# Agent Activity
section("agents", "🤖", "Agent Activity", "Three CrewAI agents plus the external A2A specialist")


def agent_card(icon, name, role, color, done, output):
    state = pill("Completed" + (" · demo" if r and r.get("demo") else ""), "ok") if done else pill("Waiting", "wait")
    out = f'<div class="agent-out">{e(output)}</div>' if output else ""
    return (f'<div class="card agent" style="--c:{color}"><div class="agent-head"><div class="agent-icon">{icon}</div>'
            f'<div><div class="agent-name">{name}</div><div class="agent-role">{role}</div></div></div>{state}{out}</div>')


rv = (r or {}).get("reviews", [])
sp = (r or {}).get("specialist")
verdicts = "\n".join(f"Q{int(v['index'])+1}: {v['verdict']}" for v in rv)
st.markdown(
    '<div class="agrid">'
    + agent_card("🧠", "Content Analyst", "Finds key concepts, writes study notes", "#bfdbfe", bool(r and r.get("notes")),
                 f"{len((r or {}).get('passages', []))} passages analysed" if r else "")
    + agent_card("📝", "Quiz Creator", "Writes 5 MCQs with answers", "#ddd6fe", bool(r and r.get("questions")),
                 f"{len(r['questions'])} questions created" if r else "")
    + agent_card("🔍", "Accuracy Reviewer", "Checks answers against the document", "#fbcfe8", bool(rv), verdicts)
    + agent_card("🌐", "A2A Specialist", "Separate service · JSON-RPC over HTTP", "#c7d2fe", bool(sp and sp["ok"]),
                 sp["response"] if sp else "")
    + '</div>', unsafe_allow_html=True)
if r:
    with st.expander("Retrieved passages (RAG citations)"):
        for i, p in enumerate(r["passages"], 1):
            st.write(f"**[P{i}] {p['source']}, page {p['page']}:** {p['text']}")
    with st.expander("Workflow log"):
        st.code("\n".join(r.get("log", [])))

if not (r and r.get("questions")):
    st.markdown('<div class="alert card">👆 Pick a document and click <b>Generate</b> to start.</div>',
                unsafe_allow_html=True)
    st.stop()

passages = r["passages"]


def cite(c):
    n = str(c or "").strip("P[] ")
    p = passages[int(n) - 1] if n.isdigit() and 0 < int(n) <= len(passages) else None
    return f"{p['source']}, page {p['page']}" if p else "no supporting passage"


# Study Material
section("notes", "📘", "Study Material", "Short notes written by the Content Analyst")
with st.container(key="notes"):
    st.markdown(r["notes"])

# Quiz Generator
section("quiz", "📝", "Quiz Generator", "Five MCQs with answers, explanations and source citations")
reviews = {int(v.get("index", -1)): v for v in rv}
kinds = {"SUPPORTED": "ok", "CONTRADICTED": "bad", "NO_EVIDENCE": "warn"}
cards = []
for i, q in enumerate(r["questions"]):
    opts = "".join(f'<div class="opt{" correct" if k == q["answer"] else ""}">{e(k)}) {e(v)}'
                   f'{" ✔" if k == q["answer"] else ""}</div>' for k, v in q["options"].items())
    v = reviews.get(i, {})
    verdict = pill(v.get("verdict", "NOT REVIEWED"), kinds.get(v.get("verdict"), "wait"))
    cards.append(f'<div class="card q"><div class="q-title">Q{i+1}. {e(q["question"])}</div>{opts}'
                 f'<div class="q-foot"><b>Answer {e(q["answer"])}:</b> {e(q["explanation"])}<br>'
                 f'📌 {e(cite(q.get("citation")))} &nbsp; {verdict}</div></div>')
st.markdown('<div class="qgrid">' + "".join(cards) + "</div>", unsafe_allow_html=True)

# Human Approval
section("approval", "✅", "Human Approval", "Review the conflicts, then approve or reject")
if r.get("escalated"):
    st.markdown(f'<div class="alert warn card">⚠️ <b>Escalated to you:</b> {e(r["escalation_reason"])}</div>',
                unsafe_allow_html=True)
else:
    st.markdown('<div class="alert ok card">🎉 <b>No conflicts detected.</b> Ready for review.</div>',
                unsafe_allow_html=True)
for c in r.get("conflicts", []) + r.get("missing_evidence", []):
    st.markdown(
        f'<div class="card conflict" style="margin:.6rem 0"><b>Q{c["index"]+1}: {e(c.get("type", "Missing evidence"))}</b>'
        f'<br>❌ Conflicting answer: {e(c["generated_answer"])} &nbsp;|&nbsp; 📄 Document answer: {e(c["document_answer"])}'
        f'<br>📌 Supporting passage: {e(c["passage"])}'
        f'<br>🔍 Reviewer decision: {pill(c["reviewer_decision"], "bad")} {e(c["correction"])}</div>',
        unsafe_allow_html=True)

if not r.get("approval"):
    c1, c2, _ = st.columns([1, 1, 2])
    with c1.container(key="approve"):
        approve = st.button("✅ Approve", use_container_width=True)
    with c2.container(key="reject"):
        reject = st.button("❌ Reject", use_container_width=True)
    if approve or reject:
        ss.graph.update_state(ss.config, {"approval_decision": "APPROVED" if approve else "REJECTED"})
        ss.graph.invoke(None, ss.config)
        ss.result = ss.graph.get_state(ss.config).values
        st.rerun()
else:
    a = r["approval"]
    st.markdown(f'<div class="alert {"ok" if a["decision"] == "APPROVED" else "warn"} card">'
                f'<b>Decision:</b> {pill(a["decision"], "ok" if a["decision"] == "APPROVED" else "bad")} '
                f'recorded at {e(a["timestamp"])}</div>', unsafe_allow_html=True)

# n8n / Email Status
section("n8n", "📧", "n8n / Email Status", "Application Trigger → Record Result → Check Approval → Email Action → Execution Status")
n = r.get("n8n")
if not n:
    st.markdown('<div class="alert card">⏳ Waiting for the human decision. Nothing is sent to n8n before that.</div>',
                unsafe_allow_html=True)
else:
    real = n.get("mode") == "ACTUAL"
    colors = {"done": "#22c55e", "simulated": "#8b5cf6", "skipped": "#9ca3af", "failed": "#ef4444"}
    steps = n.get("steps") or []
    flow = '<span class="arrow">→</span>'.join(
        f'<div class="step" style="--b:{colors.get(s["status"], "#c7d2fe")}"><div class="step-name">{e(s["node"])}</div>'
        f'{pill(s["status"].upper(), {"done": "ok", "simulated": "demo", "skipped": "wait", "failed": "bad"}.get(s["status"], "wait"))}'
        f'<div class="step-detail">{e(s.get("detail", ""))}</div></div>' for s in steps)
    st.markdown(f'<div class="alert {"real" if real else "demo"} card">{"🔗" if real else "🧪"} {e(n["status"])}</div>',
                unsafe_allow_html=True)
    if flow:
        st.markdown(f'<div class="flow">{flow}</div>', unsafe_allow_html=True)
    es = n.get("email_status", "UNKNOWN")
    delivery = ("Not verified: check the test inbox" if es == "ACCEPTED_BY_SMTP_SERVER" else "No email sent")
    st.markdown(
        '<div class="grid" style="margin-top:1rem">'
        f'<div class="card"><div class="metric-label">Demo execution</div><div class="metric-value">'
        f'{pill("Simulated run completed", "demo") if not real else pill("Not used", "wait")}</div></div>'
        f'<div class="card"><div class="metric-label">Actual n8n execution</div><div class="metric-value">'
        f'{pill(n["status"].replace("ACTUAL n8n call: ", ""), "real") if real else pill("Not run (no webhook set)", "wait")}</div></div>'
        f'<div class="card"><div class="metric-label">Email status</div><div class="metric-value">{pill(es, "ok" if es == "ACCEPTED_BY_SMTP_SERVER" else "wait")}</div></div>'
        f'<div class="card"><div class="metric-label">Actual email delivery</div><div class="metric-value">{pill(delivery, "warn" if es == "ACCEPTED_BY_SMTP_SERVER" else "wait")}</div></div>'
        '</div>', unsafe_allow_html=True)
    if n.get("email_preview"):
        with st.expander("Email that would be sent (demo preview)"):
            st.write(f"**To:** {n['email_preview']['to']}  \n**Subject:** {n['email_preview']['subject']}")
            st.markdown(r["notes"])
