"""Independent Simpson-quadrature check of the ideal pendulum notebook CSV (stdlib)."""
import argparse
import csv
import json
import math
from pathlib import Path

T0 = 2 * math.pi / math.sqrt(9.81)


def reference(deg, n=512):
    """4 sqrt(L/g) integral[0, pi/2] 1/sqrt(1-k² sin²u) du; independent of AGM."""
    k2 = math.sin(math.radians(deg) / 2) ** 2
    h = math.pi / (2 * n)
    area = sum((1 if i in (0, n) else 4 if i % 2 else 2)
               / math.sqrt(1 - k2 * math.sin(i*h)**2) for i in range(n+1)) * h / 3
    t = 4 / math.sqrt(9.81) * area
    return t, 100 * abs(t - T0) / t


def audit(rows):
    """Audit provenance and controls before looking for *independent* adjacent endpoints."""
    errors, points, seen = [], {}, set()
    predictions = set()
    for n, row in enumerate(rows, 1):
        try:
            src = row['source']
            angle = int(row['release_angle_deg'])
            pred = int(row['guess_low_deg']), int(row['guess_high_deg'])
            if not (1 <= pred[0] < pred[1] <= 90):
                raise ValueError('invalid prediction')
            predictions.add(pred)
            if not (1 <= angle <= 90 and src in ('manual','auto') and int(row['record_id']) == n):
                raise ValueError('bad ID, angle or source')
            if (src, angle) in seen:
                raise ValueError('duplicate source/angle; repeated settings are not new evidence')
            seen.add((src, angle))
            if (float(row['length_m']), float(row['gravity_m_s2']), float(row['release_velocity_rad_s']),
                float(row['damping']), float(row['readout_noise'])) != (1, 9.81, 0, 0, 0):
                raise ValueError('control values changed')
            if row['clock'] != 'ideal_simulation' or row['model'] != 'undamped_AGM_v1':
                raise ValueError('incompatible clock or model provenance')
            if row['denominator'] != 'period_exact_s':
                raise ValueError('wrong denominator; this assay uses exact period')
            t, err = reference(angle)
            for field, expected in [('event1_left_s',t/4), ('event2_left_s',5*t/4),
                                    ('period_exact_s',t), ('period_small_s',T0),
                                    ('relative_error_exact_pct',err)]:
                if not math.isclose(float(row[field]), expected, rel_tol=1e-10, abs_tol=2e-10):
                    raise ValueError('independent reference mismatch: '+field)
            if src == 'manual':
                points[angle] = err
        except (ValueError, KeyError, TypeError) as exc:
            errors.append(f'row {n}: {exc}')
    if len(predictions)>1:
        errors.append('different locked predictions; do not pool sessions')
    pairs = [[a,a+1] for a in sorted(points) if points[a]<=1 and points.get(a+1,-1)>1]
    return {'status':'invalid' if errors else 'bracketed' if pairs else 'incomplete',
            'manual_distinct':len(points), 'adjacent_grid_endpoints_deg':pairs if not errors else [],
            'errors':errors}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv_file', type=Path)
    args=p.parse_args()
    with args.csv_file.open(encoding='utf-8-sig', newline='') as f:
        result=audit(csv.DictReader(f))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status']=='bracketed' else 1)
