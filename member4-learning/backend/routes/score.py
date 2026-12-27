"""Knowledge Score, Progress, and Recommendations routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings, get_settings
from backend.database import get_db
from backend.models.learning import LearnCompletionCertificate, LearnUserProgress
from backend.services.auth_service import AuthenticatedUser, fetch_core_profile, get_current_user
from backend.services.score_service import build_recommendations, get_knowledge_score_summary
from backend.utils.ist_time import to_ist_iso
from backend.utils.response import success_response

router = APIRouter(tags=["Knowledge Score & Progress"])


@router.get("/score")
def get_score(
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return user's overall educational score, topic breakdown, unassessed topics, and badges."""
    data = get_knowledge_score_summary(db, user.id, language=language)
    return success_response(data=data, message="Knowledge score calculated")


@router.get("/progress")
def get_progress(
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return user's lesson completion records and earned certificates."""
    prog_rows = list(
        db.scalars(select(LearnUserProgress).where(LearnUserProgress.user_id == user.id))
    )
    certs = list(
        db.scalars(
            select(LearnCompletionCertificate).where(LearnCompletionCertificate.user_id == user.id)
        )
    )
    summary = get_knowledge_score_summary(db, user.id, language=language)
    return success_response(
        data={
            "overall_score": summary["overall_score"],
            "total_xp": summary["total_xp"],
            "current_streak": summary["current_streak"],
            "longest_streak": summary["longest_streak"],
            "completed_lessons": summary["completed_lessons"],
            "total_lessons": summary["total_lessons"],
            "lesson_records": [
                {
                    "lesson_id": p.lesson_id,
                    "status": p.status,
                    "progress_percent": p.progress_percent,
                    "completed_at": to_ist_iso(p.completed_at),
                }
                for p in prog_rows
            ],
            "certificates": [
                {
                    "course_id": c.course_id,
                    "certificate_code": c.certificate_code,
                    "learner_name": c.learner_name,
                    "issued_at": to_ist_iso(c.issued_at),
                }
                for c in certs
            ],
        },
        message="Learning progress retrieved",
    )


@router.get("/recommendations")
async def get_recommendations(
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
):
    """Return personalized weak-topic, unfinished-lesson, and profile-aligned recommendations."""
    profile = await fetch_core_profile(user, settings)
    data = build_recommendations(db, user.id, profile=profile, language=language)
    return success_response(data=data, message="Recommendations generated")
