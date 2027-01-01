"""Один и тот же товар в разных магазинах.
Анвар и Дина сопоставляются по штрихкоду (он есть в имени файла фото), Магнум по названию: марка, вес, жирность, вкус."""
import collections, json, math, pathlib, re

DATA = pathlib.Path(__file__).parent / 'site' / 'data'
EAN = re.compile(r'(?:^|imported/|\|)(\d{8,14})-')
QTY = re.compile(r'(\d+(?:[.,]\d+)?)\s*(кг|гр|г|мл|л)(?![а-яa-z])')
MULTI = re.compile(r'(\d+)\s*(?:шт|пак\w*|пир\w*|\*|x|х)(?![а-яa-z])')
PCT = re.compile(r'(\d+(?:[.,]\d+)?)\s*%')
STOP = set('и с со из для в на по д вкусом вкус весовой вес россия казахстан беларусь турция китай белоруссия польша италия германия сорт высший фин пак уп упак упаковка шт '
           'продукт изделие изделия изд питьевой питьевая питьевое коровье пастеризованное ультрапастеризованное пастеризованный тп пл бут бутылка пэт жб сб дой дойпак классический классик classic '
           'стерилизованное пб тф кор коробка м у бзмж гост неострый неострая неострое смесь напиток безалкогольный растворимый быстрого приготовления бп приготовл пищевой пищевая '
           'листовой original ориг оригинальный газированный газированная'.split())
SAME = {'чеснок': 'чесн', 'goodwill': 'гудвил', 'гудвилл': 'гудвил', 'бигбон': 'bigbon', 'макфа': 'makfa', 'гранум': 'granum', 'цесна': 'цесн', 'роллтон': 'rollton', 'нескафе': 'nescafe', 'якобс': 'jacobs',
        'негаз': 'негаз', 'негазированная': 'негаз', 'негазированный': 'негаз', 'спагетти': 'спагет', 'бондюэль': 'bonduelle', 'тассай': 'tassay', 'фудмастер': 'foodmaster', 'мед': 'мед', 'молочный': 'молочн', 'молочного': 'молочн'}
# Слова, которые меняют товар: если они есть только у одного, это разные товары
KEY = ('негаз', 'безла', 'бекон', 'сыр', 'сметан', 'краб', 'лук', 'чесн', 'темн', 'горьк', 'бел', 'зелен', 'черн', 'клубн', 'банан', 'персик', 'вишн', 'малин', 'лимон', 'апельс', 'яблок', 'груш', 'виног', 'ананас',
       'манго', 'шокол', 'ванил', 'карам', 'орех', 'минда', 'фунду', 'курин', 'куриц', 'говяд', 'говяж', 'свин', 'баран', 'индей', 'томат', 'остр', 'zero', 'light', 'сахар', 'кокос', 'кофе', 'капуч', 'латте', 'грибн', 'грибы',
       'перец', 'перц', 'олив', 'подсо', 'кукур', 'рис', 'гречн', 'овсян', 'топл', 'детск', 'молот', 'зерно', 'творо', 'ягод', 'черни', 'смород', 'абрик', 'мята', 'мят', 'имбир', 'паприк', 'укроп', 'зелень', 'арахи', 'изюм', 'мак', 'какао',
       'красн', 'цельн', 'перья', 'спирал', 'рожки', 'ракуш', 'вермиш', 'спагет', 'бабоч', 'гнезд', 'лапша', 'докто', 'сервел', 'салям', 'премиум', 'gold', 'голд', 'крепк', 'экстр', 'мускат', 'грана', 'тропи', 'мульт')


def qty(t):
    m = QTY.findall(t)
    if not m:
        return None
    v, u = m[-1]
    v = float(v.replace(',', '.'))
    return ('л' if u in ('мл', 'л') else 'г', v * (1000 if u in ('кг', 'л') else 1))


def words(t):
    t = re.sub(r'\d+\s*/\s*\d+|/\s*\d+', ' ', t)
    t = QTY.sub(' ', PCT.sub(' ', t))
    out = set()
    for w in re.findall(r'[a-zа-я]+|№\s*\d+|\d+', t):
        w = w.replace(' ', '')
        if w in STOP or (len(w) < 3 and not w.startswith('№') and not w.isdigit()):
            continue
        w = SAME.get(w, w)
        out.add(w if w[0] in '№0123456789' or w.isascii() else w[:5])
    return out


