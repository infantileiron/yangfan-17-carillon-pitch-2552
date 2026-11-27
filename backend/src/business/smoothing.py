from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Parameters:
    level_weight: float
    trend_weight: float
    damping: float


def parameter_grid():
    for level, trend, damping in product((0.3, 0.55, 0.8), (0.15, 0.35), (0.85, 0.95)):
        yield Parameters(level, trend, damping)


def next_state(level, trend, reading, parameters):
    damped_trend = parameters.damping * trend
    updated_level = parameters.level_weight * reading + (1 - parameters.level_weight) * (level + damped_trend)
    updated_trend = parameters.trend_weight * (updated_level - level) + (1 - parameters.trend_weight) * damped_trend
    return updated_level, updated_trend


def fitted_states(values, parameters):
    level = values[1]
    trend = values[1] - values[0]
    states = [None, (level, trend)]
    for value in values[2:]:
        level, trend = next_state(level, trend, value, parameters)
        states.append((level, trend))
    return states


def forecast(state, parameters, horizon):
    level, trend = state
    return level + sum(parameters.damping ** step for step in range(1, horizon + 1)) * trend
