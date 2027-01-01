"""Check author-supplied predictions. No automatic grading or learner profiling."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def nonempty(row, key):
    if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key].strip():
        raise ValueError(f"missing {key}")
    return row[key].strip()


def analyze(plan):
    for k in ("goal", "valid", "misconception", "transfer", "changed", "verify"):
        nonempty(plan, k)
    if plan["valid"].strip() == plan["misconception"].strip():
        raise ValueError("identical explanations")
    if not isinstance(plan.get("cases"), list) or not plan["cases"]:
        raise ValueError("no observations")
    options, rejected, ids = [], [], set()
    for row in plan["cases"]:
        key = nonempty(row, "id")
        if key in ids:
            raise ValueError("duplicate observation")
        ids.add(key)
        for k in ("condition", "observe", "representation", "limit"):
            nonempty(row, k)
        a, b = row.get("expected"), row.get("alternative")
        if row.get("kind") == "numeric":
            nonempty(row, "unit")
            nums = [a, b, row.get("uncertainty")]
            if any(type(x) not in (int, float) or not Decimal(str(x)).is_finite() for x in nums):
                raise ValueError("expected finite predictions and uncertainty")
            a, b, err = map(lambda x: Decimal(str(x)), nums)
            if err < 0:
                raise ValueError("negative uncertainty")
            useful = abs(a-b) > 2*err
            reason = "误差区间重叠或接触"
        elif row.get("kind") == "category":
            codes = row.get("codes")
            if not isinstance(codes, list) or not all(isinstance(x,str) and x.strip() == x and x for x in codes) or len(set(codes)) != len(codes) or len(codes)<2:
                raise ValueError("provide distinct observation codes")
            if a not in codes or b not in codes:
                raise ValueError("unknown code")
            useful = a != b
            reason = "观察结果相同"
        else:
            raise ValueError("unknown observation type")
        if useful:
            options.append(row)
        else:
            rejected.append({"id": key, "reason": reason})
    return dict(options=options, rejected=rejected, transfer=plan["transfer"],
                changed=plan["changed"], verify=plan["verify"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan",type=Path)
    args=cli.parse_args()
    try:
        report=analyze(json.loads(args.plan.read_text(encoding="utf8")))
    except (ValueError,OSError) as exc:
        cli.error(str(exc))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(0 if report['options'] else 1)
