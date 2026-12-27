"""Quiz, News-to-Quiz, Attempt History, and Opt-In Leaderboard routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings, get_settings
from backend.database import get_db
from backend.models.learning import LearnKnowledgeScore, LearnQuiz, LearnQuizAttempt, LearnStreak
from backend.schemas.learning import (
    LeaderboardPreferenceRequest,
    NewsQuizGenerateRequest,
    QuizSubmitRequest,
)
from backend.services.auth_service import AuthenticatedUser, get_current_user, get_optional_user
from backend.services.news_quiz_service import create_or_get_news_quiz
from backend.services.quiz_service import get_daily_quiz, get_topic_quiz, submit_quiz
from backend.utils.ist_time import to_ist_iso
from backend.utils.response import error_response, success_response

router = APIRouter(tags=["Quiz & Gamification"])


@router.get("/quiz/daily")
def fetch_daily_quiz(
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    db: Session = Depends(get_db),
):
    """Return today's daily quiz (IST rollover) without revealing correct answers."""
    quiz = get_daily_quiz(db, language=language)
    if quiz is None:
        return error_response(code="QUIZ_NOT_FOUND", message="No daily quiz configured.", status_code=404)
    return success_response(data=quiz, message="Daily quiz loaded")


@router.get("/quiz/topic/{topic}")
def fetch_topic_quiz(
    topic: str,
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    quiz_type: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return topic quiz without revealing answers or explanations."""
    quiz = get_topic_quiz(db, topic=topic, language=language, quiz_type=quiz_type, difficulty=difficulty)
    if quiz is None:
        return error_response(
            code="QUIZ_NOT_FOUND",
            message=f"No quiz found for topic '{topic}'.",
            status_code=404,
        )
    return success_response(data=quiz, message="Topic quiz loaded")


@router.post("/quiz/news/{article_id}")
async def post_news_quiz(
    article_id: int,
    payload: Optional[NewsQuizGenerateRequest] = None,
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_user),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
):
    """Build grounded 3-5 question quiz from Member 2 /news/{id}/facts."""
    req = payload or NewsQuizGenerateRequest(language=language)
    eff_lang = req.language or language
    result = await create_or_get_news_quiz(
        db=db,
        article_id=article_id,
        settings=settings,
        language=eff_lang,
        use_ai_wording=req.use_ai_wording,
        bearer_token=user.raw_token if user else None,
    )
    return success_response(
        data=result,
        message="News quiz prepared",
        meta={"demo": bool(result.get("is_demo", False))},
    )


@router.post("/quiz/submit")
def post_submit_quiz(
    payload: QuizSubmitRequest,
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Grade quiz answers server-side with idempotent XP protection."""
    try:
        result = submit_quiz(db=db, user_id=user.id, payload=payload, language=language)
        return success_response(data=result, message="Quiz graded")
    except ValueError as exc:
        return error_response(code="VALIDATION_ERROR", message=str(exc), status_code=422)


@router.get("/quiz/history")
def get_quiz_history(
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return authenticated user's quiz attempt history."""
    rows = db.execute(
        select(LearnQuizAttempt, LearnQuiz)
        .join(LearnQuiz, LearnQuizAttempt.quiz_id == LearnQuiz.id)
        .where(LearnQuizAttempt.user_id == user.id)
        .order_by(LearnQuizAttempt.submitted_at.desc())
    ).all()
    attempts = [
        {
            "attempt_id": att.id,
            "quiz_id": att.quiz_id,
            "quiz_title": q.title_en,
            "topic_id": att.topic_id,
            "is_first_attempt": att.is_first_attempt,
            "is_practice": att.is_practice,
            "correct_count": att.correct_count,
            "total_questions": att.total_questions,
            "score_percent": float(att.score_percent),
            "xp_awarded": att.xp_awarded,
            "ist_attempt_date": att.ist_attempt_date.isoformat(),
            "submitted_at_ist": to_ist_iso(att.submitted_at),
        }
        for att, q in rows
    ]
    return success_response(data={"attempts": attempts}, message="Quiz history fetched")


@router.get("/quiz/leaderboard")
def get_leaderboard(
    user: Optional[AuthenticatedUser] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Return opt-in XP leaderboard (only learners who explicitly opted in)."""
    rows = db.execute(
        select(LearnStreak, LearnKnowledgeScore)
        .join(LearnKnowledgeScore, LearnStreak.user_id == LearnKnowledgeScore.user_id)
        .where(LearnStreak.leaderboard_opt_in.is_(True))
        .order_by(LearnKnowledgeScore.total_xp.desc(), LearnStreak.current_streak.desc())
        .limit(20)
    ).all()
    entries = [
        {
            "rank": idx,
            "learner_label": f"Learner #{st.user_id}",
            "is_you": bool(user and st.user_id == user.id),
            "total_xp": ks.total_xp,
            "current_streak": st.current_streak,
            "overall_score": float(ks.overall_score),
        }
        for idx, (st, ks) in enumerate(rows, start=1)
    ]
    return success_response(data={"entries": entries}, message="Opt-in leaderboard fetched")


@router.post("/quiz/leaderboard/preference")
def set_leaderboard_preference(
    payload: LeaderboardPreferenceRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    streak = db.scalar(select(LearnStreak).where(LearnStreak.user_id == user.id))
    if streak is None:
        streak = LearnStreak(user_id=user.id, leaderboard_opt_in=payload.opt_in)
        db.add(streak)
    else:
        streak.leaderboard_opt_in = payload.opt_in
    db.commit()
    return success_response(
        data={"leaderboard_opt_in": streak.leaderboard_opt_in},
        message="Leaderboard preference updated",
    )