class Item:
    def __init__(self, shop, r, ean=None):
        t = r[1].lower().replace('ё', 'е').replace('«', ' ').replace('»', ' ').replace("'", '').replace('-', ' ')
        t = re.sub(r'(\d)[\s]?[хx*](\d)', r'\1 * \2', t)
        self.shop, self.id, self.name, self.price, self.ean = shop, r[0], r[1], r[2], ean
        self.q = qty(t)
        self.pct = {float(x.replace(',', '.')) for x in PCT.findall(t)}
        self.n = {int(x) for x in MULTI.findall(t) if int(x) > 1}
        self.w = words(t)
        self.key = {k for k in KEY if any(w.startswith(k) for w in self.w)}
        self.unit = r[4]


def close(a, b, tol):
    return a and b and a[0] == b[0] and abs(a[1] - b[1]) <= tol * max(a[1], b[1])


def load(shop):
    f = DATA / f'{shop}.json'
    return json.loads(f.read_text('utf-8'))['items'] if f.exists() else []


def eans(shop):
    f = DATA / f'img-{shop}.json'
    out = {}
    for k, v in (json.loads(f.read_text('utf-8')) if f.exists() else {}).items():
        m = EAN.search(v)
        if m and not m[1].startswith('2'):       # коды на 2 магазин придумывает сам
            out[k] = m[1]
    return out


def build(debug=False):
    ea, ed = eans('anvar'), eans('dina')
    A = [Item('anvar', r, ea.get(r[0])) for r in load('anvar')]
    D = [Item('dina', r, ed.get(r[0])) for r in load('dina')]
    M = [Item('magnum', r) for r in load('magnum')]
    by = collections.defaultdict(list)
    for d in D:
        if d.ean:
            by[d.ean].append(d)
    groups, used = [], set()
    for a in A:
        for d in by.get(a.ean, []) if a.ean else []:
            if d.id in used or (a.q and d.q and a.q[0] == d.q[0] and not close(a.q, d.q, .12)) or a.unit != d.unit or not .4 < a.price / d.price < 2.5:
                continue
            used.add(d.id)
            groups.append({'anvar': a, 'dina': d})
            break
    have = {g['anvar'].id for g in groups}
    units = groups + [{'anvar': a} for a in A if a.id not in have] + [{'dina': d} for d in D if d.id not in used]
    df = collections.Counter(w for i in A + D + M for w in i.w)
    total = len(A) + len(D) + len(M)
    idf = lambda w: math.log(total / (1 + df[w]))
    weight = lambda ws: sum(idf(w) for w in ws)
    index = collections.defaultdict(list)
    for n, g in enumerate(units):
        for i in g.values():
            for w in i.w:
                index[w].append((n, i))
    best = {}
    for m in M:
        if not m.q or len(m.w) < 2:
            continue
        seen, top = {}, []
        for w in m.w:
            if df[w] < 900:
                for n, i in index[w]:
                    seen[id(i)] = (n, i)
        for n, i in seen.values():
            if not close(m.q, i.q, .03) or (m.pct and i.pct and not m.pct & i.pct) or m.key ^ i.key or (m.n and i.n and not m.n & i.n):
                continue
            nums = lambda x: {w for w in x.w if w[0] in '№0123456789'}
            if nums(m) and nums(i) and not nums(m) & nums(i):
                continue
            both = weight(m.w & i.w)
            s = min(both / weight(i.w), both / weight(m.w) * 1.15)
            # марка: самое редкое слово товара должно совпасть
            rare = max(i.w, key=idf)
            if rare not in m.w and s < .85:
                continue
            top.append((s, n, i))
        top.sort(key=lambda x: -x[0])
        if top and top[0][0] >= .76:
            other = next((t[0] for t in top if t[1] != top[0][1]), 0)
            if top[0][0] - other >= .04:
                s, n, i = top[0]
                if n not in best or best[n][0] < s:
                    best[n] = (s, m, i)
    for n, (s, m, i) in best.items():
        units[n]['magnum'] = m
        units[n]['score'] = s
    for g in units:                          # слишком большая разница: скорее всего, это не одно и то же
        p = [g[s].price for s in ('anvar', 'dina') if s in g]
        if 'magnum' in g and not .45 < g['magnum'].price / (sum(p) / len(p)) < 2.2:
            del g['magnum']
    result = [g for g in units if len([k for k in g if k != 'score']) > 1]
    if debug:
        return result
    out = [[g[s].id if s in g else 0 for s in ('anvar', 'dina', 'magnum')] for g in result]
    (DATA / 'match.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    print(f'одинаковых товаров: {len(out)}, с Магнумом {len(best)}, во всех трёх {sum(all(x) for x in out)}', flush=True)


if __name__ == '__main__':
    build()
