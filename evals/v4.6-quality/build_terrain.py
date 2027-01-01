"""Rebuild the self-contained synthetic geography lesson (standard library only)."""
from pathlib import Path
def figure(name,heights):
    lines=''.join(f'<path d="M{x} 32v82"/><text x="{x}" y="23" class="label">{h} m</text>' for x,h in zip((40,130,220),heights))
    return f'<figure><figcaption>{name}</figcaption><svg viewBox="0 0 260 153" role="img" aria-label="{name}：三条等距等高线，高程见下方数据"><g>{lines}</g><path class="route" d="M40 74h180m-5 -4 5 4 -5 4"/><path d="M40 120v5h90v-5"/><text x="85" y="146">100 m</text></svg><small class="label">自西向东：{"、".join(map(str,heights))} 米</small></figure>'
p=Path(__file__).parent
(p/'terrain-lesson.html').write_text((p/'terrain-template.txt').read_text().replace('@FIGURES@',figure('甲 · 西岭',(30,40,50))+figure('乙 · 东岭',(30,50,70))))
