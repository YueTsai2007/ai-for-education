"""One offline contract for baseline, alternatives, reference and learner implementations.
Only execute trusted local Python. This is an engineering fixture, not a security sandbox.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fixture(name):
    manifest = json.loads((FIXTURES / "manifest.json").read_text())
    blob = (FIXTURES / (name + ".json")).read_bytes()
    if digest(blob) != manifest["sha256"][name]:
        raise ValueError("fixture SHA-256 mismatch: " + name)
    return json.loads(blob), manifest


def checked(fn, xs):
    out = fn(list(xs))
    if not isinstance(out, dict):
        raise ValueError("interface: expected dict")
    for key, pred in [
        ("smoothed", lambda x: type(x) in (int, float) and math.isfinite(x)),
        ("spikes", lambda x: type(x) is bool),
    ]:
        arr = out.get(key)
        if not isinstance(arr, list) or len(arr) != len(xs):
            raise ValueError(f"interface: {key} length must be {len(xs)}")
        for i, x in enumerate(arr):
            if not pred(x):
                raise ValueError(f"interface: invalid {key}[{i}]")
    # A legitimate implementation may reuse its output buffers on the next call.
    return {key: list(out[key]) for key in ("smoothed", "spikes")}


def prefix_witness(fn, xs, full):
    # Compare every truncated prefix AND the same prefix attached to a different suffix.
    for end in range(1, len(xs)):
        for change, seq in (("cut", xs[:end]), ("replace", xs[:end] + [73.25-i for i in range(len(xs)-end)])):
            other = checked(fn, seq)
            for key in ("smoothed", "spikes"):
                for i in range(end):
                    if full[key][i] != other[key][i]:
                        return {"prefix_end": end-1, "index": i, "field": key, "operation": change}
    return None


def evaluate_impl(path, name="public", expected_sha=None):
    path = Path(path)
    code = path.read_bytes()
    code_hash = digest(code)
    if expected_sha and code_hash != expected_sha.lower():
        raise ValueError("submission SHA-256 mismatch")
    sig, mf = fixture(name)
    raw, clean = sig["raw"], sig["clean"]
    impulses, step = sig["spike_indices"], sig["step_index"]
    lim = mf["limits"]
    receipt = {"impl": path.name, "impl_sha256": code_hash, "fixture": name,
               "fixture_sha256": mf["sha256"][name], "contract": mf["contract"],
               "evaluator_sha256": digest(Path(__file__).read_bytes()), "limits": lim}
    # Use the exact bytes just hashed, not an import cache from a previous revision.
    env = {"__file__": str(path), "__name__": "submitted_filter"}
    rows = []
    def row(cid, milestone, label, ok, value, threshold, witness):
        rows.append(dict(id="chk-"+cid, milestone=milestone, label=label, passed=bool(ok),
                         value=value, threshold=threshold, witness=witness))
    try:
        exec(compile(code, str(path), "exec"), env)
        fn = env["filter_stream"]
        checked(fn, [])
        out = checked(fn, raw)
        witness = prefix_witness(fn, raw, out)
        flat = checked(fn, [5.0]*12 + [50.0] + [5.0]*12)["smoothed"]
    except Exception as e:
        row("interface", "M1", "输出接口", False, type(e).__name__, "有限数值 / 布尔 / 同长", {"reason": str(e)})
        return {**receipt, "checks": rows, "first_failure": rows[0], "metrics": {}}
    sm, flags = out["smoothed"], out["spikes"]
    row("interface","M1","接口与有限值",True,"合规","有限数值 / 布尔 / 同长",None)
    row("causal","M1","前缀与替换后缀检验",witness is None,int(witness is None),"== 1",witness)
    lo, hi = sig["base_window"]
    indices = [i for i in range(lo,hi+1) if i not in impulses]
    def rmse(arr):
        return math.sqrt(sum((arr[i]-clean[i])**2 for i in indices)/len(indices))
    rms = rmse(sm)
    worst = max(indices, key=lambda i: abs(sm[i]-clean[i]))
    row("baseline-rmse","M1","平稳段 RMSE",rms<lim["baseline_rmse_lt"],round(rms,4),"< 0.35",
        {"window":[lo,hi],"excluded":[i for i in impulses if lo<=i<=hi],"count":len(indices),
         "largest_contributor":worst,"output":sm[worst],"truth":clean[worst]})
    i = max(impulses,key=lambda j: abs(sm[j]-clean[j]))
    res = abs(sm[i]-clean[i])
    row("spike-reject","M2","尖峰时刻最大残差",res<lim["impulse_residual_lt"],round(res,4),"< 0.90",
        {"index":i,"raw":raw[i],"truth":clean[i],"output":sm[i]})
    direction = 1 if clean[step]>clean[step-1] else -1
    target = clean[step-1]+.9*(clean[step]-clean[step-1])
    hit = next((i for i in range(step,len(sm)) if direction*(sm[i]-target)>=0),None)
    rise = None if hit is None else hit-step+1
    row("step-rise","M3","到达 90% 的点数",rise is not None and rise<=lim["rise_inclusive_le"],rise,"≤ 5",
        {"step_index":step,"crossing":hit,"level":target,"convention":"step is sample 1"})
    diff = max(abs(x-5) for x in flat)
    row("flatline","M3","平直线上插入孤立异常",diff<lim["flat_residual_lt"],round(diff,4),"< 1.0",
        {"index":max(range(len(flat)),key=lambda i:abs(flat[i]-5)), "tested_window":[0,len(flat)-1]})
    return {**receipt,"checks":rows,"first_failure":next((r for r in rows if not r["passed"]),None),
            "metrics":{"raw_rmse":round(rmse(raw),4),"rmse_base":round(rms,4),"spike_max_residual":round(res,4),
                       "step_rise_samples":rise,"detected_spikes":sum(flags),
                       "labelled_impulses_flagged":sum(flags[i] for i in impulses)},
            "trace":sm}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--impl",type=Path)
    cli.add_argument("--fixture",choices=["public","holdout"],default="public")
    cli.add_argument("--expect-sha",help="Refuse if submission bytes changed since public receipt")
    args = cli.parse_args()
    if args.impl is None and not (HERE/"reference_solution.py").is_file():
        args.impl = HERE/"starter.py"  # student-only bundle: no teacher module required
    if args.fixture == "holdout" and not (FIXTURES/"holdout.json").is_file():
        cli.error("holdout fixture is available only in the reviewer pack")
    if args.impl:
        report = evaluate_impl(args.impl,args.fixture,args.expect_sha)
    else:
        report = {"signal":fixture(args.fixture)[0],"starter":evaluate_impl(HERE/"starter.py",args.fixture),
                  "reference":evaluate_impl(HERE/"reference_solution.py",args.fixture)}
    print(json.dumps(report,ensure_ascii=False,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
