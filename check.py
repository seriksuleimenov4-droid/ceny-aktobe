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
        g.wait_for_selector('.card')
        for where in ('#home', '#our', '#compare', '#sale'):
            g.goto(os.environ['SITE_URL'] + where); g.wait_for_timeout(1500)
            for _ in range(8):
                g.mouse.wheel(0, 700); g.wait_for_timeout(400)
            print(w, where, g.evaluate("(()=>{const i=[...document.querySelectorAll('.card img')],l=i.filter(x=>x.complete);return 'строк '+document.querySelectorAll('.card').length+', фото '+i.length+', загружено '+l.filter(x=>x.naturalWidth>1).length+', с разницей цен '+document.querySelectorAll('.df').length})()"))
        g.goto(os.environ['SITE_URL'] + '#our'); g.wait_for_timeout(1500); print(w, 'СПИСОК', g.inner_text('.sum').replace(chr(10), ' ')[:330], '|', g.inner_text('.ctl').replace(chr(10), ' '))
        g.locator('.card .add').first.click(); g.goto(os.environ['SITE_URL'] + '#cart'); g.wait_for_timeout(800)
        print(w, 'строк в корзине', g.locator('.ln').count(), 'ссылка', g.locator('a.go').first.get_attribute('href'))
        print(w, 'ширина страницы', g.evaluate('document.documentElement.scrollWidth'), 'не загрузилось:', len(bad), bad[:4])
    g = b.new_page(); g.goto(os.environ['SITE_URL'])
    print('фото Kaspi:', g.evaluate("new Promise(r=>{const i=new Image();i.onload=()=>r('загружается '+i.naturalWidth);i.onerror=()=>r('не загружается');i.src='https://resources.cdn-kaspi.kz/img/m/p/pe1/p1e/185594425.bin?format=preview-medium'})"))
