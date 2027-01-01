"""Deterministic acceptance benchmark for the O(1) LRU cache PBL project."""
from __future__ import annotations

import importlib.util
import json
import time
from pathlib import Path


def _load_cls(path: Path):
    spec = importlib.util.spec_from_file_location(f"lru_impl_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.LRUCache


def evaluate_impl(path: Path) -> dict:
    cls = _load_cls(path)

    # Check 1: Basic put/get & capacity bound
    c1 = cls(2)
    c1.put("a", 1); c1.put("b", 2); c1.put("c", 3)
    basic_ok = c1.get("a") == -1 and c1.get("b") == 2 and c1.get("c") == 3

    # Check 2: get() promotes recency (FIFO starter fails here!)
    c2 = cls(2)
    c2.put("a", 1); c2.put("b", 2)
    hit_a = c2.get("a")
    c2.put("c", 3)  # should evict b, NOT a
    get_promo_ok = (hit_a == 1 and c2.get("a") == 1 and c2.get("b") == -1 and c2.get("c") == 3)

    # Check 3: overwrite promotes recency
    c3 = cls(2)
    c3.put("a", 1); c3.put("b", 2)
    c3.put("a", 10)  # promotes a
    c3.put("c", 3)   # should evict b
    overwrite_ok = (c3.get("a") == 10 and c3.get("b") == -1 and c3.get("c") == 3)

    # Check 4: zero-capacity safety (must not raise IndexError)
    zero_ok = False
    try:
        cz = cls(0)
        cz.put("x", 99)
        zero_ok = (cz.get("x") == -1)
    except Exception:
        zero_ok = False

    # Check 5: 20,000-op throughput (< 0.5 s in pure Python)
    t0 = time.perf_counter()
    c5 = cls(256)
    for i in range(10000):
        k = f"k{i % 400}"
        c5.put(k, i)
        _ = c5.get(f"k{(i * 7) % 400}")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    perf_ok = elapsed_ms < 500.0

    checks = [
        {"id": "chk-basic", "milestone": "M1", "label": "基础存取与容量淘汰上界", "passed": basic_ok, "value": 1 if basic_ok else 0, "threshold": "== 1"},
        {"id": "chk-get-promote", "milestone": "M2", "label": "get 命中后提升为最近使用", "passed": get_promo_ok, "value": 1 if get_promo_ok else 0, "threshold": "== 1"},
        {"id": "chk-overwrite", "milestone": "M3", "label": "覆盖写入更新最近使用顺序", "passed": overwrite_ok, "value": 1 if overwrite_ok else 0, "threshold": "== 1"},
        {"id": "chk-zero-cap", "milestone": "M3", "label": "零容量边界不崩溃", "passed": zero_ok, "value": 1 if zero_ok else 0, "threshold": "== 1"},
        {"id": "chk-perf", "milestone": "M3", "label": "2 万次读写耗时 (ms)", "passed": perf_ok, "value": round(elapsed_ms, 2), "threshold": "< 500 ms"},
    ]
    return {
        "impl": path.name,
        "checks": checks,
        "metrics": {"ops_20k_ms": round(elapsed_ms, 2), "passed_count": sum(c["passed"] for c in checks)},
    }


def main() -> int:
    here = Path(__file__).resolve().parent
    out = {
        "starter": evaluate_impl(here / "starter.py"),
        "reference": evaluate_impl(here / "reference_solution.py"),
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
