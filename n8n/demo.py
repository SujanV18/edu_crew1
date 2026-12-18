"""n8n DEMO MODE: simulates the n8n workflow steps when no real n8n webhook is configured.

Nothing is sent to n8n and no email is sent. Every result is labelled mode="DEMO".
The steps mirror the real workflow in educrew_workflow.json:
Application Trigger -> Record Result -> Check Approval -> Email Action -> Execution Status
"""
from datetime import datetime

DEMO_STUDENT = {"name": "Demo Student", "roll_no": "CSE-3A-042", "course": "Database Management Systems",
                "email": "demo.student@example.com"}


def simulate(payload):
    decision = payload["approval"]["decision"]
    approved = decision == "APPROVED"
    student = payload.get("student", DEMO_STUDENT)
    to = payload.get("test_email") or student["email"]
    now = lambda: datetime.now().strftime("%H:%M:%S")  # noqa: E731
    steps = [
        {"node": "Application Trigger", "status": "done", "time": now(),
         "detail": f"Received result for {payload.get('document')} ({len(payload.get('questions') or [])} questions)"},
        {"node": "Record Result", "status": "done", "time": now(),
         "detail": f"Recorded {decision} for {student['name']} ({student['roll_no']})"},
        {"node": "Check Approval", "status": "done", "time": now(),
         "detail": "APPROVED: take the email branch" if approved else "REJECTED: take the no-email branch"},
        {"node": "Email Action", "status": "simulated" if approved else "skipped", "time": now(),
         "detail": f"Email to {to} prepared but NOT sent (demo, no SMTP)" if approved else "Skipped: content was not approved"},
        {"node": "Execution Status", "status": "done", "time": now(),
         "detail": "Demo run finished"},
    ]
    return {
        "mode": "DEMO",
        "status": "DEMO SIMULATION: no n8n webhook configured, so the workflow was simulated and no email was sent",
        "email_status": "SIMULATED_NOT_SENT" if approved else "NOT_SENT_REJECTED",
        "steps": steps,
        "email_preview": {"to": to, "subject": f"Crazy Study Guide - Approved study material: {payload.get('document')}"}
        if approved else None,
    }
