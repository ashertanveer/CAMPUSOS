"""Lightweight AI helpers for CAMPUSOS.

Uses OpenAI when OPENAI_API_KEY is configured, and automatically falls back
to deterministic local logic otherwise. LLM results are advisory: an authorized
faculty member must make all official decisions.

Quick start:
    from ai_engine import verify_application, answer_policy_question
    result = verify_application(request, student_record)
    answer = answer_policy_question("What attendance is required?")

Optional environment settings: OPENAI_API_KEY, OPENAI_MODEL,
CAMPUSOS_POLICY_FILE. In Streamlit, secrets may also provide OPENAI_API_KEY.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any


DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_POLICY_FILE = Path(__file__).with_name("university_policies.txt")
_client = None
_client_checked = False


def _api_key() -> str | None:
    """Read an API key from the environment or Streamlit secrets, if available."""
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return key.strip() or None
    try:
        import streamlit as st

        value = st.secrets.get("OPENAI_API_KEY")
        return str(value).strip() if value else None
    except Exception:
        # Streamlit may not be installed or running in this process.
        return None


def _get_client():
    """Return an OpenAI client when configured; otherwise return None."""
    global _client, _client_checked
    if _client_checked:
        return _client
    _client_checked = True
    key = _api_key()
    if not key:
        return None
    try:
        from openai import OpenAI

        _client = OpenAI(api_key=key, timeout=20.0, max_retries=1)
    except Exception:
        # Missing package or invalid local client setup should not break demo mode.
        _client = None
    return _client


def ai_mode() -> str:
    """Report whether this process can use the configured LLM integration."""
    return "online" if _get_client() is not None else "demo/offline"


def _chat(system_prompt: str, user_prompt: str) -> str | None:
    """Make one bounded API call. Return None on any provider/network failure."""
    client = _get_client()
    if client is None:
        return None
    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", DEFAULT_MODEL),
            temperature=0.2,
            max_tokens=500,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content
        return content.strip() if content else None
    except Exception:
        # Offline, quota, key, and transient API errors all use local fallback.
        return None


def _as_float(record: dict[str, Any], key: str) -> float | None:
    value = record.get(key)
    try:
        return float(value) if value is not None and value != "" else None
    except (TypeError, ValueError):
        return None


def verify_application(
    request: dict[str, Any],
    student_record: dict[str, Any],
) -> dict[str, Any]:
    """Assess an application using student records and produce an admin summary.

    Expected request keys include document_type (or request_type), purpose, and
    optionally application_text. Student keys include cgpa, attendance_pct,
    dues_status, and optionally full_name/registration_number.

    Returns a dictionary with priority, recommendation, score, anomalies,
    admin_summary, and mode. The recommendation is advisory, never an approval.
    """
    cgpa = _as_float(student_record, "cgpa")
    attendance = _as_float(student_record, "attendance_pct")
    dues = str(student_record.get("dues_status") or "Unknown")
    doc_type = str(request.get("document_type") or request.get("request_type") or "Application")
    purpose = str(request.get("purpose") or "Not provided").strip()
    application_text = str(request.get("application_text") or "").strip()

    anomalies: list[str] = []
    if cgpa is None:
        anomalies.append("CGPA is missing or invalid; verify the student record.")
    elif not 0 <= cgpa <= 4:
        anomalies.append("CGPA is outside the expected 0.00–4.00 range.")
    if attendance is None:
        anomalies.append("Attendance is missing; verify the student record.")
    elif not 0 <= attendance <= 100:
        anomalies.append("Attendance is outside the expected 0–100% range.")
    if dues.lower() not in {"clear", "outstanding"}:
        anomalies.append("Dues status is missing or unrecognized; confirm with Accounts.")
    elif dues.lower() == "outstanding":
        anomalies.append("Student record shows outstanding dues.")
    if not purpose or purpose == "Not provided":
        anomalies.append("Application purpose was not provided.")
    if len(application_text) > 5000:
        anomalies.append("Application text is unusually long; review for irrelevant or pasted content.")

    # Transparent score used to prioritize review, not to decide eligibility.
    components: list[tuple[float, float]] = []
    if cgpa is not None and 0 <= cgpa <= 4:
        components.append((cgpa / 4 * 100, 0.40))
    if attendance is not None and 0 <= attendance <= 100:
        components.append((attendance, 0.40))
    if dues.lower() in {"clear", "outstanding"}:
        components.append((100.0 if dues.lower() == "clear" else 0.0, 0.20))
    score = round(sum(value * weight for value, weight in components) / sum(weight for _, weight in components), 1) if components else 0.0

    if anomalies or score < 60:
        priority, recommendation = "High", "Manual review required"
    elif score >= 85:
        priority, recommendation = "Normal", "Likely eligible; verify documents"
    else:
        priority, recommendation = "Normal", "Review record and policy before deciding"

    # Always construct a useful local summary first. It remains available if the
    # model is unavailable or returns an unusable response.
    student_name = str(student_record.get("full_name") or "Student")
    facts = [
        f"{student_name} submitted a {doc_type.lower()} request for: {purpose}.",
        f"Record: CGPA {cgpa if cgpa is not None else 'not available'}/4.00; "
        f"attendance {attendance if attendance is not None else 'not available'}%; dues {dues}.",
        f"Rule-based review score: {score}/100. Recommendation: {recommendation.lower()}.",
    ]
    summary = " ".join(facts)
    mode = "demo/offline"

    llm_text = _chat(
        "You assist university staff with administrative triage. Use only the supplied facts. "
        "Do not invent policy, student data, or evidence. Do not make an official decision. "
        "Write a concise professional admin summary, mention anomalies, and label the recommendation advisory.",
        f"Request type: {doc_type}\nPurpose: {purpose}\nApplication text: {application_text[:5000]}\n"
        f"Student record: CGPA={cgpa}; attendance_pct={attendance}; dues_status={dues}\n"
        f"Calculated score={score}; priority={priority}; recommendation={recommendation}\n"
        f"Anomalies={anomalies}",
    )
    if llm_text:
        summary = llm_text
        mode = "openai"

    return {
        "priority": priority,
        "recommendation": recommendation,
        "eligibility_score": score,
        "anomalies": anomalies,
        "admin_summary": summary,
        "mode": mode,
        "advisory_only": True,
    }


def _load_policies() -> list[tuple[str, str]]:
    """Load named sections from the plain-text policy knowledge base."""
    policy_path = Path(os.getenv("CAMPUSOS_POLICY_FILE", str(DEFAULT_POLICY_FILE)))
    try:
        raw = policy_path.read_text(encoding="utf-8")
    except OSError:
        return []
    sections: list[tuple[str, str]] = []
    current_title: str | None = None
    current_lines: list[str] = []
    for line in raw.splitlines():
        match = re.match(r"^\[([^]]+)\]\s*$", line.strip())
        if match:
            if current_title and current_lines:
                sections.append((current_title, " ".join(current_lines).strip()))
            current_title, current_lines = match.group(1).strip(), []
        elif current_title and line.strip() and not line.lstrip().startswith("#"):
            current_lines.append(line.strip())
    if current_title and current_lines:
        sections.append((current_title, " ".join(current_lines).strip()))
    return sections


def _tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if len(word) > 2}


def _relevant_policies(question: str, sections: list[tuple[str, str]], limit: int = 3) -> list[tuple[str, str]]:
    question_tokens = _tokens(question)
    ranked = []
    for title, body in sections:
        section_tokens = _tokens(title + " " + body)
        overlap = len(question_tokens & section_tokens)
        if overlap:
            ranked.append((overlap, title, body))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [(title, body) for _, title, body in ranked[:limit]]


def answer_policy_question(question: str) -> dict[str, Any]:
    """Answer strictly from matching policy sections, or abstain.

    Returns {answer, sources, mode}. No relevant policy text means an explicit
    refusal to guess. The chatbot content is a sample and should be replaced
    with policies approved by the university before real use.
    """
    question = question.strip()
    if not question:
        return {"answer": "Please enter a policy question.", "sources": [], "mode": "demo/offline"}
    sections = _load_policies()
    matches = _relevant_policies(question, sections)
    if not matches:
        return {
            "answer": "I couldn't find that in the available university policy notes. Please check with the relevant university office.",
            "sources": [],
            "mode": "demo/offline" if ai_mode() == "demo/offline" else "openai",
        }

    context = "\n\n".join(f"[{title}] {body}" for title, body in matches)
    # Local mode quotes only retrieved policy text, avoiding unsupported claims.
    answer = "Based on the available policy notes: " + " ".join(f"[{title}] {body}" for title, body in matches)
    mode = "demo/offline"
    llm_answer = _chat(
        "You are a university policy Q&A assistant. Answer only using the provided policy excerpts. "
        "If the excerpts do not answer the question, say that the notes do not specify and direct the user "
        "to the relevant university office. Never add general knowledge or infer unstated rules. "
        "Cite each claim with its section name in square brackets.",
        f"Question: {question}\n\nPolicy excerpts (the only allowed source):\n{context}",
    )
    if llm_answer:
        answer, mode = llm_answer, "openai"
    return {"answer": answer, "sources": [title for title, _ in matches], "mode": mode}
