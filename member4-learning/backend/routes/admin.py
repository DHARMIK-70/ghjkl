"""Staff-only Admin endpoints for content review queue, translations, courses, and analytics."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.learning import (
    LearnCourse,
    LearnGlossary,
    LearnLesson,
    LearnLessonTranslation,
    LearnQuiz,
    LearnQuizAttempt,
    LearnUserProgress,
)
from backend.schemas.learning import (
    AdminCourseCreate,
    AdminReviewUpdate,
    AdminTranslationUpdate,
)
from backend.services.auth_service import AuthenticatedUser, require_staff_user
from backend.utils.ist_time import utc_now
from backend.utils.response import error_response, success_response

router = APIRouter(prefix="/admin", tags=["Admin (Staff Only)"])


@router.get("/analytics")
def get_admin_analytics(
    _staff: AuthenticatedUser = Depends(require_staff_user),
    db: Session = Depends(get_db),
):
    """Return aggregate learning analytics (staff/admin only)."""
    total_courses = db.scalar(select(func.count(LearnCourse.id))) or 0
    total_lessons = db.scalar(select(func.count(LearnLesson.id))) or 0
    total_glossary = db.scalar(select(func.count(LearnGlossary.id))) or 0
    total_quizzes = db.scalar(select(func.count(LearnQuiz.id))) or 0
    total_attempts = db.scalar(select(func.count(LearnQuizAttempt.id))) or 0
    total_completions = (
        db.scalar(
            select(func.count(LearnUserProgress.id)).where(LearnUserProgress.status == "completed")
        )
        or 0
    )
    avg_quiz_score = db.scalar(select(func.avg(LearnQuizAttempt.score_percent)))
    human_reviewed_lessons = (
        db.scalar(
            select(func.count(LearnLesson.id)).where(LearnLesson.review_status == "human_reviewed")
        )
        or 0
    )

    return success_response(
        data={
            "total_courses": total_courses,
            "total_lessons": total_lessons,
            "human_reviewed_lessons": human_reviewed_lessons,
            "total_glossary_terms": total_glossary,
            "total_quizzes": total_quizzes,
            "total_quiz_attempts": total_attempts,
            "total_lesson_completions": total_completions,
            "average_quiz_score_percent": round(float(avg_quiz_score), 2) if avg_quiz_score else 0.0,
        },
        message="Aggregate learning analytics retrieved",
    )


@router.get("/review-queue")
def get_review_queue(
    _staff: AuthenticatedUser = Depends(require_staff_user),
    db: Session = Depends(get_db),
):
    """List lessons, translations, glossary terms, and quizzes awaiting human review."""
    lessons = list(
        db.scalars(
            select(LearnLesson).where(LearnLesson.review_status != "human_reviewed").limit(50)
        )
    )
    translations = list(
        db.scalars(
            select(LearnLessonTranslation)
            .where(LearnLessonTranslation.review_status != "human_reviewed")
            .limit(50)
        )
    )
    quizzes = list(
        db.scalars(select(LearnQuiz).where(LearnQuiz.review_status != "human_reviewed").limit(50))
    )
    return success_response(
        data={
            "lessons": [
                {"id": l.id, "slug": l.slug, "topic_id": l.topic_id, "review_status": l.review_status}
                for l in lessons
            ],
            "translations": [
                {
                    "id": t.id,
                    "lesson_id": t.lesson_id,
                    "language": t.language,
                    "title": t.title,
                    "review_status": t.review_status,
                }
                for t in translations
            ],
            "quizzes": [
                {"id": q.id, "slug": q.slug, "quiz_type": q.quiz_type, "review_status": q.review_status}
                for q in quizzes
            ],
        },
        message="Content review queue retrieved",
    )


@router.post("/review")
def update_review_status(
    payload: AdminReviewUpdate,
    _staff: AuthenticatedUser = Depends(require_staff_user),
    db: Session = Depends(get_db),
):
    """Update review status transparently for lessons, translations, glossary, quizzes, or courses."""
    model_map = {
        "lesson": LearnLesson,
        "lesson_translation": LearnLessonTranslation,
        "glossary": LearnGlossary,
        "quiz": LearnQuiz,
        "course": LearnCourse,
    }
    model = model_map[payload.entity_type]
    obj = db.scalar(select(model).where(model.id == payload.entity_id))
    if obj is None:
        return error_response(code="NOT_FOUND", message="Target entity not found.", status_code=404)

    obj.review_status = payload.review_status
    if payload.entity_type == "lesson":
        obj.reviewer_notes = payload.reviewer_notes
        if payload.review_status == "human_reviewed":
            obj.reviewed_at = utc_now()
    db.commit()
    return success_response(
        data={
            "entity_type": payload.entity_type,
            "entity_id": payload.entity_id,
            "review_status": obj.review_status,
        },
        message="Review status updated",
    )


@router.post("/courses")
def create_course(
    payload: AdminCourseCreate,
    _staff: AuthenticatedUser = Depends(require_staff_user),
    db: Session = Depends(get_db),
):
    """Create a new course (staff/admin only)."""
    existing = db.scalar(select(LearnCourse).where(LearnCourse.slug == payload.slug))
    if existing is not None:
        return error_response(code="DUPLICATE_SLUG", message="Course slug already exists.", status_code=409)
    course = LearnCourse(
        category_id=payload.category_id,
        slug=payload.slug,
        topic_id=payload.topic_id,
        level=payload.level,
        title_en=payload.title_en,
        title_hi=payload.title_hi,
        title_gu=payload.title_gu,
        summary_en=payload.summary_en,
        estimated_minutes=payload.estimated_minutes,
        review_status="pending_review",
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return success_response(data={"id": course.id, "slug": course.slug}, message="Course created", status_code=201)


@router.put("/translations")
def upsert_lesson_translation(
    payload: AdminTranslationUpdate,
    _staff: AuthenticatedUser = Depends(require_staff_user),
    db: Session = Depends(get_db),
):
    """Create or update localized lesson content and review status (staff/admin only)."""
    lsn = db.scalar(select(LearnLesson).where(LearnLesson.id == payload.lesson_id))
    if lsn is None:
        return error_response(code="LESSON_NOT_FOUND", message="Lesson not found.", status_code=404)
    tr = db.scalar(
        select(LearnLessonTranslation).where(
            LearnLessonTranslation.lesson_id == payload.lesson_id,
            LearnLessonTranslation.language == payload.language,
        )
    )
    if tr is None:
        tr = LearnLessonTranslation(
            lesson_id=payload.lesson_id,
            language=payload.language,
            title=payload.title,
            summary=payload.summary,
            content_markdown=payload.content_markdown,
            indian_example=payload.indian_example,
            review_status=payload.review_status,
        )
        db.add(tr)
    else:
        tr.title = payload.title
        tr.summary = payload.summary
        tr.content_markdown = payload.content_markdown
        tr.indian_example = payload.indian_example
        tr.review_status = payload.review_status
    db.commit()
    return success_response(
        data={"lesson_id": payload.lesson_id, "language": payload.language, "review_status": tr.review_status},
        message="Translation saved",
    )
