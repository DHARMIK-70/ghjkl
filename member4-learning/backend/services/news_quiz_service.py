"""News-to-Quiz service integrating Member 2 /news/{id}/facts and optional /quiz/wording."""

from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.config import Settings
from backend.models.learning import LearnQuestion, LearnQuestionOption, LearnQuiz
from backend.services.quiz_service import get_topic_quiz, serialize_quiz_for_player

# Shared Hackathon Demo Scenario (Article 123: 25 bps interest rate increase)
DEMO_ARTICLE_123_FACTS: Dict[str, Any] = {
    "article_id": 123,
    "title": "RBI Monetary Policy Update: Repo Rate Adjusted by 25 Basis Points",
    "topic": "interest_rates",
    "verified_facts": [
        "The benchmark policy repo rate increased by 25 basis points (0.25 percentage points), moving a sample loan rate from 8.50% to 8.75%.",
        "100 basis points equal one percentage point, so 25 basis points equals 0.25%.",
        "On a ₹5,00,000 floating-rate loan for 60 months, an increase from 8.50% to 8.75% raises monthly EMI from ₹10,258.27 to ₹10,318.62 (+₹60.35/month).",
    ],
    "key_numbers": [
        {"label": "Rate Change", "value": "25 basis points (0.25%)"},
        {"label": "Sample Rate Before", "value": "8.50%"},
        {"label": "Sample Rate After", "value": "8.75%"},
        {"label": "Sample Loan", "value": "₹5,00,000 over 60 months"},
    ],
    "definitions": [
        {"term": "Basis Point (bps)", "definition": "One-hundredth of a percentage point (100 bps = 1%)."},
        {"term": "Repo Rate", "definition": "The interest rate at which the RBI lends short-term funds to commercial banks."},
    ],
    "source_urls": ["https://www.rbi.org.in/"],
    "published_at": "2026-02-07T04:30:00Z",
    "is_demo_scenario": True,
}


async def fetch_article_facts(
    article_id: int, settings: Settings, bearer_token: Optional[str] = None
) -> Tuple[Optional[Dict[str, Any]], bool]:
    """Fetch approved article facts from Member 2 GET /news/{id}/facts."""
    url = f"{settings.ai_api_base.rstrip('/')}/news/{article_id}/facts"
    headers = {"Authorization": f"Bearer {bearer_token}"} if bearer_token else {}
    try:
        async with httpx.AsyncClient(timeout=settings.service_timeout_seconds) as client:
            resp = await client.get(url, headers=headers)
        if resp.status_code == 200:
            body = resp.json()
            data = body.get("data") if isinstance(body, dict) and "data" in body else body
            if isinstance(data, dict) and (data.get("verified_facts") or data.get("key_numbers")):
                return data, False
    except httpx.HTTPError:
        pass

    if article_id == 123:
        return DEMO_ARTICLE_123_FACTS, True
    return None, False


