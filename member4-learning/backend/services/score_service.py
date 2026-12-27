"""Knowledge Score, IST Streak, Achievements, and Personalized Recommendations service."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.learning import (
    LearnAchievement,
    LearnCourse,
    LearnLesson,
    LearnLessonTranslation,
    LearnQuizAttempt,
    LearnStreak,
    LearnTopicScore,
    LearnKnowledgeScore,
    LearnUserAchievement,
    LearnUserProgress,
)
from backend.utils.decimal_math import HUNDRED, ZERO, round_rate
from backend.utils.ist_time import ist_today, to_ist_iso, utc_now

TRACKED_DOMAINS = [
    {"topic_id": "personal_finance", "label": "Personal Finance"},
    {"topic_id": "banking", "label": "Banking"},
    {"topic_id": "stock_market", "label": "Stocks"},
    {"topic_id": "mutual_funds", "label": "Mutual Funds"},
    {"topic_id": "taxation", "label": "Taxation"},
    {"topic_id": "interest_rates", "label": "Economics & Rates"},
    {"topic_id": "financial_safety", "label": "Financial Safety"},
    {"topic_id": "retirement", "label": "Retirement"},
]

SCORE_FORMULA_TEXT = (
    "Assessed Topic Score = 0.80 * First-Attempt Accuracy + 0.10 * Practice Accuracy + 0.10 * Topic Lesson Completion (%). "
    "Practice-only topics without a first-attempt quiz are capped at 0.60 * Practice Accuracy + 0.10 * Lesson Completion (%). "
    "Overall Knowledge Score = 0.75 * Average(Assessed Topic Scores) + 0.25 * Overall Lesson Completion (%). "
    "This is an educational literacy metric only, never a credit score or investment rating."
)


def update_ist_streak(db: Session, user_id: int) -> LearnStreak:
    """Update user's daily learning streak using IST (UTC+05:30) rollover."""
    today_ist = ist_today()
    streak = db.scalar(select(LearnStreak).where(LearnStreak.user_id == user_id))
    if streak is None:
        streak = LearnStreak(
            user_id=user_id,
            current_streak=1,
            longest_streak=1,
            last_activity_ist_date=today_ist,
            leaderboard_opt_in=False,
        )
        db.add(streak)
        db.flush()
        return streak

    last_date = streak.last_activity_ist_date
    if last_date is None:
        streak.current_streak = 1
    elif last_date == today_ist:
        pass
    elif (today_ist - last_date).days == 1:
        streak.current_streak += 1
    else:
        streak.current_streak = 1

    streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    streak.last_activity_ist_date = today_ist
    db.flush()
    return streak


def award_achievement_if_new(db: Session, user_id: int, code: str) -> Optional[Dict[str, Any]]:
    """Unlock achievement badge once per user and award its bonus XP."""
    ach = db.scalar(select(LearnAchievement).where(LearnAchievement.code == code))
    if ach is None:
        return None
    existing = db.scalar(
        select(LearnUserAchievement).where(
            LearnUserAchievement.user_id == user_id,
            LearnUserAchievement.achievement_id == ach.id,
        )
    )
    if existing is not None:
        return None
    db.add(LearnUserAchievement(user_id=user_id, achievement_id=ach.id))
    db.flush()
    return {
        "code": ach.code,
        "title_en": ach.title_en,
        "xp_reward": ach.xp_reward,
        "badge_icon": ach.badge_icon,
    }


