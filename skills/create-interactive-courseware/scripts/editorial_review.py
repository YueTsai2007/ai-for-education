"""Optional, local screenshot packet and editorial-note checks (no model or aesthetic score)."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import struct
import sys
from urllib.parse import quote
import zlib

from audit_states import compare_png, read_plan


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def label(obj, key):
    value = obj.get(key)
    need(isinstance(value, str) and value.strip(), f"missing or empty {key}")
    return value


def local_file(root, name):
    need(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.png", name),
         f"invalid local PNG name: {name!r}")
    p = root / name
    need(p.resolve().parent == root.resolve() and p.is_file(), f"missing or nonlocal PNG: {name}")
    return p


def png_size(path):
    """Validate container framing/CRCs and dimensions, not a pixel or readability oracle."""
    with path.open("rb") as f:
        need(f.read(8) == b"\x89PNG\r\n\x1a\n", f"not a PNG: {path.name}")
        size, has_data = None, False
        while True:
            header = f.read(8)
            need(len(header) == 8, f"incomplete PNG: {path.name}")
            n, tag = struct.unpack(">I4s", header)
            need(n <= path.stat().st_size-f.tell()-4, f"truncated PNG: {path.name}")
            data, crc = f.read(n), f.read(4)
            need(zlib.crc32(tag+data) == int.from_bytes(crc, "big"), f"bad PNG CRC: {path.name}")
            if size is None:
                need(tag == b"IHDR" and n == 13, f"bad PNG header: {path.name}")
                size = list(struct.unpack(">II", data[:8]))
            if tag == b"IDAT":
                has_data |= n > 0
            if tag == b"IEND":
                need(n == 0 and has_data and not f.read(1), f"invalid PNG end: {path.name}")
                return size


def pack(root, source, plan, revision):
    manifest = root / "report.json"
    r = read(manifest)
    need(isinstance(r, dict) and r.get("schema") == 1 and r.get("states"), "no v2.5 capture rows")
    need(r.get("status") in ("passed", "failed"), "capture unavailable")
    need(r.get("source") == source.name and r.get("sha256") == sha(source), "wrong source file or revision")
    need(r.get("planSha256") == sha(plan), "wrong state-plan revision")
    states = {s["name"]: s for s in read_plan(plan)}
    images = {}
    for row in r["states"]:
        name = row["png"]
        p = local_file(root, name)
        v = row["viewport"]
        need(isinstance(v,list) and len(v)==2 and all(type(n) is int and n>0 for n in v),
             "invalid viewport")
        need(v == png_size(p), f"PNG/viewport mismatch: {name}")
        state = row["state"]
        need(state in states and name == f"{state}-{v[0]}x{v[1]}.png" and name not in images,
             f"missing, duplicate or unknown named view: {name}")
        s = states[state]
        images[name] = {"sha256": sha(p), "state": state, "active": row.get("active"),
                        "entry": s["page"], "viewport": v, "media": s.get("media","screen"),
                        "motion": s.get("motion","normal"), "environment": row.get("environment"),
                        "errors": row["errors"]}
    packet = {"format":"editorial-packet/1", "revisionLabel":revision, "source":source.name,
              "sourceSha256":r["sha256"], "planSha256":r["planSha256"], "runnerSha256":r["runnerSha256"],
              "manifestSha256":sha(manifest), "auditStatus":r["status"],
              "runErrors":r.get("errors",[]), "images":images}
    # Summary text and filenames can originate in arbitrary authored material.
    esc = lambda x: html.escape(str(x), quote=True)
    cards = []
    for name, row in images.items():
        w,h = row["viewport"]
        src = quote(name)
        desc = f"{row['active']} · {row['state']} · {w}×{h} · {row['media']} / {row['motion']}"
        cards.append(f'<figure><a href="{src}"><img loading="lazy" src="{src}" alt="{esc(desc)}"></a>'
                     f'<figcaption>{esc(desc)}<br><code>{esc(name)}</code><br>'
                     + (f'采集警告：{esc("; ".join(row["errors"]))}' if row["errors"] else "")
                     + '</figcaption></figure>')
    index = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" '
             'content="width=device-width,initial-scale=1"><title>视觉编辑证据</title><style>'
             'body{margin:2rem auto;padding:0 1rem;max-width:100rem;font:16px/1.5 system-ui,sans-serif}'
             'main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr));gap:1rem}'
             'figure{margin:0}img{max-width:100%;height:auto;border:1px solid #aaa}code{overflow-wrap:anywhere}'
             '</style><h1>视觉编辑证据</h1><p>点开原尺寸图片再判断。这里只列出采集状态，不给设计打分。</p>'
             f'<p>{esc(source.name)} · {esc(revision or "")} · <code>{esc(r["sha256"])}</code>'
             f'<br>原始技术审计：{esc(r["status"])}；全局警告：{esc(r.get("errors",[]))}</p>'
             '<main>' + "".join(cards) + '</main></html>')
    # Keep exact state definitions so a later check can validate derived media/page fields, too.
    (root/"editorial-state-plan.json").write_bytes(plan.read_bytes())
    (root/"editorial-index.html").write_text(index, encoding="utf-8")
    (root/"editorial-packet.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(images)} captured views indexed locally; audit={r['status']}; not a visual verdict.")


def load_packet(root):
    p = read(root/"editorial-packet.json")
    need(p["format"] == "editorial-packet/1" and p["images"], "empty or unknown packet")
    manifest = root/"report.json"
    need(p["manifestSha256"] == sha(manifest), "capture report changed; repack")
    report = read(manifest)
    need((p["sourceSha256"],p["planSha256"],p["runnerSha256"]) ==
         (report["sha256"],report["planSha256"],report["runnerSha256"]), "packet/version mismatch")
    need(p["source"] == report["source"] and p["auditStatus"] == report["status"],
         "packet/source name or audit status mismatch")
    plan_file = root/"editorial-state-plan.json"
    need(sha(plan_file) == report["planSha256"], "packet state plan changed; repack")
    plan = {s["name"]:s for s in read_plan(plan_file)}
    by_name = {r["png"]:r for r in report["states"]}
    need(set(by_name) == set(p["images"]) and p["runErrors"] == report.get("errors",[]),
         "packet incomplete or capture warnings changed")
    for name, view in p["images"].items():
        need(all(view.get(k) == by_name[name].get(k) for k in
                 ("state","active","viewport","environment","errors")), "capture metadata changed; repack")
        s = plan[view["state"]]
        need((view["entry"],view["motion"],view["media"]) ==
             (s["page"],s.get("motion","normal"),s.get("media","screen")), "packet/state-plan mismatch")
        need(view["sha256"] == sha(local_file(root,name)), f"PNG changed after packing: {name}")
    return p


def check_region(rect, view):
    valid = isinstance(rect,list) and len(rect)==4 and all(type(x) is int for x in rect)
    need(valid,"regionPx must be [x,y,width,height] in original screenshot pixels")
    x,y,w,h = rect
    need(x>=0 and y>=0 and w>0 and h>0 and x+w<=view["viewport"][0] and y+h<=view["viewport"][1],
         "regionPx outside screenshot")


def check(root, path, after):
    p, n = load_packet(root), read(path)
    need(n.get("format") == "editorial-notes/1", "unknown notes format")
    need(n.get("sourceSha256")==p["sourceSha256"], "notes/source revision mismatch")
    need(n.get("manifestSha256")==p["manifestSha256"], "notes/capture report mismatch")
    label(n,"reviewer")
    reviews = n.get("inspections")
    need(isinstance(reviews,list) and reviews,"no inspected screenshots")
    a = load_packet(after) if after else None
    observed, closed = set(), 0
    for r in reviews:
        name = label(r,"image")
        need(name in p["images"], f"uncaptured image: {name}")
        view = p["images"][name]
        need(r.get("imageSha256") == view["sha256"], f"inspection/PNG mismatch: {name}")
        label(r,"learnerTask"); label(r,"observed")
        if "regionPx" in r: check_region(r["regionPx"],view)
        outcome = r.get("disposition")
        need(outcome in {"open","closed","intentional","no-issue-observed"},"invalid disposition")
        if outcome in {"intentional","no-issue-observed"}:
            need(view["active"] and view["environment"] and not view["errors"] and not p["runErrors"],
                 "capture warnings prevent non-issue assessment; inspect or recapture")
        if outcome in {"open","closed"}:
            fid = label(r,"findingId")
            need(fid not in observed, f"duplicate findingId: {fid}")
            observed.add(fid)
            label(r,"region"); label(r,"possibleConsequence"); label(r,"proposedRepair")
        else:
            label(r,"rationale")
        if outcome != "closed": continue
        need(a is not None, "closed finding needs --after packet")
        c = r.get("closure")
        need(isinstance(c,dict) and c.get("sourceSha256")==a["sourceSha256"] and
             c.get("manifestSha256")==a["manifestSha256"] and
             a["sourceSha256"]!=p["sourceSha256"], "closure missing new, matching revision/capture")
        need(p["planSha256"]==a["planSha256"] and p["runnerSha256"]==a["runnerSha256"],
             "incomparable plan or capture runner")
        dest = a["images"].get(c.get("image"))
        need(dest and c["image"]==name and all(dest[k]==view[k] for k in
             ("active","viewport","state","entry","media","motion","environment")) and
             dest["environment"] and dest["active"], "incomparable page/state/viewport/environment")
        need(c.get("imageSha256")==dest["sha256"] and dest["sha256"]!=view["sha256"],
             "missing new matching PNG evidence")
        need(not dest["errors"] and not a["runErrors"], "unresolved capture errors in closure evidence")
        try:
            # Use the v2.5 decoder, not byte identity: PNG metadata/compression may differ.
            diff = compare_png(after/name,root/name)
        except ImportError as exc:
            raise ValueError("cannot verify closure pixels without Pillow; keep finding open") from exc
        need(diff > 0,"identical decoded pixels; metadata alone is not closure evidence")
        for k in ("changed","observedAfter","reviewer"): label(c,k)
        if "regionPx" in c: check_region(c["regionPx"],dest)
        closed += 1
    print(f"{len(reviews)} inspection records consistent; {closed} human-labelled closure(s). "
          "No automatic visual, accessibility or learning verdict.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action",required=True)
    a=sub.add_parser("pack",help="index a local v2.5 capture directory (no copies/uploads)")
    a.add_argument("evidence",type=Path)
    a.add_argument("--source",required=True,type=Path)
    a.add_argument("--plan",required=True,type=Path)
    a.add_argument("--revision",help="optional human-readable label in addition to source hash")
    b=sub.add_parser("check",help="check screenshot identity, note structure and comparable closure evidence")
    b.add_argument("evidence",type=Path); b.add_argument("notes",type=Path); b.add_argument("--after",type=Path)
    opts=cli.parse_args()
    try:
        if opts.action=="pack": pack(opts.evidence,opts.source,opts.plan,opts.revision)
        else: check(opts.evidence,opts.notes,opts.after)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"Editorial evidence unavailable or inconsistent: {e}")


if __name__=="__main__":
    main()
