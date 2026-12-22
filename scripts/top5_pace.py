"""Еталонний темп по групах: середній темп першої трійки (TOPK; файли історично звуться top5_*) на всіх змаганнях 2026 з 200+ учасниками.

Запуск з кореня проєкту:  python -X utf8 scripts/top5_pace.py
Результат: data/out/top5_pace.csv (Excel, ';') і data/out/top5_pace.json (з деталями по забігах)

Методика:
- змагання: без Купави (дуже важкий рельєф, навіть переможці 14–20 хв/км), без шкільних і обласних кубків Полтавщини та «Пліч-о-пліч»; ≥ MIN_PART різних учасників (ПІБ + рік) у наших протоколах (data/all_rows.json — це змагання, де стартував клуб);
- не беремо: зал (приміщення), дистанції за вибором і рогейни, естафети/масстарт, групи OPEN/ПК/МІК та інші не-вікові;
- забіг = змагання × день × група × довжина; лише забіги з ≥ 5 фінішерами;
  якщо той самий забіг є у двох протоколах (напр. «загальний» і «з печаткою») — беремо той, де більше фінішерів;
- довжину, якої немає в розібраних рядках, беремо з заголовка протоколу («Вікова група Ж12 Довжина дистанції 1,3 км»);
- темп забігу = середнє темпів 1–3 місць (TOPK); еталон групи = МЕДІАНА темпів її забігів (рішення користувача: середнє завищували
  малі групи, де 4–5 місця йдуть пішки). Медіана всередині п'ятірки перевірена — дає лише шум ±1–7%, тому не використовується.
"""
import json, re, csv, statistics as st
from collections import defaultdict

MIN_PART, MIN_FIN, MIN_RACES, TOPK = 200, 5, 3, 3   # TOPK — скільки перших місць беремо (рішення користувача: трійка)
EXCL_EVENT = re.compile(r'Купава|приміщен|Шкільн|ШКІЛЬН|Кубку? області|ПЛІЧ', re.I)   # зал; шкільні й обласні кубки Полтавщини, Пліч-о-пліч (рішення користувача)
EXCL_RACE = re.compile(r'вибір|вибором|рогейн|естафет|масстарт|приміщен|Пліч', re.I)
AGE_G = re.compile(r'^[ЖЧ]\d{1,2}[ЕАБ]?$')
norm_g = lambda g: (g.strip().upper().replace('M', 'Ч').replace('М', 'Ч').replace('W', 'Ж')
                    .replace('E', 'Е').replace('A', 'А').replace('B', 'Б'))

def header_lengths(pdf):
    """група -> км із заголовків протоколу; довжина може стояти в рядку групи або за кілька рядків перед ним"""
    try: lines = open('data/prot/' + re.sub(r'\.pdf$', '', pdf) + '.txt', encoding='utf-8').read().splitlines()
    except FileNotFoundError: return {}
    out, pend = {}, None
    for i, ln in enumerate(lines):
        km = re.search(r'Довжина дистанції\s+([\d.,]+)\s*км', ln)
        if km and '(всі ет.)' not in ln: pend = (i, float(km.group(1).replace(',', '.')))
        g = re.search(r'Вікова група\s+(\S+)', ln)
        if g:
            if km: out[g.group(1)] = pend[1]
            elif pend and i - pend[0] <= 6: out[g.group(1)] = pend[1]
            pend = None if km is None else pend
    return out

def day_of(r):
    m = re.search(r'(\d\d)[._](\d\d)', (r.get('label') or '') + ' ' + r['file'])
    return m.group(0).replace('_', '.') if m else r['file']

R = json.load(open('data/all_rows.json', encoding='utf-8'))
E = {e['id']: e['name'] for e in json.load(open('data/events2026.json', encoding='utf-8'))}
part = defaultdict(set)
for r in R: part[r['event']].add((r['name'], r.get('year')))
events = sorted(e for e, p in part.items() if len(p) >= MIN_PART and not EXCL_EVENT.search(E.get(e, '')))

hl_cache = {}
cand = defaultdict(list)          # (event, file, day, group, km) -> rows
for r in R:
    if r['event'] not in events or not r.get('sec') or not r.get('place'): continue
    if EXCL_RACE.search(' '.join(str(r.get(k) or '') for k in ('label', 'dist', 'file'))): continue
    g = norm_g(r['group'])
    if not AGE_G.match(g): continue
    if r['file'] not in hl_cache: hl_cache[r['file']] = header_lengths(r['file'])
    km = r['length_km'] or hl_cache[r['file']].get(r['group'])
    if not km: continue
    cand[(r['event'], r['file'], day_of(r), g, km)].append(r)

best = {}                         # (event, day, group, km) -> (file, rows) з найбільшою кількістю фінішерів
for (e, f, d, g, km), rs in cand.items():
    k = (e, d, g, km)
    if len(rs) >= MIN_FIN and (k not in best or len(rs) > len(best[k][1])): best[k] = (f, rs)

grp = defaultdict(list)
for (e, d, g, km), (f, rs) in best.items():
    top = sorted(rs, key=lambda r: r['place'])[:TOPK]
    paces = [r['sec'] / 60 / km for r in top]
    grp[g].append(dict(event=e, event_name=E.get(e, '')[:90], day=d, file=f, km=km, finishers=len(rs),
                       pace=round(st.mean(paces), 3), paces=[round(p, 3) for p in paces], names=[r['name'] for r in top]))

def mmss(p): t = round(p * 60); return f'{t // 60}:{t % 60:02d}'
def gkey(g):
    m = re.match(r'([ЖЧ])(\d+)(.*)', g); return (m.group(1), int(m.group(2)), m.group(3))

out = []
for g in sorted(grp, key=gkey):
    rr = sorted(grp[g], key=lambda x: (x['event'], x['day'])); p = [x['pace'] for x in rr]
    out.append(dict(group=g, races=len(rr), events=len({x['event'] for x in rr}), pace=round(st.median(p), 3), mean=round(st.mean(p), 3),
                    pace_mmss=mmss(st.median(p)), mean_mmss=mmss(st.mean(p)), min_pace=mmss(min(p)), max_pace=mmss(max(p)),
                    reliable=len(rr) >= MIN_RACES, details=rr))

events = sorted({d['event'] for o in out for d in o['details']})   # лише ті, що дали хоч один забіг
json.dump(dict(events={e: E.get(e, '') for e in events}, groups=out),
          open('data/out/top5_pace.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open('data/out/top5_pace.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.writer(fh, delimiter=';')
    w.writerow(['група', 'забігів', 'змагань', 'еталон (медіана топ-3), хв/км', 'еталон (хв:с)', 'середнє (довідково)', 'найшвидший забіг', 'найповільніший забіг', 'достатньо даних', 'забіги'])
    for o in out:
        w.writerow([o['group'], o['races'], o['events'], str(o['pace']).replace('.', ','), o['pace_mmss'], o['mean_mmss'],
                    o['min_pace'], o['max_pace'], 'так' if o['reliable'] else 'мало даних',
                    ' · '.join(f"{d['day']} {d['km']} км {mmss(d['pace'])}" for d in o['details'])])
print('змагань:', len(events))
for e in events: print('  ', e, E.get(e, '')[:80])
for o in out: print(f"{o['group']:6} {o['races']:3} заб. {o['events']:2} зм.  мед {o['pace_mmss']}  сер {o['mean_mmss']}  ({o['min_pace']}–{o['max_pace']}){'' if o['reliable'] else '  мало даних'}")
