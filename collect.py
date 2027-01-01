"""Сбор цен: python collect.py auto   (или имена магазинов: anvar dina magnum)
auto: Анвар и Дина всегда, Магнум дважды в день в часы, которые просит Kaspi (4:00–8:45 UTC).
Пишет site/data/<магазин>.json. Если собрано слишком мало, старый файл остаётся."""
import base64, datetime, json, os, re, pathlib, sys, time, urllib.request
from playwright.sync_api import sync_playwright
import match

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / 'site' / 'data'
SHOPS = {  # адрес, скрипт, минимум товаров для записи
    'anvar': ('https://shop.anvar.kz/ru/catalog/sale-products', 'hive.js', 1250),
    'dina': ('https://dinamarket.kz/ru/catalog/sale-products', 'hive.js', 1750),
    'magnum': ('https://kaspi.kz/shop/aktobe/c/food/', 'kaspi.js', 750),
}
LIMIT = int(os.environ.get('LIMIT_MIN', '50')) * 60
SITE = os.environ.get('SITE_URL', '').rstrip('/')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def pull_live():
    """Берём то, что сейчас на сайте: там данные новее, чем в репозитории."""
    for shop in SHOPS:
        if not SITE:
            return
        try:
            with urllib.request.urlopen(f'{SITE}/data/{shop}.json', timeout=30) as r:
                d = json.load(r)
            f = DATA / f'{shop}.json'
            old = json.loads(f.read_text('utf-8')) if f.exists() else {'updatedAt': ''}
            if d['updatedAt'] > old['updatedAt']:
                f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf-8')
        except Exception as e:
            log(shop, 'на сайте данных пока нет:', e)
        try:
            with urllib.request.urlopen(f'{SITE}/data/img-{shop}.json', timeout=30) as r:
                d = json.load(r)
            (DATA / f'img-{shop}.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf-8')
        except Exception as e:
            log(shop, 'фото на сайте пока нет:', e)


ANVAR = re.compile(r'https://media\.shop\.anvar\.kz/([\w-]+)/300x300/([\w-]+)\.jpg$')
ANVAR_SRC = 'https://backend.shop.anvar.kz/public/product/preview/imported/'
SHORT = {'dina': 'https://backend.dinamarket.kz/public/', 'magnum': 'https://resources.cdn-kaspi.kz/img/m/p/'}


def b64(t):
    return base64.urlsafe_b64encode(t.encode()).decode().rstrip('=')


def short(shop, url):
    """Адрес фото без повторяющейся части; страница собирает его обратно."""
    if shop == 'anvar':
        m = ANVAR.match(url)
        if m:
            src = base64.urlsafe_b64decode(m[2] + '=' * (-len(m[2]) % 4)).decode('utf-8', 'ignore')
            if src.startswith(ANVAR_SRC) and src.isascii() and b64(src) == m[2]:
                return m[1] + '|' + src[len(ANVAR_SRC):]
    elif url.startswith(SHORT[shop]):
        return url[len(SHORT[shop]):]
    return url


