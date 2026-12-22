"""Еталонний темп: темп першої трійки на Чемпіонатах України 2025–2026 (бігом, на місцевості) для кожної групи.

Запуск з кореня проєкту:  python -X utf8 scripts/chu2025_rows.py && python -X utf8 scripts/chu_top5_pace.py
Результат: data/out/chu_top3_pace.csv, data/out/chu_top3_pace.json (цей еталон використовує report_v2.py)

Методика (рішення користувача 22.12.2026):
- лише офіційні протоколи ЧУ бігом (дорослі/юніори/юнаки + ветерани): 2026 — список FILES нижче, 2025 — scripts/chu2025_rows.py;
  не беремо: лижі, велосипед, зал, дистанцію за вибором, естафети, нокаут-спринт, супутні відкриті змагання
  (Різдвяні старти, Uzhgorod open, Калуш open, Універ-О), групи OPEN/ПК;
- без гірських лісових етапів (MOUNTAIN: Закарпаття — Циганівці, Стрипа, «Агнес»; Прикарпаття — Вістова):
  там темп у всіх групах на 19–58% повільніший; міські спринти в Ужгороді залишаються;
- у кожному забігу (протокол × група) з щонайменше 5 фінішерами беремо 1–3 місця з часом; темп = час ÷ довжина (хв/км);
- темп забігу = середнє темпів трійки; еталон групи = МЕДІАНА по забігах; < MIN_RACES забігів — «мало даних».
- ветерани: старша група щонайменше на 3% повільніша за молодшу (VET_STEP, монотонна підгонка);
- Ч10/Ж10 = Ч12/Ж12 + 30%.
"""
import json, re, csv, sys, math, statistics as st
# Рішення користувача (22.12.2026): ЧУ 2025+2026, без гірських лісових етапів, МЕДІАНА по забігах.
# --old — як було раніше (лише 2026, усі етапи, середнє), для порівняння.
OLD = '--old' in sys.argv
TWO_Y = not OLD   # + ЧУ 2025 (data/chu2025_rows.json з scripts/chu2025_rows.py)
AGG = st.mean if OLD else st.median
FLAT = not OLD  # без гірських лісових етапів (Закарпаття, Прикарпаття)
MOUNTAIN = {'04.01 довга (масстарт)', '20.03 середня', '21.03 довга',          # 2026: Циганівці, Стрипа
            '2025 28.03 середня', '2025 29.03 довга', '2025 09.05 середня', '2025 10.05 довга'}  # 2025: «Агнес», Вістова
SUF = '_old' if OLD else ''
from collections import defaultdict

FILES = {  # файл -> назва забігу
    'PROT_7_04_01_2026_pech.pdf': '04.01 довга (масстарт)', 'PROT_7_04_01_2026_vetr.pdf': '04.01 довга (масстарт)',
    'PROT_20.03.2026.r_e_d.pdf': '20.03 середня', 'PROT_20.03.2026.veterany.pdf': '20.03 середня',
    'PROT_21.03.2026.red.pdf': '21.03 довга', 'PROT_21.03.2026.veterany.pdf': '21.03 довга',
    'PROT.22.03.2026.red.pdf': '22.03 спринт', 'PROT_22.03.2026veterany.pdf': '22.03 спринт',
    '2Prot_17.04_chemp.pdf': '17.04 спринт', 'Vet_Prot_17.04_chemp.pdf': '17.04 спринт',
    'Prot_18.04_chemp.pdf': '18.04 спринт', 'Vet_Prot_18.04_chemp.pdf': '18.04 спринт',
    'Prot_19.04_chemp.docx.pdf': '19.04 спринт', 'Vet_Prot_19.04_chemp.pdf': '19.04 спринт',
    '1day_pech_2026.pdf': '11.09 багатоборство', '1day_pech_2026vet.pdf': '11.09 багатоборство',
    '2day_pech_2026.pdf': '12.09 багатоборство', '2day_pech_2026vet.pdf': '12.09 багатоборство',
    '3day_pech_2026.pdf': '13.09 багатоборство', '3day_pech_2026vet.pdf': '13.09 багатоборство',
}
MIN_RACES, TOPK = 3, 3   # TOPK — перша трійка (рішення користувача)
NC = re.compile(r'OPEN|ПК', re.I)
norm_g = lambda g: g.strip().replace('M', 'Ч').replace('М', 'Ч').replace('W', 'Ж').replace('E', 'Е').replace('A', 'А')