def recompute_knowledge_scores(
    db: Session, user_id: int, xp_delta: int = 0
) -> LearnKnowledgeScore:
    """Recompute topic scores and overall educational knowledge score deterministically."""
    total_published_lessons = (
        db.scalar(select(func.count(LearnLesson.id)).where(LearnLesson.is_published.is_(True))) or 0
    )
    completed_lessons_rows = list(
        db.scalars(
            select(LearnUserProgress).where(
                LearnUserProgress.user_id == user_id,
                LearnUserProgress.status == "completed",
            )
        )
    )
    completed_count = len(completed_lessons_rows)
    completed_lesson_ids = {r.lesson_id for r in completed_lessons_rows}

    all_lessons = list(db.scalars(select(LearnLesson).where(LearnLesson.is_published.is_(True))))
    lessons_by_topic: Dict[str, List[int]] = {}
    for lsn in all_lessons:
        lessons_by_topic.setdefault(lsn.topic_id, []).append(lsn.id)

    topic_scores = list(db.scalars(select(LearnTopicScore).where(LearnTopicScore.user_id == user_id)))
    topic_map = {ts.topic_id: ts for ts in topic_scores}

    # Ensure topics with completed lessons also update their completion component
    assessed_scores: List[Decimal] = []
    total_first_q = 0
    total_first_ok = 0
    total_prac_q = 0
    total_prac_ok = 0

    for ts in topic_scores:
        topic_lessons = lessons_by_topic.get(ts.topic_id, [])
        if topic_lessons:
            done_in_topic = sum(1 for lid in topic_lessons if lid in completed_lesson_ids)
            lesson_pct = (Decimal(done_in_topic) / Decimal(len(topic_lessons))) * HUNDRED
        else:
            lesson_pct = ZERO

        if ts.first_attempt_total > 0:
            ts.first_attempt_accuracy = round_rate(
                (Decimal(ts.first_attempt_correct) / Decimal(ts.first_attempt_total)) * HUNDRED
            )
            ts.is_assessed = True
        else:
            ts.first_attempt_accuracy = ZERO

        if ts.practice_total > 0:
            ts.practice_accuracy = round_rate(
                (Decimal(ts.practice_correct) / Decimal(ts.practice_total)) * HUNDRED
            )
        else:
            ts.practice_accuracy = ZERO

        if ts.first_attempt_total > 0:
            ts.topic_score = round_rate(
                Decimal("0.80") * ts.first_attempt_accuracy
                + Decimal("0.10") * ts.practice_accuracy
                + Decimal("0.10") * lesson_pct
            )
            assessed_scores.append(ts.topic_score)
        elif ts.practice_total > 0:
            ts.is_assessed = True
            ts.topic_score = round_rate(
                Decimal("0.60") * ts.practice_accuracy + Decimal("0.10") * lesson_pct
            )
            assessed_scores.append(ts.topic_score)
        else:
            ts.topic_score = ZERO
            ts.is_assessed = False

        total_first_q += ts.first_attempt_total
        total_first_ok += ts.first_attempt_correct
        total_prac_q += ts.practice_total
        total_prac_ok += ts.practice_correct

    course_completion_pct = (
        (Decimal(completed_count) / Decimal(total_published_lessons)) * HUNDRED
        if total_published_lessons > 0
        else ZERO
    )

    if assessed_scores:
        avg_topic = sum(assessed_scores) / Decimal(len(assessed_scores))
        overall_score = round_rate(
            Decimal("0.75") * avg_topic + Decimal("0.25") * course_completion_pct
        )
    else:
        overall_score = round_rate(Decimal("0.25") * course_completion_pct)

    overall_first_acc = (
        round_rate((Decimal(total_first_ok) / Decimal(total_first_q)) * HUNDRED)
        if total_first_q > 0
        else ZERO
    )
    overall_prac_acc = (
        round_rate((Decimal(total_prac_ok) / Decimal(total_prac_q)) * HUNDRED)
        if total_prac_q > 0
        else ZERO
    )

    attempts_count = (
        db.scalar(select(func.count(LearnQuizAttempt.id)).where(LearnQuizAttempt.user_id == user_id)) or 0
    )

    ks = db.scalar(select(LearnKnowledgeScore).where(LearnKnowledgeScore.user_id == user_id))
    if ks is None:
        ks = LearnKnowledgeScore(
            user_id=user_id,
            overall_score=overall_score,
            total_xp=max(0, xp_delta),
            completed_lessons_count=completed_count,
            quizzes_attempted_count=attempts_count,
            first_attempt_accuracy=overall_first_acc,
            practice_accuracy=overall_prac_acc,
            history_points=[],
        )
        db.add(ks)
    else:
        ks.overall_score = overall_score
        ks.total_xp = max(0, ks.total_xp + xp_delta)
        ks.completed_lessons_count = completed_count
        ks.quizzes_attempted_count = attempts_count
        ks.first_attempt_accuracy = overall_first_acc
        ks.practice_accuracy = overall_prac_acc

    history = list(ks.history_points or [])
    today_str = ist_today().isoformat()
    point = {"date_ist": today_str, "overall_score": float(overall_score), "total_xp": ks.total_xp}
    if history and history[-1].get("date_ist") == today_str:
        history[-1] = point
    else:
        history.append(point)
    ks.history_points = history[-30:]

    db.flush()
    return ks


