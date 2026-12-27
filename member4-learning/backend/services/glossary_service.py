"""Financial Dictionary service with trilingual explanations and Member 2 fast lookup."""

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.models.learning import LearnGlossary, LearnGlossaryTranslation
from backend.repositories import glossary_repo


def _pick_glossary_translation(
    translations: List[LearnGlossaryTranslation], language: str
) -> Optional[LearnGlossaryTranslation]:
    by_lang = {t.language: t for t in translations}
    return by_lang.get(language) or by_lang.get("en") or (translations[0] if translations else None)


def serialize_glossary_entry(entry: LearnGlossary, language: str = "en") -> Dict[str, Any]:
    """Serialize a glossary entry with requested language and full en/hi/gu map."""
    picked = _pick_glossary_translation(entry.translations, language)
    all_langs = {
        t.language: {
            "term": t.term_localized,
            "definition": t.definition,
            "example": t.example_text,
            "review_status": t.review_status,
        }
        for t in entry.translations
    }
    return {
        "id": entry.id,
        "term_slug": entry.term_slug,
        "term_en": entry.term_en,
        "topic_id": entry.topic_id,
        "language": picked.language if picked else "en",
        "term": picked.term_localized if picked else entry.term_en,
        "definition": picked.definition if picked else "",
        "example": picked.example_text if picked else "",
        "translations": all_langs,
        "related_terms": entry.related_terms or [],
        "related_lesson_slug": entry.related_lesson_slug,
        "related_calculator": entry.related_calculator,
        "review_status": entry.review_status,
    }


def list_glossary(
    db: Session,
    q: Optional[str] = None,
    letter: Optional[str] = None,
    topic_id: Optional[str] = None,
    language: str = "en",
) -> List[Dict[str, Any]]:
    entries = glossary_repo.search_glossary(db, q=q, letter=letter, topic_id=topic_id)
    return [serialize_glossary_entry(e, language=language) for e in entries]


def get_glossary_term(db: Session, term: str, language: str = "en") -> Optional[Dict[str, Any]]:
    entry = glossary_repo.get_glossary_by_term(db, term)
    if entry is None:
        return None
    return serialize_glossary_entry(entry, language=language)
