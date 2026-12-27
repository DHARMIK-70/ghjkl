"""What-If Simulator and Financial Stress Test routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.learning import LearnSavedScenario
from backend.repositories import saved_repo
from backend.schemas.simulator import SaveScenarioRequest, SimulatorRequest, StressTestRequest
from backend.services.auth_service import AuthenticatedUser, get_current_user
from backend.services.simulator_service import run_simulation, run_stress_test
from backend.utils.decimal_math import round_money
from backend.utils.ist_time import to_ist_iso
from backend.utils.response import error_response, success_response

router = APIRouter(tags=["Simulator & Stress Test"])


@router.post("/simulate")
def post_simulate(payload: SimulatorRequest):
    """Run one of the 7 What-If Simulator flows."""
    try:
        result = run_simulation(payload)
        return success_response(data=result, message="Simulation completed")
    except ValueError as exc:
        return error_response(code="VALIDATION_ERROR", message=str(exc), status_code=422)


@router.post("/stress-test")
def post_stress_test(payload: StressTestRequest):
    """Run 'Can Your Finances Handle It?' educational stress test."""
    try:
        result = run_stress_test(payload)
        return success_response(data=result, message="Stress test completed")
    except ValueError as exc:
        return error_response(code="VALIDATION_ERROR", message=str(exc), status_code=422)


@router.get("/simulator/saved")
def get_saved_scenarios(
    scenario_type: Optional[str] = Query(None),
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = saved_repo.list_saved_scenarios(db, user.id, scenario_type=scenario_type)
    items = [
        {
            "id": r.id,
            "scenario_type": r.scenario_type,
            "title": r.title,
            "headline_amount": float(r.headline_amount),
            "inputs": r.inputs_json,
            "outputs": r.outputs_json,
            "created_at": to_ist_iso(r.created_at),
        }
        for r in rows
    ]
    return success_response(data={"saved_scenarios": items}, message="Saved scenarios fetched")


@router.post("/simulator/saved")
def create_saved_scenario(
    payload: SaveScenarioRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.consent_granted:
        return error_response(
            code="CONSENT_REQUIRED",
            message="Explicit consent is required before saving personal financial stress scenarios.",
            status_code=400,
        )
    row = LearnSavedScenario(
        user_id=user.id,
        scenario_type=payload.scenario_type,
        title=payload.title,
        headline_amount=round_money(payload.headline_amount),
        inputs_json=payload.inputs_json,
        outputs_json=payload.outputs_json,
        consent_granted=True,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return success_response(
        data={"id": row.id, "scenario_type": row.scenario_type, "title": row.title},
        message="Scenario saved",
        status_code=201,
    )


@router.delete("/simulator/saved/{scenario_id}")
def delete_saved_scenario(
    scenario_id: int,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.scalar(
        select(LearnSavedScenario).where(
            LearnSavedScenario.id == scenario_id,
            LearnSavedScenario.user_id == user.id,
        )
    )
    if row is None:
        return error_response(code="NOT_FOUND", message="Saved scenario not found.", status_code=404)
    db.delete(row)
    db.commit()
    return success_response(data={"deleted_id": scenario_id}, message="Saved scenario deleted")
