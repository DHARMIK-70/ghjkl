"""Repository for financial glossary entries and translations."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.models.learning import LearnGlossary, LearnGlossaryTranslation


def search_glossary(
    db: Session,
    q: Optional[str] = None,
    letter: Optional[str] = None,
    topic_id: Optional[str] = None,
) -> List[LearnGlossary]:
    stmt = select(LearnGlossary).options(selectinload(LearnGlossary.translations))
    if topic_id:
        stmt = stmt.where(LearnGlossary.topic_id == topic_id)
    if letter:
        stmt = stmt.where(LearnGlossary.term_en.ilike(f"{letter.strip()[0]}%"))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            (LearnGlossary.term_en.ilike(pattern))
            | (LearnGlossary.term_slug.ilike(pattern))
            | (LearnGlossary.id.in_(
                select(LearnGlossaryTranslation.glossary_id).where(
                    (LearnGlossaryTranslation.term_localized.ilike(pattern))
                    | (LearnGlossaryTranslation.definition.ilike(pattern))
                )
            ))
        )
    stmt = stmt.order_by(LearnGlossary.term_en)
    return list(db.scalars(stmt))


def get_glossary_by_term(db: Session, term: str) -> Optional[LearnGlossary]:
    normalized = term.strip().lower().replace(" ", "_").replace("-", "_")
    stmt = (
        select(LearnGlossary)
        .options(selectinload(LearnGlossary.translations))
        .where(
            (LearnGlossary.term_slug == normalized)
            | (LearnGlossary.term_slug == term.strip().lower())
            | (LearnGlossary.term_en.ilike(term.strip()))
        )
    )
    return db.scalar(stmt)