def header_lengths(pdf):
    """довжини з заголовків «Вікова група Ж12 Довжина дистанції 1,3 км» (розбирач їх пропускав у квітневих протоколах)"""
    try: t = open('data/prot/' + pdf[:-4] + '.txt', encoding='utf-8').read()
    except FileNotFoundError: return {}
    return {g: float(km.replace(',', '.')) for g, km in re.findall(r'Вікова група\s+(\S+)\s+Довжина дистанції\s+([\d.,]+)\s*км', t)}

R = json.load(open('data/all_rows.json', encoding='utf-8'))
races = defaultdict(list)
for f in FILES:
    hl = header_lengths(f)
    for r in R:
        if r['file'] != f or NC.search(r['group']) or not r.get('sec') or not r.get('place'): continue
        km = r['length_km'] or hl.get(r['group'])
        if km: races[(f, r['group'], km)].append(r)
RACE = dict(FILES)
if TWO_Y:
    for r in json.load(open('data/chu2025_rows.json', encoding='utf-8')):
        if NC.search(r['group']): continue
        RACE[r['file']] = r['race']; races[(r['file'], r['group'], r['length_km'])].append(dict(r, name=''))

grp = defaultdict(list)   # група -> [(забіг, км, темп п'ятірки, [темпи])]
for (f, g, km), rs in races.items():
    if len(rs) < 5 or (FLAT and RACE[f] in MOUNTAIN): continue
    top = sorted(rs, key=lambda r: r['place'])[:TOPK]
    paces = [r['sec'] / 60 / km for r in top]
    grp[norm_g(g)].append(dict(race=RACE[f], km=km, n_top=len(top), finishers=len(rs),
                               pace=round(st.mean(paces), 3), paces=[round(p, 3) for p in paces],
                               names=[r['name'] for r in top]))

def mmss(p): t = round(p * 60); return f'{t // 60}:{t % 60:02d}'
def gkey(g):
    m = re.match(r'([ЖЧ])(\d+)(.*)', g); return (m.group(1), int(m.group(2)), m.group(3)) if m else ('я', 0, g)

out = []
for g in sorted(grp, key=gkey):
    rr = sorted(grp[g], key=lambda x: x['race']); p = [x['pace'] for x in rr]
    out.append(dict(group=g, races=len(rr), pace=round(AGG(p), 3), pace_mmss=mmss(AGG(p)),
                    min_pace=mmss(min(p)), max_pace=mmss(max(p)), reliable=len(rr) >= MIN_RACES, details=rr))

# Ветерани: чим старша група, тим повільніша (рішення користувача 22.12.2026).
# Ланцюжок лише ветеранських груп 35 → 40 → … (21Е — не ветерани, не чіпаємо); кожна наступна група щонайменше на VET_STEP повільніша за попередню.
# Підгонка — зважена (вага = к-сть забігів) монотонна регресія на log(темп) з урахуванням кроку; групи з «мало даних»
# у підгонці не беруть участь і заповнюються між сусідами (або продовженням ланцюжка). Виміряний темп — у pace_raw.
VET_STEP = 0.03
def _pav(v, w):
    B = [[vi * wi, wi, 1] for vi, wi in zip(v, w)]; i = 0
    while i < len(B) - 1:
        if B[i][0] / B[i][1] > B[i + 1][0] / B[i + 1][1]:
            B[i] = [B[i][0] + B[i + 1][0], B[i][1] + B[i + 1][1], B[i][2] + B[i + 1][2]]; del B[i + 1]; i = max(i - 1, 0)
        else: i += 1
    return [b[0] / b[1] for b in B for _ in range(b[2])]