def get_knowledge_score_summary(db: Session, user_id: int, language: str = "en") -> Dict[str, Any]:
    """Build complete knowledge score, topic breakdown, unassessed topics, and badges."""
    ks = recompute_knowledge_scores(db, user_id, xp_delta=0)
    streak = db.scalar(select(LearnStreak).where(LearnStreak.user_id == user_id))
    topic_rows = list(db.scalars(select(LearnTopicScore).where(LearnTopicScore.user_id == user_id)))
    topic_map = {r.topic_id: r for r in topic_rows}

    domain_entries = []
    assessed_list = []
    unassessed_list = []
    for dom in TRACKED_DOMAINS:
        tid = dom["topic_id"]
        row = topic_map.get(tid)
        if row and row.is_assessed:
            entry = {
                "topic_id": tid,
                "label": dom["label"],
                "score": float(row.topic_score),
                "first_attempt_accuracy": float(row.first_attempt_accuracy),
                "practice_accuracy": float(row.practice_accuracy),
                "first_attempt_total": row.first_attempt_total,
                "practice_total": row.practice_total,
                "is_assessed": True,
            }
            assessed_list.append(entry)
        else:
            entry = {
                "topic_id": tid,
                "label": dom["label"],
                "score": None,
                "first_attempt_accuracy": None,
                "practice_accuracy": None,
                "first_attempt_total": 0,
                "practice_total": 0,
                "is_assessed": False,
            }
            unassessed_list.append(tid)
        domain_entries.append(entry)

    # Also include any non-core assessed topics (e.g. inflation, ipo)
    core_ids = {d["topic_id"] for d in TRACKED_DOMAINS}
    for tid, row in topic_map.items():
        if tid not in core_ids and row.is_assessed:
            entry = {
                "topic_id": tid,
                "label": tid.replace("_", " ").title(),
                "score": float(row.topic_score),
                "first_attempt_accuracy": float(row.first_attempt_accuracy),
                "practice_accuracy": float(row.practice_accuracy),
                "first_attempt_total": row.first_attempt_total,
                "practice_total": row.practice_total,
                "is_assessed": True,
            }
            domain_entries.append(entry)
            assessed_list.append(entry)

    assessed_sorted = sorted(assessed_list, key=lambda x: x["score"])
    weakest = assessed_sorted[:3]
    strongest = list(reversed(assessed_sorted[-3:]))

    earned_rows = db.execute(
        select(LearnUserAchievement, LearnAchievement)
        .join(LearnAchievement, LearnUserAchievement.achievement_id == LearnAchievement.id)
        .where(LearnUserAchievement.user_id == user_id)
        .order_by(LearnUserAchievement.earned_at.desc())
    ).all()

    achievements = []
    for ua, ach in earned_rows:
        title = getattr(ach, f"title_{language}", ach.title_en)
        achievements.append(
            {
                "code": ach.code,
                "title": title,
                "description": ach.description_en,
                "xp_reward": ach.xp_reward,
                "badge_icon": ach.badge_icon,
                "earned_at": to_ist_iso(ua.earned_at),
            }
        )

    total_lessons = db.scalar(select(func.count(LearnLesson.id)).where(LearnLesson.is_published.is_(True))) or 0

    return {
        "overall_score": float(ks.overall_score),
        "max_score": 100,
        "total_xp": ks.total_xp,
        "completed_lessons": ks.completed_lessons_count,
        "total_lessons": total_lessons,
        "quizzes_attempted": ks.quizzes_attempted_count,
        "first_attempt_accuracy": float(ks.first_attempt_accuracy),
        "practice_accuracy": float(ks.practice_accuracy),
        "current_streak": streak.current_streak if streak else 0,
        "longest_streak": streak.longest_streak if streak else 0,
        "last_activity_ist_date": streak.last_activity_ist_date.isoformat() if streak and streak.last_activity_ist_date else None,
        "leaderboard_opt_in": streak.leaderboard_opt_in if streak else False,
        "topics": domain_entries,
        "assessed_count": len(assessed_list),
        "radar_ready": len(assessed_list) >= 3,
        "unassessed_topics": unassessed_list,
        "strongest_topics": strongest,
        "weakest_topics": weakest,
        "history_points": ks.history_points or [],
        "achievements": achievements,
        "formula": SCORE_FORMULA_TEXT,
        "disclaimer": "Educational learning score only. Does not represent creditworthiness, financial health, or investment advice.",
    }


