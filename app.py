"""EduCrew AI - Streamlit UI. Run: streamlit run app.py"""
import os
import shutil
import tempfile
import uuid

import streamlit as st
from dotenv import load_dotenv

load_dotenv()
from workflow.graph import build_graph  # noqa: E402

SAMPLES = os.path.join(os.path.dirname(__file__), "sample_documents")
st.set_page_config(page_title="EduCrew AI")
st.title("EduCrew AI")
st.caption("Multi-Agent Study Material and Quiz Generator")
ss = st.session_state
ss.setdefault("result", None)

demo = st.toggle("Demo mode (pre-written agent outputs, no Groq API key needed)", value=not os.getenv("GROQ_API_KEY"))
if demo:
    st.info("DEMO MODE: PDF reading, RAG retrieval, the A2A HTTP call, conflict detection and approval run for real. "
            "The agents' text comes from predefined DBMS sample data instead of the Groq LLM.")

# 1. Upload PDF
st.header("1. Upload PDF")
uploaded = st.file_uploader("Upload a PDF", type="pdf")
sample = st.selectbox("...or pick a sample document", sorted(f for f in os.listdir(SAMPLES) if f.endswith(".pdf")))

# 2. Generate
st.header("2. Generate Study Material and Quiz")
if st.button("Generate", type="primary"):
    name = uploaded.name if uploaded else sample
    path = os.path.join(tempfile.gettempdir(), f"educrew_{uuid.uuid4().hex}.pdf")
    if uploaded:
        with open(path, "wb") as f:
            f.write(uploaded.getbuffer())
    else:
        shutil.copy(os.path.join(SAMPLES, sample), path)
    ss.graph, ss.config = build_graph(), {"configurable": {"thread_id": uuid.uuid4().hex}}
    with st.status("Running workflow...", expanded=True) as status:
        try:
            for step in ss.graph.stream({"pdf_path": path, "filename": name, "demo": demo, "log": []},
                                        ss.config, stream_mode="updates"):
                for node in step:
                    st.write(f"✅ {node}")
            ss.result = ss.graph.get_state(ss.config).values
            status.update(label="Done – waiting for your approval", state="complete")
        except Exception as e:
            ss.result = None
            status.update(label="Workflow failed", state="error")
            st.error(f"Error: {e}")

r = ss.result
if r and r.get("questions"):
    passages = r["passages"]

    def cite(c):
        n = str(c or "").strip("P[] ")
        p = passages[int(n) - 1] if n.isdigit() and 0 < int(n) <= len(passages) else None
        return f"{p['source']}, page {p['page']}" if p else "no supporting passage"

    st.subheader("Study Material")
    st.markdown(r["notes"])

    st.subheader("Quiz")
    for i, q in enumerate(r["questions"]):
        st.markdown(f"**Q{i+1}. {q['question']}**")
        st.write("  \n".join(f"{k}) {v}" for k, v in q["options"].items()))
        st.success(f"Answer: {q['answer']} – {q['explanation']}  \n_Source: {cite(q.get('citation'))}_")

    # 3. Agent results
    st.header("3. Agent Results")
    with st.expander("Content Analyst / Quiz Creator"):
        st.write("Notes and quiz shown above, generated from these retrieved passages:")
        for i, p in enumerate(passages, 1):
            st.write(f"[P{i}] {p['source']}, page {p['page']}: {p['text']}")
    with st.expander("A2A Specialist (separate HTTP service)", expanded=True):
        sp = r["specialist"]
        (st.info if sp["ok"] else st.error)(f"**{sp['agent']}**\n\n{sp['response']}")
    with st.expander("Accuracy Reviewer", expanded=True):
        for v in r.get("reviews", []):
            st.write(f"Q{int(v['index'])+1}: **{v['verdict']}** – {v.get('evidence', '')} {v.get('correction', '')}")
    if r.get("escalated"):
        st.warning(f"Conflict detection: escalated to human – {r['escalation_reason']}")
    else:
        st.success("Conflict detection: no conflicts found.")
    for c in r.get("conflicts", []) + r.get("missing_evidence", []):
        with st.container(border=True):
            st.markdown(f"**Q{c['index']+1}: {c.get('type', 'Missing evidence')}**")
            st.write(f"Conflicting answer: {c['generated_answer']}  \nDocument answer: {c['document_answer']}")
            st.write(f"Supporting passage: {c['passage']}")
            st.write(f"Reviewer decision: {c['reviewer_decision']}. {c['correction']}")
    with st.expander("Workflow log"):
        st.code("\n".join(r.get("log", [])))

    # 4. Approve / Reject
    st.header("4. Approve / Reject")
    if not r.get("approval"):
        col1, col2 = st.columns(2)
        decision = "APPROVED" if col1.button("✅ Approve", use_container_width=True) else \
                   "REJECTED" if col2.button("❌ Reject", use_container_width=True) else None
        if decision:
            ss.graph.update_state(ss.config, {"approval_decision": decision})
            ss.graph.invoke(None, ss.config)
            ss.result = ss.graph.get_state(ss.config).values
            st.rerun()
    else:
        a = r["approval"]
        st.write(f"**Decision:** {a['decision']} at {a['timestamp']}")

        # 5. Email status
        st.header("5. Email Status")
        st.write(f"**n8n:** {r['n8n']['status']}")
        if r["n8n"].get("response"):
            st.json(r["n8n"]["response"])
        if a["decision"] == "APPROVED":
            st.caption("Even if n8n reports the email as accepted, check the test inbox to confirm it arrived.")
