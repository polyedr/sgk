from __future__ import annotations

import argparse
import importlib
import json
import logging
import pkgutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import yaml

from . import adapters as _adapters_pkg
from .adapters.base import TestResult, get_adapter

for _m in pkgutil.iter_modules(_adapters_pkg.__path__, _adapters_pkg.__name__ + "."):
    importlib.import_module(_m.name)


def setup_logger(log_file: Path | None):
    fmt = "%(asctime)s | %(levelname)s | %(message)s"
    if log_file:
        logging.basicConfig(
            level=logging.INFO,
            format=fmt,
            handlers=[
                logging.FileHandler(log_file, encoding="utf-8"),
                logging.StreamHandler(),
            ],
        )
    else:
        logging.basicConfig(level=logging.INFO, format=fmt)


def load_tests(path: Path) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, list):
        raise ValueError("YAML must contain a list of test cases.")
    return data


def main():
    parser = argparse.ArgumentParser(description="Mini QA test framework runner")
    parser.add_argument("--tests", required=True, help="Path to YAML with tests")
    parser.add_argument(
        "--result-json", default=None, help="Path to write JSON results (optional)"
    )
    parser.add_argument(
        "--log-file", default=None, help="Path to write log file (optional)"
    )
    parser.add_argument(
        "--fail-fast", action="store_true", help="Stop on first failure"
    )
    args = parser.parse_args()

    tests_path = Path(args.tests)
    result_json_path = (
        Path(args.result_json)
        if args.result_json
        else Path("results")
        / f"test_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    log_file_path = (
        Path(args.log_file)
        if args.log_file
        else Path("logs") / f"test_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )

    # Ensure dirs
    result_json_path.parent.mkdir(parents=True, exist_ok=True)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    setup_logger(log_file_path)
    logging.info("Loading tests from %s", tests_path)

    tests = load_tests(tests_path)

    all_results: List[TestResult] = []
    passed_count = 0
    failed_count = 0

    for idx, test in enumerate(tests, start=1):
        name = test.get("name", f"test_{idx}")
        ttype = test.get("type")
        params = test.get("params", {})

        logging.info("[%d/%d] Running '%s' (%s)", idx, len(tests), name, ttype)

        try:
            adapter = get_adapter(ttype)
        except Exception as e:
            logging.exception("Adapter error for test '%s'", name)
            tr = TestResult(
                name=name, type=str(ttype), passed=False, details={"error": str(e)}
            )
            all_results.append(tr)
            failed_count += 1
            if args.fail_fast:
                break
            else:
                continue

        # Pass name inside params for richer context
        params = dict(params)
        params["name"] = name

        tr = adapter.safe_run(**params)

        expected = (test.get("expect") or "pass").lower()  # "pass" по умолчанию
        logical_pass = (tr.passed and expected == "pass") or (
            (not tr.passed) and expected == "fail"
        )

        # инфо в details
        tr.details["expected"] = expected
        tr.details["logical_pass"] = logical_pass

        all_results.append(tr)

        if logical_pass:
            logging.info("✅ PASSED: %s", name)
            passed_count += 1
        else:
            logging.error("❌ FAILED: %s | details: %s", name, tr.details)
            failed_count += 1
            if args.fail_fast:
                break

    summary = {
        "total": len(all_results),
        "passed": passed_count,
        "failed": failed_count,
        "timestamp": datetime.now().isoformat(),
        "results": [tr.__dict__ for tr in all_results],
        "log_file": str(log_file_path),
    }

    with open(result_json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    logging.info("--- SUMMARY ---")
    logging.info(
        "Total: %s | Passed: %s | Failed: %s",
        summary["total"],
        summary["passed"],
        summary["failed"],
    )
    logging.info("Results JSON: %s", result_json_path)


if __name__ == "__main__":
    main()
