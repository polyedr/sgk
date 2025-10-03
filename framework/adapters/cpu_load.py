from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import psutil

from .base import BaseAdapter, register_adapter


@register_adapter("cpu_load")
class CpuLoadAdapter(BaseAdapter):
    """Измеряет загрузку CPU и проверяет, что не превышен порог."""

    adapter_name = "cpu_load"

    def run(self, **params) -> Tuple[bool, dict]:
        threshold = float(params.get("threshold_percent", 50.0))
        duration = float(params.get("duration_seconds", 30.0))
        interval = float(params.get("interval_seconds", 1.0))
        mode = str(params.get("mode", "max")).lower()
        samples: List[float] = []

        # Первое измерение psutil считает со сдвигом — слегка прогреем
        psutil.cpu_percent(interval=None)

        end_time = time.time() + duration
        while time.time() < end_time:
            val = psutil.cpu_percent(interval=interval)
            samples.append(val)

        avg_val = sum(samples) / len(samples) if samples else 0.0
        max_val = max(samples) if samples else 0.0

        metric = max_val if mode == "max" else avg_val
        passed = metric <= threshold

        return passed, {
            "threshold_percent": threshold,
            "duration_seconds": duration,
            "interval_seconds": interval,
            "mode": mode,
            "samples": samples,
            "avg": avg_val,
            "max": max_val,
            "value_checked": metric,
        }
