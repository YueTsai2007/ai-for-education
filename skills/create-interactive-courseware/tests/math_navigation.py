"""Stdlib baseline; pass --katex for real strict, offline KaTeX regression tests."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build
from math_build import collect, prepare


class MathNavigation(unittest.TestCase):
    def test_legacy_mathml_and_internal_targets(self):
        pages = [dict(id='intro', body='<a href="#sub">sub</a><a href="#page2">next</a>'),
                 dict(id='page2', body='<math id="sub"><mi>x</mi></math><svg><use xlink:href="#g"/><g id="g"/></svg>')]
        before = str(pages)
        self.assertEqual(prepare(pages), '')
        self.assertEqual(str(pages), before)

    def test_invalid_references_and_duplicate_ids(self):
        for body in ['<a href="#missing">?', '<svg><use href="#missing"/></svg>', '<p id="p"></p>', '<b id="toc">x</b>']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                collect([dict(id='p', body=body)])

    def test_richer_tex_opt_in_and_placeholder_failure(self):
        with self.assertRaisesRegex(ValueError, '--katex'):
            prepare([dict(id='p', body='<span data-tex="E"></span>')])
        for body in ['<span data-tex="x">hidden existing content</span>', '<div data-tex=""/>', '<div data-tex="z"/>']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                collect([dict(id='p', body=body)])

    def test_real_katex_and_optional_runtime(self):
        if not OPTIONS.katex:
            self.skipTest('pass --katex /path/to/katex for real prerender')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'course.html'
            build(ROOT/'tests/fixtures/math-links.json', out, OPTIONS.reveal, OPTIONS.katex)
            s = out.read_text()
            self.assertIn('class="katex-mathml"', s)
            self.assertIn('data-course-hit="radius"', s)
            self.assertIn('application/x-tex', s)
            self.assertIn('<span class="course-eq-number">(1)</span>', s)
            self.assertIn('<math><mi>r</mi>', s)
            self.assertIn('data:font/woff2;base64,', s)
            self.assertIn('The MIT License (MIT)', s)
            self.assertIn('Copyright (c) 2009-2010, Design Science, Inc.', s)
            self.assertIn('with Reserved Font Name KaTeX_Main.', s)
            self.assertIn('SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007', s)
            self.assertIn('TERMINATION', s)
            fonts = re.findall(r'url\(([^)]+)\)', s[s.index('<style>'):s.index('</style>')])
            self.assertTrue(all(f.startswith('data:') or f.startswith('#') for f in fonts))
            if OPTIONS.dom:
                subprocess.run(['node', str(ROOT/'tests/math_navigation_dom.cjs'), str(out)], check=True)
            if OPTIONS.browser:
                browser_regression(out)
        complex_tex = (r'\begin{aligned} A&=\begin{bmatrix}1&2\\0&1\end{bmatrix}\\'
                       r'x(t)&=\begin{cases}0&t&lt;0\\1&t\ge 0\end{cases}\end{aligned}')
        richer = [dict(id='matrix-and-cases', body=f'<div data-tex="{complex_tex}"></div>')]
        prepare(richer, OPTIONS.katex)
        self.assertIn('<mtable', richer[0]['body'])
        for tex in [r'\doesnotexist', r'\href{https://example.test}{x}', r'\htmlData{unsafe=unexpected}{x}']:
            with self.subTest(tex=tex), self.assertRaisesRegex(ValueError, 'test-page'):
                prepare([dict(id='test-page', body=f'<span data-tex="{tex}"></span>')], OPTIONS.katex)


def browser_regression(out):
    # Actual layout/font, focus, keyboard and history in offline Chromium.
    from playwright.sync_api import expect, sync_playwright
    from audit import launch
    with sync_playwright() as runtime:
        browser = launch(runtime)
        for viewport in [dict(width=1366, height=768), dict(width=390, height=844)]:
            page = browser.new_page(offline=True, viewport=viewport, reduced_motion='reduce')
            errors, requests = [], []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('request', lambda req: requests.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
            page.goto(out.as_uri()+'#eq-area')
            if OPTIONS.reveal:
                expect(page.locator('main .reveal')).to_have_class(re.compile(r'\bready\b'))
            page.evaluate('document.fonts.ready')
            assert page.evaluate("[...document.fonts].some(f=>f.family.includes('KaTeX') && f.status==='loaded')")
            q = page.locator
            active = q('main .slides > section.active')
            expect(active).to_have_attribute('id','circle')
            expect(q('#circle details')).to_have_attribute('open','')
            assert page.evaluate("document.activeElement.id === 'eq-area'")
            expect(q('.katex-html').first).to_be_visible()
            # A native button is the keyboard equivalent, regardless of how
            # the author arranges or marks up the visual equation.
            native = q('button[data-math-term]')
            native.focus()
            native.press('Enter')
            expect(native).to_have_attribute('aria-pressed','true')
            expect(q('[data-math-object=radius]')).to_have_class(re.compile('course-math-active'))
            original = q('[data-math-object=radius]').get_attribute('x2')
            page.evaluate('window.mathFixtureRepaint()')
            expect(q('[data-math-object=radius]')).to_have_class(re.compile('course-math-active'))
            assert q('[data-math-object=radius]').get_attribute('x2') != original
            q('[data-course-hit]').click()
            expect(native).to_have_attribute('aria-pressed','false')
            expect(q('[data-math-object=radius]')).not_to_have_class(re.compile('course-math-active'))
            q('#circle a[href="#start"]').click()
            expect(active).to_have_attribute('id','start')
            expect(q('#answer')).not_to_have_attribute('open','')
            expect(q('#course-page-announcement')).to_contain_text('看图猜方向')
            assert all('SECRET-ANSWER' not in t for t in page.get_by_role('status').all_text_contents())
            if OPTIONS.reveal:
                expect(q('.reveal > .aria-status')).to_have_attribute('aria-hidden','true')
                expect(q('.reveal > .aria-status')).to_have_attribute('aria-live','off')
            q('#to-eq').focus()
            q('#to-eq').press('Enter')
            expect(active).to_have_attribute('id','circle')
            expect(page).to_have_url(re.compile('#eq-area$'))
            page.go_back()
            expect(active).to_have_attribute('id','start')
            page.go_forward()
            expect(active).to_have_attribute('id','circle')
            expect(page).to_have_url(re.compile('#eq-area$'))
            q('#mode').click()
            q('a[href="#radius"]').click()
            expect(page).to_have_url(re.compile('#radius$'))
            assert page.evaluate("document.activeElement.id === 'radius'")
            # Let the scroll/paint requested by the object link arrive before
            # touching the mode control. Its owner must remain current even
            # if the last slide's top cannot reach the viewport's top edge.
            settle_scroll = '() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))'
            page.evaluate(settle_scroll)
            expect(active).to_have_attribute('id','circle')
            q('#mode').click()
            expect(active).to_have_attribute('id','circle')
            expect(page).to_have_url(re.compile('#radius$'))
            # The hash only names the *last link*: subsequent free scrolling
            # in the reader should still decide which slide to present.
            q('#mode').click()
            # Guarantee room to scroll on both viewports, independent of
            # theme/desktop font metrics; leave page ordering unmodified.
            page.evaluate("""() => { document.querySelector('#start article').style.minHeight='160vh' }""")
            q('main').evaluate('m => { m.scrollTop=m.scrollHeight }')
            page.evaluate(settle_scroll)
            expect(active).to_have_attribute('id','circle')
            q('main').evaluate('m => { m.scrollTop=0 }')
            page.evaluate(settle_scroll)
            expect(active).to_have_attribute('id','start')
            q('#mode').click()
            expect(active).to_have_attribute('id','start')
            assert q('use').get_attribute('href')=='#circle-shape'
            assert not requests, requests
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--katex', type=Path)
    parser.add_argument('--reveal', type=Path)
    parser.add_argument('--browser', action='store_true', help='optional actual Chromium regression (Playwright)')
    parser.add_argument('--dom', action='store_true', help='optional Node/jsdom routing checks (NODE_PATH as needed)')
    OPTIONS, argv = parser.parse_known_args()
    if OPTIONS.browser and not OPTIONS.katex:
        parser.error('--browser needs --katex')
    unittest.main(argv=[sys.argv[0], *argv])
