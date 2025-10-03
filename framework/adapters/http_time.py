from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

import requests

from .base import BaseAdapter, register_adapter


@register_adapter("http_time")
class HttpTimeAdapter(BaseAdapter):
    """Сравнивает серверное время и локальное.
    Пытается прочитать unixtime или ISO-строку.
    """

    adapter_name = "http_time"

    def run(self, **params) -> Tuple[bool, dict]:
        url = params.get(
            "url", "https://worldtimeapi.org/api/timezone/Asia/Novosibirsk"
        )
        json_path = params.get("json_path", "unixtime")
        threshold_seconds = float(params.get("threshold_seconds", 5))

        t0 = time.time()
        resp = requests.get(url, timeout=10)
        t1 = time.time()
        resp.raise_for_status()
        data = resp.json()

        # Попытка взять unixtime
        server_ts = None
        if json_path in data and isinstance(data[json_path], (int, float)):
            server_ts = float(data[json_path])
        elif "datetime" in data:
            # worldtimeapi.org -> ISO 8601 строка
            iso = data["datetime"]
            # Пример: 2025-10-02T07:12:34.123456+00:00
            server_dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            server_ts = server_dt.timestamp()

        if server_ts is None:
            raise ValueError(
                f"Can't extract server time from response; keys: {list(data.keys())}"
            )

        if isinstance(server_ts, (int, float)) and server_ts > 1e12:
            server_ts = server_ts / 1000.0

        # Учтём сетевую задержку (среднее между t0 и t1)
        mid_client_ts = (t0 + t1) / 2.0
        diff = abs(server_ts - mid_client_ts)

        passed = diff <= threshold_seconds
        return passed, {
            "url": url,
            "server_ts": server_ts,
            "client_ts": mid_client_ts,
            "diff_seconds": diff,
            "threshold_seconds": threshold_seconds,
            "http_status": resp.status_code,
            "roundtrip_ms": int((t1 - t0) * 1000),
        }
