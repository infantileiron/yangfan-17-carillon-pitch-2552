from fastapi import APIRouter, HTTPException

from src.config.settings import Session
from src.services.runs import require

from .retuning import summarize

router = APIRouter()


@router.get("/domain/retuning/{run_id}")
def retuning_plan(run_id: str):
    """Group flagged horizons into one earliest retuning appointment per bell."""
    with Session() as db:
        run = require(db, run_id)
        if run.status != "succeeded" or not run.result:
            raise HTTPException(409, "预报完成后才能生成复调单。")
        return {"run_id": run_id, "backtests": run.result["backtests"], **summarize(run.result)}