def save_pictures(shop, rows):
    f = DATA / f'img-{shop}.json'
    was = json.loads(f.read_text('utf-8')) if f.exists() else {}
    now = {r[0]: short(shop, r[6]) if len(r) > 6 and r[6] else was.get(r[0], '') for r in rows}
    now = {k: v for k, v in now.items() if v and 'marketing-label' not in v and '/600xauto/' not in v}  # рекламные наклейки не фото
    f.write_text(json.dumps(now, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    log(shop, f'фото: {len(now)} из {len(rows)}, {f.stat().st_size // 1024} КБ')


def save(shop, rows, minimum):
    rows = [r for r in rows if r[1] and r[2] and r[2] >= 15]   # 1–8 ₸ магазин ставит товарам, которых нет
    if len(rows) < minimum:
        log(shop, f'собрано {len(rows)}, нужно хотя бы {minimum}: старые цены оставлены')
        return False
    f = DATA / f'{shop}.json'
    prev = {r[0]: r for r in json.loads(f.read_text('utf-8'))['items']} if f.exists() else {}
    day = datetime.datetime.now(datetime.timezone.utc).date()
    today, week_ago = day.isoformat(), (day - datetime.timedelta(days=7)).isoformat()
    items = []
    for slug, name, price, old, unit, cat in (r[:6] for r in rows):
        row = [slug, name, price, old if old and old > price else 0, unit, cat or '']
        was = prev.get(slug)
        if was and was[2] != price:
            row += [was[2], today]           # прежняя цена и день изменения
        elif was and len(was) > 7 and was[7] >= week_ago:
            row += was[6:8]                  # помним изменение неделю
        items.append(row)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    f.write_text(json.dumps({'store': shop, 'updatedAt': now, 'items': items}, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    save_pictures(shop, rows)
    log(shop, f'записано {len(items)}, со скидкой {sum(i[3] > 0 for i in items)}')
    return True


def main(shops, prepare=None):
    DATA.mkdir(parents=True, exist_ok=True)
    pull_live()
    good = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pages = {}
        for shop in shops:
            url, script, _ = SHOPS[shop]
            page = browser.new_context(locale='ru-RU', timezone_id='Asia/Aqtobe', viewport={'width': 1280, 'height': 900}).new_page()
            if prepare:
                prepare(page)
            try:
                r = page.goto(url, wait_until='domcontentloaded', timeout=60000)
                log(shop, 'ответ сайта', r.status if r else '?')
                if r and r.status >= 400:
                    continue
                if script == 'hive.js':
                    page.wait_for_selector('a[class*="bottom-link"]', timeout=45000)
                page.evaluate((ROOT / script).read_text('utf-8'))
                pages[shop] = page
            except Exception as e:
                log(shop, 'не открылся:', str(e).splitlines()[0])
        start, left = time.time(), set(pages)
        rows, again = {}, set()
        while left:
            for shop in sorted(left):
                try:
                    pages[shop].wait_for_timeout(100 if prepare else 5000)
                    n, done = pages[shop].evaluate('() => [__m.size, __st.done]')
                    if done or time.time() - start > LIMIT:
                        log(shop, 'закончил:', done, 'товаров', n)
                        if n < SHOPS[shop][2] and shop not in again and done is True and time.time() - start < LIMIT / 2:
                            again.add(shop)          # собралось подозрительно мало: одна повторная попытка
                            log(shop, 'повторяю сбор')
                            url, script, _ = SHOPS[shop]
                            pages[shop].goto(url, wait_until='domcontentloaded', timeout=60000)
                            if script == 'hive.js':
                                pages[shop].wait_for_selector('a[class*="bottom-link"]', timeout=45000)
                            pages[shop].evaluate((ROOT / script).read_text('utf-8'))
                            continue
                        f = DATA / f'{shop}.json'
                        had = len(json.loads(f.read_text('utf-8'))['items']) if f.exists() else 0
                        if done is not True and n < had * .9:
                            log(shop, f'сбор прерван, было {had}: старые цены оставлены')
                            left.discard(shop)
                            continue
                        rows[shop] = pages[shop].evaluate('() => [...__m.values()]')
                        left.discard(shop)
                except Exception as e:
                    log(shop, 'ошибка:', str(e).splitlines()[0])
                    left.discard(shop)
        browser.close()
    for shop, r in rows.items():
        good += save(shop, r, SHOPS[shop][2])
    return good


def age_hours(shop):
    f = DATA / f'{shop}.json'
    if not f.exists():
        return 1e6
    t = datetime.datetime.fromisoformat(json.loads(f.read_text('utf-8'))['updatedAt'])
    return (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 3600


def output(key, value):
    log(key, '=', value)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'{key}={value}\n')


def pick(args, hour):
    if 'auto' not in args:
        return [s for s in args if s in SHOPS] or list(SHOPS)
    return ['anvar', 'dina'] + (['magnum'] if 4 <= hour < 8 and age_hours('magnum') >= 2 else [])


if __name__ == '__main__':
    today = datetime.datetime.now(datetime.timezone.utc)
    saved = [age_hours(s) for s in SHOPS]          # что лежит в репозитории до обновления
    output('daily', 'true' if min(saved) > 20 else 'false')
    pull_live()
    wanted = pick(sys.argv[1:], today.hour)
    got = main(wanted)
    match.build()
    log(f'обновлено магазинов: {got} из {len(wanted)}')
    # Магазин молчит слишком долго: нужно вмешательство человека
    output('stale', ' '.join(s for s in SHOPS if age_hours(s) > (54 if s == 'magnum' else 12)))
    sys.exit(0 if got else 1)