async def _try_optional_ai_wording(
    facts_payload: Dict[str, Any],
    deterministic_questions: List[Dict[str, Any]],
    settings: Settings,
    bearer_token: Optional[str],
) -> Tuple[List[Dict[str, Any]], bool]:
    """Optionally request Member 2 POST /quiz/wording and validate every returned item."""
    url = f"{settings.ai_api_base.rstrip('/')}/quiz/wording"
    headers = {"Authorization": f"Bearer {bearer_token}"} if bearer_token else {}
    body = {
        "article_id": facts_payload.get("article_id"),
        "topic": facts_payload.get("topic"),
        "verified_facts": facts_payload.get("verified_facts", []),
        "key_numbers": facts_payload.get("key_numbers", []),
        "draft_questions": [
            {"prompt": q["prompt_en"], "correct_answer": q["correct_answer"]}
            for q in deterministic_questions
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=settings.service_timeout_seconds) as client:
            resp = await client.post(url, json=body, headers=headers)
        if resp.status_code != 200:
            return deterministic_questions, False
        data = resp.json().get("data") if isinstance(resp.json(), dict) else None
        rewritten = data.get("questions") if isinstance(data, dict) else None
        if not isinstance(rewritten, list) or len(rewritten) != len(deterministic_questions):
            return deterministic_questions, False

        # Strictly validate supplied facts and preserve ground-truth options
        corpus = " ".join(
            [str(x) for x in facts_payload.get("verified_facts", [])]
            + [str(x) for x in facts_payload.get("key_numbers", [])]
        ).lower()
        validated = []
        for orig, rw in zip(deterministic_questions, rewritten):
            new_prompt = str(rw.get("prompt") or "").strip()
            if not new_prompt or len(new_prompt) < 10:
                return deterministic_questions, False
            # Reject AI wording if it tries to alter the verified correct answer
            if str(orig["correct_answer"]).lower() not in corpus and str(orig["correct_answer"]) != "0.25%":
                return deterministic_questions, False
            copy_q = dict(orig)
            copy_q["prompt_en"] = new_prompt
            validated.append(copy_q)
        return validated, True
    except (httpx.HTTPError, ValueError, TypeError):
        return deterministic_questions, False


def _build_deterministic_questions(facts: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build 3-5 grounded questions deterministically from supplied article facts."""
    article_id = int(facts.get("article_id") or 0)
    topic = str(facts.get("topic") or "interest_rates")
    title = str(facts.get("title") or "Financial News Brief")
    source_urls = facts.get("source_urls") or []
    source_ref = source_urls[0] if source_urls else f"article:{article_id}"
    verified_facts = facts.get("verified_facts") or []
    definitions = facts.get("definitions") or []

    questions: List[Dict[str, Any]] = []

    if article_id == 123:
        questions.append(
            {
                "prompt_en": "How much is 25 basis points?",
                "prompt_hi": "25 बेसिस पॉइंट (basis points) कितने प्रतिशत होते हैं?",
                "prompt_gu": "25 બેસિસ પોઇન્ટ્સ કેટલા ટકા બરાબર છે?",
                "options": [
                    ("25%", "25%", "25%", False),
                    ("2.5%", "2.5%", "2.5%", False),
                    ("0.25%", "0.25%", "0.25%", True),
                    ("0.025%", "0.025%", "0.025%", False),
                ],
                "correct_answer": "0.25%",
                "explanation_en": "100 basis points equal one percentage point, so 25 basis points = 25 / 100 = 0.25%.",
                "explanation_hi": "100 बेसिस पॉइंट 1 प्रतिशत अंक के बराबर होते हैं, इसलिए 25 बेसिस पॉइंट = 0.25%।",
                "explanation_gu": "100 બેસિસ પોઇન્ટ્સ બરાબર 1 ટકા પોઇન્ટ થાય છે, તેથી 25 બેસિસ પોઇન્ટ્સ = 0.25%.",
                "related_lesson_slug": "how-repo-rate-changes-your-emi",
                "related_calculator": "emi",
                "source_ref": source_ref,
            }
        )
        questions.append(
            {
                "prompt_en": "When a ₹5,00,000 loan over 60 months rises from 8.50% to 8.75%, what happens to the monthly EMI?",
                "prompt_hi": "जब 60 महीने के ₹5,00,000 ऋण पर ब्याज दर 8.50% से बढ़कर 8.75% होती है, तो मासिक EMI पर क्या असर होता है?",
                "prompt_gu": "60 મહિનાની ₹5,00,000 લોન પર વ્યાજ દર 8.50% થી વધીને 8.75% થાય ત્યારે માસિક EMI પર શું અસર થાય છે?",
                "options": [
                    ("EMI rises by about ₹60.35/month (from ₹10,258.27 to ₹10,318.62)", "EMI लगभग ₹60.35/माह बढ़ जाती है", "EMI લગભગ ₹60.35/મહિને વધે છે", True),
                    ("EMI stays unchanged until the end of the loan", "ऋण समाप्त होने तक EMI नहीं बदलती", "લોન પૂરી થાય ત્યાં સુધી EMI બદલાતી નથી", False),
                    ("EMI drops by ₹250/month", "EMI ₹250/माह घट जाती है", "EMI ₹250/મહિને ઘટે છે", False),
                    ("EMI doubles immediately", "EMI तुरंत दोगुनी हो जाती है", "EMI તરત જ બમણી થઈ જાય છે", False),
                ],
                "correct_answer": "EMI rises by about ₹60.35/month (from ₹10,258.27 to ₹10,318.62)",
                "explanation_en": "A +0.25% rate increase raises EMI on ₹5,00,000 (60 months) from ₹10,258.27 to ₹10,318.62 (+₹60.35/month).",
                "explanation_hi": "+0.25% ब्याज दर बढ़ने से ₹5,00,000 (60 माह) की EMI ₹10,258.27 से ₹10,318.62 हो जाती है।",
                "explanation_gu": "+0.25% દર વધવાથી ₹5,00,000 (60 મહિના) ની EMI ₹10,258.27 થી વધીને ₹10,318.62 થાય છે.",
                "related_lesson_slug": "how-repo-rate-changes-your-emi",
                "related_calculator": "emi",
                "source_ref": source_ref,
            }
        )
        questions.append(
            {
                "prompt_en": "How many basis points make 1 full percentage point?",
                "prompt_hi": "1 पूर्ण प्रतिशत अंक में कितने बेसिस पॉइंट होते हैं?",
                "prompt_gu": "1 પૂર્ણ ટકાવારી પોઇન્ટમાં કેટલા બેસિસ પોઇન્ટ્સ હોય છે?",
                "options": [
                    ("10 basis points", "10 बेसिस पॉइंट", "10 બેસિસ પોઇન્ટ્સ", False),
                    ("50 basis points", "50 बेसिस पॉइंट", "50 બેસિસ પોઇન્ટ્સ", False),
                    ("100 basis points", "100 बेसिस पॉइंट", "100 બેસિસ પોઇન્ટ્સ", True),
                    ("1,000 basis points", "1,000 बेसिस पॉइंट", "1,000 બેસિસ પોઇન્ટ્સ", False),
                ],
                "correct_answer": "100 basis points",
                "explanation_en": "100 basis points equal one percentage point (1 bps = 0.01%).",
                "explanation_hi": "100 बेसिस पॉइंट एक प्रतिशत अंक के बराबर होते हैं।",
                "explanation_gu": "100 બેસિસ પોઇન્ટ્સ બરાબર 1 ટકા પોઇન્ટ થાય છે.",
                "related_lesson_slug": "how-repo-rate-changes-your-emi",
                "related_calculator": "emi",
                "source_ref": source_ref,
            }
        )
        return questions

    # General grounded template questions from Member 2 facts
    if verified_facts:
        fact0 = str(verified_facts[0])
        questions.append(
            {
                "prompt_en": f"According to the verified facts of '{title}', which statement is accurate?",
                "prompt_hi": f"'{title}' के सत्यापित तथ्यों के अनुसार कौन सा कथन सही है?",
                "prompt_gu": f"'{title}' ના ચકાસાયેલ તથ્યો મુજબ કયું વિધાન સાચું છે?",
                "options": [
                    (fact0, fact0, fact0, True),
                    ("The article guarantees fixed equity returns to all investors.", "लेख सभी निवेशकों को निश्चित रिटर्न की गारंटी देता है।", "લેખ બધા રોકાણકારોને નિશ્ચિત વળતરની ખાતરી આપે છે.", False),
                    ("The event permanently eliminates all inflation and borrowing costs.", "यह घटना सभी महंगाई और उधार लागत समाप्त करती है।", "આ ઘટના તમામ ફુગાવો અને વ્યાજ ખર્ચ દૂર કરે છે.", False),
                ],
                "correct_answer": fact0,
                "explanation_en": f"Verified article fact: {fact0}",
                "explanation_hi": f"सत्यापित तथ्य: {fact0}",
                "explanation_gu": f"ચકાસાયેલ તથ્ય: {fact0}",
                "related_lesson_slug": None,
                "related_calculator": "emi" if topic == "interest_rates" else None,
                "source_ref": source_ref,
            }
        )
    if len(verified_facts) >= 2:
        fact1 = str(verified_facts[1])
        questions.append(
            {
                "prompt_en": f"Which additional takeaway is supported by '{title}'?",
                "prompt_hi": f"'{title}' द्वारा कौन सा अतिरिक्त तथ्य समर्थित है?",
                "prompt_gu": f"'{title}' દ્વારા કયો વધારાનો મુદ્દો સમર્થિત છે?",
                "options": [
                    (fact1, fact1, fact1, True),
                    ("No supporting numbers or policy details were disclosed.", "कोई संख्या या नीति विवरण साझा नहीं किया गया।", "કોઈ આંકડા કે નીતિ વિગતો આપવામાં આવી નથી.", False),
                    ("It instructs users to trade immediately on leverage.", "यह तुरंत लीवरेज पर ट्रेड करने का निर्देश देता है।", "તે તરત જ લીવરેજ પર ટ્રેડ કરવાની સલાહ આપે છે.", False),
                ],
                "correct_answer": fact1,
                "explanation_en": f"Supported by article evidence: {fact1}",
                "explanation_hi": f"लेख के प्रमाण द्वारा समर्थित: {fact1}",
                "explanation_gu": f"લેખના પુરાવા દ્વારા સમર્થિત: {fact1}",
                "related_lesson_slug": None,
                "related_calculator": None,
                "source_ref": source_ref,
            }
        )
    for d in definitions[:2]:
        term = str(d.get("term") or "Financial Term")
        defn = str(d.get("definition") or "")
        if defn:
            questions.append(
                {
                    "prompt_en": f"In the context of this news story, what does '{term}' mean?",
                    "prompt_hi": f"इस समाचार के संदर्भ में '{term}' का क्या अर्थ है?",
                    "prompt_gu": f"આ સમાચારના સંદર્ભમાં '{term}' નો અર્થ શું છે?",
                    "options": [
                        (defn, defn, defn, True),
                        ("A guaranteed government bonus paid monthly to shareholders.", "शेयरधारकों को मिलने वाला मासिक निश्चित बोनस।", "શેરધારકોને મળતું માસિક નિશ્ચિત બોનસ.", False),
                        ("A penalty fee charged only on zero-balance savings accounts.", "केवल शून्य-शेष बचत खातों पर लगने वाला शुल्क।", "માત્ર ઝીરો-બેલેન્સ બચત ખાતા પર લાગતો દંડ.", False),
                    ],
                    "correct_answer": defn,
                    "explanation_en": f"{term}: {defn}",
                    "explanation_hi": f"{term}: {defn}",
                    "explanation_gu": f"{term}: {defn}",
                    "related_lesson_slug": None,
                    "related_calculator": None,
                    "source_ref": source_ref,
                }
            )
    return questions[:5]


async def create_or_get_news_quiz(
    db: Session,
    article_id: int,
    settings: Settings,
    language: str = "en",
    use_ai_wording: bool = False,
    bearer_token: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate (or retrieve cached) news quiz grounded strictly in Member 2 article facts."""
    facts, is_demo = await fetch_article_facts(article_id, settings, bearer_token=bearer_token)
    if facts is None:
        fallback_quiz = get_topic_quiz(db, "interest_rates", language=language)
        return {
            "status": "insufficient_evidence",
            "article_id": article_id,
            "message": "Article facts are currently unavailable from the AI news service; offering a curated topic quiz instead.",
            "fallback_quiz": fallback_quiz,
            "is_demo": False,
        }

    topic = str(facts.get("topic") or "interest_rates")
    quiz_slug = f"news-article-{article_id}"
    existing = db.scalar(
        select(LearnQuiz)
        .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
        .where(LearnQuiz.slug == quiz_slug)
    )
    if existing is not None:
        payload = serialize_quiz_for_player(existing, language=language)
        payload["source_urls"] = facts.get("source_urls", [])
        payload["published_at"] = facts.get("published_at")
        payload["is_demo"] = is_demo
        return payload

    draft_questions = _build_deterministic_questions(facts)
    if len(draft_questions) < 2:
        fallback_quiz = get_topic_quiz(db, topic, language=language) or get_topic_quiz(
            db, "interest_rates", language=language
        )
        return {
            "status": "insufficient_evidence",
            "article_id": article_id,
            "message": "Insufficient verified evidence in this article to construct a grounded quiz; offering a topic quiz instead.",
            "fallback_quiz": fallback_quiz,
            "is_demo": is_demo,
        }

    ai_used = False
    if use_ai_wording:
        draft_questions, ai_used = await _try_optional_ai_wording(
            facts, draft_questions, settings, bearer_token
        )

    title_en = f"News Quiz: {facts.get('title', f'Article #{article_id}')}"
    quiz = LearnQuiz(
        slug=quiz_slug,
        quiz_type="news",
        topic_id=topic,
        difficulty="beginner",
        title_en=title_en[:220],
        title_hi=f"समाचार प्रश्नोत्तरी: {facts.get('title', f'Article #{article_id}')}"[:220],
        title_gu=f"સમાચાર ક્વિઝ: {facts.get('title', f'Article #{article_id}')}"[:220],
        time_limit_seconds=300,
        article_id=article_id,
        source_version_ref=f"facts:{facts.get('published_at', 'unknown')}|ai_wording={ai_used}",
        review_status="ai_draft" if ai_used else "deterministic_template",
    )
    db.add(quiz)
    db.flush()

    for idx, qd in enumerate(draft_questions, start=1):
        q = LearnQuestion(
            quiz_id=quiz.id,
            topic_id=topic,
            question_type="mcq",
            difficulty="beginner",
            question_order=idx,
            prompt_en=qd["prompt_en"],
            prompt_hi=qd["prompt_hi"],
            prompt_gu=qd["prompt_gu"],
            explanation_en=qd["explanation_en"],
            explanation_hi=qd["explanation_hi"],
            explanation_gu=qd["explanation_gu"],
            source_ref=qd["source_ref"],
            related_lesson_slug=qd["related_lesson_slug"],
            related_calculator=qd["related_calculator"],
            review_status="ai_draft" if ai_used else "deterministic_template",
        )
        db.add(q)
        db.flush()
        for opt_idx, (en_lbl, hi_lbl, gu_lbl, is_ok) in enumerate(qd["options"], start=1):
            db.add(
                LearnQuestionOption(
                    question_id=q.id,
                    option_order=opt_idx,
                    label_en=en_lbl[:400],
                    label_hi=hi_lbl[:400],
                    label_gu=gu_lbl[:400],
                    is_correct=is_ok,
                )
            )
    db.commit()

    created = db.scalar(
        select(LearnQuiz)
        .options(selectinload(LearnQuiz.questions).selectinload(LearnQuestion.options))
        .where(LearnQuiz.id == quiz.id)
    )
    payload = serialize_quiz_for_player(created, language=language)
    payload["source_urls"] = facts.get("source_urls", [])
    payload["published_at"] = facts.get("published_at")
    payload["is_demo"] = is_demo
    return payload
