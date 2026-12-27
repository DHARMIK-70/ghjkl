"""Pydantic schemas for Learning Zone, Glossary, Quizzes, Score, and Admin."""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class LessonCompleteRequest(BaseModel):
    progress_percent: int = Field(100, ge=0, le=100)
    last_position_seconds: int = Field(0, ge=0, le=36000)


class BookmarkLessonRequest(BaseModel):
    lesson_id: int = Field(..., gt=0)
    note: Optional[str] = Field(None, max_length=500)


class QuizAnswerInput(BaseModel):
    question_id: int = Field(..., gt=0)
    selected_option_id: int = Field(..., gt=0)


class QuizSubmitRequest(BaseModel):
    quiz_id: int = Field(..., gt=0)
    idempotency_key: str = Field(..., min_length=6, max_length=120)
    is_practice: bool = False
    duration_seconds: Optional[int] = Field(None, ge=0, le=7200)
    answers: List[QuizAnswerInput] = Field(..., min_length=1)


class LeaderboardPreferenceRequest(BaseModel):
    opt_in: bool


class NewsQuizGenerateRequest(BaseModel):
    use_ai_wording: bool = False
    language: Literal["en", "hi", "gu"] = "en"


class AdminCourseCreate(BaseModel):
    category_id: int = Field(..., gt=0)
    slug: str = Field(..., min_length=2, max_length=120)
    topic_id: str = Field(..., min_length=2, max_length=64)
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    title_en: str = Field(..., min_length=2, max_length=200)
    title_hi: str = Field(..., min_length=2, max_length=200)
    title_gu: str = Field(..., min_length=2, max_length=200)
    summary_en: str = Field(..., min_length=5)
    estimated_minutes: int = Field(20, ge=1, le=600)


class AdminReviewUpdate(BaseModel):
    entity_type: Literal["lesson", "lesson_translation", "glossary", "quiz", "course"]
    entity_id: int = Field(..., gt=0)
    review_status: Literal["unreviewed", "ai_draft", "pending_review", "human_reviewed"]
    reviewer_notes: Optional[str] = Field(None, max_length=1000)


class AdminTranslationUpdate(BaseModel):
    lesson_id: int = Field(..., gt=0)
    language: Literal["en", "hi", "gu"]
    title: str = Field(..., min_length=2, max_length=220)
    summary: str = Field(..., min_length=2)
    content_markdown: str = Field(..., min_length=10)
    indian_example: str = Field(..., min_length=5)
    review_status: Literal["unreviewed", "ai_draft", "pending_review", "human_reviewed"] = "pending_review"
