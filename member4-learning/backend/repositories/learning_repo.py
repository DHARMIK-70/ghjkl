"""Repository for courses, chapters, lessons, progress, bookmarks, and certificates."""

from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.models.learning import (
    LearnChapter,
    LearnCompletionCertificate,
    LearnCourse,
    LearnCourseCategory,
    LearnDailyFact,
    LearnLesson,
    LearnLessonTranslation,
    LearnSavedLesson,
    LearnUserProgress,
)


def list_categories(db: Session) -> List[LearnCourseCategory]:
    return list(
        db.scalars(
            select(LearnCourseCategory).order_by(LearnCourseCategory.display_order, LearnCourseCategory.id)
        )
    )


def list_courses(
    db: Session,
    topic_id: Optional[str] = None,
    level: Optional[str] = None,
    category_slug: Optional[str] = None,
    search: Optional[str] = None,
) -> List[LearnCourse]:
    stmt = (
        select(LearnCourse)
        .options(selectinload(LearnCourse.category), selectinload(LearnCourse.chapters).selectinload(LearnChapter.lessons))
        .where(LearnCourse.is_published.is_(True))
    )
    if topic_id:
        stmt = stmt.where(LearnCourse.topic_id == topic_id)
    if level:
        stmt = stmt.where(LearnCourse.level == level)
    if category_slug:
        stmt = stmt.join(LearnCourseCategory).where(LearnCourseCategory.slug == category_slug)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            (LearnCourse.title_en.ilike(pattern))
            | (LearnCourse.summary_en.ilike(pattern))
            | (LearnCourse.topic_id.ilike(pattern))
        )
    stmt = stmt.order_by(LearnCourse.id)
    return list(db.scalars(stmt))


def get_course_by_id_or_slug(db: Session, identifier: str) -> Optional[LearnCourse]:
    stmt = (
        select(LearnCourse)
        .options(
            selectinload(LearnCourse.category),
            selectinload(LearnCourse.chapters)
            .selectinload(LearnChapter.lessons)
            .selectinload(LearnLesson.translations),
        )
    )
    if identifier.isdigit():
        stmt = stmt.where(LearnCourse.id == int(identifier))
    else:
        stmt = stmt.where(LearnCourse.slug == identifier)
    return db.scalar(stmt)


def get_lesson_by_id_or_slug(db: Session, identifier: str) -> Optional[LearnLesson]:
    stmt = select(LearnLesson).options(
        selectinload(LearnLesson.translations),
        selectinload(LearnLesson.chapter).selectinload(LearnChapter.course),
    )
    if identifier.isdigit():
        stmt = stmt.where(LearnLesson.id == int(identifier))
    else:
        stmt = stmt.where(LearnLesson.slug == identifier)
    return db.scalar(stmt)


def get_user_progress_map(db: Session, user_id: int) -> dict[int, LearnUserProgress]:
    rows = db.scalars(select(LearnUserProgress).where(LearnUserProgress.user_id == user_id))
    return {row.lesson_id: row for row in rows}


def get_saved_lessons(db: Session, user_id: int) -> List[Tuple[LearnSavedLesson, LearnLesson]]:
    stmt = (
        select(LearnSavedLesson, LearnLesson)
        .join(LearnLesson, LearnSavedLesson.lesson_id == LearnLesson.id)
        .options(selectinload(LearnLesson.translations))
        .where(LearnSavedLesson.user_id == user_id)
        .order_by(LearnSavedLesson.created_at.desc())
    )
    return list(db.execute(stmt).all())


def get_daily_facts(db: Session) -> List[LearnDailyFact]:
    return list(db.scalars(select(LearnDailyFact).order_by(LearnDailyFact.display_order, LearnDailyFact.id)))


def count_published_lessons(db: Session) -> int:
    return db.scalar(select(func.count(LearnLesson.id)).where(LearnLesson.is_published.is_(True))) or 0


def get_user_certificates(db: Session, user_id: int) -> List[LearnCompletionCertificate]:
    return list(
        db.scalars(select(LearnCompletionCertificate).where(LearnCompletionCertificate.user_id == user_id))
    )
