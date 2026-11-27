from datetime import datetime
from math import sin
from random import Random

from .observations import INTERVAL, TIME_FORMAT

START = datetime(2026, 11, 24, 20, 0)


def demo_rows():
    rng = Random(171125)
    rows = []
    for bell, reference, initial, slope in (
        ("DJ-C4", 261.626, -5.68, 0.49),
        ("DJ-E4", 329.628, 2.8, -0.41),
        ("DJ-G4", 391.995, 0.8, -0.025),
    ):
        for index in range(32):
            cents = initial + slope * index + 0.15 * sin(index / 2.5) + rng.uniform(-0.12, 0.12)
            rows.append({
                "sample_id": f"{bell}-{index + 1:02d}",
                "bell": bell,
                "measured_at": (START + index * INTERVAL).strftime(TIME_FORMAT),
                "reference_hz": reference,
                "observed_hz": round(reference * 2 ** (cents / 1200), 5),
            })
    return rows
