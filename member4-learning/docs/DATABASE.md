# Member 4 Database Schema (`learn_*` Tables)

Database: `smartmoney` | Character Set: `utf8mb4` | Collation: `utf8mb4_unicode_ci`

Member 4 exclusively owns these **23 tables**:

1. `learn_course_categories` — 15 financial literacy categories mapped to shared topic identifiers
2. `learn_courses` — Courses across beginner, intermediate, and advanced paths
3. `learn_chapters` — Ordered chapters inside each course
4. `learn_lessons` — Lesson metadata, reading time, calculator links, review status (`ai_draft` / `pending_review` / `human_reviewed`)
5. `learn_lesson_translations` — Localized lesson titles, markdown body, Indian examples, takeaways, and exercises (`en`, `hi`, `gu`)
6. `learn_user_progress` — Per-user lesson completion, reading progress, and one-time XP awards
7. `learn_saved_lessons` — User lesson bookmarks and notes
8. `learn_glossary` — 104 financial terms with topic, lesson, and calculator cross-links
9. `learn_glossary_translations` — Trilingual term names, plain definitions, and Indian examples (`en`, `hi`, `gu`)
10. `learn_quizzes` — Daily, topic, course, news, timed, scenario, true/false, terminology, and revision quizzes
11. `learn_questions` — 115+ quiz questions with explanations and source references
12. `learn_question_options` — Answer choices (`is_correct` stored server-side only)
13. `learn_quiz_attempts` — Idempotent quiz attempts (`UNIQUE(user_id, idempotency_key)`), first-attempt vs practice flags, `DECIMAL(5,2)` score, IST date
14. `learn_quiz_answers` — Per-question chosen option and server-evaluated correctness
15. `learn_topic_scores` — Per-topic accuracy distinguishing `first_attempt_*` vs `practice_*`
16. `learn_knowledge_scores` — Overall educational score (`DECIMAL(5,2)`), XP total, and historical improvement points
17. `learn_achievements` — Badge catalog
18. `learn_user_achievements` — Unlocked user badges
19. `learn_streaks` — Daily IST (`UTC+05:30`) learning streaks and opt-in leaderboard preference
20. `learn_daily_facts` — Localized daily financial literacy facts
21. `learn_saved_calculations` — Consent-gated saved calculator runs (`DECIMAL(18,2)` primary amount)
22. `learn_saved_scenarios` — Consent-gated saved simulator/stress scenarios (`DECIMAL(18,2)` headline amount)
23. `learn_completion_certificates` — Course completion certificates with unique codes

## MySQL 8 Setup
```sql
CREATE DATABASE IF NOT EXISTS smartmoney CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Run `database/schema.sql` or `python database/migrate.py`.
