from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import log2

INTERVAL = timedelta(minutes=30)
TIME_FORMAT = "%Y-%m-%dT%H:%M"
MIN_READINGS = 28
MAX_BELLS = 30


@dataclass(frozen=True)
class BellSeries:
    bell: str
    reference_hz: float
    last_reading: datetime
    readings_cents: tuple[float, ...]


def assemble(rows):
    grouped = defaultdict(list)
    for row in rows:
        raw_time = row["measured_at"]
        try:
            timestamp = datetime.strptime(raw_time, TIME_FORMAT)
        except ValueError as exc:
            raise ValueError(f"{row['sample_id']} 的测音时间须写为 YYYY-MM-DDTHH:MM。") from exc
        if raw_time != timestamp.strftime(TIME_FORMAT) or timestamp.minute not in {0, 30}:
            raise ValueError(f"{row['sample_id']} 的测音时间须对齐整点或半点。")
        if len(row["bell"]) > 100:
            raise ValueError(f"{row['sample_id']} 的钟号不可超过 100 字符。")
        grouped[row["bell"]].append((timestamp, row["reference_hz"], row["observed_hz"]))

    if not 1 <= len(grouped) <= MAX_BELLS:
        raise ValueError(f"每份校音记录须含 1 至 {MAX_BELLS} 口钟。")

    series = []
    for bell, samples in sorted(grouped.items()):
        samples.sort()
        if len(samples) < MIN_READINGS:
            raise ValueError(f"{bell} 至少需 {MIN_READINGS} 条时序测音记录。")
        reference = samples[0][1]
        if any(sample[1] != reference for sample in samples):
            raise ValueError(f"{bell} 的标称频率在同一段记录必须固定。")
        if any(later[0] - earlier[0] != INTERVAL for earlier, later in zip(samples, samples[1:])):
            raise ValueError(f"{bell} 缺少半小时读数或包含重复时刻，请补齐或去重。")
        if samples[-1][0] > datetime.max - 3 * INTERVAL:
            raise ValueError(f"{bell} 的最后采样时间超出可预报范围。")
        cents = tuple(1200 * log2(measured / reference) for _, _, measured in samples)
        series.append(BellSeries(bell, reference, samples[-1][0], cents))
    return series
