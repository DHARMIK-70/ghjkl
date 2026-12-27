"""Quiz selection, answer-secrecy serialization, and idempotent server-side grading."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.models.learning import (
    LearnQuestion,
    LearnQuestionOption,
    LearnQuiz,
    LearnQuizAnswer,
    LearnQuizAttempt,
    LearnTopicScore,
)
from backend.schemas.learning import QuizSubmitRequest
from backend.services.score_service import (
    award_achievement_if_new,
    recompute_knowledge_scores,
    update_ist_streak,
)
from backend.utils.decimal_math import HUNDRED, round_rate
from backend.utils.ist_time import ist_today, to_ist_iso


def serialize_quiz_for_player(quiz: LearnQuiz, language: str = "en") -> Dict[str, Any]:
    """Serialize quiz for client play WITHOUT ever exposing correct answers or explanations."""
    title = getattr(quiz, f"title_{language}", quiz.title_en)
    questions_out = []
    for q in quiz.questions:
        prompt = getattr(q, f"prompt_{language}", q.prompt_en)
        options_out = [
            {
                "id": opt.id,
                "option_order": opt.option_order,
                "label": getattr(opt, f"label_{language}", opt.label_en),
            }
            for opt in q.options
        ]
        questions_out.append(
            {
                "id": q.id,
                "topic_id": q.topic_id,
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "question_order": q.question_order,
                "prompt": prompt,
                "options": options_out,
                "related_lesson_slug": q.related_lesson_slug,
                "related_calculator": q.related_calculator,
            }
        )

    return {
        "id": quiz.id,
        "slug": quiz.slug,
        "quiz_type": quiz.quiz_type,
        "topic_id": quiz.topic_id,
        "difficulty": quiz.difficulty,
        "title": title,
        "time_limit_seconds": quiz.time_limit_seconds,
        "article_id": quiz.article_id,
        "source_version_ref": quiz.source_version_ref,
        "review_status": quiz.review_status,
        "total_questions": len(questions_out),
        "ist_date": ist_today().isoformat(),
        "questions": questions_out,
    }


def get_daily_quiz(db: Session, language: str = "en") -> Optional[Dict[str, Any]]:
    """Select daily quiz deterministically based on IST calendar date rollover."""
    daily_quizzes = list(
        db.scalars(
            select(LearnQuiz)
            .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
            .where(LearnQuiz.quiz_type == "daily")
            .order_by(LearnQuiz.id)
        )
    )
    if not daily_quizzes:
        daily_quizzes = list(
            db.scalars(
                select(LearnQuiz)
                .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
                .order_by(LearnQuiz.id)
            )
        )
    if not daily_quizzes:
        return None
    idx = ist_today().toordinal() % len(daily_quizzes)
    return serialize_quiz_for_player(daily_quizzes[idx], language=language)


def get_topic_quiz(
    db: Session,
    topic: str,
    language: str = "en",
    quiz_type: Optional[str] = None,
    difficulty: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Fetch a quiz matching a topic identifier (and optional quiz_type/difficulty)."""
    stmt = (
        select(LearnQuiz)
        .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
        .where(LearnQuiz.topic_id == topic)
    )
    if quiz_type:
        stmt = stmt.where(LearnQuiz.quiz_type == quiz_type)
    if difficulty:
        stmt = stmt.where(LearnQuiz.difficulty == difficulty)
    quiz = db.scalar(stmt.order_by(LearnQuiz.id))
    if quiz is None and (quiz_type or difficulty):
        quiz = db.scalar(
            select(LearnQuiz)
            .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
            .where(LearnQuiz.topic_id == topic)
            .order_by(LearnQuiz.id)
        )
    if quiz is None:
        return None
    return serialize_quiz_for_player(quiz, language=language)


def _format_attempt_breakdown(
    db: Session, attempt: LearnQuizAttempt, quiz: LearnQuiz, language: str, duplicate: bool, xp_now: int
) -> Dict[str, Any]:
    """Build post-submission graded review with explanations, mistakes, and links."""
    answers_by_q = {a.question_id: a for a in attempt.answers}
    review_items = []
    mistakes = []

    for q in quiz.questions:
        ans = answers_by_q.get(q.id)
        correct_opt = next((o for o in q.options if o.is_correct), None)
        selected_opt = next((o for o in q.options if ans and o.id == ans.selected_option_id), None)
        explanation = getattr(q, f"explanation_{language}", q.explanation_en)
        is_ok = bool(ans and ans.is_correct)
        item = {
            "question_id": q.id,
            "prompt": getattr(q, f"prompt_{language}", q.prompt_en),
            "selected_option_id": selected_opt.id if selected_opt else None,
            "selected_label": getattr(selected_opt, f"label_{language}", selected_opt.label_en)
            if selected_opt
            else None,
            "correct_option_id": correct_opt.id if correct_opt else None,
            "correct_label": getattr(correct_opt, f"label_{language}", correct_opt.label_en)
            if correct_opt
            else None,
            "is_correct": is_ok,
            "explanation": explanation,
            "related_lesson_slug": q.related_lesson_slug,
            "related_calculator": q.related_calculator,
            "source_ref": q.source_ref,
        }
        review_items.append(item)
        if not is_ok:
            mistakes.append(item)

    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz.id,
        "quiz_slug": quiz.slug,
        "topic_id": quiz.topic_id,
        "article_id": quiz.article_id,
        "duplicate_submission": duplicate,
        "is_first_attempt": attempt.is_first_attempt,
        "is_practice": attempt.is_practice,
        "total_questions": attempt.total_questions,
        "correct_count": attempt.correct_count,
        "score_percent": float(attempt.score_percent),
        "xp_awarded_now": xp_now,
        "total_attempt_xp": attempt.xp_awarded,
        "ist_attempt_date": attempt.ist_attempt_date.isoformat(),
        "submitted_at_ist": to_ist_iso(attempt.submitted_at),
        "review": review_items,
        "mistakes": mistakes,
        "related_article_url": f"/news/{quiz.article_id}" if quiz.article_id else None,
        "related_lesson_route": f"/learn/{quiz.topic_id}",
    }


