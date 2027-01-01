"""Deterministic acceptance benchmark for the 1D causal sensor filter PBL project."""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import sys
from pathlib import Path


def _load_filter(path: Path):
    spec = importlib.util.spec_from_file_location(f"pbl_impl_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.filter_stream


def build_benchmark_signal() -> dict:
    rng = random.Random(42)
    n = 100
    clean = [0.0 if i < 60 else 10.0 for i in range(n)]
    spike_indices = {20, 42, 82}
    raw = []
    for i, c in enumerate(clean):
        val = c + rng.gauss(0.0, 0.45)
        if i in spike_indices:
            val += 12.0 if i != 42 else -12.0
        raw.append(round(val, 4))
    return {"clean": clean, "raw": raw, "spike_indices": sorted(spike_indices), "step_index": 60}


def evaluate_impl(path: Path) -> dict:
    fn = _load_filter(path)
    sig = build_benchmark_signal()
    clean = sig["clean"]
    raw = sig["raw"]
    spike_idx = sig["spike_indices"]
    step_idx = sig["step_index"]

    out = fn(raw)
    sm = out["smoothed"]
    flags = out["spikes"]

    # Check 1: Causality — perturbing future sample t=50 must not change outputs [0..49]
    pert = list(raw)
    pert[50] += 999.0
    sm_pert = fn(pert)["smoothed"]
    causal_ok = len(sm) == len(raw) and all(math.isclose(sm[i], sm_pert[i], abs_tol=1e-12) for i in range(50))

    # Check 2: Baseline noise RMSE on spike-free region [10..55] excluding spikes
    base_idxs = [i for i in range(10, 56) if i not in spike_idx]
    rmse_base = math.sqrt(sum((sm[i] - clean[i]) ** 2 for i in base_idxs) / len(base_idxs))
    raw_rmse = math.sqrt(sum((raw[i] - clean[i]) ** 2 for i in base_idxs) / len(base_idxs))
    base_ok = rmse_base < 0.35

    # Check 3: Impulse spike rejection max residual at spike indices
    spike_res = max(abs(sm[i] - clean[i]) for i in spike_idx)
    spike_ok = spike_res < 0.90

    # Check 4: Genuine step response (90% rise <= 5 samples after step_index=60)
    rise_samples = 99
    for k in range(step_idx, len(clean)):
        if sm[k] >= 9.0:
            rise_samples = k - step_idx + 1
            break
    step_ok = rise_samples <= 5

    # Check 5: Zero-variance flatline robustness (finite outputs, exact steady value)
    flat = [5.0] * 12 + [50.0] + [5.0] * 12
    flat_sm = fn(flat)["smoothed"]
    flat_ok = all(math.isfinite(v) for v in flat_sm) and abs(flat_sm[12] - 5.0) < 1.0

    checks = [
        {"id": "chk-causal", "milestone": "M1", "label": "严格因果性（不偷看未来采样）", "passed": causal_ok, "value": 1 if causal_ok else 0, "threshold": "== 1"},
        {"id": "chk-baseline-rmse", "milestone": "M1", "label": "基线平稳段降噪 RMSE", "passed": base_ok, "value": round(rmse_base, 4), "threshold": "< 0.35"},
        {"id": "chk-spike-reject", "milestone": "M2", "label": "脉冲尖峰最大残差", "passed": spike_ok, "value": round(spike_res, 4), "threshold": "< 0.90"},
        {"id": "chk-step-rise", "milestone": "M3", "label": "阶跃 90% 响应延迟（采样点）", "passed": step_ok, "value": rise_samples, "threshold": "<= 5"},
        {"id": "chk-flatline", "milestone": "M3", "label": "零方差平直线抗孤立异常", "passed": flat_ok, "value": round(abs(flat_sm[12] - 5.0), 4), "threshold": "< 1.0"},
    ]
    return {
        "impl": path.name,
        "checks": checks,
        "metrics": {
            "raw_rmse": round(raw_rmse, 4),
            "rmse_base": round(rmse_base, 4),
            "spike_max_residual": round(spike_res, 4),
            "step_rise_samples": rise_samples,
            "detected_spikes": sum(1 for f in flags if f),
        },
        "trace": [round(v, 4) for v in sm],
    }


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--impl", type=Path, help="Single implementation file to evaluate")
    args = cli.parse_args()
    here = Path(__file__).resolve().parent
    if args.impl:
        print(json.dumps(evaluate_impl(args.impl), ensure_ascii=False))
        return 0
    sig = build_benchmark_signal()
    out = {
        "signal": sig,
        "starter": evaluate_impl(here / "starter.py"),
        "reference": evaluate_impl(here / "reference_solution.py"),
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
