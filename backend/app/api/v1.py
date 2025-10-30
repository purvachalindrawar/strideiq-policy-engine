from fastapi import APIRouter, Path, Body, HTTPException
from pydantic import BaseModel
from typing import Optional, Any
from app.services.evaluator import evaluate_expense

router = APIRouter()

class ExpenseIn(BaseModel):
    expense_id: str
    amount: Optional[float] = None
    category: Optional[str] = None
    working_hours: Optional[int] = None
    employee_id: Optional[str] = None
    submitted_at: Optional[str] = None
    class Config:
        extra = "allow"

@router.post("/evaluate")
async def evaluate(org_id: str = Path(..., description="Organization id"),
                   expense: ExpenseIn = Body(...)):
    """
    Evaluate the provided expense against stored rules for the org.
    Returns matched_rules, winning_rule, actions, and a human-readable trace.
    """
    try:
        resp = evaluate_expense(org_id, expense.dict())
        return resp
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
