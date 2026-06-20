"""
AI features using Google Gemini (Flash model — free tier friendly).
All calls are button-triggered, not on every keystroke.
"""
import json
import os
from config import Config

# ── Gemini client ─────────────────────────────────────────────────────────────
try:
    from google import genai
    from google.genai import types

    _client = genai.Client(api_key=Config.GEMINI_API_KEY) if Config.GEMINI_API_KEY else None
    MODEL = "gemini-2.0-flash"
except Exception:
    _client = None
    MODEL = None


def _is_available() -> bool:
    return _client is not None and MODEL is not None


# ── 1. Auto-Categorize ────────────────────────────────────────────────────────
def categorize_ticket(title: str, description: str) -> dict:
    """
    Returns {"department": str, "urgency": str} from ticket text.
    department: IT | HR | Finance | Admin
    urgency: low | medium | high | critical
    """
    if not _is_available():
        return {"department": "IT", "urgency": "medium", "error": "Gemini API key not configured"}

    prompt = f"""You are an internal IT helpdesk AI. Analyse the following support ticket and classify it.

Ticket Title: {title}
Ticket Description: {description}

Return ONLY a valid JSON object with exactly these two keys:
- "department": one of ["IT", "HR", "Finance", "Admin"]
- "urgency": one of ["low", "medium", "high", "critical"]

Rules:
- IT: software, hardware, network, access, email, systems
- HR: leave, payroll, onboarding, policy, performance
- Finance: invoices, reimbursements, expenses, budget, payments
- Admin: office supplies, facilities, travel, maintenance
- critical: production down / security breach / data loss
- high: blocking work for multiple people
- medium: inconvenient but workaround exists
- low: minor / informational

Respond with ONLY the JSON, no markdown, no explanation."""

    try:
        response = _client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
                max_output_tokens=100,
            ),
        )
        raw = response.text.strip()
        # strip ```json``` if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)
        dept = data.get("department", "IT")
        urg = data.get("urgency", "medium")
        if dept not in ["IT", "HR", "Finance", "Admin"]:
            dept = "IT"
        if urg not in ["low", "medium", "high", "critical"]:
            urg = "medium"
        return {"department": dept, "urgency": urg}
    except Exception as e:
        return {"department": "IT", "urgency": "medium", "error": str(e)}


# ── 2. Similar Tickets ─────────────────────────────────────────────────────────
def find_similar_tickets(current_description: str, resolved_tickets: list) -> list:
    """
    resolved_tickets: list of dicts with keys id, title, description, resolution
    Returns list of ticket IDs that are similar (up to 3).
    """
    if not _is_available():
        return []

    if not resolved_tickets:
        return []

    tickets_text = "\n".join(
        [
            f"[Ticket #{t['id']}] Title: {t['title']}\nDescription: {t['description'][:200]}"
            for t in resolved_tickets[:20]  # send max 20 to stay within token limit
        ]
    )

    prompt = f"""You are a helpdesk assistant. A new ticket has been raised:

New Ticket Description:
\"\"\"{current_description}\"\"\"

Below are previously RESOLVED tickets. Identify which ones are SIMILAR (same root cause or issue type). 
Return at most 3 most similar ticket IDs.

Previously resolved tickets:
{tickets_text}

Return ONLY a JSON array of ticket ID numbers (integers). Example: [12, 7, 23]
If none are similar, return an empty array: []
No explanation, no markdown."""

    try:
        response = _client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
                max_output_tokens=50,
            ),
        )
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        ids = json.loads(raw)
        if not isinstance(ids, list):
            return []
        return [int(i) for i in ids if isinstance(i, (int, float))][:3]
    except Exception:
        return []


# ── 3. Draft Reply ─────────────────────────────────────────────────────────────
def draft_reply(ticket: dict, similar_resolved: list) -> str:
    """
    ticket: dict with title, description, department, urgency, status
    similar_resolved: list of dicts with title, description, comments (resolved tickets)
    Returns a drafted first reply string.
    """
    if not _is_available():
        return "Gemini API key not configured. Please add GEMINI_API_KEY to your .env file."

    similar_text = ""
    if similar_resolved:
        similar_text = "\n\nSimilar resolved tickets for context:\n" + "\n---\n".join(
            [
                f"Title: {t['title']}\nResolution: {t.get('resolution', t.get('description', ''))[:300]}"
                for t in similar_resolved[:3]
            ]
        )

    prompt = f"""You are a professional and empathetic support agent drafting a FIRST RESPONSE to an internal employee support ticket.

Ticket Details:
- Title: {ticket['title']}
- Department: {ticket['department']}
- Urgency: {ticket['urgency']}
- Description: {ticket['description']}
{similar_text}

Write a helpful, professional, and concise first response (3-5 sentences). 
- Acknowledge the issue
- Show empathy
- Mention next steps or expected timeline based on urgency
- If similar resolved tickets provide a solution, include a brief solution hint
- Do NOT use placeholders like [Name] or [Agent Name] — use generic "Hi there," or "Hello,"
- Keep it warm, human, and actionable
- Do NOT use markdown formatting in the reply itself

Write ONLY the reply text, nothing else."""

    try:
        response = _client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=300,
            ),
        )
        return response.text.strip()
    except Exception as e:
        return f"Could not generate draft: {str(e)}"
