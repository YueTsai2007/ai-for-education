"""Four independent, network-off Chromium reader journeys; run from any directory."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[3]
CASES = {'column-space-3d-view': 'predict-title', 'evidence-exam-30': 'first-sheet', 'linalg-review-routes': 'next-title', 'quadratic-frame-essay': 'essay-text'}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM', 'chromium'), args=['--no-sandbox'])
    for width in (320, 390, 683, 1366):
        for work, target in CASES.items():
            c = browser.new_context(viewport={'width': width, 'height': 800}, offline=True, reduced_motion='reduce')
            p = c.new_page()
            p.goto((ROOT / 'examples' / f'{work}.html').as_uri())
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), (width, work, 'overflow')
            assert p.evaluate('matchMedia("(prefers-reduced-motion: reduce)").matches')
            p.keyboard.press('Tab')
            assert p.locator(':focus').get_attribute('class') == 'reader-jump'
            p.keyboard.press('Enter')
            p.wait_for_selector('#' + target + ':focus', timeout=2500)
            if work == 'column-space-3d-view':
                # A native hashchange must not be queued to steal the next Tab.
                assert p.evaluate("location.hash !== '#predict-title'"), 'skip queued a slide hash transition'

            # Check the actual tab stop after the skip destination; .focus() would
            # mask off-screen controls, DOM order regressions and broken skip targets.
            p.keyboard.press('Tab')
            first = {'column-space-3d-view': '[data-p=yes]', 'evidence-exam-30': '[name=q1]',
                     'linalg-review-routes': '#mark-current', 'quadratic-frame-essay': 'button[data-angle="45"]'}[work]
            assert p.locator(':focus').evaluate('(e,s)=>e.matches(s)', first), (work, 'first tab', first)

            def key(sel, key='Enter'):
                loc = p.locator(sel).first
                loc.focus()
                p.keyboard.press(key)
            if work.startswith('column'):
                p.keyboard.press('Tab')
                assert p.locator(':focus').get_attribute('data-p') == 'no'
                p.keyboard.press('Enter')
                assert p.locator(':focus').get_attribute('data-v') == 'section'
                p.keyboard.press('Enter')
                p.locator('#qRead').fill('1')
                p.locator('#bRead').fill('2')
                key('#heightCheck button')
                assert p.locator('#height').is_enabled()
                key('#height', 'ArrowUp')
                assert p.locator('#mem').inner_text()
            elif work.startswith('evidence'):
                key('#unanswered')
                assert p.locator('#unanswered-note').inner_text().startswith('第 1 题')
                assert p.locator(':focus').get_attribute('name') == 'q1'
                p.keyboard.type('2')
                key('#unanswered')
                assert p.locator(':focus').get_attribute('name') == 'q2'
                assert p.locator('[name=q1]').input_value() == '2'
                key('#start')
                assert '暂停' in p.locator('#start').inner_text()
                key('#start')
                key('#hand2')
                assert p.locator('#report').is_visible()
                assert p.locator('#report-title').inner_text()
            elif work.startswith('linalg'):
                key('#deep')
                assert p.locator('#deep').get_attribute('aria-pressed') == 'true'
                before = p.locator('#next-title').inner_text()
                key('#mark-current', 'Space')
                assert p.locator('#next-title').inner_text() != before
            else:
                initial_angle = float(p.locator('#angle').input_value())
                key('#angle', 'ArrowRight')
                next_angle = initial_angle + 0.5
                assert float(p.locator('#angle').input_value()) == next_angle
                assert float(p.locator('#mix-angle').input_value()) == next_angle
                assert p.locator('#angle').get_attribute('aria-valuetext') == f'{next_angle:g} 度'
                assert p.locator('#mix-angle').get_attribute('aria-valuetext') == f'{next_angle:g} 度'
            session = c.new_cdp_session(p)
            nodes = session.send('Accessibility.getFullAXTree')['nodes']
            roles = [(n.get('role', {}).get('value'), n.get('name', {}).get('value', '')) for n in nodes if not n.get('ignored')]
            assert ('main', '') in roles and any((r == 'heading' and name for r, name in roles))
            assert not [r for r, n in roles if r in ('button', 'slider', 'combobox', 'textbox', 'checkbox', 'radio') and (not n)], (work, 'unnamed control')
            if os.getenv('V46_SCREENSHOTS'):
                folder = Path(os.environ['V46_SCREENSHOTS'])
                folder.mkdir(parents=True, exist_ok=True)
                p.screenshot(path=folder / f'{work}-{width}.png')
            p.emulate_media(media='print')
            assert not p.locator('.reader-jump').is_visible()
            if width == 1366:
                assert len(p.pdf(format='A4')) > 5000
            print(work, width, 'PASS', flush=True)
            c.close()
    browser.close()
