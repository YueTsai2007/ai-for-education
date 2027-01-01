"""Create a version-bound review draft, prioritize repairs and verify the final ledger."""
from pathlib import Path
import argparse
import json
from release_gate import CHECKS, REGRESSION_CASES, validate, digest

ROLES = {
    "subject": ("science", "独立复算一个最容易被误读的关键量，并覆盖全部关键答案和条件。"),
    "editor": ("scope", "逐项核对原材料与成品，找出首尾章遗漏、符号变化或指代错误。"),
    "novice": ("pedagogy", "不看答案走一次，定位首次需要未知先修的那一步。"),
    "visual": ("visual", "实际截图中先看见什么？检查小屏、最密状态和图形指向。"),
    "interaction": ("interaction", "从深链进入，逆向、拖动、中断、重载并检查键盘和触屏。"),
    "evaluation": ("assessment", "不看答案独立做变式，测试一个合理错解和边界答案。"),
}
IMPACT = {
    "model": ("science","pedagogy","assessment","visual"),
    "content": ("scope","pedagogy","science","assessment"),
    "style": ("visual","interaction","packaging"),
    "engine": CHECKS,
}


def draft(source):
    sha = digest(source)
    binding = dict(status="blocked", artifact_sha256=sha, observation="", evidence=[])
    return dict(schema=1, review_mode="separate-pass",
                artifact=dict(path=source.name, sha256=sha),
                checks=[dict(binding,evidence=[],id=k,reviewer="",method="",coverage="") for k in CHECKS],
                regression_cases=[dict(binding,evidence=[],id=k) for k in REGRESSION_CASES],
                issues=[], limitations=[], perspectives={
                    k:dict(check=v[0],prompt=v[1],location="",challenge="",observed="",evidence=[])
                    for k,v in ROLES.items()})


def inspect(record,base):
    failures=validate(record,base)
    if not isinstance(record,dict):
        return failures
    roles=record.get("perspectives")
    if not isinstance(roles,dict):
        return failures+["missing six perspectives"]
    seen = {}
    for key,(check,_) in ROLES.items():
        row=roles.get(key)
        if not isinstance(row,dict) or row.get("check") != check:
            failures.append(key+": missing or mismatched perspective")
            continue
        for field in ("location","challenge","observed"):
            if not isinstance(row.get(field),str) or not row[field].strip():
                failures.append(key+": missing "+field)
        rows=record.get("checks")
        if not isinstance(rows,list):
            continue
        parent=next((c for c in rows if isinstance(c,dict) and c.get("id")==check),{})
        if parent.get("status")=="na":
            continue
        # One screenshot can support several readings. A verbatim review
        # repeated under a different role provides no second observation.
        signature = tuple("".join(str(row.get(k, "")).split()).casefold()
                          for k in ("challenge", "observed"))
        if signature in seen:
            failures.append(key+": duplicate challenge and observation with "+seen[signature])
        seen[signature] = key
        refs=row.get("evidence")
        allowed=parent.get("evidence")
        if not isinstance(refs,list) or not refs or not isinstance(allowed,list) or any(ref not in allowed for ref in refs):
            failures.append(key+": cite at least one verified parent check evidence file")
    return failures


def queue(record):
    issues=record.get("issues",[])
    if not isinstance(issues,list):
        raise ValueError("invalid issues")
    work=[]
    for item in issues:
        if not isinstance(item,dict):
            raise ValueError("invalid issue")
        if item.get("status")!="open":
            continue
        area=item.get("area")
        targets=set(IMPACT.get(area,CHECKS)) if isinstance(area,str) else set(CHECKS)
        targets.update(("regression","packaging"))
        work.append(dict(id=item.get("id"),severity=item.get("severity"),location=item.get("location"),
                         finding=item.get("finding"),retest=[k for k in CHECKS if k in targets]))
    return sorted(work,key=lambda r:str(r["severity"]))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=("init","queue","check"))
    ap.add_argument("path",type=Path)
    args=ap.parse_args()
    p=args.path
    try:
        if args.mode=="init":
            if p.suffix.lower() not in (".html",".htm") or not p.stat().st_size:
                raise ValueError("use a nonempty HTML file")
            out=p.with_suffix(".review.json")
            data=draft(p)
            with out.open("x",encoding="utf8") as dest:
                json.dump(data,dest,ensure_ascii=False,indent=2)
            print(out,"draft only; no checks passed yet")
            return 0
        data=json.loads(p.read_text(encoding="utf8"))
        if not isinstance(data,dict):
            raise ValueError("expected a JSON record")
        if args.mode=="queue":
            print(json.dumps(queue(data),ensure_ascii=False,indent=2))
            return 0
        errors=inspect(data,p.parent)
        for e in errors:
            print("BLOCK",e)
        if not errors:
            print("Evidence references consistent. Not a verdict on accuracy or mastery.")
        return int(bool(errors))
    except (OSError,ValueError) as exc:
        ap.error(str(exc))


if __name__=="__main__":
    raise SystemExit(main())