def build_recommendations(
    db: Session,
    user_id: int,
    profile: Optional[Dict[str, Any]] = None,
    language: str = "en",
) -> Dict[str, Any]:
    """Generate personalized learning, quiz, and calculator recommendations."""
    score_summary = get_knowledge_score_summary(db, user_id, language=language)
    completed_ids = set(
        db.scalars(
            select(LearnUserProgress.lesson_id).where(
                LearnUserProgress.user_id == user_id,
                LearnUserProgress.status == "completed",
            )
        )
    )

    interests = set((profile or {}).get("interests") or [])
    loans = set((profile or {}).get("loans") or [])

    recs: List[Dict[str, Any]] = []

    # 1. Link weak topics to targeted lessons and calculators
    for weak in score_summary["weakest_topics"]:
        tid = weak["topic_id"]
        if tid == "inflation":
            recs.append(
                {
                    "type": "remediation",
                    "topic_id": "inflation",
                    "reason": f"First-attempt accuracy in Inflation is {weak['first_attempt_accuracy']}%.",
                    "title": "Inflation & Purchasing Power + Inflation Calculator",
                    "route": "/learn/inflation",
                    "calculator_route": "/calculators/inflation",
                }
            )
        elif tid == "financial_safety":
            recs.append(
                {
                    "type": "remediation",
                    "topic_id": "financial_safety",
                    "reason": "Strengthen your fraud awareness score to avoid common UPI & stock tip scams.",
                    "title": "Spotting Financial Scams & SEBI Verification",
                    "route": "/learn/financial_safety",
                    "calculator_route": None,
                }
            )
        else:
            recs.append(
                {
                    "type": "remediation",
                    "topic_id": tid,
                    "reason": f"Score is {weak['score']}/100 — review lessons and retake a topic quiz.",
                    "title": f"Strengthen {weak['label']}",
                    "route": f"/learn/{tid}",
                    "calculator_route": "/calculators/emi" if tid in ("banking", "interest_rates") else None,
                }
            )

    # 2. Profile-based nudges (consented profile from Member 1)
    if "home" in loans or "banking" in interests:
        recs.append(
            {
                "type": "profile_match",
                "topic_id": "interest_rates",
                "reason": "Based on your banking interest or home loan profile.",
                "title": "How Repo Rate Changes Your EMI",
                "route": "/learn/interest_rates",
                "calculator_route": "/calculators/emi?rate=8.5&change=0.25",
            }
        )
    if "stocks" in interests or "ipo" in interests:
        recs.append(
            {
                "type": "profile_match",
                "topic_id": "ipo",
                "reason": "Understand IPO allotment, GMP risks, and listing fundamentals.",
                "title": "IPO Basics & Allotment Mechanics",
                "route": "/learn/ipo",
                "calculator_route": "/calculators/cagr",
            }
        )

    # 3. Unfinished lessons
    unfinished_stmt = (
        select(LearnLesson, LearnLessonTranslation)
        .join(LearnLessonTranslation, LearnLesson.id == LearnLessonTranslation.lesson_id)
        .where(
            LearnLesson.is_published.is_(True),
            LearnLessonTranslation.language == language,
        )
        .order_by(LearnLesson.id)
    )
    unfinished_lessons = []
    for lsn, tr in db.execute(unfinished_stmt).all():
        if lsn.id not in completed_ids:
            unfinished_lessons.append(
                {
                    "lesson_id": lsn.id,
                    "slug": lsn.slug,
                    "topic_id": lsn.topic_id,
                    "title": tr.title,
                    "reading_minutes": lsn.reading_minutes,
                    "related_calculator": lsn.related_calculator,
                    "route": f"/learn/{lsn.topic_id}",
                }
            )
        if len(unfinished_lessons) >= 5:
            break

    # 4. Unassessed topics prompt
    unassessed_prompts = [
        {
            "topic_id": tid,
            "title": f"Take your baseline {tid.replace('_', ' ').title()} quiz",
            "route": f"/quiz/{tid}",
        }
        for tid in score_summary["unassessed_topics"][:4]
    ]

    return {
        "recommendations": recs[:6],
        "unfinished_lessons": unfinished_lessons,
        "unassessed_topic_quizzes": unassessed_prompts,
        "profile_used": bool(profile),
    }
