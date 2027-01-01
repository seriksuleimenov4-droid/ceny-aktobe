"""Проверка готового сайта: открывает его как телефон и компьютер и считает загруженные фото."""
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (390, 1200):
        g = b.new_page(viewport={'width': w, 'height': 900})
        g.on('pageerror', lambda e: print('ОШИБКА', e))
        bad = []
        g.on('response', lambda r: r.status >= 400 and bad.append((r.status, r.url[:110])))
        g.on('requestfailed', lambda r: bad.append((r.failure, r.url[:110])))
        g.goto(os.environ['SITE_URL'], wait_until='networkidle')
        for shop in ('anvar', 'dina', 'magnum'):
            for s in ('anvar', 'dina', 'magnum'):
                e = g.locator(f'[data-s={s}]')
                if (e.get_attribute('aria-pressed') == 'true') != (s == shop):
                    e.click()
            g.evaluate("document.querySelector('#list').scrollIntoView()")
            for _ in range(8):
                g.mouse.wheel(0, 700); g.wait_for_timeout(500)
            print(w, shop, g.evaluate("(()=>{const r=[...document.querySelectorAll('.it')].slice(0,30),i=r.map(x=>x.querySelector('img')).filter(Boolean);return 'строк '+r.length+', фото '+i.length+', загружено '+i.filter(x=>x.naturalWidth>1).length})()"))
        print(w, 'ширина страницы', g.evaluate('document.documentElement.scrollWidth'), 'не загрузилось:', len(bad), bad[:4])
    g = b.new_page(); g.goto(os.environ['SITE_URL'])
    print('фото Kaspi:', g.evaluate("new Promise(r=>{const i=new Image();i.onload=()=>r('загружается '+i.naturalWidth);i.onerror=()=>r('не загружается');i.src='https://resources.cdn-kaspi.kz/img/m/p/pe1/p1e/185594425.bin?format=preview-medium'})"))
