from __future__ import annotations

import traceback
from dataclasses import dataclass
from typing import Any, Callable, Dict, Tuple

# Реестр адаптеров
_ADAPTERS: Dict[str, Callable[[], "BaseAdapter"]] = {}


def register_adapter(name: str):
    def decorator(cls):
        _ADAPTERS[name] = cls
        cls.adapter_name = name
        return cls

    return decorator


def get_adapter(name: str) -> "BaseAdapter":
    if name not in _ADAPTERS:
        raise KeyError(f"Unknown adapter: {name}. Registered: {list(_ADAPTERS.keys())}")
    return _ADAPTERS[name]()


@dataclass
class TestResult:
    name: str
    type: str
    passed: bool
    details: dict


class BaseAdapter:
    adapter_name: str = "base"

    def run(self, **params) -> Tuple[bool, dict]:
        """Должен вернуть (passed: bool, details: dict)."""
        raise NotImplementedError

    def safe_run(self, **params) -> TestResult:
        try:
            passed, details = self.run(**params)
            return TestResult(
                name=params.get("name", "<unnamed>"),
                type=self.adapter_name,
                passed=passed,
                details=details,
            )
        except Exception as e:
            return TestResult(
                name=params.get("name", "<unnamed>"),
                type=self.adapter_name,
                passed=False,
                details={"error": str(e), "traceback": traceback.format_exc()},
            )
