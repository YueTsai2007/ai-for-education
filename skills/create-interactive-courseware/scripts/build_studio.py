"""Produce the self-contained fiber teaching scene."""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'examples/fiber'
LIB = ROOT / 'assets/runtime'


def build():
    parts = [LIB / name for name in ('motion.js', 'timeline.js', 'solid.js')]
    parts += [EX / 'lesson.js']
    js = '\n;'.join(p.read_text(encoding='utf8') for p in parts)
    return (EX / 'page.html').read_text(encoding='utf8').replace('/* scripts */', js)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = build().encode('utf8')
    if args.check:
        if args.output.read_bytes() != data:
            raise SystemExit('outdated fiber studio')
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
