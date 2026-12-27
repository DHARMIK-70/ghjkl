"""Financial Dictionary routes including Member 2 fast term lookup."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.services.glossary_service import get_glossary_term, list_glossary
from backend.utils.response import error_response, success_response

router = APIRouter(tags=["Financial Dictionary"])


@router.get("/glossary")
def search_glossary_terms(
    q: Optional[str] = Query(None),
    letter: Optional[str] = Query(None, min_length=1, max_length=1),
    topic_id: Optional[str] = Query(None),
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    db: Session = Depends(get_db),
):
    """Search glossary terms alphabetically, by topic, or by keyword in en/hi/gu."""
    terms = list_glossary(db, q=q, letter=letter, topic_id=topic_id, language=language)
    return success_response(
        data={"total": len(terms), "language": language, "terms": terms},
        message="Glossary entries retrieved",
    )


@router.get("/glossary/{term}")
def get_single_glossary_term(
    term: str,
    language: str = Query("en", pattern="^(en|hi|gu)$"),
    db: Session = Depends(get_db),
):
    """Fast lookup of a single term by slug or English name with documented 404 response."""
    entry = get_glossary_term(db, term=term, language=language)
    if entry is None:
        return error_response(
            code="GLOSSARY_TERM_NOT_FOUND",
            message=f"Glossary term '{term}' was not found.",
            status_code=404,
            details={"requested_term": term, "language": language},
        )
    return success_response(data=entry, message="Glossary term retrieved")
