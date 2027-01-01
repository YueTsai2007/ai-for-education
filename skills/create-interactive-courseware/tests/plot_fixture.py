"""Build a portable, original standalone teaching excerpt; does not change the normal builder."""
import argparse
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
def build():
    text=(BASE/'tests/fixtures/plot-lesson.html').read_text(encoding='utf-8')
    js=(BASE/'assets/runtime/scientific-plot.js').read_text(encoding='utf-8')
    marker='<!--PLOT-RUNTIME-->'
    assert text.count(marker)==1 and '</script' not in js.lower()
    return text.replace(marker,'<script>'+js+'</script>')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',type=Path);args=p.parse_args()
    args.path.write_text(build(),encoding='utf-8')
