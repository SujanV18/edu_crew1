"""DEMO MODE: predefined DBMS outputs used instead of calling the Groq LLM.

The RAG retrieval, A2A HTTP call, conflict detection, approval and n8n steps still run for real.
Only the LLM text below is pre-written. Q5 contains a deliberate mistake so the
Accuracy Reviewer and conflict detection have something to catch.
"""

DEMO_NOTES = """- A DBMS (Database Management System) stores, retrieves and manages data; examples are MySQL, PostgreSQL and Oracle.
- A primary key uniquely identifies each row and cannot be NULL; a table has only one primary key.
- A foreign key refers to the primary key of another table and links tables.
- Normalization reduces redundancy: 1NF = atomic values, 2NF = no partial dependencies, 3NF = no transitive dependencies.
- SQL: DDL = CREATE, ALTER, DROP; DML = SELECT, INSERT, UPDATE, DELETE.
- ACID = Atomicity, Consistency, Isolation, Durability; Atomicity means all or nothing."""

# "keyword" is the phrase the demo reviewer looks for in the retrieved passages.
DEMO_QUESTIONS = [
    {"question": "What does DBMS stand for?",
     "options": {"A": "Database Management System", "B": "Data Backup Management Software",
                 "C": "Digital Base Memory System", "D": "Database Monitoring Service"},
     "answer": "A", "explanation": "DBMS stands for Database Management System.", "keyword": "Database Management System"},
    {"question": "Which normal form removes partial dependencies on a composite key?",
     "options": {"A": "1NF", "B": "2NF", "C": "3NF", "D": "BCNF"},
     "answer": "B", "explanation": "2NF removes partial dependencies on a composite key.", "keyword": "partial dependencies"},
    {"question": "Which SQL statement is used to retrieve data from a table?",
     "options": {"A": "INSERT", "B": "UPDATE", "C": "SELECT", "D": "DROP"},
     "answer": "C", "explanation": "SELECT retrieves data from a table.", "keyword": "SELECT statement"},
    {"question": "In ACID, what does the letter A stand for?",
     "options": {"A": "Availability", "B": "Atomicity", "C": "Accuracy", "D": "Authorization"},
     "answer": "B", "explanation": "ACID stands for Atomicity, Consistency, Isolation and Durability.", "keyword": "Atomicity"},
    {"question": "Which statement about a primary key is true?",
     "options": {"A": "It can contain duplicate values", "B": "It can contain NULL values",
                 "C": "It uniquely identifies each row and cannot be NULL", "D": "A table can have many primary keys"},
     "answer": "B", "explanation": "(Deliberate demo mistake) A primary key may contain NULL values.",
     "keyword": "primary key uniquely identifies", "document_answer": "C"},
]

DEMO_SPECIALIST = ("[DEMO MODE - pre-written specialist reply, no LLM used]\n"
                   "Q1: CORRECT\nQ2: CORRECT\nQ3: CORRECT\nQ4: CORRECT\n"
                   "Q5: INCORRECT - a primary key can never contain NULL values")


def demo_review(questions, passages):
    """Simple rule-based reviewer: look for each question's keyword in the retrieved passages."""
    reviews = []
    for i, q in enumerate(questions):
        hit = next((n for n, p in enumerate(passages, 1) if q.get("keyword", "").lower() in p["text"].lower()), None)
        if hit is None:
            reviews.append({"index": i, "verdict": "NO_EVIDENCE", "document_answer": "NONE",
                            "evidence": "", "citation": "", "correction": "Remove or rewrite: not covered by the document."})
            continue
        q["citation"] = f"P{hit}"
        doc_ans = q.get("document_answer", q["answer"])
        reviews.append({"index": i, "verdict": "SUPPORTED" if doc_ans == q["answer"] else "CONTRADICTED",
                        "document_answer": doc_ans, "evidence": q["keyword"], "citation": f"P{hit}",
                        "correction": "" if doc_ans == q["answer"] else f"Change the answer to {doc_ans}."})
    return reviews
