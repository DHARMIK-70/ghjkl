"""SQLAlchemy models for all 23 learn_ tables owned by Member 4."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from backend.utils.ist_time import utc_now


class LearnCourseCategory(Base):
    """Course categories mapped to shared SmartMoney topic identifiers."""

    __tablename__ = "learn_course_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(150), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(150), nullable=False)
    title_gu: Mapped[str] = mapped_column(String(150), nullable=False)
    description_en: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(64), default="book-open", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    courses: Mapped[list["LearnCourse"]] = relationship(back_populates="category", cascade="all, delete-orphan")


class LearnCourse(Base):
    """Structured financial literacy courses."""

    __tablename__ = "learn_courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("learn_course_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(200), nullable=False)
    title_gu: Mapped[str] = mapped_column(String(200), nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="ai_draft", nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    category: Mapped["LearnCourseCategory"] = relationship(back_populates="courses")
    chapters: Mapped[list["LearnChapter"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="LearnChapter.chapter_order"
    )


class LearnChapter(Base):
    """Chapters grouping lessons inside a course."""

    __tablename__ = "learn_chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("learn_courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chapter_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(200), nullable=False)
    title_gu: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    course: Mapped["LearnCourse"] = relationship(back_populates="chapters")
    lessons: Mapped[list["LearnLesson"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan", order_by="LearnLesson.lesson_order"
    )


class LearnLesson(Base):
    """Individual educational lesson with metadata, interactive exercise, and review status."""

    __tablename__ = "learn_lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("learn_chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    lesson_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    reading_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    related_calculator: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    related_news_article_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="ai_draft", nullable=False)
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    chapter: Mapped["LearnChapter"] = relationship(back_populates="lessons")
    translations: Mapped[list["LearnLessonTranslation"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan"
    )


class LearnLessonTranslation(Base):
    """Localized lesson content in en, hi, and gu."""

    __tablename__ = "learn_lesson_translations"
    __table_args__ = (UniqueConstraint("lesson_id", "language", name="uq_lesson_lang"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("learn_lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    indian_example: Mapped[str] = mapped_column(Text, nullable=False)
    key_takeaways: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    interactive_exercise: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    review_status: Mapped[str] = mapped_column(String(32), default="unreviewed", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    lesson: Mapped["LearnLesson"] = relationship(back_populates="translations")


class LearnUserProgress(Base):
    """Tracks user lesson completion and reading progress."""

    __tablename__ = "learn_user_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson_progress"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("learn_lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="in_progress", nullable=False)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_position_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class LearnSavedLesson(Base):
    """Bookmarked lessons owned by an authenticated user."""

    __tablename__ = "learn_saved_lessons"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_user_saved_lesson"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("learn_lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    note: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class LearnGlossary(Base):
    """Financial dictionary entries with fast slug lookup and cross-links."""

    __tablename__ = "learn_glossary"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    term_slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    term_en: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    related_terms: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    related_lesson_slug: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    related_calculator: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="ai_draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    translations: Mapped[list["LearnGlossaryTranslation"]] = relationship(
        back_populates="glossary", cascade="all, delete-orphan"
    )


class LearnGlossaryTranslation(Base):
    """Multilingual glossary definitions and realistic Indian examples."""

    __tablename__ = "learn_glossary_translations"
    __table_args__ = (UniqueConstraint("glossary_id", "language", name="uq_glossary_lang"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    glossary_id: Mapped[int] = mapped_column(
        ForeignKey("learn_glossary.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    term_localized: Mapped[str] = mapped_column(String(160), nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    example_text: Mapped[str] = mapped_column(Text, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="unreviewed", nullable=False)

    glossary: Mapped["LearnGlossary"] = relationship(back_populates="translations")


class LearnQuiz(Base):
    """Quizzes supporting daily, topic, course, news, timed, scenario, and revision modes."""

    __tablename__ = "learn_quizzes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    quiz_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    title_en: Mapped[str] = mapped_column(String(220), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(220), nullable=False)
    title_gu: Mapped[str] = mapped_column(String(220), nullable=False)
    time_limit_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    article_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    source_version_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="ai_draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    questions: Mapped[list["LearnQuestion"]] = relationship(
        back_populates="quiz", cascade="all, delete-orphan", order_by="LearnQuestion.question_order"
    )


class LearnQuestion(Base):
    """Quiz questions supporting MCQ, true/false, scenario, and terminology modes."""

    __tablename__ = "learn_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey("learn_quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    question_type: Mapped[str] = mapped_column(String(32), default="mcq", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner", nullable=False)
    question_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    prompt_en: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_hi: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_gu: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_en: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_hi: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_gu: Mapped[str] = mapped_column(Text, nullable=False)
    source_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    related_lesson_slug: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    related_calculator: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="ai_draft", nullable=False)

    quiz: Mapped["LearnQuiz"] = relationship(back_populates="questions")
    options: Mapped[list["LearnQuestionOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="LearnQuestionOption.option_order"
    )


class LearnQuestionOption(Base):
    """Answer choices for a question; is_correct is kept strictly server-side before submission."""

    __tablename__ = "learn_question_options"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("learn_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    label_en: Mapped[str] = mapped_column(String(400), nullable=False)
    label_hi: Mapped[str] = mapped_column(String(400), nullable=False)
    label_gu: Mapped[str] = mapped_column(String(400), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    question: Mapped["LearnQuestion"] = relationship(back_populates="options")


class LearnQuizAttempt(Base):
    """Idempotent user quiz submission record."""

    __tablename__ = "learn_quiz_attempts"
    __table_args__ = (UniqueConstraint("user_id", "idempotency_key", name="uq_user_quiz_idempotency"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    quiz_id: Mapped[int] = mapped_column(
        ForeignKey("learn_quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    is_first_attempt: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_practice: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    score_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ist_attempt_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    answers: Mapped[list["LearnQuizAnswer"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan"
    )


class LearnQuizAnswer(Base):
    """Per-question answer details recorded during quiz submission."""

    __tablename__ = "learn_quiz_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("learn_quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("learn_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    selected_option_id: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    attempt: Mapped["LearnQuizAttempt"] = relationship(back_populates="answers")


class LearnTopicScore(Base):
    """Per-user per-topic knowledge assessment score distinguishing first-attempt vs practice."""

    __tablename__ = "learn_topic_scores"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_user_topic_score"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    first_attempt_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    first_attempt_correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    practice_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    practice_correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    first_attempt_accuracy: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    practice_accuracy: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    topic_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    is_assessed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class LearnKnowledgeScore(Base):
    """Aggregate educational knowledge score and XP summary per user."""

    __tablename__ = "learn_knowledge_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    overall_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    total_xp: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_lessons_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quizzes_attempted_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    first_attempt_accuracy: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    practice_accuracy: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    history_points: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class LearnAchievement(Base):
    """Catalog of learning badges and milestones."""

    __tablename__ = "learn_achievements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(120), nullable=False)
    title_gu: Mapped[str] = mapped_column(String(120), nullable=False)
    description_en: Mapped[str] = mapped_column(String(300), nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    badge_icon: Mapped[str] = mapped_column(String(64), default="award", nullable=False)


class LearnUserAchievement(Base):
    """Unlocked achievements for a specific user."""

    __tablename__ = "learn_user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    achievement_id: Mapped[int] = mapped_column(
        ForeignKey("learn_achievements.id", ondelete="CASCADE"), nullable=False, index=True
    )
    earned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class LearnStreak(Base):
    """Daily learning streak tracked using IST calendar dates."""

    __tablename__ = "learn_streaks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    current_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_activity_ist_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    leaderboard_opt_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class LearnDailyFact(Base):
    """Daily financial literacy facts localized in en, hi, gu."""

    __tablename__ = "learn_daily_facts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    fact_en: Mapped[str] = mapped_column(Text, nullable=False)
    fact_hi: Mapped[str] = mapped_column(Text, nullable=False)
    fact_gu: Mapped[str] = mapped_column(Text, nullable=False)
    source_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class LearnSavedCalculation(Base):
    """Explicitly saved calculator inputs & outputs (consent-gated)."""

    __tablename__ = "learn_saved_calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    calculator_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    primary_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), nullable=False)
    inputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    outputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class LearnSavedScenario(Base):
    """Explicitly saved What-If Simulator or Stress Test scenarios (consent-gated)."""

    __tablename__ = "learn_saved_scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    scenario_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    headline_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), nullable=False)
    inputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    outputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class LearnCompletionCertificate(Base):
    """Optional educational completion certificates when a user completes all lessons in a course."""

    __tablename__ = "learn_completion_certificates"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_user_course_certificate"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("learn_courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    certificate_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    learner_name: Mapped[str] = mapped_column(String(150), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
