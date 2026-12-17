"""The three CrewAI agents: Content Analyst, Quiz Creator, Accuracy Reviewer."""
import json
import os
import re

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from crewai import LLM, Agent, Crew, Process, Task  # noqa: E402

RULE = "Use ONLY the numbered passages provided. Never use outside knowledge. If the passages do not support something, say so."


def get_llm():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it to .env")
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    return LLM(model=f"groq/{model}", api_key=key, temperature=0.2)


def extract_json(text):
    """Pull the first JSON object/array out of an LLM reply."""
    text = re.sub(r"```(json)?", "", text)
    start = min([i for i in (text.find("{"), text.find("[")) if i != -1], default=-1)
    if start == -1:
        raise ValueError(f"No JSON found in agent output: {text[:200]}")
    end = max(text.rfind("}"), text.rfind("]"))
    return json.loads(text[start:end + 1])


def _run(agent, description, expected_output):
    task = Task(description=description, expected_output=expected_output, agent=agent)
    return Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False).kickoff().raw


def content_analyst(passages_text):
    agent = Agent(
        role="Content Analyst",
        goal="Identify key concepts in study material and write concise study notes.",
        backstory="A careful teaching assistant who summarises documents faithfully. " + RULE,
        llm=get_llm(), allow_delegation=False, verbose=False,
    )
    return _run(
        agent,
        f"Passages:\n{passages_text}\n\nWrite short study notes (6-10 bullet points) covering the key concepts. "
        "End each bullet with its citation like (P2). " + RULE,
        "Markdown bullet list of study notes with passage citations.",
    )


def quiz_creator(passages_text, notes):
    agent = Agent(
        role="Quiz Creator",
        goal="Create accurate multiple-choice questions grounded in the document.",
        backstory="An exam setter who writes clear MCQs strictly from the source text. " + RULE,
        llm=get_llm(), allow_delegation=False, verbose=False,
    )
    raw = _run(
        agent,
        f"Passages:\n{passages_text}\n\nStudy notes from the Content Analyst:\n{notes}\n\n"
        "Create exactly 5 MCQs. Return ONLY a JSON array, each item: "
        '{"question": str, "options": {"A": str, "B": str, "C": str, "D": str}, '
        '"answer": "A|B|C|D", "explanation": str, "citation": "P<n>"}. ' + RULE,
        "A JSON array of 5 MCQ objects.",
    )
    return extract_json(raw)


def accuracy_reviewer(passages_text, questions, specialist_feedback):
    agent = Agent(
        role="Accuracy Reviewer",
        goal="Verify every quiz answer against the original document passages.",
        backstory="A strict fact-checker. You flag answers the document contradicts or does not support. " + RULE,
        llm=get_llm(), allow_delegation=False, verbose=False,
    )
    raw = _run(
        agent,
        f"Passages:\n{passages_text}\n\nQuestions (JSON):\n{json.dumps(questions, indent=1)}\n\n"
        f"Technical specialist feedback (A2A):\n{specialist_feedback}\n\n"
        "For each question decide a verdict: SUPPORTED (document supports the given answer), "
        "CONTRADICTED (document supports a different answer), or NO_EVIDENCE (document does not cover it). "
        "Return ONLY a JSON array, one item per question: "
        '{"index": int (0-based), "verdict": "SUPPORTED|CONTRADICTED|NO_EVIDENCE", '
        '"document_answer": "A|B|C|D|NONE", "evidence": "short quote from passages", '
        '"citation": "P<n>", "correction": "requested fix or empty"}.',
        "A JSON array of review objects.",
    )
    return extract_json(raw)
