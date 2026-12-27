"""Learning Dashboard summary endpoint for Member 1 shell."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.learning import (
    LearnDailyFact,
    LearnKnowledgeScore,
    LearnLesson,
    LearnLessonTranslation,
    LearnStreak,
    LearnUserProgress,
)
from backend.services.auth_service import AuthenticatedUser, get_optional_user
from backend.utils.ist_time import ist_today
from backend.utils.response import success_response

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard")
async def get_learning_dashboard(
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Return Learning Dashboard keys: knowledge_score, completed_lessons, streak, daily_fact, continue_learning, recommended_lesson."""
    facts = list(
        db.scalars(select(LearnDailyFact).order_by(LearnDailyFact.display_order, LearnDailyFact.id))
    )
    daily_fact = None
    if facts:
        picked = facts[ist_today().toordinal() % len(facts)]
        daily_fact = {
            "id": picked.id,
            "topic_id": picked.topic_id,
            "fact": getattr(picked, f"fact_{language}", picked.fact_en),
            "source_ref": picked.source_ref,
        }

    # Default recommended lesson (interest_rates for shared demo scenario)
    rec_row = db.execute(
        select(LearnLesson, LearnLessonTranslation)
        .join(LearnLessonTranslation, LearnLesson.id == LearnLessonTranslation.lesson_id)
        .where(
            LearnLesson.is_published.is_(True),
            LearnLessonTranslation.language == language,
        )
        .order_by(LearnLesson.id)
    ).first()

    recommended_lesson = (
        {
            "lesson_id": rec_row[0].id,
            "slug": rec_row[0].slug,
            "topic_id": rec_row[0].topic_id,
            "title": rec_row[1].title,
            "reading_minutes": rec_row[0].reading_minutes,
            "route": f"/learn/{rec_row[0].topic_id}",
        }
        if rec_row
        else None
    )

    if user is None:
        return success_response(
            data={
                "knowledge_score": None,
                "completed_lessons": 0,
                "streak": 0,
                "daily_fact": daily_fact,
                "continue_learning": None,
                "recommended_lesson": recommended_lesson,
            },
            message="Learning dashboard loaded",
            meta={"demo": False, "authenticated": False},
        )

    ks = db.scalar(select(LearnKnowledgeScore).where(LearnKnowledgeScore.user_id == user.id))
    streak = db.scalar(select(LearnStreak).where(LearnStreak.user_id == user.id))
    completed_ids = set(
        db.scalars(
            select(LearnUserProgress.lesson_id).where(
                LearnUserProgress.user_id == user.id,
                LearnUserProgress.status == "completed",
            )
        )
    )

    in_prog_row = db.execute(
        select(LearnUserProgress, LearnLesson, LearnLessonTranslation)
        .join(LearnLesson, LearnUserProgress.lesson_id == LearnLesson.id)
        .join(LearnLessonTranslation, LearnLesson.id == LearnLessonTranslation.lesson_id)
        .where(
            LearnUserProgress.user_id == user.id,
            LearnUserProgress.status == "in_progress",
            LearnLessonTranslation.language == language,
        )
        .order_by(LearnUserProgress.updated_at.desc())
    ).first()

    continue_learning = (
        {
            "lesson_id": in_prog_row[1].id,
            "slug": in_prog_row[1].slug,
            "topic_id": in_prog_row[1].topic_id,
            "title": in_prog_row[2].title,
            "progress_percent": in_prog_row[0].progress_percent,
            "route": f"/learn/{in_prog_row[1].topic_id}",
        }
        if in_prog_row
        else None
    )

    # First uncompleted lesson as recommended
    all_lessons = db.execute(
        select(LearnLesson, LearnLessonTranslation)
        .join(LearnLessonTranslation, LearnLesson.id == LearnLessonTranslation.lesson_id)
        .where(
            LearnLesson.is_published.is_(True),
            LearnLessonTranslation.language == language,
        )
        .order_by(LearnLesson.id)
    ).all()
    for lsn, tr in all_lessons:
        if lsn.id not in completed_ids:
            recommended_lesson = {
                "lesson_id": lsn.id,
                "slug": lsn.slug,
                "topic_id": lsn.topic_id,
                "title": tr.title,
                "reading_minutes": lsn.reading_minutes,
                "route": f"/learn/{lsn.topic_id}",
            }
            break

    return success_response(
        data={
            "knowledge_score": float(ks.overall_score) if ks else 0.0,
            "completed_lessons": len(completed_ids),
            "streak": streak.current_streak if streak else 0,
            "daily_fact": daily_fact,
            "continue_learning": continue_learning,
            "recommended_lesson": recommended_lesson,
        },
        message="Learning dashboard loaded",
        meta={"demo": user.is_demo, "authenticated": True},
    )
