"""Tests for quiz secrecy, idempotent submissions, XP prevention, News-to-Quiz, and Knowledge Score."""

from backend.services import news_quiz_service


def test_quiz_answer_secrecy_idempotency_and_practice_separation(client):
    headers = {"Authorization": "Bearer user-1-token"}

    # 1. Fetch topic quiz and assert answers/explanations are NOT exposed
    q_resp = client.get("/api/v1/learning/quiz/topic/inflation", headers=headers)
    assert q_resp.status_code == 200
    quiz = q_resp.json()["data"]
    assert quiz["total_questions"] >= 5
    for q in quiz["questions"]:
        assert "explanation" not in q
        assert "explanation_en" not in q
        for opt in q["options"]:
            assert "is_correct" not in opt

    # Build answers payload (pick option index 0 for all questions)
    answers = [{"question_id": q["id"], "selected_option_id": q["options"][0]["id"]} for q in quiz["questions"]]
    idem_key = "test-idem-key-inflation-001"

    # 2. First submission
    sub1 = client.post(
        "/api/v1/learning/quiz/submit",
        headers=headers,
        json={"quiz_id": quiz["id"], "idempotency_key": idem_key, "answers": answers},
    )
    assert sub1.status_code == 200
    d1 = sub1.json()["data"]
    assert d1["duplicate_submission"] is False
    assert d1["is_first_attempt"] is True
    assert len(d1["review"]) == len(quiz["questions"])

    score_after_1 = client.get("/api/v1/learning/score", headers=headers).json()["data"]
    xp_after_1 = score_after_1["total_xp"]

    # 3. Duplicate submission with same idempotency_key grants 0 extra XP
    sub_dup = client.post(
        "/api/v1/learning/quiz/submit",
        headers=headers,
        json={"quiz_id": quiz["id"], "idempotency_key": idem_key, "answers": answers},
    )
    assert sub_dup.status_code == 200
    d_dup = sub_dup.json()["data"]
    assert d_dup["duplicate_submission"] is True
    assert d_dup["xp_awarded_now"] == 0

    score_after_dup = client.get("/api/v1/learning/score", headers=headers).json()["data"]
    assert score_after_dup["total_xp"] == xp_after_1

    # 4. Practice retry with new idempotency key is classified as practice and gives 0 duplicate XP
    sub_prac = client.post(
        "/api/v1/learning/quiz/submit",
        headers=headers,
        json={"quiz_id": quiz["id"], "idempotency_key": "test-idem-key-inflation-002", "answers": answers},
    )
    assert sub_prac.status_code == 200
    d_prac = sub_prac.json()["data"]
    assert d_prac["is_first_attempt"] is False
    assert d_prac["is_practice"] is True
    assert d_prac["xp_awarded_now"] == 0


def test_news_to_quiz_article_123_and_unavailable_fallback(client, monkeypatch):
    headers = {"Authorization": "Bearer user-1-token"}

    # Shared demo scenario article 123
    r123 = client.post("/api/v1/learning/quiz/news/123", headers=headers)
    assert r123.status_code == 200
    q123 = r123.json()["data"]
    assert q123["article_id"] == 123
    assert q123["topic_id"] == "interest_rates"
    bps_q = next((q for q in q123["questions"] if "25 basis points" in q["prompt"]), None)
    assert bps_q is not None
    labels = [o["label"] for o in bps_q["options"]]
    assert labels == ["25%", "2.5%", "0.25%", "0.025%"]

    # Submit 0.25% choice and verify post-submission explanation
    correct_opt = next(o for o in bps_q["options"] if o["label"] == "0.25%")
    answers = [
        {
            "question_id": q["id"],
            "selected_option_id": correct_opt["id"] if q["id"] == bps_q["id"] else q["options"][0]["id"],
        }
        for q in q123["questions"]
    ]
    sub = client.post(
        "/api/v1/learning/quiz/submit",
        headers=headers,
        json={"quiz_id": q123["id"], "idempotency_key": "article-123-submit-1", "answers": answers},
    )
    assert sub.status_code == 200
    sd = sub.json()["data"]
    assert sd["related_article_url"] == "/news/123"
    assert sd["related_lesson_route"] == "/learn/interest_rates"
    bps_review = next(r for r in sd["review"] if r["question_id"] == bps_q["id"])
    assert bps_review["is_correct"] is True
    assert "100 basis points" in bps_review["explanation"]

    # Unavailable article facts fallback gracefully to topic quiz without hallucination
    async def fake_unavailable(_article_id, _settings, bearer_token=None):
        return None, False

    monkeypatch.setattr(news_quiz_service, "fetch_article_facts", fake_unavailable)
    r999 = client.post("/api/v1/learning/quiz/news/999", headers=headers)
    assert r999.status_code == 200
    d999 = r999.json()["data"]
    assert d999["status"] == "insufficient_evidence"
    assert d999["fallback_quiz"] is not None


def test_knowledge_score_unassessed_topics_and_recommendations(client):
    headers = {"Authorization": "Bearer user-2-token"}
    sc = client.get("/api/v1/learning/score", headers=headers).json()["data"]
    assert len(sc["unassessed_topics"]) == 8
    assert sc["radar_ready"] is False
    assert "formula" in sc and "First-Attempt Accuracy" in sc["formula"]

    recs = client.get("/api/v1/learning/recommendations", headers=headers).json()["data"]
    assert len(recs["unfinished_lessons"]) >= 1
    assert len(recs["unassessed_topic_quizzes"]) >= 1
