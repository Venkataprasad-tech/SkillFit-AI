from __future__ import annotations

import asyncio
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from html import escape
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.admin import Admin
from app.models.candidate import Candidate
from app.models.evaluation import InterviewEvaluation
from app.models.interview import Interview
from app.models.result_delivery import CandidateReport, ResultEmailDelivery

TEMPLATE_VERSION = "stage-11-v1"


def validate_release(interview: Interview, evaluation: InterviewEvaluation | None) -> None:
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Only completed interviews can be released.")
    if evaluation is None or evaluation.status != "COMPLETED" or evaluation.overall_score is None:
        raise HTTPException(
            status_code=409,
            detail="A complete Stage 10 evaluation is required before releasing results.",
        )


def build_snapshot(interview: Interview, candidate: Candidate, evaluation: InterviewEvaluation) -> dict:
    """Use saved evaluation columns only. Deliberately excludes transcript/internal notes."""
    validate_release(interview, evaluation)
    dimensions = {
        "answer_correctness": evaluation.answer_correctness_score,
        "technical_knowledge": evaluation.technical_knowledge_score,
        "problem_solving_and_reasoning": evaluation.reasoning_score,
        "communication_clarity": evaluation.communication_score,
        "skill_and_role_alignment": evaluation.role_alignment_score,
    }
    return {
        "candidate_name": candidate.full_name,
        "job_role": interview.role,
        "interview_date": (interview.completed_at or interview.started_at or interview.created_at).isoformat(),
        "interview_status": interview.status,
        "evaluation_completion_status": evaluation.status,
        "overall_score": evaluation.overall_score,
        "skill_assessment": {key: score for key, score in dimensions.items() if score is not None},
        "strengths": list(evaluation.strengths or []),
        "improvement_areas": list(evaluation.suggested_improvements or []),
        "evaluation_summary": evaluation.summary,
    }


def report_response(report: CandidateReport) -> dict:
    return {
        "id": str(report.id), "interview_id": str(report.interview_id), "version": report.version,
        "approved_at": report.approved_at, "released_at": report.released_at, "report": report.snapshot,
    }


def delivery_response(delivery: ResultEmailDelivery | None) -> dict:
    if delivery is None:
        return {"status": "NOT_SENT"}
    return {
        "id": str(delivery.id), "status": delivery.status, "recipient_email": delivery.recipient_email,
        "template_version": delivery.template_version, "attempt_number": delivery.attempt_number,
        "sent_at": delivery.sent_at, "requested_at": delivery.requested_at,
        "provider_message_id": delivery.provider_message_id, "error_detail": delivery.error_detail,
    }


def _email_content(report: CandidateReport) -> tuple[str, str, str]:
    snapshot = report.snapshot
    link = f"{settings.frontend_url.rstrip('/')}/candidate/results/{report.interview_id}"
    next_steps = "Please sign in to view your interview performance report."
    subject = "Your SkillFit AI Interview Results Are Available"
    text = (
        f"Hello {snapshot['candidate_name']},\n\nYour interview results for {snapshot['job_role']} are available. "
        f"Your saved interview performance report is ready.\n\n{next_steps}\n\n"
        f"Sign in securely to view your report: {link}\n\nSkillFit AI Recruitment Team"
    )
    html = (
        f"<p>Hello {escape(snapshot['candidate_name'])},</p><p>Your interview results for "
        f"<strong>{escape(snapshot['job_role'])}</strong> are available.</p><p>Your saved interview performance report is ready.</p>"
        f"<p>{escape(next_steps)}</p><p><a href=\"{escape(link, quote=True)}\">View your secure report</a></p>"
        "<p>SkillFit AI Recruitment Team</p>"
    )
    return subject, text, html


def _smtp_send(subject: str, text: str, html: str, recipient: str) -> str | None:
    if not (settings.smtp_host and settings.smtp_from_email):
        raise RuntimeError("SMTP is not configured. Set SMTP_HOST and SMTP_FROM_EMAIL before sending results.")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    message["To"] = recipient
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password or "")
        server.send_message(message)
    return message.get("Message-ID")


async def latest_delivery(db: AsyncSession, report_id: UUID) -> ResultEmailDelivery | None:
    result = await db.execute(
        select(ResultEmailDelivery).where(ResultEmailDelivery.report_id == report_id)
        .order_by(ResultEmailDelivery.requested_at.desc()).limit(1)
    )
    return result.scalar_one_or_none()


async def send_report_email(
    db: AsyncSession, report: CandidateReport, candidate: Candidate, admin: Admin, *, resend: bool = False
) -> ResultEmailDelivery:
    if not candidate.is_verified:
        raise HTTPException(status_code=409, detail="The candidate email address is not verified.")
    previous = await latest_delivery(db, report.id)
    if previous and previous.status in {"PENDING", "SENDING"}:
        raise HTTPException(status_code=409, detail="A result email is already being sent.")
    if previous and previous.status == "SENT" and not resend:
        raise HTTPException(status_code=409, detail="Results have already been sent. Use the explicit resend action.")
    attempt = (previous.attempt_number if previous else 0) + 1
    delivery = ResultEmailDelivery(
        report_id=report.id, candidate_id=candidate.id, interview_id=report.interview_id,
        evaluation_id=report.evaluation_id, recipient_email=candidate.email, status="SENDING",
        template_version=TEMPLATE_VERSION, attempt_number=attempt, requested_by_admin_id=admin.id,
        requested_at=datetime.now(timezone.utc),
    )
    db.add(delivery)
    await db.commit()
    await db.refresh(delivery)
    try:
        subject, text, html = _email_content(report)
        delivery.provider_message_id = await asyncio.to_thread(_smtp_send, subject, text, html, candidate.email)
        delivery.status = "SENT"
        delivery.sent_at = datetime.now(timezone.utc)
        delivery.error_detail = None
    except Exception as exc:
        delivery.status = "FAILED"
        delivery.error_detail = str(exc)[:4000]
    await db.commit()
    await db.refresh(delivery)
    return delivery
