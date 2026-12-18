# Crazy Study Guide – Architecture

```mermaid
flowchart TD
    U[User - Streamlit UI] -->|PDF upload| P[Document Processing<br/>pypdf, page numbers kept]
    P --> R[RAG Retrieval<br/>Sentence Transformers + ChromaDB]
    R --> CA[CrewAI: Content Analyst<br/>study notes]
    CA --> QC[CrewAI: Quiz Creator<br/>5 MCQs]
    QC -->|A2A JSON-RPC message/send| A2A[A2A Technical Specialist<br/>separate FastAPI process :8001]
    A2A --> AR[CrewAI: Accuracy Reviewer<br/>checks against passages]
    AR --> CD{Conflict Detection}
    CD -->|conflict / missing evidence| ESC[Escalate]
    CD -->|clean| RDY[Ready for review]
    ESC --> HA[Human Approval<br/>APPROVE / REJECT in Streamlit]
    RDY --> HA
    HA -->|webhook POST| N8N[n8n workflow :5678]
    N8N --> IF{Approved?}
    IF -->|yes| SMTP[SMTP email to TEST_EMAIL]
    IF -->|no| NS[Record: not sent]
    G[Groq LLM API] -.-> CA & QC & AR & A2A
    subgraph LangGraph shared state
      P & R & CA & QC & AR & CD & ESC & RDY & HA
    end
```
