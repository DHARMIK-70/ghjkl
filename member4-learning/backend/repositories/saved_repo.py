"""Repository for saved calculations and simulator scenarios."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.learning import LearnSavedCalculation, LearnSavedScenario


def list_saved_calculations(db: Session, user_id: int, calculator_type: Optional[str] = None) -> List[LearnSavedCalculation]:
    stmt = select(LearnSavedCalculation).where(LearnSavedCalculation.user_id == user_id)
    if calculator_type:
        stmt = stmt.where(LearnSavedCalculation.calculator_type == calculator_type)
    return list(db.scalars(stmt.order_by(LearnSavedCalculation.created_at.desc())))


def list_saved_scenarios(db: Session, user_id: int, scenario_type: Optional[str] = None) -> List[LearnSavedScenario]:
    stmt = select(LearnSavedScenario).where(LearnSavedScenario.user_id == user_id)
    if scenario_type:
        stmt = stmt.where(LearnSavedScenario.scenario_type == scenario_type)
    return list(db.scalars(stmt.order_by(LearnSavedScenario.created_at.desc())))
