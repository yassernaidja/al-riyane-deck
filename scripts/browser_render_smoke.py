#!/usr/bin/env python3
"""Render the real site in memory with its actual source-build metadata.

This checks the source site's missing-firmware state and responsive layout. No
real internet/CDN, public server, USB device, or actual flash is exercised.
Requires Playwright and Chromium. Screenshots preserve the true build status.
"""
from pathlib import Path
import base64
import re
import json
import mimetypes
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT/'web'



def inline_site():
    html=(WEB/'index.html').read_text()
    html=html.replace('<link rel="stylesheet" href="styles.css">','<style>'+(WEB/'styles.css').read_text()+'</style>')
    html=re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S)
    def embed(match):
        path=WEB/match.group(1)
        return 'src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"'
    html=re.sub(r'src="(assets/[^\"]+\.png)"',embed,html)
    helpers=(WEB/'state.js').read_text().replace('export function','function').replace('export class','class')
    app=(WEB/'app.js').read_text().split('\n',1)[1]
    # Navigation is blocked by the delivery environment. Supply only actual
    # unbuilt-source metadata; never substitute a success state for screenshots.
    setup='window.AL_RIYANE_SITE={};window.fetch=async()=>new Response('+json.dumps((WEB/'firmware/build-info.json').read_text())+');'
    return html,setup+helpers+app


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1080},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        html,script=inline_site()
        page.set_content(html,wait_until='load')
        page.add_script_tag(content=script)
        page.wait_for_function("document.getElementById('build-state').textContent.includes('not included')")
        assert page.locator('#flash-button').is_disabled()
        page.locator('#consent').check()
        assert page.locator('#flash-button').is_disabled()
        assert page.locator('#build-help').is_visible()
        page.locator('[data-demo="Screenshot"]').click()
        assert page.locator('#preview-title').inner_text()=='Screenshot'
        assert 'Win + Shift + S' in page.locator('#preview-action').inner_text()
        page.locator('[data-demo="Mic toggle"]').click()
        page.locator('#variant').select_option('cyd-st7789')
        assert not page.locator('#consent').is_checked()
        assert 'ST7789' in page.locator('#variant-help').inner_text()
        page.locator('#variant').select_option('cyd-ili9341')
        page.wait_for_function("document.getElementById('build-state').textContent.includes('not included')")
        assert page.locator('[slot="unsupported"]').count()==0
        assert page.locator('[slot="not-allowed"]').count()==0
        page.evaluate('window.scrollTo(0,document.body.scrollHeight)')
        page.wait_for_timeout(200)
        page.evaluate('window.scrollTo(0,0)')
        page.wait_for_timeout(200)
        assert page.evaluate('Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0)')
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        page.screenshot(path=str(ROOT/'docs/web-preview.png'),full_page=True)
        page.screenshot(path=str(ROOT/'docs/web-hero.png'),full_page=False)
        for width in (390,320):
            page.set_viewport_size({'width':width,'height':844})
            page.wait_for_timeout(100)
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),f'{width}px viewport overflow'
            if width==390:page.screenshot(path=str(ROOT/'docs/web-mobile.png'),full_page=True)
        assert not errors,errors
        print('Browser checks passed: real HTML/CSS and injected JavaScript with actual source metadata; assets, 1440/390/320px layouts, preview selection, controller selection, consent reset, source-build guard, and no duplicate browser warnings.')
        print('No navigation, real network, module download, external installer distribution, USB transport, or firmware flashing was tested.')
        browser.close()


if __name__=='__main__':
    main()
