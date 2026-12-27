"""Learning Zone service: courses, chapters, lessons, completion, bookmarks, and certificates."""

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.learning import (
    LearnChapter,
    LearnCompletionCertificate,
    LearnCourse,
    LearnLesson,
    LearnLessonTranslation,
    LearnSavedLesson,
    LearnUserProgress,
)
from backend.repositories import learning_repo
from backend.services.score_service import (
    award_achievement_if_new,
    recompute_knowledge_scores,
    update_ist_streak,
)
from backend.utils.ist_time import to_ist_iso, utc_now


def _pick_translation(translations: List[LearnLessonTranslation], lang: str) -> Optional[LearnLessonTranslation]:
    by_lang = {t.language: t for t in translations}
    return by_lang.get(lang) or by_lang.get("en") or (translations[0] if translations else None)


def list_courses_payload(
    db: Session,
    language: str = "en",
    topic_id: Optional[str] = None,
    level: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Return categories and courses with completion counts for the requested language."""
    categories = learning_repo.list_categories(db)
    courses = learning_repo.list_courses(db, topic_id=topic_id, level=level, category_slug=category, search=search)
    progress_map = learning_repo.get_user_progress_map(db, user_id) if user_id else {}

    cat_list = [
        {
            "id": c.id,
            "slug": c.slug,
            "topic_id": c.topic_id,
            "title": getattr(c, f"title_{language}", c.title_en),
            "title_en": c.title_en,
            "description": c.description_en,
            "icon": c.icon,
        }
        for c in categories
    ]

    course_list = []
    for c in courses:
        lesson_ids = [lsn.id for ch in c.chapters for lsn in ch.lessons if lsn.is_published]
        completed = sum(
            1 for lid in lesson_ids if lid in progress_map and progress_map[lid].status == "completed"
        )
        course_list.append(
            {
                "id": c.id,
                "slug": c.slug,
                "topic_id": c.topic_id,
                "category_slug": c.category.slug if c.category else None,
                "category_title": getattr(c.category, f"title_{language}", c.category.title_en) if c.category else None,
                "level": c.level,
                "title": getattr(c, f"title_{language}", c.title_en),
                "summary": c.summary_en,
                "estimated_minutes": c.estimated_minutes,
                "total_lessons": len(lesson_ids),
                "completed_lessons": completed,
                "progress_percent": round((completed / len(lesson_ids)) * 100) if lesson_ids else 0,
                "review_status": c.review_status,
            }
        )

    return {"categories": cat_list, "courses": course_list}


def get_course_detail_payload(
    db: Session, identifier: str, language: str = "en", user_id: Optional[int] = None
) -> Optional[Dict[str, Any]]:
    """Return full course outline with chapters, lessons, user progress, and certificate status."""
    course = learning_repo.get_course_by_id_or_slug(db, identifier)
    if course is None:
        return None
    progress_map = learning_repo.get_user_progress_map(db, user_id) if user_id else {}

    chapters_payload = []
    total_lessons = 0
    completed_lessons = 0

    for ch in course.chapters:
        lessons_payload = []
        for lsn in ch.lessons:
            if not lsn.is_published:
                continue
            total_lessons += 1
            tr = _pick_translation(lsn.translations, language)
            prog = progress_map.get(lsn.id)
            is_done = prog is not None and prog.status == "completed"
            if is_done:
                completed_lessons += 1
            lessons_payload.append(
                {
                    "id": lsn.id,
                    "slug": lsn.slug,
                    "topic_id": lsn.topic_id,
                    "difficulty": lsn.difficulty,
                    "reading_minutes": lsn.reading_minutes,
                    "title": tr.title if tr else lsn.slug,
                    "summary": tr.summary if tr else "",
                    "related_calculator": lsn.related_calculator,
                    "review_status": lsn.review_status,
                    "translation_review_status": tr.review_status if tr else "unreviewed",
                    "completed": is_done,
                    "progress_percent": prog.progress_percent if prog else 0,
                }
            )
        chapters_payload.append(
            {
                "id": ch.id,
                "chapter_order": ch.chapter_order,
                "title": getattr(ch, f"title_{language}", ch.title_en),
                "lessons": lessons_payload,
            }
        )

    cert = (
        db.scalar(
            select(LearnCompletionCertificate).where(
                LearnCompletionCertificate.user_id == user_id,
                LearnCompletionCertificate.course_id == course.id,
            )
        )
        if user_id
        else None
    )

    return {
        "id": course.id,
        "slug": course.slug,
        "topic_id": course.topic_id,
        "level": course.level,
        "title": getattr(course, f"title_{language}", course.title_en),
        "summary": course.summary_en,
        "estimated_minutes": course.estimated_minutes,
        "review_status": course.review_status,
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "progress_percent": round((completed_lessons / total_lessons) * 100) if total_lessons else 0,
        "certificate": (
            {
                "certificate_code": cert.certificate_code,
                "learner_name": cert.learner_name,
                "issued_at": to_ist_iso(cert.issued_at),
            }
            if cert
            else None
        ),
        "chapters": chapters_payload,
    }


def get_lesson_detail_payload(
    db: Session, identifier: str, language: str = "en", user_id: Optional[int] = None
) -> Optional[Dict[str, Any]]:
    """Return full lesson reader payload in requested language with fallback & progress."""
    lsn = learning_repo.get_lesson_by_id_or_slug(db, identifier)
    if lsn is None:
        return None
    tr = _pick_translation(lsn.translations, language)
    prog = (
        db.scalar(
            select(LearnUserProgress).where(
                LearnUserProgress.user_id == user_id,
                LearnUserProgress.lesson_id == lsn.id,
            )
        )
        if user_id
        else None
    )
    bookmarked = (
        db.scalar(
            select(LearnSavedLesson).where(
                LearnSavedLesson.user_id == user_id,
                LearnSavedLesson.lesson_id == lsn.id,
            )
        )
        is not None
        if user_id
        else False
    )

    return {
        "id": lsn.id,
        "slug": lsn.slug,
        "topic_id": lsn.topic_id,
        "difficulty": lsn.difficulty,
        "reading_minutes": lsn.reading_minutes,
        "course_id": lsn.chapter.course.id if lsn.chapter and lsn.chapter.course else None,
        "course_slug": lsn.chapter.course.slug if lsn.chapter and lsn.chapter.course else None,
        "course_title": getattr(lsn.chapter.course, f"title_{language}", lsn.chapter.course.title_en)
        if lsn.chapter and lsn.chapter.course
        else None,
        "language_returned": tr.language if tr else "en",
        "title": tr.title if tr else lsn.slug,
        "summary": tr.summary if tr else "",
        "content_markdown": tr.content_markdown if tr else "",
        "indian_example": tr.indian_example if tr else "",
        "key_takeaways": tr.key_takeaways if tr else [],
        "interactive_exercise": tr.interactive_exercise if tr else {},
        "related_calculator": lsn.related_calculator,
        "related_news_article_id": lsn.related_news_article_id,
        "review_status": lsn.review_status,
        "translation_review_status": tr.review_status if tr else "unreviewed",
        "completed": prog is not None and prog.status == "completed",
        "progress_percent": prog.progress_percent if prog else 0,
        "last_position_seconds": prog.last_position_seconds if prog else 0,
        "bookmarked": bookmarked,
    }


def complete_lesson(
    db: Session,
    user_id: int,
    learner_name: str,
    lesson_identifier: str,
    progress_percent: int = 100,
    last_position_seconds: int = 0,
) -> Optional[Dict[str, Any]]:
    """Mark lesson completed (or update progress), award XP once, update streak & issue certificate."""
    lsn = learning_repo.get_lesson_by_id_or_slug(db, lesson_identifier)
    if lsn is None:
        return None

    prog = db.scalar(
        select(LearnUserProgress).where(
            LearnUserProgress.user_id == user_id,
            LearnUserProgress.lesson_id == lsn.id,
        )
    )
    xp_now = 0
    is_completed = progress_percent >= 100

    if prog is None:
        xp_now = 20 if is_completed else 0
        prog = LearnUserProgress(
            user_id=user_id,
            lesson_id=lsn.id,
            status="completed" if is_completed else "in_progress",
            progress_percent=progress_percent,
            xp_awarded=xp_now,
            last_position_seconds=last_position_seconds,
            completed_at=utc_now() if is_completed else None,
        )
        db.add(prog)
    else:
        prog.last_position_seconds = max(prog.last_position_seconds, last_position_seconds)
        prog.progress_percent = max(prog.progress_percent, progress_percent)
        if is_completed and prog.status != "completed":
            prog.status = "completed"
            prog.completed_at = utc_now()
            if prog.xp_awarded == 0:
                xp_now = 20
                prog.xp_awarded = 20

    db.flush()

    unlocked = []
    if is_completed:
        streak = update_ist_streak(db, user_id)
        badge = award_achievement_if_new(db, user_id, "first_lesson")
        if badge:
            xp_now += badge["xp_reward"]
            unlocked.append(badge)
        if streak.current_streak >= 3:
            b3 = award_achievement_if_new(db, user_id, "streak_3_days")
            if b3:
                xp_now += b3["xp_reward"]
                unlocked.append(b3)

        # Check course completion certificate
        course = lsn.chapter.course if lsn.chapter else None
        if course is not None:
            course_lesson_ids = [
                cl.id
                for ch in db.scalars(select(LearnChapter).where(LearnChapter.course_id == course.id))
                for cl in ch.lessons
                if cl.is_published
            ]
            done_ids = set(
                db.scalars(
                    select(LearnUserProgress.lesson_id).where(
                        LearnUserProgress.user_id == user_id,
                        LearnUserProgress.status == "completed",
                        LearnUserProgress.lesson_id.in_(course_lesson_ids),
                    )
                )
            )
            if course_lesson_ids and len(done_ids) == len(course_lesson_ids):
                existing_cert = db.scalar(
                    select(LearnCompletionCertificate).where(
                        LearnCompletionCertificate.user_id == user_id,
                        LearnCompletionCertificate.course_id == course.id,
                    )
                )
                if existing_cert is None:
                    cert = LearnCompletionCertificate(
                        user_id=user_id,
                        course_id=course.id,
                        certificate_code=f"SM-CERT-{course.id}-{user_id}-{uuid.uuid4().hex[:6].upper()}",
                        learner_name=learner_name,
                    )
                    db.add(cert)

    ks = recompute_knowledge_scores(db, user_id, xp_delta=xp_now)
    db.commit()

    return {
        "lesson_id": lsn.id,
        "slug": lsn.slug,
        "status": prog.status,
        "progress_percent": prog.progress_percent,
        "xp_awarded_now": xp_now,
        "total_xp": ks.total_xp,
        "overall_knowledge_score": float(ks.overall_score),
        "unlocked_achievements": unlocked,
    }
