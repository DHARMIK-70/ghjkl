"""Database integrity, seed content counts, auth/role guards, user isolation, and frontend serving tests."""

from sqlalchemy import func, inspect, select

from backend.models.learning import LearnQuestion

EXPECTED_23_TABLES = {
    "learn_course_categories",
    "learn_courses",
    "learn_chapters",
    "learn_lessons",
    "learn_lesson_translations",
    "learn_user_progress",
    "learn_saved_lessons",
    "learn_glossary",
    "learn_glossary_translations",
    "learn_quizzes",
    "learn_questions",
    "learn_question_options",
    "learn_quiz_attempts",
    "learn_quiz_answers",
    "learn_topic_scores",
    "learn_knowledge_scores",
    "learn_achievements",
    "learn_user_achievements",
    "learn_streaks",
    "learn_daily_facts",
    "learn_saved_calculations",
    "learn_saved_scenarios",
    "learn_completion_certificates",
}


def test_all_23_tables_and_seed_counts(test_engine, db_session, client):
    inspector = inspect(test_engine)
    tables = set(inspector.get_table_names())
    assert EXPECTED_23_TABLES.issubset(tables)

    question_count = db_session.scalar(select(func.count(LearnQuestion.id))) or 0
    assert question_count >= 100

    courses_resp = client.get("/api/v1/learning/courses")
    assert courses_resp.status_code == 200
    cdata = courses_resp.json()["data"]
    assert len(cdata["categories"]) >= 15
    assert len(cdata["courses"]) >= 15
    total_lessons = sum(c["total_lessons"] for c in cdata["courses"])
    assert total_lessons >= 30

    glossary_resp = client.get("/api/v1/learning/glossary")
    assert glossary_resp.status_code == 200
    assert glossary_resp.json()["data"]["total"] >= 100

    # Staff analytics confirms >= 100 quiz questions and non-fake review counts
    staff_resp = client.get("/api/v1/learning/admin/analytics", headers={"Authorization": "Bearer staff-token"})
    assert staff_resp.status_code == 200
    adata = staff_resp.json()["data"]
    assert adata["total_lessons"] >= 30
    assert adata["total_glossary_terms"] >= 100
    assert adata["human_reviewed_lessons"] == 0


def test_trilingual_content_and_glossary_fast_lookup(client):
    for lang in ("en", "hi", "gu"):
        r = client.get(f"/api/v1/learning/glossary/repo_rate?language={lang}")
        assert r.status_code == 200
        d = r.json()["data"]
        assert d["language"] == lang
        assert len(d["definition"]) > 5

    missing = client.get("/api/v1/learning/glossary/nonexistent_term_xyz")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "GLOSSARY_TERM_NOT_FOUND"


def test_auth_failure_role_check_and_user_isolation(client):
    # Protected endpoints fail securely without token (401)
    assert client.get("/api/v1/learning/score").status_code == 401
    assert client.get("/api/v1/learning/calculators/saved").status_code == 401
    assert client.post("/api/v1/learning/lessons/1/complete", json={"progress_percent": 100}).status_code == 401

    # Invalid token rejected (401)
    assert client.get("/api/v1/learning/score", headers={"Authorization": "Bearer bad-token"}).status_code == 401

    # Learner cannot access staff /admin/ endpoint (403)
    assert client.get("/api/v1/learning/admin/analytics", headers={"Authorization": "Bearer user-1-token"}).status_code == 403

    # Consent enforcement & user isolation on saved calculations
    u1_headers = {"Authorization": "Bearer user-1-token"}
    u2_headers = {"Authorization": "Bearer user-2-token"}

    no_consent = client.post(
        "/api/v1/learning/calculators/saved",
        headers=u1_headers,
        json={"calculator_type": "emi", "title": "My EMI", "primary_amount": 10258.27, "inputs_json": {}, "outputs_json": {}, "consent_granted": False},
    )
    assert no_consent.status_code == 400
    assert no_consent.json()["error"]["code"] == "CONSENT_REQUIRED"

    saved_u1 = client.post(
        "/api/v1/learning/calculators/saved",
        headers=u1_headers,
        json={"calculator_type": "emi", "title": "User1 Home Loan", "primary_amount": 10258.27, "inputs_json": {"principal": 500000}, "outputs_json": {"previous_emi": 10258.27}, "consent_granted": True},
    )
    assert saved_u1.status_code == 201
    calc_id = saved_u1.json()["data"]["id"]

    # User 2 must not see or delete User 1's saved calculation
    u2_list = client.get("/api/v1/learning/calculators/saved", headers=u2_headers).json()["data"]["saved_calculations"]
    assert all(item["id"] != calc_id for item in u2_list)
    assert client.delete(f"/api/v1/learning/calculators/saved/{calc_id}", headers=u2_headers).status_code == 404


def test_dashboard_health_and_frontend_assets(client):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["data"]["status"] == "ok"

    dash = client.get("/api/v1/learning/dashboard", headers={"Authorization": "Bearer user-1-token"})
    assert dash.status_code == 200
    dd = dash.json()["data"]
    for key in ("knowledge_score", "completed_lessons", "streak", "daily_fact", "continue_learning", "recommended_lesson"):
        assert key in dd

    for asset in ("/frontend/module.js", "/frontend/module.css", "/frontend/standalone.html", "/frontend/i18n/en.json", "/frontend/i18n/hi.json", "/frontend/i18n/gu.json"):
        r = client.get(asset)
        assert r.status_code == 200, f"Missing frontend asset: {asset}"


def test_lesson_completion_certificate_bookmark_and_admin_review(client):
    u1_headers = {"Authorization": "Bearer user-1-token"}
    u2_headers = {"Authorization": "Bearer user-2-token"}
    staff_headers = {"Authorization": "Bearer staff-token"}

    # Fetch course-economics (2 lessons) and complete both for certificate
    c_resp = client.get("/api/v1/learning/courses/course-economics")
    assert c_resp.status_code == 200
    lessons = c_resp.json()["data"]["chapters"][0]["lessons"]
    assert len(lessons) == 2

    for lsn in lessons:
        done = client.post(
            f"/api/v1/learning/lessons/{lsn['id']}/complete",
            headers=u1_headers,
            json={"progress_percent": 100},
        )
        assert done.status_code == 200

    # Certificate issued on course completion
    c_after = client.get("/api/v1/learning/courses/course-economics", headers=u1_headers).json()["data"]
    assert c_after["certificate"] is not None
    assert c_after["certificate"]["certificate_code"].startswith("SM-CERT-")

    # Bookmark & user isolation
    bm = client.post("/api/v1/learning/bookmarks", headers=u1_headers, json={"lesson_id": lessons[0]["id"], "note": "Review bps"})
    assert bm.status_code == 201
    assert len(client.get("/api/v1/learning/bookmarks", headers=u2_headers).json()["data"]["bookmarks"]) == 0

    # Admin review status transition
    rev = client.post(
        "/api/v1/learning/admin/review",
        headers=staff_headers,
        json={"entity_type": "lesson", "entity_id": lessons[0]["id"], "review_status": "human_reviewed", "reviewer_notes": "Verified RBI math."},
    )
    assert rev.status_code == 200
    assert rev.json()["data"]["review_status"] == "human_reviewed"
