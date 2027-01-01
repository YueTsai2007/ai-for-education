"""Render the one-instrument article. Static figures are real SVG, not screenshots."""
from html import escape
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent

def plate(theta, live=False):
    # Diagram geometry is world-fixed except for the primed frame and projections.
    c, s = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    x0, y0, u = 184, 158, 45
    fx, fy = x0 + 2*u*c*c, y0 - 2*u*c*s
    def tag(key):
        return f' data-part="{key}"' if live else ''
    knob='<g class="knob" data-part="knob" aria-hidden="true" transform="rotate(-20 184 158)"><circle cx="310" cy="158" r="20" fill="transparent"/><rect x="302" y="150" width="16" height="16" rx="1" fill="#fbf9f3" stroke="#833e2a" stroke-width="2"/><path d="M306 158h8" stroke="#833e2a" stroke-width="2"/></g>' if live else ''
    return f"""<svg viewBox="0 0 390 316" role="img" aria-label="固定椭圆经过黑点 P；虚线表示新坐标轴，点划折线表示两段坐标。">
    <g fill="none" stroke="#e1e8e9" stroke-width=".8">{''.join(f'<path d="M{x0+n*u} 13v284 M31 {y0+n*u}h304"/>' for n in range(-3,4))}</g>
    <g stroke="#88969b" stroke-width="1.3"><path d="M25 158h340m-181 141V14"/></g>
    <g font-size="14" fill="#5d605b"><text x="364" y="177">x</text><text x="166" y="19">y</text><text x="167" y="178">O</text></g>
    <g fill="none" stroke="#63958a" stroke-opacity=".22" stroke-width=".9">{''.join(f'<ellipse cx="184" cy="158" rx="{u*math.sqrt(k):.4f}" ry="{u*math.sqrt(k/3):.4f}" transform="rotate(45 184 158)"/>' for k in (2,4,6,10))}</g>
    <ellipse{tag('curve')} cx="184" cy="158" rx="{u*math.sqrt(8):.6f}" ry="{u*math.sqrt(8/3):.6f}" transform="rotate(45 184 158)" fill="#a9d8d0" fill-opacity=".48" stroke="#39685e" stroke-width="2.2"/>
    <g{tag('frame')} transform="rotate({-theta} 184 158)" stroke="#8c3c26" stroke-width="1.8" stroke-dasharray="6 5">
    <path d="M48 158h272 M184 294V22"/><g stroke-dasharray="none" fill="#8c3c26"><path d="m320 158-7 -3v6z M184 22l-3 7h6z"/></g></g>
    <g{tag('labels')} fill="#863d28" font-size="16" font-weight="bold"><text x="{x0+144*c+3:.3f}" y="{y0-144*s-4:.3f}">x′</text><text x="{x0-150*s+5:.3f}" y="{y0-150*c+3:.3f}">y′</text></g>
    <path{tag('legs')} d="M184 158 L{fx:.3f} {fy:.3f} L274 158" fill="none" stroke="#1b776b" stroke-width="3" stroke-dasharray="2 3"/>
    <circle{tag('pin')} cx="274" cy="158" r="5.8" stroke="#fff" stroke-width="1.5" fill="#212821"/>
    <g font-weight="bold" fill="#212821" font-size="16"><text x="281" y="148">P</text></g>
    {knob}</svg>"""

def build():
    src = (HERE/'article.html.in').read_text()
    return (src.replace('@@LIVE@@',plate(20, True)).replace('@@BEFORE@@',plate(0))
            .replace('@@AFTER@@',plate(45)).replace('@@SCRIPT@@',(HERE/'stage.js').read_text()))

if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parents[3]/'examples/quadratic-frame-essay.html'
    out.write_text(build(),encoding='utf-8')
