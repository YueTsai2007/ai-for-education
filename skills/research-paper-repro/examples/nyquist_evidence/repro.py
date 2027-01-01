"""Independent teaching experiment, not Shannon's code. Python 3.9+, standard library."""
import argparse
import csv
import hashlib
import io
import json
import math
import platform
from pathlib import Path

RATES = (16, 7)
WINDOWS = (40, 80, 160)
TIME = [i * 0.01 for i in range(101)]  # exactly the legacy evaluation grid
COLUMNS = ["fs_Hz", "half_span_samples", "index", "time_s", "input_5Hz",
           "alternative_2Hz", "reconstruction", "residual_reconstruction_minus_input"]


def tone(f, t):
    return math.cos(2 * math.pi * f * t)


def reconstruct(fs, k, t):
    # Same centered finite sinc sum as nyquist_sampling/repro.py. Samples beyond
    # the display interval are available from the infinite synthetic cosine.
    dt = 1 / fs
    center = round(t / dt)
    value = 0.
    for n in range(center - k, center + k + 1):
        tn = n * dt
        u = (t - tn) / dt
        kernel = 1. if abs(u) < 1e-12 else math.sin(math.pi * u) / (math.pi * u)
        value += tone(5, tn) * kernel
    return value


def sha(data):
    return hashlib.sha256(data).hexdigest()


def calculate():
    records, summary, metrics = [], [], {}
    for fs in RATES:
        for k in WINDOWS:
            case = []
            for i, t in enumerate(TIME):
                y, ref, alt = reconstruct(fs, k, t), tone(5, t), tone(2, t)
                case.append([fs, k, i, t, ref, alt, y, y - ref])
            records.extend(case)
            err = math.sqrt(sum(row[-1] ** 2 for row in case) / len(case))
            alt_err = math.sqrt(sum((r[6] - r[5]) ** 2 for r in case) / len(case))
            metrics[f"rmse_{fs}_{k}"] = err
            metrics[f"alt_rmse_{fs}_{k}"] = alt_err
            summary.append([fs, k, err, alt_err])
    samples = [[n / 7, tone(5, n / 7), tone(2, n / 7)] for n in range(8)]
    metrics["sample_difference_7"] = max(abs(y - z) for _, y, z in samples)
    metrics["safe_ratio_160_to_40"] = metrics["rmse_16_160"] / metrics["rmse_16_40"]
    metrics["safe_largest_step_ratio"] = max(metrics[f"rmse_16_{b}"] / metrics[f"rmse_16_{a}"]
                                           for a, b in zip(WINDOWS, WINDOWS[1:]))
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(records)
    data_csv = stream.getvalue()
    manifest = {
        "mode": "independent_synthetic_experiment", "original_author_code_run": False,
        "primary_source": "C. E. Shannon (1949), §II, Theorem 1 and (7), pp. 11–12",
        "source_url": "https://fab.cba.mit.edu/classes/S62.12/docs/Shannon_noise.pdf#page=2",
        "implementation": "Author of this teaching case; extends the bundled nyquist_sampling example",
        "command": "python3 repro.py", "csv_command": "python3 repro.py --csv > rows.csv",
        "manifest_command": "python3 repro.py --manifest > manifest.json",
        "interpreter": platform.python_implementation() + " " + platform.python_version(),
        "dependencies": "Python standard library only", "randomness": "none",
        "input": "cos(2π·5t), unit amplitude, zero phase, unlimited duration",
        "evaluation": "101 common times i*0.01 s for i=0..100 inclusive; not acquisition times",
        "fs_Hz": RATES, "half_span_samples": WINDOWS,
        "window": "n from round(t/(1/fs))−K to round(t/(1/fs))+K inclusive; Python round ties to even",
        "residual": "reconstruction minus original, dimensionless amplitude",
        "metric": "RMSE = sqrt(sum(residual**2)/101), no rounding before subtraction",
        "acceptance_source": "case author, not paper-reported numbers; see study.json",
        "limits": "No hardware measurements, original data, original code execution or general theorem proof.",
        "sha256_script": sha(Path(__file__).read_bytes()),
        "sha256_csv_utf8_lf": sha(data_csv.encode()), "csv_data_rows": len(records),
    }
    return {"metrics": metrics, "evidence": {"columns": COLUMNS, "records": records,
            "summary": summary,
            "summary_metric_keys": [[None, None, f"rmse_{fs}_{k}", f"alt_rmse_{fs}_{k}"]
                                    for fs, k, _, _ in summary],
            "summary_labels": ["采样率 / Hz", "半窗 K / 点", "对 5 Hz 的 RMSE", "对 2 Hz 的 RMSE"], "samples": samples, "csv": data_csv, "manifest": manifest}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--csv", action="store_true")
    mode.add_argument("--manifest", action="store_true")
    mode.add_argument("--publication", action="store_true", help="Capture a new published run seal from this actual execution")
    args = parser.parse_args()
    result = calculate()
    if args.csv:
        import sys
        sys.stdout.buffer.write(result["evidence"]["csv"].encode("utf-8"))
    elif args.publication:
        canonical = json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        print(json.dumps({"manifest": result["evidence"]["manifest"],
                          "sha256_output": sha(canonical.encode("utf-8"))}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result["evidence"]["manifest"] if args.manifest else result, ensure_ascii=False))