if not OLD:
    O = {o['group']: o for o in out}
    for sx in 'ЖЧ':
        chain = sorted((g for g in O if g[0] == sx and g[1:].isdigit() and int(g[1:]) >= 35), key=lambda g: int(g[1:]))
        k = lambda g: (int(g[1:]) - 35) // 5            # 35→0, 40→1, …
        ok = [g for g in chain if O[g]['reliable']]
        fit = dict(zip(ok, _pav([math.log(O[g]['pace']) - k(g) * math.log(1 + VET_STEP) for g in ok], [O[g]['races'] for g in ok])))
        for g in chain:
            if g in fit: q = fit[g]
            else:
                lo = max((h for h in ok if k(h) < k(g)), key=k, default=None); hi = min((h for h in ok if k(h) > k(g)), key=k, default=None)
                q = (fit[lo] + fit[hi]) / 2 if lo and hi else fit[lo or hi]
            p_ = math.exp(q + k(g) * math.log(1 + VET_STEP)); o = O[g]
            if abs(p_ - o['pace']) > 0.02 or not o['reliable']:
                o['pace_raw'] = o['pace']; o['pace'] = round(p_, 3); o['pace_mmss'] = mmss(p_)
                o['adjusted'] = 'поправка за віком' + ('' if o['reliable'] else ' (мало даних — за сусідніми групами)'); o['reliable'] = True
        last = chain[-1]                                    # старші групи без даних ЧУ: продовження ланцюжка (+VET_STEP на кожні 5 років)
        for age in range(int(last[1:]) + 5, 85, 5):
            g = f'{sx}{age}'
            if g in O: continue
            p_ = O[last]['pace'] * (1 + VET_STEP) ** ((age - int(last[1:])) // 5)
            out.append(dict(group=g, races=0, pace=round(p_, 3), pace_mmss=mmss(p_), min_pace='—', max_pace='—', reliable=True,
                            adjusted=f'немає даних ЧУ — {last} + {VET_STEP * 100:.0f}% на кожні 5 років', details=[]))

# Ч10/Ж10 на ЧУ немає: еталон = Ч12/Ж12 + 30% (рішення користувача)
DERIVED = {'Ж10': ('Ж12', 1.3), 'Ч10': ('Ч12', 1.3)}
for g, (src, k) in DERIVED.items():
    o = next(x for x in out if x['group'] == src); p_ = o['pace'] * k
    out.append(dict(group=g, races=0, pace=round(p_, 3), pace_mmss=mmss(p_), min_pace='—', max_pace='—', reliable=True,
                    derived=f'{src} + {round((k - 1) * 100)}%', details=[]))
out.sort(key=lambda o: gkey(o['group']))

json.dump(dict(events=sorted(set(RACE.values()) - (MOUNTAIN if FLAT else set())), groups=out), open(f'data/out/chu_top3_pace{SUF}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(f'data/out/chu_top3_pace{SUF}.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.writer(fh, delimiter=';')
    w.writerow(['група', 'забігів', 'еталон: середній темп топ-3, хв/км', 'темп (хв:с)', 'найшвидший забіг', 'найповільніший забіг', 'достатньо даних', 'забіги'])
    for o in out:
        w.writerow([o['group'], o['races'], str(o['pace']).replace('.', ','), o['pace_mmss'], o['min_pace'], o['max_pace'], o.get('derived') or o.get('adjusted') or ('так' if o['reliable'] else 'мало даних'),
                    ' · '.join(f"{d['race']} {d['km']} км {mmss(d['pace'])}" for d in o['details'])])
for o in out: print(f"{o['group']:6} {o['races']:2}  {o['pace_mmss']}  ({o['min_pace']}–{o['max_pace']}){'' if o['reliable'] else '  мало даних'}{'  (' + ('виміряно ' + mmss(o['pace_raw']) + ', ' if 'pace_raw' in o else '') + o['adjusted'] + ')' if o.get('adjusted') else ''}{'  = ' + o['derived'] if o.get('derived') else ''}")
