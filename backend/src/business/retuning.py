from collections import Counter

from .backtest import HORIZONS
from .observations import INTERVAL, TIME_FORMAT
from .smoothing import forecast

RETUNE = "安排复调"
ROUTINE = "常规测音"


def worklist(series, parameters, state, threshold):
    rows = []
    for horizon in HORIZONS:
        cents = forecast(state, parameters, horizon)
        rows.append({
            "sample_id": f"{series.bell}-H{horizon}",
            "bell": series.bell,
            "horizon": horizon,
            "schedule_at": (series.last_reading + horizon * INTERVAL).strftime(TIME_FORMAT),
            "forecast_cents": round(cents, 3),
            "forecast_hz": round(series.reference_hz * 2 ** (cents / 1200), 4),
            "decision": RETUNE if abs(cents) >= threshold else ROUTINE,
        })
    return rows


def summarize(result):
    first_action = {}
    for row in result["rows"]:
        if row["decision"] == RETUNE:
            previous = first_action.get(row["bell"])
            if previous is None or row["schedule_at"] < previous["schedule_at"]:
                first_action[row["bell"]] = row
    queue = sorted(first_action.values(), key=lambda item: (item["schedule_at"], -abs(item["forecast_cents"]), item["bell"]))
    return {"queue": queue, "decision_counts": dict(Counter(row["decision"] for row in result["rows"]))}
