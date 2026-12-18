"""Crazy Study Guide - Streamlit UI. Run: streamlit run app.py"""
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

st.set_page_config(page_title="Crazy Study Guide", page_icon="🎓", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea { font-family: 'Inter', sans-serif; }
.stApp { background:
  radial-gradient(1200px 500px at 10% -10%, rgba(168,85,247,.18), transparent 60%),
  radial-gradient(900px 500px at 100% 0%, rgba(168,85,247,.16), transparent 60%),
  linear-gradient(180deg, #fdf8f0 0%, #faf3e8 50%, #fdf9f3 100%); }
.block-container { padding-top: 1.6rem; max-width: 1220px; }
#MainMenu, footer { visibility: hidden; }

/* Sidebar */
section[data-testid="stSidebar"] { background: linear-gradient(195deg, #2e1065 0%, #3b0764 45%, #4c1d95 100%);
  border-right: 1px solid rgba(255,255,255,.08); }
section[data-testid="stSidebar"] *:not(.pill) { color: #ede9fe !important; }
.side-logo { font-family: 'Space Grotesk', sans-serif; font-size: 1.6rem; font-weight: 700; margin-bottom: .1rem;
  background: linear-gradient(90deg, #e9d5ff, #c4b5fd, #f0abfc); -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; }
.side-sub { font-size: .78rem; opacity: .75; margin-bottom: 1.2rem; }
.nav a { display: block; padding: .5rem .85rem; margin: .2rem 0; border-radius: 12px; text-decoration: none;
  font-size: .9rem; border: 1px solid transparent; transition: all .2s; }
.nav a:hover { background: rgba(255,255,255,.08); border-color: rgba(196,181,253,.35); transform: translateX(4px); }
.svc { display: flex; justify-content: space-between; align-items: center; padding: .5rem .75rem; margin: .35rem 0;
  background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.08); border-radius: 12px; font-size: .82rem; }

/* Hero */
@keyframes shift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
.hero { position: relative; overflow: hidden; color: #fff; padding: 2.3rem 2.4rem; border-radius: 26px; margin-bottom: 1.2rem;
  background: linear-gradient(120deg, #6b21a8, #7e22ce, #7c3aed, #a21caf); background-size: 300% 300%;
  animation: shift 14s ease infinite; box-shadow: 0 20px 45px rgba(126,34,206,.35); }
.hero:after { content: ''; position: absolute; width: 320px; height: 320px; right: -80px; top: -120px; border-radius: 50%;
  background: radial-gradient(circle, rgba(255,255,255,.28), transparent 70%); }
.hero h1 { font-family: 'Space Grotesk', sans-serif; color: #fff; font-size: 2.4rem; font-weight: 700; margin: 0; padding: 0; letter-spacing: -.02em; }
.hero p { margin: .5rem 0 0; opacity: .9; font-size: 1.02rem; max-width: 720px; }
.badge-row { margin-top: 1rem; display: flex; flex-wrap: wrap; gap: .5rem; }
.tech { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.25); padding: .25rem .75rem; border-radius: 999px;
  font-size: .75rem; font-weight: 500; backdrop-filter: blur(6px); }

/* Progress tracker */
.track { display: flex; gap: .4rem; background: rgba(255,250,242,.8); backdrop-filter: blur(10px); border: 1px solid #ede9fe;
  border-radius: 18px; padding: .8rem; margin-bottom: 1rem; box-shadow: 0 6px 20px rgba(76,29,149,.06); flex-wrap: wrap; }
.tstep { flex: 1 1 120px; display: flex; align-items: center; gap: .55rem; padding: .45rem .6rem; border-radius: 12px; font-size: .84rem;
  font-weight: 600; color: #94a3b8; }
.tdot { width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: .8rem;
  background: #e2e8f0; color: #64748b; flex-shrink: 0; }
.tstep.done { color: #4c1d95; }
.tstep.done .tdot { background: linear-gradient(135deg, #22c55e, #16a34a); color: #fff; }
.tstep.now { color: #4c1d95; background: #f5f3ff; }
.tstep.now .tdot { background: linear-gradient(135deg, #a78bfa, #a855f7); color: #fff; box-shadow: 0 0 0 4px rgba(139,92,246,.2); }

/* Section headings */
.sec { display: flex; align-items: center; gap: .85rem; margin: 2.4rem 0 1rem; scroll-margin-top: 4rem; }
.sec-icon { width: 46px; height: 46px; border-radius: 14px; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #a855f7, #8b5cf6 60%, #d946ef); font-size: 1.35rem; box-shadow: 0 8px 18px rgba(124,58,237,.32); }
.sec-title { font-family: 'Space Grotesk', sans-serif; font-size: 1.45rem; font-weight: 700; color: #3b0764; line-height: 1.1; letter-spacing: -.01em; }
.sec-sub { font-size: .85rem; color: #64748b; }

/* Cards */
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1rem; }
.qgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1rem; }
.agrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; }
.card { background: rgba(255,251,244,.92); backdrop-filter: blur(8px); border-radius: 20px; padding: 1.2rem 1.3rem;
  box-shadow: 0 6px 22px rgba(76,29,149,.07); border: 1px solid #e9e5ff; transition: transform .2s, box-shadow .2s, border-color .2s; }
.card:hover { transform: translateY(-4px); box-shadow: 0 16px 34px rgba(147,51,234,.16); border-color: #c4b5fd; }
.metric-label { font-size: .72rem; color: #64748b; text-transform: uppercase; letter-spacing: .08em; font-weight: 600; }
.metric-value { font-family: 'Space Grotesk', sans-serif; font-size: 1.2rem; font-weight: 700; margin-top: .25rem; overflow-wrap: anywhere;
  background: linear-gradient(90deg, #7e22ce, #7c3aed); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.metric-value .pill { -webkit-text-fill-color: currentColor; font-family: Inter, sans-serif; }
.agent { position: relative; overflow: hidden; }
.agent:before { content: ''; position: absolute; left: 0; right: 0; top: 0; height: 5px; background: var(--g); }
.agent-head { display: flex; align-items: center; gap: .75rem; margin-bottom: .7rem; }
.agent-icon { width: 48px; height: 48px; border-radius: 14px; background: var(--g); display: flex; align-items: center;
  justify-content: center; font-size: 1.45rem; box-shadow: 0 6px 14px rgba(147,51,234,.25); }
.agent-name { font-family: 'Space Grotesk', sans-serif; font-weight: 700; color: #3b0764; }
.agent-role { font-size: .78rem; color: #64748b; }
.agent-out { font-size: .8rem; color: #334155; margin-top: .7rem; white-space: pre-wrap; max-height: 150px; overflow-y: auto;
  background: #fdf8f1; border-radius: 10px; padding: .55rem .65rem; }

/* Pills */
.pill { display: inline-block; padding: .2rem .72rem; border-radius: 999px; font-size: .72rem; font-weight: 700; letter-spacing: .02em; }
.ok { background: #dcfce7; color: #166534 !important; }
.warn { background: #fef3c7; color: #92400e !important; }
.bad { background: #fee2e2; color: #991b1b !important; }
.wait { background: #e2e8f0; color: #334155 !important; }
.demo { background: #ede9fe; color: #5b21b6 !important; }
.real { background: #f3e8ff; color: #6b21a8 !important; }

/* Quiz */
.q { margin-bottom: 1rem; }
.q-title { font-weight: 600; color: #3b0764; margin-bottom: .65rem; }
.opt { padding: .5rem .85rem; border-radius: 12px; background: #fbf7f1; border: 1px solid #f3eefe; margin: .3rem 0; font-size: .9rem; }
.opt.correct { background: linear-gradient(90deg, #ede9fe, #f3e8ff); border: 1px solid #c4b5fd; border-left: 4px solid #7c3aed; font-weight: 600; }
.q-foot { font-size: .82rem; color: #475569; margin-top: .65rem; }

/* Alerts */
.alert { padding: 1rem 1.2rem; border-radius: 16px; margin: .6rem 0; font-size: .92rem; }
.alert.warn { border-left: 5px solid #f59e0b; background: linear-gradient(90deg, #fffbeb, #ffffff); }
.alert.ok { border-left: 5px solid #22c55e; background: linear-gradient(90deg, #f0fdf4, #ffffff); }
.alert.demo { border-left: 5px solid #8b5cf6; background: linear-gradient(90deg, #f5f3ff, #ffffff); }
.alert.real { border-left: 5px solid #a855f7; background: linear-gradient(90deg, #faf5ff, #ffffff); }
.conflict { border-left: 5px solid #ef4444; background: linear-gradient(90deg, #fef2f2, #ffffff); }

/* n8n pipeline */
.flow { display: flex; flex-wrap: wrap; align-items: stretch; gap: .5rem; }
.step { flex: 1 1 150px; background: #fffbf4; border-radius: 16px; padding: .85rem; border: 2px solid var(--b);
  box-shadow: 0 4px 14px rgba(76,29,149,.06); }
.step-name { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: .9rem; color: #3b0764; }
.step-detail { font-size: .76rem; color: #475569; margin-top: .35rem; }
.arrow { align-self: center; color: #8b5cf6; font-size: 1.3rem; font-weight: 700; }

/* Buttons */
.stButton button { border-radius: 14px; padding: .65rem 1.5rem; font-weight: 700; border: none; letter-spacing: .01em;
  background: linear-gradient(120deg, #9333ea, #7c3aed 60%, #c026d3); background-size: 200% 100%; color: #fff;
  box-shadow: 0 8px 20px rgba(147,51,234,.32); transition: transform .15s, box-shadow .15s, background-position .4s; }
.stButton button:hover { transform: translateY(-2px); background-position: 100% 0; box-shadow: 0 14px 28px rgba(124,58,237,.42); color: #fff; }
.stButton button:active { transform: translateY(0); }
.st-key-reject .stButton button { background: linear-gradient(120deg, #ef4444, #db2777); box-shadow: 0 8px 20px rgba(239,68,68,.3); }
.st-key-approve .stButton button { background: linear-gradient(120deg, #16a34a, #0d9488); box-shadow: 0 8px 20px rgba(22,163,74,.3); }
.st-key-notes, .st-key-upload { background: rgba(255,251,244,.94); border-radius: 20px; padding: 1.3rem 1.5rem;
  box-shadow: 0 6px 22px rgba(76,29,149,.07); border: 1px solid #e9e5ff; }
[data-testid="stFileUploaderDropzone"] { border: 2px dashed #c4b5fd; background: #faf8ff; border-radius: 14px; }
details { border-radius: 14px !important; border: 1px solid #e9e5ff !important; background: rgba(255,251,244,.9); }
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
    st.markdown('<div class="side-logo">🎓 Crazy Study Guide</div><div class="side-sub">Multi-Agent Study Material '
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
st.markdown('<div class="hero"><h1>🎓 Crazy Study Guide</h1><p>Upload study material, let three AI agents create notes '
            'and a quiz from it, check every answer against the document, then approve and send.</p>'
            '<div class="badge-row">' + "".join(f'<span class="tech">{t}</span>' for t in
            ["CrewAI", "LangGraph", "RAG · ChromaDB", "Sentence Transformers", "A2A Protocol", "Groq", "n8n", "Streamlit"])
            + '</div></div>', unsafe_allow_html=True)
stage = 0 if not r else 2 if not r.get("approval") else 4
labels = ["Upload", "Generate", "Review", "Approve", "Email"]
st.markdown('<div class="track">' + "".join(
    f'<div class="tstep {"done" if i < stage or (stage == 4 and i == 4) else "now" if i == stage else ""}">'
    f'<div class="tdot">{"✓" if i < stage or (stage == 4 and i == 4) else i + 1}</div>{lab}</div>'
    for i, lab in enumerate(labels)) + '</div>', unsafe_allow_html=True)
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
    return (f'<div class="card agent" style="--g:{color}"><div class="agent-head"><div class="agent-icon">{icon}</div>'
            f'<div><div class="agent-name">{name}</div><div class="agent-role">{role}</div></div></div>{state}{out}</div>')


rv = (r or {}).get("reviews", [])
sp = (r or {}).get("specialist")
verdicts = "\n".join(f"Q{int(v['index'])+1}: {v['verdict']}" for v in rv)
st.markdown(
    '<div class="agrid">'
    + agent_card("🧠", "Content Analyst", "Finds key concepts, writes study notes", "linear-gradient(135deg,#c4b5fd,#a855f7)", bool(r and r.get("notes")),
                 f"{len((r or {}).get('passages', []))} passages analysed" if r else "")
    + agent_card("📝", "Quiz Creator", "Writes 5 MCQs with answers", "linear-gradient(135deg,#a78bfa,#7c3aed)", bool(r and r.get("questions")),
                 f"{len(r['questions'])} questions created" if r else "")
    + agent_card("🔍", "Accuracy Reviewer", "Checks answers against the document", "linear-gradient(135deg,#f472b6,#db2777)", bool(rv), verdicts)
    + agent_card("🌐", "A2A Specialist", "Separate service · JSON-RPC over HTTP", "linear-gradient(135deg,#c084fc,#7e22ce)", bool(sp and sp["ok"]),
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
        f'<div class="step" style="--b:{colors.get(s["status"], "#ddd6fe")}"><div class="step-name">{e(s["node"])}</div>'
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
