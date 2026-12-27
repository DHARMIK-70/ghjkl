"""Learning Zone routes: courses, lessons, completion, and protected bookmarks."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.learning import LearnLesson, LearnSavedLesson
from backend.repositories import learning_repo
from backend.schemas.learning import BookmarkLessonRequest, LessonCompleteRequest
from backend.services.auth_service import AuthenticatedUser, get_current_user, get_optional_user
from backend.services.learning_service import (
    complete_lesson,
    get_course_detail_payload,
    get_lesson_detail_payload,
    list_courses_payload,
)
from backend.utils.ist_time import to_ist_iso
from backend.utils.response import error_response, success_response

router = APIRouter(tags=["Learning Zone"])


@router.get("/courses")
def get_courses(
    topic_id: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    data = list_courses_payload(
        db,
        language=language,
        topic_id=topic_id,
        level=level,
        category=category,
        search=search,
        user_id=user.id if user else None,
    )
    return success_response(data=data, message="Courses fetched")


@router.get("/courses/{course_id}")
def get_course_detail(
    course_id: str,
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    data = get_course_detail_payload(
        db, course_id, language=language, user_id=user.id if user else None
    )
    if data is None:
        return error_response(code="COURSE_NOT_FOUND", message="Course not found.", status_code=404)
    return success_response(data=data, message="Course details fetched")


@router.get("/lessons/{lesson_id}")
def get_lesson_detail(
    lesson_id: str,
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: Optional[AuthenticatedUser] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    data = get_lesson_detail_payload(
        db, lesson_id, language=language, user_id=user.id if user else None
    )
    if data is None:
        return error_response(code="LESSON_NOT_FOUND", message="Lesson not found.", status_code=404)
    return success_response(data=data, message="Lesson details fetched")


@router.post("/lessons/{lesson_id}/complete")
def post_complete_lesson(
    lesson_id: str,
    payload: LessonCompleteRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = complete_lesson(
        db=db,
        user_id=user.id,
        learner_name=user.name,
        lesson_identifier=lesson_id,
        progress_percent=payload.progress_percent,
        last_position_seconds=payload.last_position_seconds,
    )
    if data is None:
        return error_response(code="LESSON_NOT_FOUND", message="Lesson not found.", status_code=404)
    return success_response(data=data, message="Lesson progress saved")


@router.get("/bookmarks")
def get_bookmarks(
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = learning_repo.get_saved_lessons(db, user.id)
    bookmarks = []
    for saved, lsn in rows:
        tr = next((t for t in lsn.translations if t.language == language), None) or (
            lsn.translations[0] if lsn.translations else None
        )
        bookmarks.append(
            {
                "bookmark_id": saved.id,
                "lesson_id": lsn.id,
                "slug": lsn.slug,
                "topic_id": lsn.topic_id,
                "title": tr.title if tr else lsn.slug,
                "note": saved.note,
                "saved_at": to_ist_iso(saved.created_at),
            }
        )
    return success_response(data={"bookmarks": bookmarks}, message="Bookmarks retrieved")


@router.post("/bookmarks")
def add_bookmark(
    payload: BookmarkLessonRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lsn = db.scalar(select(LearnLesson).where(LearnLesson.id == payload.lesson_id))
    if lsn is None:
        return error_response(code="LESSON_NOT_FOUND", message="Lesson not found.", status_code=404)
    existing = db.scalar(
        select(LearnSavedLesson).where(
            LearnSavedLesson.user_id == user.id,
            LearnSavedLesson.lesson_id == payload.lesson_id,
        )
    )
    if existing is None:
        existing = LearnSavedLesson(user_id=user.id, lesson_id=payload.lesson_id, note=payload.note)
        db.add(existing)
    else:
        existing.note = payload.note
    db.commit()
    db.refresh(existing)
    return success_response(
        data={"bookmark_id": existing.id, "lesson_id": payload.lesson_id},
        message="Lesson bookmarked",
        status_code=201,
    )


@router.delete("/bookmarks/{lesson_id}")
def delete_bookmark(
    lesson_id: int,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(LearnSavedLesson).where(
            LearnSavedLesson.user_id == user.id,
            LearnSavedLesson.lesson_id == lesson_id,
        )
    )
    if existing is None:
        return error_response(code="NOT_FOUND", message="Bookmark not found.", status_code=404)
    db.delete(existing)
    db.commit()
    return success_response(data={"removed_lesson_id": lesson_id}, message="Bookmark removed")