def submit_quiz(
    db: Session,
    user_id: int,
    payload: QuizSubmitRequest,
    language: str = "en",
) -> Dict[str, Any]:
    """Grade quiz submission idempotently on the server and update scores/streaks/XP."""
    quiz = db.scalar(
        select(LearnQuiz)
        .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
        .where(LearnQuiz.id == payload.quiz_id)
    )
    if quiz is None:
        raise ValueError("Quiz not found.")

    # Idempotency check: duplicate submissions return original result with 0 extra XP
    existing_attempt = db.scalar(
        select(LearnQuizAttempt)
        .options(selectinload(LearnQuizAttempt.answers))
        .where(
            LearnQuizAttempt.user_id == user_id,
            LearnQuizAttempt.idempotency_key == payload.idempotency_key,
        )
    )
    if existing_attempt is not None:
        return _format_attempt_breakdown(db, existing_attempt, quiz, language, duplicate=True, xp_now=0)

    question_map = {q.id: q for q in quiz.questions}
    if not question_map:
        raise ValueError("Quiz has no questions.")

    # Determine first-attempt vs practice strictly on the server
    prior_attempts = (
        db.scalar(
            select(func.count(LearnQuizAttempt.id)).where(
                LearnQuizAttempt.user_id == user_id,
                LearnQuizAttempt.quiz_id == quiz.id,
            )
        )
        or 0
    )
    is_first = (prior_attempts == 0) and (not payload.is_practice)
    is_practice = not is_first

    seen_q_ids = set()
    graded_answers: List[Dict[str, Any]] = []
    correct_count = 0

    for ans in payload.answers:
        if ans.question_id in seen_q_ids:
            raise ValueError(f"Duplicate answer for question {ans.question_id}.")
        seen_q_ids.add(ans.question_id)

        q = question_map.get(ans.question_id)
        if q is None:
            raise ValueError(f"Question {ans.question_id} does not belong to quiz {quiz.id}.")

        opt = next((o for o in q.options if o.id == ans.selected_option_id), None)
        if opt is None:
            raise ValueError(f"Option {ans.selected_option_id} does not belong to question {q.id}.")

        is_ok = bool(opt.is_correct)
        if is_ok:
            correct_count += 1
        graded_answers.append({"question_id": q.id, "selected_option_id": opt.id, "is_correct": is_ok, "topic_id": q.topic_id})

    total_q = len(quiz.questions)
    score_pct = round_rate((Decimal(correct_count) / Decimal(total_q)) * HUNDRED)

    # Prevent duplicate XP: only first attempts earn quiz XP
    xp_now = (correct_count * 10 + (20 if correct_count == total_q else 0)) if is_first else 0

    attempt = LearnQuizAttempt(
        user_id=user_id,
        quiz_id=quiz.id,
        topic_id=quiz.topic_id,
        idempotency_key=payload.idempotency_key,
        is_first_attempt=is_first,
        is_practice=is_practice,
        total_questions=total_q,
        correct_count=correct_count,
        score_percent=score_pct,
        xp_awarded=xp_now,
        duration_seconds=payload.duration_seconds,
        ist_attempt_date=ist_today(),
    )
    db.add(attempt)
    db.flush()

    for ga in graded_answers:
        db.add(
            LearnQuizAnswer(
                attempt_id=attempt.id,
                question_id=ga["question_id"],
                selected_option_id=ga["selected_option_id"],
                is_correct=ga["is_correct"],
            )
        )

    # Update topic score table distinguishing first attempt vs practice
    ts = db.scalar(
        select(LearnTopicScore).where(
            LearnTopicScore.user_id == user_id,
            LearnTopicScore.topic_id == quiz.topic_id,
        )
    )
    if ts is None:
        ts = LearnTopicScore(user_id=user_id, topic_id=quiz.topic_id)
        db.add(ts)
        db.flush()

    if is_first:
        ts.first_attempt_total += total_q
        ts.first_attempt_correct += correct_count
    else:
        ts.practice_total += total_q
        ts.practice_correct += correct_count

    update_ist_streak(db, user_id)
    if is_first:
        b1 = award_achievement_if_new(db, user_id, "first_quiz")
        if b1:
            xp_now += b1["xp_reward"]
        if correct_count == total_q:
            b2 = award_achievement_if_new(db, user_id, "perfect_quiz")
            if b2:
                xp_now += b2["xp_reward"]

    recompute_knowledge_scores(db, user_id, xp_delta=xp_now)
    db.commit()
    db.refresh(attempt)

    return _format_attempt_breakdown(db, attempt, quiz, language, duplicate=False, xp_now=xp_now)
