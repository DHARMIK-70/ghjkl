-- SmartMoney Member 4 Learning Service Schema (MySQL 8)
-- Database: smartmoney | Character Set: utf8mb4

CREATE DATABASE IF NOT EXISTS smartmoney
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smartmoney;

CREATE TABLE IF NOT EXISTS learn_course_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  slug VARCHAR(80) NOT NULL UNIQUE,
  topic_id VARCHAR(64) NOT NULL,
  title_en VARCHAR(150) NOT NULL,
  title_hi VARCHAR(150) NOT NULL,
  title_gu VARCHAR(150) NOT NULL,
  description_en TEXT NOT NULL,
  icon VARCHAR(64) NOT NULL DEFAULT 'book-open',
  display_order INT NOT NULL DEFAULT 0,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX idx_cat_topic (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_courses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  slug VARCHAR(120) NOT NULL UNIQUE,
  topic_id VARCHAR(64) NOT NULL,
  level VARCHAR(32) NOT NULL DEFAULT 'beginner',
  title_en VARCHAR(200) NOT NULL,
  title_hi VARCHAR(200) NOT NULL,
  title_gu VARCHAR(200) NOT NULL,
  summary_en TEXT NOT NULL,
  estimated_minutes INT NOT NULL DEFAULT 20,
  review_status VARCHAR(32) NOT NULL DEFAULT 'ai_draft',
  is_published BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_courses_category FOREIGN KEY (category_id) REFERENCES learn_course_categories(id) ON DELETE CASCADE,
  INDEX idx_course_cat (category_id),
  INDEX idx_course_topic (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_chapters (
  id INT AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  chapter_order INT NOT NULL DEFAULT 1,
  title_en VARCHAR(200) NOT NULL,
  title_hi VARCHAR(200) NOT NULL,
  title_gu VARCHAR(200) NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_chapters_course FOREIGN KEY (course_id) REFERENCES learn_courses(id) ON DELETE CASCADE,
  INDEX idx_chapter_course (course_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_lessons (
  id INT AUTO_INCREMENT PRIMARY KEY,
  chapter_id INT NOT NULL,
  slug VARCHAR(120) NOT NULL UNIQUE,
  topic_id VARCHAR(64) NOT NULL,
  lesson_order INT NOT NULL DEFAULT 1,
  difficulty VARCHAR(32) NOT NULL DEFAULT 'beginner',
  reading_minutes INT NOT NULL DEFAULT 5,
  related_calculator VARCHAR(64) NULL,
  related_news_article_id INT NULL,
  review_status VARCHAR(32) NOT NULL DEFAULT 'ai_draft',
  reviewer_notes TEXT NULL,
  reviewed_at DATETIME(6) NULL,
  is_published BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_lessons_chapter FOREIGN KEY (chapter_id) REFERENCES learn_chapters(id) ON DELETE CASCADE,
  INDEX idx_lesson_chapter (chapter_id),
  INDEX idx_lesson_topic (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_lesson_translations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  lesson_id INT NOT NULL,
  language VARCHAR(8) NOT NULL,
  title VARCHAR(220) NOT NULL,
  summary TEXT NOT NULL,
  content_markdown TEXT NOT NULL,
  indian_example TEXT NOT NULL,
  key_takeaways JSON NOT NULL,
  interactive_exercise JSON NOT NULL,
  review_status VARCHAR(32) NOT NULL DEFAULT 'unreviewed',
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_lesson_trans_lesson FOREIGN KEY (lesson_id) REFERENCES learn_lessons(id) ON DELETE CASCADE,
  CONSTRAINT uq_lesson_lang UNIQUE (lesson_id, language),
  INDEX idx_lesson_trans_lang (language)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_user_progress (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  lesson_id INT NOT NULL,
  status VARCHAR(32) NOT NULL DEFAULT 'in_progress',
  progress_percent INT NOT NULL DEFAULT 0,
  xp_awarded INT NOT NULL DEFAULT 0,
  last_position_seconds INT NOT NULL DEFAULT 0,
  completed_at DATETIME(6) NULL,
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_progress_lesson FOREIGN KEY (lesson_id) REFERENCES learn_lessons(id) ON DELETE CASCADE,
  CONSTRAINT uq_user_lesson_progress UNIQUE (user_id, lesson_id),
  INDEX idx_progress_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_saved_lessons (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  lesson_id INT NOT NULL,
  note VARCHAR(500) NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_saved_lesson FOREIGN KEY (lesson_id) REFERENCES learn_lessons(id) ON DELETE CASCADE,
  CONSTRAINT uq_user_saved_lesson UNIQUE (user_id, lesson_id),
  INDEX idx_saved_lesson_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_glossary (
  id INT AUTO_INCREMENT PRIMARY KEY,
  term_slug VARCHAR(100) NOT NULL UNIQUE,
  term_en VARCHAR(150) NOT NULL,
  topic_id VARCHAR(64) NOT NULL,
  related_terms JSON NOT NULL,
  related_lesson_slug VARCHAR(120) NULL,
  related_calculator VARCHAR(64) NULL,
  review_status VARCHAR(32) NOT NULL DEFAULT 'ai_draft',
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX idx_glossary_term_en (term_en),
  INDEX idx_glossary_topic (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_glossary_translations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  glossary_id INT NOT NULL,
  language VARCHAR(8) NOT NULL,
  term_localized VARCHAR(160) NOT NULL,
  definition TEXT NOT NULL,
  example_text TEXT NOT NULL,
  review_status VARCHAR(32) NOT NULL DEFAULT 'unreviewed',
  CONSTRAINT fk_glossary_trans_entry FOREIGN KEY (glossary_id) REFERENCES learn_glossary(id) ON DELETE CASCADE,
  CONSTRAINT uq_glossary_lang UNIQUE (glossary_id, language),
  INDEX idx_glossary_trans_lang (language)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_quizzes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  slug VARCHAR(120) NOT NULL UNIQUE,
  quiz_type VARCHAR(32) NOT NULL,
  topic_id VARCHAR(64) NOT NULL,
  difficulty VARCHAR(32) NOT NULL DEFAULT 'beginner',
  title_en VARCHAR(220) NOT NULL,
  title_hi VARCHAR(220) NOT NULL,
  title_gu VARCHAR(220) NOT NULL,
  time_limit_seconds INT NULL,
  article_id INT NULL,
  source_version_ref VARCHAR(255) NULL,
  review_status VARCHAR(32) NOT NULL DEFAULT 'ai_draft',
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX idx_quiz_type (quiz_type),
  INDEX idx_quiz_topic (topic_id),
  INDEX idx_quiz_article (article_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_questions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  quiz_id INT NOT NULL,
  topic_id VARCHAR(64) NOT NULL,
  question_type VARCHAR(32) NOT NULL DEFAULT 'mcq',
  difficulty VARCHAR(32) NOT NULL DEFAULT 'beginner',
  question_order INT NOT NULL DEFAULT 1,
  prompt_en TEXT NOT NULL,
  prompt_hi TEXT NOT NULL,
  prompt_gu TEXT NOT NULL,
  explanation_en TEXT NOT NULL,
  explanation_hi TEXT NOT NULL,
  explanation_gu TEXT NOT NULL,
  source_ref VARCHAR(255) NULL,
  related_lesson_slug VARCHAR(120) NULL,
  related_calculator VARCHAR(64) NULL,
  review_status VARCHAR(32) NOT NULL DEFAULT 'ai_draft',
  CONSTRAINT fk_questions_quiz FOREIGN KEY (quiz_id) REFERENCES learn_quizzes(id) ON DELETE CASCADE,
  INDEX idx_question_quiz (quiz_id),
  INDEX idx_question_topic (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_question_options (
  id INT AUTO_INCREMENT PRIMARY KEY,
  question_id INT NOT NULL,
  option_order INT NOT NULL DEFAULT 1,
  label_en VARCHAR(400) NOT NULL,
  label_hi VARCHAR(400) NOT NULL,
  label_gu VARCHAR(400) NOT NULL,
  is_correct BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT fk_options_question FOREIGN KEY (question_id) REFERENCES learn_questions(id) ON DELETE CASCADE,
  INDEX idx_option_question (question_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_quiz_attempts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  quiz_id INT NOT NULL,
  topic_id VARCHAR(64) NOT NULL,
  idempotency_key VARCHAR(120) NOT NULL,
  is_first_attempt BOOLEAN NOT NULL DEFAULT TRUE,
  is_practice BOOLEAN NOT NULL DEFAULT FALSE,
  total_questions INT NOT NULL,
  correct_count INT NOT NULL,
  score_percent DECIMAL(5, 2) NOT NULL,
  xp_awarded INT NOT NULL DEFAULT 0,
  duration_seconds INT NULL,
  ist_attempt_date DATE NOT NULL,
  submitted_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_attempt_quiz FOREIGN KEY (quiz_id) REFERENCES learn_quizzes(id) ON DELETE CASCADE,
  CONSTRAINT uq_user_quiz_idempotency UNIQUE (user_id, idempotency_key),
  INDEX idx_attempt_user (user_id),
  INDEX idx_attempt_topic (topic_id),
  INDEX idx_attempt_ist_date (ist_attempt_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_quiz_answers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  attempt_id INT NOT NULL,
  question_id INT NOT NULL,
  selected_option_id INT NOT NULL,
  is_correct BOOLEAN NOT NULL,
  CONSTRAINT fk_answer_attempt FOREIGN KEY (attempt_id) REFERENCES learn_quiz_attempts(id) ON DELETE CASCADE,
  CONSTRAINT fk_answer_question FOREIGN KEY (question_id) REFERENCES learn_questions(id) ON DELETE CASCADE,
  INDEX idx_answer_attempt (attempt_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_topic_scores (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  topic_id VARCHAR(64) NOT NULL,
  first_attempt_total INT NOT NULL DEFAULT 0,
  first_attempt_correct INT NOT NULL DEFAULT 0,
  practice_total INT NOT NULL DEFAULT 0,
  practice_correct INT NOT NULL DEFAULT 0,
  first_attempt_accuracy DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  practice_accuracy DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  topic_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  is_assessed BOOLEAN NOT NULL DEFAULT FALSE,
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  CONSTRAINT uq_user_topic_score UNIQUE (user_id, topic_id),
  INDEX idx_topic_score_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_knowledge_scores (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  overall_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  total_xp INT NOT NULL DEFAULT 0,
  completed_lessons_count INT NOT NULL DEFAULT 0,
  quizzes_attempted_count INT NOT NULL DEFAULT 0,
  first_attempt_accuracy DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  practice_accuracy DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
  history_points JSON NOT NULL,
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_achievements (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(64) NOT NULL UNIQUE,
  title_en VARCHAR(120) NOT NULL,
  title_hi VARCHAR(120) NOT NULL,
  title_gu VARCHAR(120) NOT NULL,
  description_en VARCHAR(300) NOT NULL,
  xp_reward INT NOT NULL DEFAULT 25,
  badge_icon VARCHAR(64) NOT NULL DEFAULT 'award'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_user_achievements (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  achievement_id INT NOT NULL,
  earned_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_user_ach_ach FOREIGN KEY (achievement_id) REFERENCES learn_achievements(id) ON DELETE CASCADE,
  CONSTRAINT uq_user_achievement UNIQUE (user_id, achievement_id),
  INDEX idx_user_ach_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_streaks (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  current_streak INT NOT NULL DEFAULT 0,
  longest_streak INT NOT NULL DEFAULT 0,
  last_activity_ist_date DATE NULL,
  leaderboard_opt_in BOOLEAN NOT NULL DEFAULT FALSE,
  updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_daily_facts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  topic_id VARCHAR(64) NOT NULL,
  fact_en TEXT NOT NULL,
  fact_hi TEXT NOT NULL,
  fact_gu TEXT NOT NULL,
  source_ref VARCHAR(255) NULL,
  display_order INT NOT NULL DEFAULT 1,
  INDEX idx_daily_fact_topic (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_saved_calculations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  calculator_type VARCHAR(64) NOT NULL,
  title VARCHAR(160) NOT NULL,
  primary_amount DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
  inputs_json JSON NOT NULL,
  outputs_json JSON NOT NULL,
  consent_granted BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX idx_saved_calc_user (user_id),
  INDEX idx_saved_calc_type (calculator_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_saved_scenarios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  scenario_type VARCHAR(64) NOT NULL,
  title VARCHAR(160) NOT NULL,
  headline_amount DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
  inputs_json JSON NOT NULL,
  outputs_json JSON NOT NULL,
  consent_granted BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX idx_saved_scen_user (user_id),
  INDEX idx_saved_scen_type (scenario_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learn_completion_certificates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  course_id INT NOT NULL,
  certificate_code VARCHAR(64) NOT NULL UNIQUE,
  learner_name VARCHAR(150) NOT NULL,
  issued_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_cert_course FOREIGN KEY (course_id) REFERENCES learn_courses(id) ON DELETE CASCADE,
  CONSTRAINT uq_user_course_certificate UNIQUE (user_id, course_id),
  INDEX idx_cert_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
