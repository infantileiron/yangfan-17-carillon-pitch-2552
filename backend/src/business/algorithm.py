from dataclasses import asdict
from statistics import fmean

from .backtest import select_and_backtest
from .observations import assemble
from .retuning import RETUNE, worklist


def analyze(rows, parameter):
    output = []
    backtests = []
    for series in assemble(rows):
        model, state, errors, baseline = select_and_backtest(series.readings_cents)
        output.extend(worklist(series, model, state, parameter))
        backtests.append({
            "bell": series.bell,
            "model": asdict(model),
            "backtest_mae_cents": {str(step): round(value, 4) for step, value in errors.items()},
            "persistence_mae_cents": {str(step): round(value, 4) for step, value in baseline.items()},
        })
    output.sort(key=lambda item: (item["decision"] != RETUNE, item["schedule_at"], -abs(item["forecast_cents"]), item["bell"]))
    retune_count = len({item["bell"] for item in output if item["decision"] == RETUNE})
    model_mae = fmean(value for item in backtests for value in item["backtest_mae_cents"].values())
    baseline_mae = fmean(value for item in backtests for value in item["persistence_mae_cents"].values())
    return {
        "summary": f"{len(backtests)} 口钟完成三步预报，{retune_count} 口钟进入复调准备。",
        "rows": output,
        "backtests": backtests,
        "metrics": [
            {"label": "滚动三步平均 MAE（音分）", "value": round(model_mae, 4)},
            {"label": "末值基准 MAE（音分）", "value": round(baseline_mae, 4)},
            {"label": "需准备复调的钟", "value": retune_count},
        ],
        "notes": ["滚动回测按预测时可见的采样逐步更新。模型选择使用留出区间之前的数据。", "预报仅安排复测顺序。实际音高仍以调音台的频率计为准。"],
    }
