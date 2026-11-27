from statistics import fmean

from .smoothing import fitted_states, forecast, parameter_grid

HORIZONS = (1, 2, 3)


def rolling_errors(values, states, parameters, first_target, after_last_target):
    errors = {horizon: [] for horizon in HORIZONS}
    baselines = {horizon: [] for horizon in HORIZONS}
    for target in range(first_target, after_last_target):
        for horizon in HORIZONS:
            origin = target - horizon
            observed = values[target]
            predicted = forecast(states[origin], parameters, horizon)
            errors[horizon].append(abs(observed - predicted))
            baselines[horizon].append(abs(observed - values[origin]))
    return (
        {horizon: fmean(errors[horizon]) for horizon in HORIZONS},
        {horizon: fmean(baselines[horizon]) for horizon in HORIZONS},
    )


def select_and_backtest(values):
    holdout_start = len(values) - 8
    candidates = []
    for parameters in parameter_grid():
        states = fitted_states(values[:holdout_start], parameters)
        scores, _ = rolling_errors(values, states, parameters, 8, holdout_start)
        candidates.append((fmean(scores.values()), parameters))
    _, chosen = min(candidates, key=lambda item: item[0])

    # Each state uses only measurements through its origin. The held-out readings
    # can update later origins after they occur, but never enter parameter selection.
    full_states = fitted_states(values, chosen)
    estimates, baseline = rolling_errors(values, full_states, chosen, holdout_start, len(values))
    return chosen, full_states[-1], estimates, baseline
