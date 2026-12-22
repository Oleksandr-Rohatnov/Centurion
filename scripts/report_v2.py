"""Сторінка підсумків року простою мовою: data/out/Centurion_2026_pidsumky.html"""
import json, html, re, base64, os
from collections import defaultdict, Counter

def is_nat(s):
    """старт у заліку ЧУ/КУ: назва змагань — ЧУ або КУ, але не група OPEN/ПК (поза заліком)
    і не супутній відкритий старт (протокол з позначкою «open», напр. масстарт 18.04)"""
    return bool(re.search(r'Чемпіонат України|Кубок України', s['event']) and not re.search(r'OPEN|ПК', s['group'], re.I)
                and not re.search(r'\bopen\b', s.get('source_label') or '', re.I))
PACE_MIN_FIN = 5    # «Найшвидший загальний темп» — від 5 фінішів з відомою довжиною (щоб усі рахувались рівно по 5 дистанціях)
PACE_BEST = 5       # ...рахується по 5 найшвидших дистанціях (рішення користувача 22.12.2026)

D = json.load(open('data/out/centurion_2026.json', encoding='utf-8'))
SPL = json.load(open('data/all_splits.json', encoding='utf-8'))
S, LEGS, ATH = D['starts'], D['legs'], {a['athlete']: a for a in D['athletes']}
e = html.escape
YEAR = 2026
MIN_FIN = 8          # мінімум фінішів для «середніх» номінацій
MIN_LEGS = 60        # мінімум перегонів для «часток»

def hms(sec):
    sec = int(round(sec)); h, m = sec // 3600, sec % 3600 // 60
    return f'{h} год {m:02d} хв' if h else f'{m} хв'
def clock(sec):
    sec = int(round(sec)); h, m, x = sec // 3600, sec % 3600 // 60, sec % 60
    return f'{h}:{m:02d}:{x:02d}' if h else f'{m}:{x:02d}'
def pace(v):
    if v is None: return '—'
    m, sec = divmod(int(round(v * 60)), 60); return f'{m}:{sec:02d}'
def num(v, d=0):
    s = f'{v:,.{d}f}'.replace(',', ' ').replace('.', ',')
    return s
def plural(n, one, few, many):
    n = abs(int(n));
    if n % 10 == 1 and n % 100 != 11: return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14: return few
    return many
def short_ev(name):
    name = re.sub(r'\s*\(.*?\)', '', name).strip(' ”"«»')
    return name[:70] + ('…' if len(name) > 70 else '')
def dmy(day): return f'{day[8:10]}.{day[5:7]}'

by = defaultdict(list)
for s in S: by[s['athlete']].append(s)
fin = lambda ss: [s for s in ss if s['sec']]
def age(a):
    y = ATH[a]['birth_year']; return YEAR - y if y else None
def category(a):
    g = age(a)
    if g is None: return None
    return 'До 14 років' if g <= 14 else '15–20 років' if g <= 20 else '21 рік і старші'
def agetxt(a):
    g = age(a) if a in ATH else None
    return f'{g} р' if g is not None else ''
def agespan(a):
    t = agetxt(a); return f' <span class="age">{t}</span>' if t else ''
CATS = ['До 14 років', '15–20 років', '21 рік і старші']

def beaten(s):
    """яку частку суперників у групі випередив (0..1)"""
    gf, p = s['group_finishers'], s['place']
    if not p or gf < 2: return None
    return max(0.0, min(1.0, (gf - p) / (gf - 1)))

# ---------- метрики спортсмена ----------
M = {}
for a, ss in by.items():
    f = fin(ss)
    b = [beaten(s) for s in f if beaten(s) is not None]
    pw = [s['pct_of_winner'] for s in f if s['pct_of_winner'] and s['group_finishers'] >= 2]
    lp = [s['loss_pct'] for s in ss if s['loss_pct'] is not None and s['group_finishers'] >= 2]
    km = sum(s['length_km'] for s in f if s['length_km'] and s['in_km'])
    srt = sorted([s for s in f if beaten(s) is not None], key=lambda s: s['day'])
    prog = None
    if len(srt) >= MIN_FIN:
        h = len(srt) // 2
        prog = (sum(beaten(s) for s in srt[h:]) / (len(srt) - h) - sum(beaten(s) for s in srt[:h]) / h) * 100
    M[a] = dict(
        starts=len(ss), events=len({s['event_id'] for s in ss}), finishes=len(f),
        gold=sum(s['place'] == 1 for s in f), silver=sum(s['place'] == 2 for s in f), bronze=sum(s['place'] == 3 for s in f),
        gold3=sum(s['place'] == 1 and s['group_finishers'] >= 3 for s in f),
        g4=sum(s['place'] == 1 and s['group_finishers'] >= 4 for s in f), s4=sum(s['place'] == 2 and s['group_finishers'] >= 4 for s in f),
        b4=sum(s['place'] == 3 and s['group_finishers'] >= 4 for s in f),
        km=km, secs=sum(s['sec'] for s in f), finish_rate=100 * len(f) / len(ss) if ss else 0,
        beaten=100 * sum(b) / len(b) if b else None, nb=len(b),
        behind=sum(pw) / len(pw) - 100 if pw else None, npw=len(pw),
        loss=sum(lp) / len(lp) if len(lp) >= 6 else None,
        prog=prog,
        longest=max([s['length_km'] for s in f if s['length_km'] and s['in_km']] or [0]) or None,
        biggest_win=max([s['group_finishers'] for s in f if s['place'] == 1] or [0]) or None,
        national=sum(1 for s in f if s['place'] and s['place'] <= 3 and is_nat(s)),
        cat=category(a), year=ATH[a]['birth_year'],
        grp=sum(s['group_size'] for s in ss) / len(ss) if ss else None)
    M[a]['medals'] = M[a]['gold'] + M[a]['silver'] + M[a]['bronze']
    pk = [s for s in f if s['length_km'] and s['in_km']]
    M[a]['npace'] = len(pk)
    M[a]['pace'] = sum(s['sec'] for s in pk) / 60 / sum(s['length_km'] for s in pk) if pk else None
    b5 = sorted(pk, key=lambda s: s['sec'] / s['length_km'])[:PACE_BEST]          # 5 найшвидших дистанцій за темпом
    M[a]['pace5'] = sum(s['sec'] for s in b5) / 60 / sum(s['length_km'] for s in b5) if b5 else None
    M[a]['best_pace'] = min(pk, key=lambda s: s['sec'] / s['length_km']) if pk else None
    M[a]['medals4'] = M[a]['g4'] + M[a]['s4'] + M[a]['b4']

# ---------- перегони ----------
finishers_in = Counter()
for r in SPL:
    if r.get('fmt') in (None,) and r.get('result') and re.fullmatch(r'\d{1,2}:\d{2}(:\d{2})?', r['result']):
        finishers_in[(r['file'], r['group'])] += 1
LG = defaultdict(list)
for l in LEGS:
    if l['leg_place']: LG[l['athlete']].append(l)
races = defaultdict(list)
for l in LEGS:
    if l['leg_place']: races[(l['athlete'], l['event_id'], l['day'], l['group'], l['split_file'])].append(l)
best_race = {}
streak = {}
for (a, eid, day, g, f), ls in races.items():
    ls.sort(key=lambda l: l['leg_no'])
    n = finishers_in.get((f, g), 0)
    won = sum(l['leg_place'] == 1 for l in ls)
    if len(ls) >= 5 and n >= 3:
        share = won / len(ls)
        if a not in best_race or share > best_race[a][0]:
            best_race[a] = (share, won, len(ls), eid, day, g, n)
    run = mx = 0
    for l in (ls if n >= 2 else []):
        run = run + 1 if l['leg_place'] == 1 else 0; mx = max(mx, run)
    if mx and (a not in streak or mx > streak[a][0]):
        streak[a] = (mx, eid, day, g)
for a in M:
    ls = LG.get(a, [])
    gn = lambda l: finishers_in.get((l['split_file'], l['group']), 0)
    l2 = [l for l in ls if gn(l) >= 2]; l3 = [l for l in ls if gn(l) >= 3]
    M[a]['legs'] = len(ls); M[a]['legs2'] = len(l2); M[a]['legs3'] = len(l3)
    M[a]['legs_won'] = sum(l['leg_place'] == 1 for l in l2)
    M[a]['legs_top3'] = sum(l['leg_place'] <= 3 for l in l3)
    M[a]['legs_share'] = 100 * M[a]['legs_won'] / len(l2) if len(l2) >= MIN_LEGS else None
    M[a]['legs_top3_share'] = 100 * M[a]['legs_top3'] / len(l3) if len(l3) >= MIN_LEGS else None
EVN = {s['event_id']: s['event'] for s in S}

# ---------- сильний фініш і швидкий старт ----------
comeback = {}       # a -> (gain, mid_place, mid_leg, final, eid, day, group)
fast_start = Counter(); fs_races = Counter()
for (a, eid, day, g, f), ls in races.items():
    n = finishers_in.get((f, g), 0)
    if n >= 2:
        fs_races[a] += 1
        if ls[0]['leg_no'] == 1 and ls[0]['leg_place'] == 1: fast_start[a] += 1
    if n >= 3 and len(ls) >= 6:
        mid = ls[len(ls) // 2 - 1]; fin_ = ls[-1]
        if mid['cum_place'] and fin_['cum_place']:
            gain = mid['cum_place'] - fin_['cum_place']
            if gain > 0 and (a not in comeback or gain > comeback[a][0]):
                comeback[a] = (gain, mid['cum_place'], mid['leg_no'], fin_['cum_place'], eid, day, g)

# ---------- відрив переможця ----------
ROWS = json.load(open('data/all_rows.json', encoding='utf-8'))
grp_secs = defaultdict(list)
for r in ROWS:
    if r.get('sec') and r.get('place'): grp_secs[(r['file'], r['group'])].append(r['sec'])
for v in grp_secs.values(): v.sort()
margin = {}         # a -> (sec_margin, pct, start)
for st in S:
    if st['place'] == 1 and st['sec'] and st['group_finishers'] >= 3:
        v = grp_secs.get((st['source_file'], st['group']), [])
        if len(v) >= 2 and v[0] == st['sec']:
            m = v[1] - v[0]
            if m > 0 and (st['athlete'] not in margin or m > margin[st['athlete']][0]):
                margin[st['athlete']] = (m, 100 * m / v[0], st)
for a in M:
    f_ = fin(by[a])
    M[a]['fourth'] = sum(s['place'] == 4 for s in f_)
    M[a]['kp_total'] = sum(s['kp'] or 0 for s in f_)

# ---------- номінації ----------
def rank(key, rev=True, flt=None, show=None, note=None):
    rows = [(a, key(a)) for a in M if (flt is None or flt(a)) and key(a) not in (None, 0)]
    rows.sort(key=lambda x: (-x[1] if rev else x[1], x[0]))
    out, prev, place = [], None, 0
    for i, (a, v) in enumerate(rows):
        if v != prev: place = i + 1; prev = v
        out.append(dict(place=place, athlete=a, value=show(a, v) if show else str(v), note=note(a) if note else ''))
    return out

GROUPS = []
def nom(group, icon, title, what, rows, cond=''):
    if not GROUPS or GROUPS[-1][0] != group: GROUPS.append((group, []))
    GROUPS[-1][1].append(dict(icon=icon, title=title, what=what, cond=cond, rows=rows))

q = lambda a: M[a]['finishes'] >= MIN_FIN
condf = f'Від {MIN_FIN} фінішів.'
q2b = lambda a: M[a]['nb'] >= MIN_FIN; q2w = lambda a: M[a]['npw'] >= MIN_FIN
cond2 = f'Від {MIN_FIN} фінішів у групах, де фінішувало хоча б двоє.'
nom('Результати', '🥇', 'Переможець(ниця) року', 'Найбільше перших місць.',
    rank(lambda a: M[a]['gold'], show=lambda a, v: f'{v}', note=lambda a: f"з них {M[a]['gold3']} у групах від 3 людей" if M[a]['gold3'] != M[a]['gold'] else ''))
nom('Результати', '🏅', 'Медаліст(ка) року', 'Найбільше медалей (1–3 місця).',
    rank(lambda a: M[a]['medals'], show=lambda a, v: f'{v}', note=lambda a: f"🥇{M[a]['gold']} 🥈{M[a]['silver']} 🥉{M[a]['bronze']}"))
nom('Результати', '💪', 'Медалі в конкурентних групах', 'Медалі лише в групах від 4 людей — там, де медаль треба виборювати.',
    rank(lambda a: M[a]['medals4'], show=lambda a, v: f'{v}', note=lambda a: f"🥇{M[a]['g4']} 🥈{M[a]['s4']} 🥉{M[a]['b4']} · усього медалей {M[a]['medals']}"))
nom('Результати', '🏆', 'Медалі всеукраїнського рівня', 'Медалі на Чемпіонатах і Кубках України.',
    rank(lambda a: M[a]['national'], show=lambda a, v: f'{v}'))
nom('Результати', '⚔️', 'Найсильніший(а) суперник(ця)', 'Яку частку суперників у групі вдається випередити в середньому. 100% — завжди перший.',
    rank(lambda a: M[a]['beaten'], flt=q2b, show=lambda a, v: f'{v:.0f}%'), cond2)
nom('Результати', '⚡', 'Найближче до переможця', 'На скільки в середньому повільніше за переможця групи.',
    rank(lambda a: M[a]['behind'], rev=False, flt=q2w, show=lambda a, v: f'+{v:.0f}%'), cond2)
nom('Результати', '👑', 'Перемога у найбільшій групі', 'Перемога в групі з найбільшою кількістю людей на фініші.',
    rank(lambda a: M[a]['biggest_win'], show=lambda a, v: f'{v} {plural(v, "учасник", "учасники", "учасників")}'))
nom('Результати', '💨', 'Перемога з найбільшим відривом', 'Найбільший відрив від другого місця.',
    rank(lambda a: margin[a][0] if a in margin else None, show=lambda a, v: hms(v) if v >= 60 else f'{v} с',
         note=lambda a: (lambda m, st: f"+{m[1]:.0f}% · {dmy(st['day'])} {st['group']}, {st['group_finishers']} фін. · {short_ev(st['event'])}")(margin[a], margin[a][2])),
    'Групи від 3 людей на фініші.')
nom('Результати', '🪵', '«Дерев\'яні медалі»', 'Найбільше четвертих місць — до медалі забракло зовсім трохи.',
    rank(lambda a: M[a]['fourth'], note=lambda a: f"медалей: {M[a]['medals']}"))
nom('Результати', '📈', 'Прогрес року', 'На скільки більше суперників вдалося випередити в другій половині сезону, ніж у першій.',
    rank(lambda a: round(M[a]['prog'], 1) if M[a]['prog'] and M[a]['prog'] > 0 else None, show=lambda a, v: f'+{v:.0f} п.п.'), condf + ' Лише ті, хто покращився.')

nom('Активність і витривалість', '🏃', 'Найактивніший(а)', 'Найбільше стартів за рік.', rank(lambda a: M[a]['starts']))
nom('Активність і витривалість', '🧭', 'Мандрівник(ця)', 'Найбільше різних змагань.', rank(lambda a: M[a]['events']))
nom('Активність і витривалість', '🛣️', 'Марафонець(ка)', 'Найбільше кілометрів за рік (без залу).',
    rank(lambda a: round(M[a]['km'], 1), show=lambda a, v: f'{num(v, 1)} км'))
nom('Активність і витривалість', '🚀', 'Найшвидший загальний темп', f'Середній темп на {PACE_BEST} найшвидших дистанціях, хв/км. Менше — швидше.',
    rank(lambda a: round(M[a]['pace5'], 3) if M[a]['pace5'] else None, rev=False, flt=lambda a: M[a]['npace'] >= PACE_MIN_FIN,
         show=lambda a, v: f'{pace(v)} хв/км', note=lambda a: f"найкращі {PACE_BEST} з {M[a]['npace']} фінішів"),
    f'Від {PACE_MIN_FIN} фінішів (без залу).')
bp = lambda a: M[a]['best_pace']['sec'] / 60 / M[a]['best_pace']['length_km']
nom('Активність і витривалість', '🏁', 'Найкращий темп на одній дистанції', 'Найшвидша дистанція року, хв/км.',
    rank(lambda a: round(bp(a), 3) if M[a]['best_pace'] else None, rev=False, show=lambda a, v: f'{pace(v)} хв/км',
         note=lambda a: (lambda s: f"{dmy(s['day'])} {s['group']} · {num(s['length_km'], 2)} км за {clock(s['sec'])} · {short_ev(s['event'])}")(M[a]['best_pace'])),
    'Без залу.')
nom('Активність і витривалість', '⏱️', 'Найвитриваліший(а)', 'Найбільше часу на дистанціях за рік.',
    rank(lambda a: M[a]['secs'], show=lambda a, v: hms(v)))
nom('Активність і витривалість', '📍', 'Найбільше КП', 'Найбільше КП за рік.',
    rank(lambda a: M[a]['kp_total'], show=lambda a, v: f'{v} КП', note=lambda a: f"{M[a]['finishes']} {plural(M[a]['finishes'], 'фініш', 'фініші', 'фінішів')}"))
nom('Активність і витривалість', '📏', 'Найдовша дистанція', 'Найдовша пройдена дистанція.',
    rank(lambda a: M[a]['longest'], show=lambda a, v: f'{num(v, 2)} км'))
nom('Активність і витривалість', '✅', 'Надійність', 'Частка стартів із зарахованим результатом. При рівності вище — у кого більше стартів.',
    rank(lambda a: round(M[a]['finish_rate'], 1) * 1000 + M[a]['starts'], flt=lambda a: M[a]['starts'] >= MIN_FIN,
         show=lambda a, v: f"{M[a]['finish_rate']:.0f}%", note=lambda a: f"{M[a]['finishes']} з {M[a]['starts']} стартів"),
    f'Від {MIN_FIN} стартів.')

nom('Перегони (спліти)', '🎯', 'Король(ева) перегонів', 'Найбільше перегонів (відрізків між КП), пройдених найшвидше в групі.',
    rank(lambda a: M[a]['legs_won'], note=lambda a: f"з {M[a]['legs2']}"), 'Групи від 2 людей на фініші.')
nom('Перегони (спліти)', '💯', 'Частка виграних перегонів', 'Частка виграних перегонів серед усіх своїх.',
    rank(lambda a: M[a]['legs_share'], show=lambda a, v: f'{v:.0f}%', note=lambda a: f"{M[a]['legs_won']} з {M[a]['legs2']}"), f'Від {MIN_LEGS} перегонів (≈4 дистанції зі сплітами), групи від 2 людей.')
nom('Перегони (спліти)', '🥉', 'Завжди серед кращих', 'Частка перегонів у трійці найшвидших.',
    rank(lambda a: M[a]['legs_top3_share'], show=lambda a, v: f'{v:.0f}%', note=lambda a: f"{M[a]['legs_top3']} з {M[a]['legs3']}"), f'Від {MIN_LEGS} перегонів (≈4 дистанції зі сплітами), групи від 3 людей.')
nom('Перегони (спліти)', '🔥', 'Найкраща гонка', 'Найбільша частка виграних перегонів за одну дистанцію (від 5 перегонів, групи від 3 людей).',
    rank(lambda a: round(100 * best_race[a][0]) if a in best_race else None, show=lambda a, v: f'{v}%',
         note=lambda a: f"{best_race[a][1]} з {best_race[a][2]} · {dmy(best_race[a][4])} {best_race[a][5]} · {short_ev(EVN[best_race[a][3]])}"))
nom('Перегони (спліти)', '🔗', 'Найдовша серія', 'Найбільше перегонів, виграних поспіль.',
    rank(lambda a: streak[a][0] if a in streak else None, note=lambda a: f"{dmy(streak[a][2])} {streak[a][3]} · {short_ev(EVN[streak[a][1]])}"), 'Групи від 2 людей на фініші.')
nom('Перегони (спліти)', '🧠', 'Найточніший(а)', 'Найменше часу втрачено на помилках порівняно з найшвидшими на кожному перегоні.',
    rank(lambda a: round(M[a]['loss'], 1) if M[a]['loss'] is not None else None, rev=False, show=lambda a, v: f'{v:.0f}% часу'), 'Від 6 дистанцій зі сплітами, групи від 2 людей.')
nom('Перегони (спліти)', '🚦', 'Швидкий старт', 'Скільки разів відрізок від старту до першого КП пройдено найшвидше в групі.',
    rank(lambda a: fast_start[a] or None, note=lambda a: f"з {fs_races[a]} дистанцій"), 'Групи від 2 людей на фініші.')
nom('Перегони (спліти)', '🏎️', 'Сильний фініш', 'Найбільше місць, відіграних у другій половині дистанції.',
    rank(lambda a: comeback[a][0] if a in comeback else None, show=lambda a, v: f'+{v} {plural(v, "місце", "місця", "місць")}',
         note=lambda a: (lambda c: f"{c[2]}-й КП: {c[1]}-й → фініш: {c[3]}-й · {dmy(c[5])} {c[6]} · {short_ev(EVN[c[4]])}")(comeback[a])),
    'Дистанції від 6 перегонів, групи від 3 людей.')

# ---------- клуб ----------
F = fin(S)
club = dict(ath=len(M), events=len({s['event_id'] for s in S}), days=len({(s['event_id'], s['day']) for s in S}), starts=len(S),
            fin=len(F), gold=sum(s['place'] == 1 for s in F), silver=sum(s['place'] == 2 for s in F), bronze=sum(s['place'] == 3 for s in F),
            km=sum(m['km'] for m in M.values()), hours=sum(m['secs'] for m in M.values()) / 3600, legs=sum(m['legs'] for m in M.values()),
            legs_won=sum(m['legs_won'] for m in M.values()))
MON = ['січ', 'лют', 'бер', 'кві', 'тра', 'чер', 'лип', 'сер', 'вер', 'жов', 'лис', 'гру']
mon = Counter(s['day'][:7] for s in S)
monmed = Counter(s['day'][:7] for s in F if s['place'] and s['place'] <= 3)

# ---------- графіки (SVG) ----------
def vbars(vals, labels, unit, aria):
    W, H, pl, pb, pt = 720, 230, 8, 26, 20
    mx = max(vals) or 1; bw = (W - pl) / len(vals); g = []
    for i, (v, lab) in enumerate(zip(vals, labels)):
        h = (H - pb - pt) * v / mx; x = pl + i * bw + 5; w = bw - 10; y = H - pb - h; r = min(4, h / 2, w / 2)
        path = f'M{x:.1f},{H-pb} V{y+r:.1f} Q{x:.1f},{y:.1f} {x+r:.1f},{y:.1f} H{x+w-r:.1f} Q{x+w:.1f},{y:.1f} {x+w:.1f},{y+r:.1f} V{H-pb}Z' if v else ''
        g.append(f'<g class="hit" data-tip="{lab}: {v} {unit}"><rect x="{pl+i*bw:.1f}" y="0" width="{bw:.1f}" height="{H}" fill="transparent"/>'
                 f'<path d="{path}" class="s1"/><text x="{x+w/2:.1f}" y="{H-8}" text-anchor="middle" class="ax">{lab}</text>'
                 + (f'<text x="{x+w/2:.1f}" y="{y-5:.1f}" text-anchor="middle" class="vl">{v}</text>' if v else '') + '</g>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(aria)}"><line x1="{pl}" x2="{W}" y1="{H-pb}" y2="{H-pb}" class="base"/>{"".join(g)}</svg>'

def lbl(lab):
    t = agetxt(lab)
    return f'<span class="hn">{e(lab)}</span>' + (f'<span class="agel">{t}</span>' if t else '')

def hbars(items, aria, stacked=False, fmtv=str, mx=None, link=None, rank=None):
    """Горизонтальні смуги HTML-розміткою (текст не зменшується на телефоні).
    items: [(label, value)] або [(label, [g,s,b])]; rank — номер першого рядка (показати місця)."""
    tot = [sum(v) if stacked else v for _, v in items]; mx = mx or max(tot) or 1; rows = []
    for i, (lab, v) in enumerate(items):
        segs = list(zip(v, ['gold', 'silver', 'bronze'])) if stacked else [(v, 's1')]
        segs = ''.join(f'<i class="{c}" style="flex:{val}"></i>' for val, c in segs if val)
        tip = f'{lab}: ' + (f'🥇{v[0]} 🥈{v[1]} 🥉{v[2]}' if stacked else fmtv(v))
        lk = f' data-p="{link[lab]}" tabindex="0" role="button"' if link and lab in link else ''
        pl = rank + i if rank else 0
        top = f' top t{pl}' if 1 <= pl <= 3 else ''
        rk = f'<span class="rk">{pl}</span>' if rank else ''
        rows.append(f'<div class="hr hit{" pr" if lk else ""}{top}"{lk} data-tip="{e(tip)}" role="listitem">{rk}'
                    f'<span class="hl{" lk" if lk else ""}">{lbl(lab)}</span>'
                    f'<span class="ht"><span class="hf" style="--f:{tot[i] / mx:.4f}">{segs}</span>'
                    f'<span class="hv">{fmtv(tot[i]) if not stacked else tot[i]}{"<span class=ic> ⓘ</span>" if lk else ""}</span></span></div>')
    return f'<div class="hb{" rank" if rank else ""}" role="list" aria-label="{e(aria)}">{"".join(rows)}</div>'

def chart_all(items, aria, top=15, stacked=False, fmtv=str, link=None, rank=False):
    """Топ-N графіком + «Показати всіх» — продовження того ж графіка в тому ж масштабі."""
    if not items: return '<p class="sub">Немає даних</p>'
    mx = max(sum(v) if stacked else v for _, v in items) or 1
    out = hbars(items[:top], aria, stacked, fmtv, mx, link, 1 if rank else None)
    if len(items) > top:
        out += (f'<details class="more"><summary>Показати всіх ({len(items)})</summary>'
                + hbars(items[top:], aria + ' (решта)', stacked, fmtv, mx, link, top + 1 if rank else None) + '</details>')
    return out

def table(head, rows):
    return ('<details><summary>Показати таблицею</summary><div class="scroll"><table class="dt"><tr>' + ''.join(f'<th>{e(h)}</th>' for h in head) + '</tr>'
            + ''.join('<tr>' + ''.join(f'<td>{e(str(c))}</td>' for c in r) + '</tr>' for r in rows) + '</table></div></details>')

months = [f'{YEAR}-{m:02d}' for m in range(1, 13)]
MONF = ['Січень','Лютий','Березень','Квітень','Травень','Червень','Липень','Серпень','Вересень','Жовтень','Листопад','Грудень']
ev_first = {}
for s_ in S: ev_first[s_['event_id']] = min(ev_first.get(s_['event_id'], '9'), s_['day'][:10])
def month_card(i, m):
    evs = sorted([eid for eid, d in ev_first.items() if d[:7] == m], key=lambda x: ev_first[x])
    if not evs: return f'<div class="mc empty"><div class="mn">{MONF[i]}</div><div class="sub">змагань не було</div></div>'
    ss = [s_ for s_ in S if s_['event_id'] in evs]
    ppl = len({s_['athlete'] for s_ in ss}); g = sum(s_['place'] == 1 for s_ in ss if s_['sec']); sv = sum(s_['place'] == 2 for s_ in ss if s_['sec']); b = sum(s_['place'] == 3 for s_ in ss if s_['sec'])
    lst = ''.join(f'<li><span class="sub">{dmy(ev_first[x])}</span> {e(short_ev(EVN[x]))} · {len({s_["athlete"] for s_ in ss if s_["event_id"]==x})} {plural(len({s_["athlete"] for s_ in ss if s_["event_id"]==x}), "наш", "наших", "наших")}</li>' for x in evs)
    return (f'<div class="mc"><div class="mn">{MONF[i]}</div><div class="mstats"><div><b>{len(evs)}</b> {plural(len(evs),"змагання","змагання","змагань")}</div>'
            f'<div><b>{ppl}</b> {plural(ppl,"спортсмен","спортсмени","спортсменів")}</div></div>'
            f'<div class="mm"><span><span class="dot" style="background:var(--gold)"></span>{g}</span><span><span class="dot" style="background:var(--silver)"></span>{sv}</span><span><span class="dot" style="background:var(--bronze)"></span>{b}</span></div>'
            f'<details><summary>Які змагання</summary><ul class="evl">{lst}</ul></details></div>')
months_html = '<div class="months">' + ''.join(month_card(i, m) for i, m in enumerate(months)) + '</div>'
topmed = sorted([a for a in M if M[a]['medals']], key=lambda a: (-M[a]['medals'], -M[a]['gold'], -M[a]['silver'], a))
ch_med = chart_all([(a, [M[a]['gold'], M[a]['silver'], M[a]['bronze']]) for a in topmed], 'Найбільше медалей', stacked=True)
topkm = sorted([a for a in M if M[a]['km']], key=lambda a: -M[a]['km'])
topmed4 = sorted([a for a in M if M[a]['medals4']], key=lambda a: (-M[a]['medals4'], -M[a]['g4'], -M[a]['s4'], a))
ch_med4 = chart_all([(a, [M[a]['g4'], M[a]['s4'], M[a]['b4']]) for a in topmed4], 'Медалі в групах від 4 людей', stacked=True)
ch_km = chart_all([(a, round(M[a]['km'], 1)) for a in topkm], 'Найбільше кілометрів', fmtv=lambda v: f'{num(v, 1)} км')
toplegs = sorted([a for a in M if M[a]['legs_won']], key=lambda a: (-M[a]['legs_won'], a))
ch_legs = chart_all([(a, M[a]['legs_won']) for a in toplegs], 'Найбільше виграних перегонів', fmtv=lambda v: f'{v}')
topt3 = sorted([a for a in M if M[a]['legs_top3_share']], key=lambda a: -M[a]['legs_top3_share'])
ch_t3 = chart_all([(a, round(M[a]['legs_top3_share'])) for a in topt3], 'Частка перегонів у трійці', fmtv=lambda v: f'{v}%')
toppace = sorted([a for a in M if M[a]['pace5'] and M[a]['npace'] >= PACE_MIN_FIN], key=lambda a: M[a]['pace5'])
ch_pace = chart_all([(a, round(M[a]['pace5'], 2)) for a in toppace], 'Найшвидший загальний темп', fmtv=lambda v: f'{pace(v)} хв/км')
tb_med = tb_km = tb_legs = tb_t3 = ''
catc = Counter(M[a]['cat'] or 'Вік невідомий' for a in M)
catlabels = CATS + ['Вік невідомий']
ch_cat = hbars([(c, catc.get(c, 0)) for c in catlabels], 'Склад клубу за віком', fmtv=lambda v: f'{v}')

# ---------- клубні рекорди ----------
def rec_card(icon, title, value, who, detail):
    return (f'<div class="rec"><div class="ri">{icon}</div><div class="rt">{e(title)}</div><div class="rv">{e(value)}</div>'
            f'<div class="rw">{who}</div><div class="rd">{e(detail)}</div></div>')
REC = []
ev_ath = defaultdict(set); ev_med = Counter(); day_gold = Counter()
for st in S:
    ev_ath[st['event_id']].add(st['athlete'])
    if st['sec'] and st['place'] and st['place'] <= 3: ev_med[st['event_id']] += 1
    if st['sec'] and st['place'] == 1: day_gold[(st['event_id'], st['day'][:10])] += 1
eid = max(ev_ath, key=lambda k: len(ev_ath[k]))
REC.append(rec_card('👥', 'Найбільше наших на одних змаганнях', f'{len(ev_ath[eid])} спортсменів', e(short_ev(EVN[eid])), dmy(ev_first[eid])))
eid = max(ev_med, key=ev_med.get)
REC.append(rec_card('🏅', 'Найуспішніші змагання', f'{ev_med[eid]} медалей', e(short_ev(EVN[eid])), dmy(ev_first[eid])))
k = max(day_gold, key=day_gold.get)
REC.append(rec_card('🥇', 'Найбільше перемог за один день', f'{day_gold[k]} перемог', e(short_ev(EVN[k[0]])), dmy(k[1])))
bw_ = max(x['group_finishers'] for x in F if x['place'] == 1)
bws = sorted((x for x in F if x['place'] == 1 and x['group_finishers'] == bw_), key=lambda x: (x['day'], x['athlete']))   # рівність — показуємо всіх
REC.append(rec_card('👑', 'Перемога в найбільшій групі', f"{bw_} {plural(bw_, 'учасник', 'учасники', 'учасників')}", ' · '.join(e(x['athlete']) + agespan(x['athlete']) for x in bws),
                    ' · '.join(f"{dmy(x['day'])} {x['group']}" for x in bws) + (f" · {short_ev(bws[0]['event'])}" if len({x['event_id'] for x in bws}) == 1 else '')))
a = max(margin, key=lambda a: margin[a][0]); m = margin[a]
REC.append(rec_card('💨', 'Найбільший відрив переможця', hms(m[0]), e(a) + agespan(a), f"{dmy(m[2]['day'])} {m[2]['group']} · {short_ev(m[2]['event'])}"))
a = max(comeback, key=lambda a: comeback[a][0]); c = comeback[a]
REC.append(rec_card('🏎️', 'Найсильніший фініш', f'+{c[0]} {plural(c[0], "місце", "місця", "місць")}', e(a) + agespan(a), f"{c[1]}-й → {c[3]}-й · {dmy(c[5])} {c[6]} · {short_ev(EVN[c[4]])}"))
st = max((x for x in F if x['in_km'] and x['length_km']), key=lambda x: x['length_km'])
REC.append(rec_card('📏', 'Найдовша дистанція', f"{num(st['length_km'], 2)} км", e(st['athlete']) + agespan(st['athlete']), f"{dmy(st['day'])} {st['group']} · {short_ev(st['event'])}"))
st = min((x for x in F if x['in_km'] and x['length_km']), key=lambda x: x['sec'] / x['length_km'])
REC.append(rec_card('🚀', 'Найшвидший темп на дистанції', f"{pace(st['sec'] / 60 / st['length_km'])} хв/км", e(st['athlete']) + agespan(st['athlete']),
                    f"{num(st['length_km'], 2)} км за {clock(st['sec'])} · {dmy(st['day'])} {st['group']}"))
st = max(F, key=lambda x: x['kp'] or 0)
REC.append(rec_card('📍', 'Найбільше КП на одній дистанції', f"{st['kp']} КП", e(st['athlete']) + agespan(st['athlete']), f"{dmy(st['day'])} {st['group']} · {short_ev(st['event'])}"))
st = max(F, key=lambda x: x['sec'])
REC.append(rec_card('⏳', 'Найдовше на дистанції', hms(st['sec']), e(st['athlete']) + agespan(st['athlete']), f"{dmy(st['day'])} {st['group']} · {short_ev(st['event'])}"))
medal_st = [x for x in F if x['place'] and x['place'] <= 3 and ATH[x['athlete']]['birth_year']]
st = max(medal_st, key=lambda x: (ATH[x['athlete']]['birth_year'], x['day']))
REC.append(rec_card('🐣', 'Наймолодший(а) призер(ка)', f"{agetxt(st['athlete'])}", e(st['athlete']), f"{st['place']}-е місце · {dmy(st['day'])} {st['group']} · {short_ev(st['event'])}"))
st = min(medal_st, key=lambda x: (ATH[x['athlete']]['birth_year'], x['day']))
REC.append(rec_card('🦉', 'Найдосвідченіший(а) призер(ка)', f"{agetxt(st['athlete'])}", e(st['athlete']), f"{st['place']}-е місце · {dmy(st['day'])} {st['group']} · {short_ev(st['event'])}"))
records_html = '<div class="recs">' + ''.join(REC) + '</div>'

# ---------- спортсмен року до 20 (лише для адміністраторів) ----------
import math
NATRE2 = r'Чемпіонат України|Кубок України'
agey = lambda a: YEAR - M[a]['year']
ACT_CAP = 30
MVP_W = dict(beaten_w=.25, pace_adj=.25, close=.15, act=.15, comp=.10, medal=.05, legs=.05)   # порядок — за вагою (так і в картках, і в методиці)   # ваги погоджені з користувачем 22.12.2026
BEST_N = 10          # темп — по 10 кращих дистанціях (відносно еталону)
ACT_SHARE = .85      # повний бал активності — від 85% доступних днів змагань (рішення користувача 22.12.2026)
NAT_SHARE = .75      # повний бал «Рівня змагань» — від 75% днів ЧУ/КУ клубу
MVP_L = dict(beaten_w='Перевага над суперниками', pace_adj='Швидкість', comp='Рівень змагань',
             medal='Призові місця', close='Відставання від переможця', legs='Перегони', act='Активність')
NCG = re.compile(r'OPEN|ПК', re.I)          # відкриті групи — у рейтингу не рахуються взагалі
SCHOOL = re.compile(r'Шкільн|ШКІЛЬН|ПЛІЧ-О-ПЛІЧ', re.I)   # шкільні змагання (групи там — класи, напр. Ч56 = 5–6 клас)
def _solve(A, bb):
    n = len(A); A = [r[:] + [bb[i]] for i, r in enumerate(A)]
    for c in range(n):
        p_ = max(range(c, n), key=lambda r: abs(A[r][c])); A[c], A[p_] = A[p_], A[c]
        for r in range(n):
            if r != c:
                f_ = A[r][c] / A[c][c]; A[r] = [x - f_ * y for x, y in zip(A[r], A[c])]
    return [A[i][n] / A[i][i] for i in range(n)]
is_girl = lambda a: any(x['group'][:1] in 'ЖW' for x in by[a])
_st = lambda a: [x for x in by[a] if not NCG.search(x['group'])]             # старти без відкритих груп
_fa = lambda a: [x for x in _st(a) if x['sec']]                               # фініші без відкритих груп
_pk = lambda a: [x for x in _fa(a) if x['length_km'] and x['in_km']]           # фініші з відомою довжиною
def r_pace(a):
    p_ = _pk(a); return sum(x['sec'] for x in p_) / 60 / sum(x['length_km'] for x in p_)
_T5 = json.load(open(os.environ.get('CHU_REF', 'data/out/chu_top3_pace.json'), encoding='utf-8'))  # scripts/chu_top5_pace.py
CHU = {o['group']: o['pace'] for o in _T5['groups'] if o['reliable']}  # еталон: медіана темпу топ-3 у групі на ЧУ 2025–2026 без гірських етапів
def chu_group(x, a):
    """група з еталоном для старту: та сама, а якщо її на ЧУ немає — найближча за віком тієї ж статі"""
    g = x['group'].upper().replace('M', 'Ч').replace('М', 'Ч').replace('W', 'Ж').replace('E', 'Е').replace('A', 'А')
    if g in CHU: return g
    m = re.match(r'(ЧЖ|Ч|Ж)?(\d+)', g)
    sx = 'Ж' if is_girl(a) else 'Ч'
    if m and m.group(1) in ('Ч', 'Ж'): sx = m.group(1)
    grade = m and SCHOOL.search(x['event']) and m.group(2) in ('56', '78', '9', '1011')   # шкільні класи (Ч56 = 5–6 клас), не вік
    n = int(m.group(2)) if m and not grade else agey(a)   # KIDS, КОРОТКА, шкільні класи — за віком спортсмена
    if 21 <= n < 35 or (m and n == 21): n = 21
    opts = [(abs(int(re.match(r'.(\d+)', k).group(1)) - n), k) for k in CHU if k[0] == sx]
    return min(opts)[1]
_reft = lambda x, a: 60 * CHU[chu_group(x, a)] * x['length_km']      # час трійки ЧУ групи на цій дистанції, с
def best_pk(a):
    """BEST_N кращих дистанцій спортсмена — з найменшим відношенням до еталону"""
    return sorted(_pk(a), key=lambda x: x['sec'] / _reft(x, a))[:BEST_N]
def r_ref(a):
    """час спортсмена ÷ час першої трійки ЧУ його групи на тих самих км, по BEST_N кращих дистанціях; 1.00 = рівень трійки"""
    p_ = best_pk(a); return sum(x['sec'] for x in p_) / sum(_reft(x, a) for x in p_)
def r_pace_best(a):
    p_ = best_pk(a); return sum(x['sec'] for x in p_) / 60 / sum(x['length_km'] for x in p_)
def _bw(a):
    ss = [x for x in _fa(a) if beaten(x) is not None]; w = [math.log2(x['group_finishers']) * LVL_K[_lvl(x)] for x in ss]
    return 100 * sum(beaten(x) * k for x, k in zip(ss, w)) / sum(w) if w else None
def _medals(a):
    return [x for x in _fa(a) if x['place'] and x['place'] <= 3 and x['group_finishers'] > x['place']]
def _med(a):
    return sum((4 - x['place']) * math.log2(x['group_finishers']) * (2 if is_nat(x) else 1) for x in _medals(a))
LVL_K = {3: 1.5, 2: 1.0, 1: 0.5}   # множник сили суперників у «Випереджає»: ЧУ/КУ, інші, шкільні
def _days(a): return len({(x['event'], x['day']) for x in _st(a)})
def _lvl(x): return 3 if is_nat(x) else 1 if SCHOOL.search(x['event']) else 2
def _comp(a):
    ss = _st(a); return sum(_lvl(x) for x in ss) / len(ss) if ss else None
def _close(a):
    v = [x['pct_of_winner'] - 100 for x in _fa(a) if x['pct_of_winner'] and x['group_finishers'] >= 2]
    return sum(v) / len(v) if v else None
def _natd(a): return len({(x['event'], x['day']) for x in _st(a) if is_nat(x)})   # днів на ЧУ/КУ (у заліку)
def _winshare(a):
    """середня частка часу переможця від часу спортсмена: 100 — переміг, 50 — удвічі повільніше"""
    v = [10000 / x['pct_of_winner'] for x in _fa(a) if x['pct_of_winner'] and x['group_finishers'] >= 2]
    return sum(v) / len(v) if v else None
def _legs(a):
    v = [max(0, (finishers_in[(l['split_file'], l['group'])] - l['leg_place']) / (finishers_in[(l['split_file'], l['group'])] - 1))
         for l in LEGS if l['athlete'] == a and l['leg_place'] and not NCG.search(l['group']) and finishers_in.get((l['split_file'], l['group']), 0) >= 2]
    return (100 * sum(v) / len(v), len(v)) if len(v) >= MIN_LEGS else (None, len(v))
ALT_W = [dict(beaten_w=.2, pace_adj=.2, comp=.15, medal=.15, close=.1, legs=.1, act=.1),
         dict(beaten_w=.25, pace_adj=.15, comp=.15, medal=.3, close=.05, legs=.05, act=.05),
         dict(beaten_w=.25, pace_adj=.15, comp=.25, medal=.15, close=.1, legs=.05, act=.05),
         dict(beaten_w=.3, pace_adj=.2, comp=.15, medal=.2, close=.1, act=.05),
         dict(beaten_w=.3, pace_adj=.3, comp=.15, medal=.1, close=.1, legs=.05)]
MED_FULL = 100       # медальних очок для повного балу (рішення користувача 22.12.2026)
def scores(a):
    """Універсальна оцінка (рішення користувача 22.12.2026): кожен пункт — за власною шкалою 0–100,
    без порівняння з іншими кандидатами; тому бал однаковий у будь-якому рейтингу (загальний, до 20, за віком)."""
    lv = _legs(a)[0]; ws = _winshare(a)
    return dict(beaten_w=_bw(a),                                         # відсоток суперників, яких випереджав
                pace_adj=min(100, 100 / r_ref(a)),                       # відсоток від рівня трійки ЧУ
                comp=min(100, 100 * _natd(a) / NAT_FULL),                # дні на ЧУ/КУ, повний бал від 75% днів ЧУ/КУ клубу
                medal=min(100, 100 * _med(a) / MED_FULL),                # медальні очки, повний бал від MED_FULL
                close=ws,                                                # частка часу переможця
                legs=lv,                                                 # відсоток суперників на відрізках
                act=100 * min(_days(a), _actfull(a)) / _actfull(a))      # дні змагань, повний бал від ACT_SHARE доступних днів
def rating(cands):
    raw = {a: scores(a) for a in cands}
    pc = {k: {a: raw[a][k] for a in cands} for k in MVP_W}
    def sc(w):          # відсутній показник не рахується, його вага перерозподіляється
        return {a: sum(w[k] * pc[k][a] for k in w if pc[k][a] is not None) / sum(w[k] for k in w if pc[k][a] is not None) for a in cands}
    main = sc(MVP_W); order = sorted(cands, key=lambda a: -main[a])
    alts = [sorted(cands, key=lambda a, s_=sc(w): -s_[a])[:2] for w in ALT_W]
    return raw, main, order, sum(x[0] == order[0] for x in alts), sum(x[:2] == order[:2] for x in alts), pc

def rating_html(key, title, who_txt, cands):
    if not cands: return ''
    raw, sc, order, st1, st2, pc = rating(cands)
    w1 = order[0]; girls = [a for a in order if is_girl(a)]
    def pod(i):
        a = order[i - 1]; sn, _, fn = a.partition(' ')
        return (f'<div class="pod p{i} pr" data-p="p-{key}-{i}" tabindex="0" role="button" aria-label="{i} місце: {e(a)}, бал {num(sc[a], 1)}">'
                f'<span class="pmd">{"🥇🥈🥉"[i - 1]}</span><span class="pnm">{e(sn)}<br>{e(fn)}</span>'
                f'<span class="pag">{agetxt(a)}</span><span class="psc"><b>{num(sc[a], 1)}</b> бала</span>'
                f'<span class="pst">{i}</span></div>')
    hero = '<div class="pods">' + ''.join(pod(i) for i in (2, 1, 3) if i <= len(order)) + '</div>'
    if girls and girls[0] != w1:
        g = girls[0]; hero += f'<p class="lead">Найкраща серед дівчат і жінок: <b>{e(g)}</b>{agespan(g)} — {num(sc[g], 1)} бала (місце {order.index(g) + 1}).</p>'
    else:
        boys = [a for a in order if not is_girl(a)]
        if boys: hero += f'<p class="lead">Найкращий серед хлопців і чоловіків: <b>{e(boys[0])}</b>{agespan(boys[0])} — {num(sc[boys[0]], 1)} бала (місце {order.index(boys[0]) + 1}).</p>'
    ch = chart_all([(a, round(sc[a], 1)) for a in order], title, top=10, fmtv=lambda v: num(v, 1),
                   link={a: f'p-{key}-{i}' for i, a in enumerate(order, 1)}, rank=True)
    def md(a):
        m_ = _medals(a); return '/'.join(str(sum(x['place'] == p_ for x in m_)) for p_ in (1, 2, 3))
    def lg(a):
        v, n = _legs(a); return '—' if v is None else f'{v:.0f}%'
    def pop_html(i, a):
        tot = sum(MVP_W[k] for k in MVP_W if pc[k][a] is not None)
        lv, ln = _legs(a)
        txt = dict(beaten_w=f'у середньому випереджає {raw[a]["beaten_w"]:.0f}% суперників',
                   pace_adj=f'{len(best_pk(a))} найкращих дистанцій: {pace(r_pace_best(a))} хв/км · {100 / r_ref(a):.0f}% від рівня призерів ЧУ',
                   comp=f'{_natd(a)} з {NAT_DAYS} днів ЧУ/КУ · повний бал від {NAT_FULL}',
                   medal=f'1-ше/2-ге/3-тє місця: {md(a)} · {_med(a):.0f} очок · повний бал від {MED_FULL}',
                   close='немає даних' if raw[a]['close'] is None else f'переможець у середньому витрачав {raw[a]["close"]:.0f}% вашого часу (+{_close(a):.0f}%)',
                   legs=f'мало перегонів зі сплітами ({ln} з {MIN_LEGS} потрібних)' if lv is None else f'на перегонах випереджає {lv:.0f}% суперників · {ln} перегонів',
                   act=f'{_days(a)} з {_elig(a)} доступних днів змагань ({100 * _days(a) / _elig(a):.0f}%) · повний бал від {_actfull(a)}')
        bars = ''
        for k in MVP_W:
            v = pc[k][a]
            if v is None:
                cls, w_, score = 'na', 0, '—'
            else:
                cls = 'g' if v >= 67 else 'y' if v >= 34 else 'r'
                mx = 100 * MVP_W[k] / tot                       # максимум за пункт (з урахуванням перерозподілу ваги)
                w_, score = max(v, 3), f'{num(MVP_W[k] * v / tot, 1)}<small> / {num(mx, 0 if abs(mx - round(mx)) < .05 else 1)}</small>'
            bars += (f'<div class="pb {cls}"><div class="pbh"><b>{e(MVP_L[k])}</b>'
                     f'<span class="pbv">{score}</span></div>'
                     f'<div class="pbt" role="img" aria-label="{e(MVP_L[k])}: {"немає даних" if v is None else f"{v:.0f} зі 100"}"><i style="width:{100 - w_:.0f}%"></i>{"" if v is None else f'<b style="left:{w_:.0f}%"></b>'}</div>'
                     f'<div class="pbf"><span>{e(txt[k])}</span></div></div>')
        cat = 'Загальний рейтинг' if key == 'mvp-all' else 'Рейтинг до 20 років'
        place = f'{i} місце'
        return (f'<template id="p-{key}-{i}"><div class="poph"><div class="phl">'
                f'<div class="pmeta"><span class="pplc{f" m{i}" if i <= 3 else ""}">{place} <small>з {len(order)}</small></span><span class="pcat">{cat}</span></div>'
                f'<div class="popn">{e(a)}</div>' + (f'<div class="pagec">{agetxt(a)}</div>' if agetxt(a) else '') + '</div>'
                f'<div class="pring" style="--v:{sc[a]:.1f}" role="img" aria-label="Загальний бал {num(sc[a], 1)} з 100"><div><b>{num(sc[a], 1)}</b><small>бал з 100</small></div></div></div>'
                f'<div class="pdiv">Бали за пунктами</div>{bars}</template>')
    W_ = lambda k: f'{MVP_W[k] * 100:.0f}%'
    how = (
        f'<p class="sub"><b>Хто в рейтингу:</b> {who_txt.lower()}, які мають щонайменше {MIN_FIN} фінішів за рік ({len(cands)} спортсменів). '
        'Відкриті групи (OPEN, ПК) не враховуються.</p>'
        '<ol class="howto">'
        f'<li><b>Перевага над суперниками — {W_("beaten_w")}.</b> Яку частку суперників у групі спортсмен(ка) в середньому випереджає. '
        'Перемога над суперниками на ЧУ/КУ важить більше, на шкільних змаганнях — менше.</li>'
        f'<li><b>Швидкість — {W_("pace_adj")}.</b> Темп на {BEST_N} найкращих дистанціях порівняно з першою трійкою Чемпіонатів України 2025–2026 у тій самій групі (без гірських етапів; у ветеранів старша група завжди повільніша за молодшу). '
        '100% — бігає на рівні призерів ЧУ.</li>'
        f'<li><b>Відставання від переможця — {W_("close")}.</b> Яку частку вашого часу в середньому витрачав переможець групи: 100% — перемога, 50% — удвічі повільніше.</li>'
        f'<li><b>Активність — {W_("act")}.</b> У скількох днях змагань клубу спортсмен(ка) стартував(ла). Рахуємо лише дні, у які спортсмен(ка) міг(ла) стартувати: '
        f'{len(KIDS_DAYS)} {plural(len(KIDS_DAYS), "день", "дні", "днів")} шкільних змагань лише для класів доступні тільки школярам до {SCHOOL_AGE} років. '
        f'Повний бал — від {ACT_SHARE * 100:.0f}% доступних днів: школярам від {math.ceil(ACT_SHARE * CLUB_DAYS)} з {CLUB_DAYS}, решті від {math.ceil(ACT_SHARE * (CLUB_DAYS - len(KIDS_DAYS)))} з {CLUB_DAYS - len(KIDS_DAYS)}.</li>'
        f'<li><b>Рівень змагань — {W_("comp")}.</b> У скількох днях Чемпіонатів і Кубків України спортсмен(ка) стартував(ла). Повний бал — від {NAT_FULL} з {NAT_DAYS} днів ({NAT_SHARE * 100:.0f}%).</li>'
        f'<li><b>Призові місця — {W_("medal")}.</b> 1-ше місце — 3 очки, 2-ге — 2, 3-тє — 1; у великій групі більше, на ЧУ/КУ — удвічі. Повний бал — від {MED_FULL} очок.</li>'
        f'<li><b>Перегони — {W_("legs")}.</b> Яку частку суперників спортсмен(ка) в середньому випереджає на окремих відрізках між контрольними пунктами.</li></ol>'
        '<p class="sub"><b>Як рахується бал.</b> Кожен пункт має власну шкалу від 0 до 100 і не залежить від інших спортсменів — тому бал однаковий у будь-якому рейтингу. '
        'За пункт можна набрати стільки балів, скільки його вага (за перевагу над суперниками — до 25). Бали додаються — виходить загальний бал зі 100. '
        'Якщо для пункту немає даних, його вага переходить до інших.</p>'
        f'<p class="sub"><b>Чи стійкий результат.</b> Ми перерахували рейтинг з {len(ALT_W)} іншими наборами ваг: перше місце не змінилося в {st1} з {len(ALT_W)} випадків.</p>')
    pops = ''.join(pop_html(i, a) for i, a in enumerate(order, 1))
    howb = f'<button type="button" class="howb pr" data-p="p-{key}-how">ⓘ Як формується рейтинг</button>'
    body = (hero + '<div class="panel"><div class="ph"><h4>Комбінований бал</h4>' + howb + '</div>'
            + '<p class="sub">Натисніть на ім\'я — побачите бали за кожним пунктом</p>' + ch + '</div>'
            + f'<template id="p-{key}-how"><h3 class="poph3">Як формується рейтинг</h3>{how}</template>' + pops)
    return f'<details class="catsec" open id="{key}"><summary><div class="cathead"><h3>{e(title)}</h3><div class="catstats"><span><b>{len(cands)}</b> кандидатів</span></div></div><span class="chev" aria-hidden="true"></span></summary>{body}</details>'

CLUB_DAYS = len({(x['event'], x['day']) for a in by for x in _st(a)}); ACT_DAYS = math.ceil(ACT_SHARE * CLUB_DAYS)
# дні лише для школярів: усі групи клубу — шкільні класи (Ч56, Ж78, Ч9 …); дорослим вони недоступні
CLASS_G = re.compile(r'^[ЧЖ](56|78|9|1011)$')
_dg = defaultdict(set)
for _a in by:
    for _x in _st(_a): _dg[(_x['event'], _x['day'])].add(_x['group'])
KIDS_DAYS = {k for k, v in _dg.items() if all(CLASS_G.match(gr) for gr in v)}
SCHOOL_AGE = 17     # до якого віку включно спортсмен(ка) може брати участь у шкільних змаганнях
def _elig(a): return CLUB_DAYS if agey(a) <= SCHOOL_AGE else CLUB_DAYS - len(KIDS_DAYS)   # доступні дні
def _actfull(a): return math.ceil(ACT_SHARE * _elig(a))
NAT_DAYS = len({(x['event'], x['day']) for a in by for x in _st(a) if is_nat(x)}); NAT_FULL = math.ceil(NAT_SHARE * NAT_DAYS)
pool_all = [a for a in M if M[a]['year'] and len(_pk(a)) >= 3]
pool_u20 = [a for a in pool_all if agey(a) <= 20]
cand_all = [a for a in pool_all if len(_fa(a)) >= MIN_FIN]
cand_u20 = [a for a in pool_u20 if len(_fa(a)) >= MIN_FIN]
no_year = sum(1 for a in M if not M[a]['year'] and len(_fa(a)) >= MIN_FIN)
def mvp_html():
    note = f'<p class="sub">Без року народження в протоколах — {no_year} спортсменів з ≥{MIN_FIN} фінішами: без віку їх не можна віднести до вікового рейтингу, тому вони в рейтинг не потрапили.</p>' if no_year else ''
    return (rating_html('mvp-all', 'Найкращий(а) спортсмен(ка)', 'Усі спортсмени клубу', cand_all)
            + rating_html('mvp-u20', 'Найкращий(а) спортсмен(ка) до 20 років', 'Спортсмени клубу віком до 20 років', cand_u20) + note)

# ---------- HTML ----------
LOGO = 'data/out/logo_hero.webp'
logo_src = 'data:image/webp;base64,' + base64.b64encode(open(LOGO, 'rb').read()).decode() if os.path.exists(LOGO) else ''

CSS = '''
.viz-root{color-scheme:light;--bg:#f5f4f0;--surface-1:#fff;--border:#e4e2dc;--text-primary:#1b1b1b;--text-secondary:#676767;
 --series-1:#257de0;--gold:#d29a12;--silver:#4f86d0;--bronze:#a8612d;--accent:#0c5a58;--hero1:#052826;--hero2:#0b4442;--bg-grad:linear-gradient(180deg,#e9eeed 0%,#e2e7e6 55%,#d6dddc 100%)}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--bg:#121212;--surface-1:#1b1b1b;--border:#2d2d2d;
 --text-primary:#efefef;--text-secondary:#9c9c9c;--series-1:#338ced;--gold:#c08a14;--silver:#6a95d0;--bronze:#c0763e;--accent:#6cc8c2;--hero1:#031a19;--hero2:#08312f;--bg-grad:linear-gradient(180deg,#0c1817 0%,#0e1313 45%,#090b0b 100%)}}
*{box-sizing:border-box} body{margin:0}
.viz-root{background:var(--bg) var(--bg-grad) fixed;color:var(--text-primary);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh}
main{max-width:1100px;margin:0 auto;padding:0 16px 48px}
.hero{background:linear-gradient(135deg,var(--hero1),var(--hero2));color:#fff;padding:40px 16px 56px}
.hero .in{max-width:1100px;margin:0 auto;text-align:center} .hero .logo{display:block;width:min(440px,100%);height:auto;margin:0 auto 18px} .hero h1{font-size:34px;line-height:1.15;margin:0 0 6px} .hero p{margin:0;opacity:.85}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(132px,100%),1fr));gap:12px;margin-top:-36px}
.tile{background:var(--surface-1);border:1px solid var(--border);border-radius:14px;padding:16px 18px}
.tile .n{font-size:30px;font-weight:750;font-variant-numeric:tabular-nums;line-height:1.1} .tile .l{color:var(--text-secondary);font-size:14px;margin-top:2px}
h2{font-size:24px;margin:48px 0 6px} .lead{color:var(--text-secondary);margin:0 0 16px;max-width:760px}
h3.grp{font-size:19px;margin:32px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--border)}
.panel{background:var(--surface-1);border:1px solid var(--border);border-radius:14px;padding:18px 20px;margin-bottom:12px}
.panel h4{margin:0 0 2px;font-size:16px} .panel .sub{color:var(--text-secondary);font-size:14px;margin:0 0 10px}
.two{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(440px,100%),1fr));gap:12px}
.two>*{min-width:0}
@media (max-width:520px){.two{grid-template-columns:1fr}}
svg{width:100%;height:auto;display:block} .s1{fill:var(--series-1)} .gold{fill:var(--gold)} .silver{fill:var(--silver)} .bronze{fill:var(--bronze)}
.hb{display:flex;flex-direction:column;gap:2px}
.hr{display:grid;grid-template-columns:minmax(0,190px) 1fr;align-items:center;gap:10px;padding:4px 6px;margin:0 -6px;border-radius:8px;font-size:14px}
.hl{display:flex;justify-content:flex-end;gap:5px;min-width:0;white-space:nowrap} .hn{overflow:hidden;text-overflow:ellipsis} .agel{flex:none;color:var(--text-secondary);font-size:.86em;align-self:center}
.ht{display:flex;align-items:center;gap:6px;min-width:0} .hf{display:flex;gap:2px;flex:none;height:16px;width:max(3px,calc((100% - 4.6em) * var(--f)))}
.hf i{display:block;min-width:2px} .hf i:last-child{border-radius:0 4px 4px 0} .hf i.s1{background:var(--series-1)} .hf i.gold{background:var(--gold)} .hf i.silver{background:var(--silver)} .hf i.bronze{background:var(--bronze)}
.hv{white-space:nowrap;font-variant-numeric:tabular-nums;font-size:13.5px}
.hr:hover{background:color-mix(in srgb,var(--text-secondary) 9%,transparent)}
@media (max-width:520px){.hr{grid-template-columns:1fr;gap:3px;padding:5px 6px} .hl{justify-content:flex-start} .hr{font-size:15px}} .age{color:var(--text-secondary);font-size:.85em;font-weight:400;white-space:nowrap}
.legend{display:flex;gap:16px;font-size:13px;color:var(--text-secondary);margin:0 0 8px} .legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.medals{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
.medal{display:flex;align-items:center;gap:10px;background:var(--surface-1);border:1px solid var(--border);border-radius:14px;padding:12px 18px;font-size:15px}
.medal b{font-size:26px} .dot{width:14px;height:14px;border-radius:50%}
.noms{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(330px,100%),1fr));gap:12px}
.nom{background:var(--surface-1);border:1px solid var(--border);border-radius:14px;padding:16px 18px;display:flex;flex-direction:column}
.nom .t{font-weight:700;font-size:17px} .nom .ic{font-size:22px;margin-right:6px} .nom .w{color:var(--text-secondary);font-size:14px;margin:4px 0 2px}
.nom .c{color:var(--text-secondary);font-size:12.5px;font-style:italic;margin-bottom:6px}
.podium{list-style:none;margin:8px 0 0;padding:0} .podium li{display:flex;align-items:baseline;gap:8px;padding:5px 0;border-top:1px solid var(--border)}
.podium li:first-child{border-top:none} .pl{min-width:26px;font-weight:700;color:var(--text-secondary);text-align:center}
.podium .p1 .pl,.podium .p2 .pl,.podium .p3 .pl{font-size:18px} .podium .p1 .nm{font-weight:700}
.nm{flex:1} .val{font-weight:650;font-variant-numeric:tabular-nums;white-space:nowrap} .note{display:block;color:var(--text-secondary);font-size:12.5px;font-weight:400}
details.all{margin-top:6px} details.all summary{cursor:pointer;color:var(--accent);font-size:14px;padding:4px 0}
details summary{cursor:pointer;color:var(--accent);font-size:14px;margin-top:8px}
.scroll{overflow-x:auto} table.dt{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
table.dt td,table.dt th{padding:6px 8px;border-bottom:1px solid var(--border);text-align:left;white-space:nowrap} table.dt th{color:var(--text-secondary);font-weight:600;font-size:13px}
#ath th{cursor:pointer} #ath th:hover{color:var(--text-primary)} .search{width:100%;max-width:340px;padding:9px 12px;border-radius:10px;border:1px solid var(--border);background:var(--surface-1);color:var(--text-primary);font:inherit;margin-bottom:10px}
.cat{margin-bottom:12px} .catgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:12px}
.cat ol{margin:6px 0 0;padding-left:22px} .cat li{margin:3px 0}
.howto li{margin:6px 0;color:var(--text-secondary)} .howto b{color:var(--text-primary)}
.months{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(250px,100%),1fr));gap:12px;margin-bottom:12px}
.mc{background:var(--surface-1);border:1px solid var(--border);border-radius:14px;padding:14px 16px} .mc.empty{opacity:.55}
.mn{font-weight:700;font-size:17px;margin-bottom:6px} .mstats{display:flex;gap:16px;font-size:14px;color:var(--text-secondary)} .mstats b{font-size:22px;color:var(--text-primary)}
.mm{display:flex;gap:14px;margin-top:8px;font-weight:650;font-variant-numeric:tabular-nums} .mm .dot{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.evl{margin:6px 0 0;padding-left:18px;font-size:13.5px} .evl li{margin:3px 0}
details.more summary{margin:6px 0 4px}
.catsec{margin-top:28px} .cathead{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 18px;padding-bottom:8px;margin-bottom:12px;border-bottom:2px solid var(--border)}
.cathead h3{margin:0;font-size:20px} .catstats{display:flex;flex-wrap:wrap;gap:4px 16px;color:var(--text-secondary);font-size:14px} .catstats b{color:var(--text-primary);font-size:16px}
.athp{padding:14px 0 0} .athp .tools{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;padding:0 16px 12px}
.athp .search{margin:0} .fbs{display:flex;flex-wrap:wrap;gap:6px}
.fb{font:inherit;font-size:13.5px;padding:6px 12px;border-radius:999px;border:1px solid var(--border);background:transparent;color:var(--text-primary);cursor:pointer}
.fb:hover{border-color:var(--accent)} .fb.on{background:var(--accent);border-color:var(--accent);color:var(--surface-1)}
.scroll.tall{max-height:75vh;overflow:auto;border-top:1px solid var(--border)}
#ath{font-size:13.5px} #ath td,#ath th{padding:8px 10px} #ath td:not(.nmcell),#ath .cols th:not(:first-child){text-align:right}
#ath thead th{position:sticky;background:var(--surface-1);z-index:2} #ath .grh th{top:0;height:30px;font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;text-align:center;border-bottom:none;cursor:default}
#ath .grh th:not(:first-child){border-left:1px solid var(--border)} #ath .cols th{top:30px;border-bottom:2px solid var(--border)}
#ath th:first-child,#ath td.nmcell{position:sticky;left:0;background:var(--surface-1);z-index:1} #ath thead th:first-child{z-index:3}
#ath tbody tr:nth-child(even) td{background:color-mix(in srgb,var(--bg) 55%,var(--surface-1))} #ath tbody tr:hover td{background:color-mix(in srgb,var(--series-1) 10%,var(--surface-1))}
#ath th[data-a="1"]::after{content:" ▲";font-size:10px} #ath th[data-a="0"]::after{content:" ▼";font-size:10px}
.nmcell b{display:block;font-weight:650} .chip{display:inline-block;font-size:12.5px;color:var(--text-secondary);margin-top:1px} .chip.mute{opacity:.7}
.mut{color:var(--text-secondary)} .md{display:inline-flex;align-items:center;gap:3px;margin-left:8px;font-weight:650} .md i{width:9px;height:9px;border-radius:50%;display:inline-block}
.cb{display:flex;align-items:center;justify-content:flex-end;gap:7px} .mbar{width:54px;height:6px;border-radius:3px;background:var(--border);overflow:hidden} .mbar i{display:block;height:100%;background:var(--series-1);border-radius:3px}
.cb span{min-width:34px} .up{color:#2f8a4a;font-weight:650} .dn{color:var(--text-secondary)}
@media (prefers-color-scheme:dark){.up{color:#5fbf7a}}
.recs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(250px,100%),1fr));gap:12px}
.rec{background:var(--surface-1);border:1px solid var(--border);border-radius:14px;padding:16px 18px}
.ri{font-size:24px} .rt{color:var(--text-secondary);font-size:14px;margin-top:4px} .rv{font-size:26px;font-weight:750;line-height:1.2;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.rw{font-weight:650} .rd{color:var(--text-secondary);font-size:13px;margin-top:2px}
.toc{position:sticky;top:0;z-index:30;margin:22px -16px 8px;padding:8px 16px;background:var(--bg);border-bottom:1px solid var(--border)}
.tin{display:flex;gap:6px;align-items:center;overflow-x:auto;scrollbar-width:none} .tin::-webkit-scrollbar{display:none}
.toc a{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;padding:7px 12px;border-radius:999px;border:1px solid var(--border);background:var(--surface-1);
 color:var(--text-primary);text-decoration:none;font-size:14px;font-weight:550} .toc a:hover{border-color:var(--accent)}
.toc a.on{background:var(--accent);border-color:var(--accent);color:#fff} .tsp{flex:1;min-width:8px}
.tb{font:inherit;font-size:13px;white-space:nowrap;padding:6px 10px;border-radius:8px;border:1px solid var(--border);background:transparent;color:var(--text-secondary);cursor:pointer}
.tb:hover{color:var(--text-primary);border-color:var(--accent)}
details.sec{margin-top:18px;scroll-margin-top:64px}
.sech{list-style:none;display:flex;align-items:center;gap:14px;cursor:pointer;padding:16px 20px;border-radius:14px;color:#fff;
 background:linear-gradient(110deg,var(--hero1),var(--hero2));user-select:none}
.sech::-webkit-details-marker{display:none} .sech:hover{filter:brightness(1.12)}
.si{font-size:26px;line-height:1;width:44px;height:44px;display:grid;place-items:center;border-radius:12px;background:rgba(255,255,255,.12);flex:none}
.st{flex:1;min-width:0} .st b{display:block;font-size:21px;line-height:1.2} .st small{display:block;font-size:14px;opacity:.8;margin-top:2px}
.chev{flex:none;width:12px;height:12px;border-right:2.5px solid currentColor;border-bottom:2.5px solid currentColor;transform:rotate(45deg);margin:0 6px 6px 0;transition:transform .2s}
details[open]>summary .chev{transform:rotate(-135deg);margin:6px 6px 0 0}
.sb{padding:16px 0 6px}
h3.grp{border-bottom:none;border-left:4px solid var(--accent);padding:4px 0 4px 12px;margin:22px 0 12px}
details.catsec{margin-top:16px;background:color-mix(in srgb,var(--accent) 6%,transparent);border:1px solid var(--border);border-radius:14px;padding:0 14px 14px}
details.catsec>summary{list-style:none;display:flex;align-items:center;gap:12px;cursor:pointer;padding:14px 4px 10px}
details.catsec>summary::-webkit-details-marker{display:none} details.catsec .cathead{flex:1;border-bottom:none;margin:0;padding:0}
details.catsec>summary .chev{color:var(--accent)} details.catsec:not([open]){padding-bottom:0}
@media (prefers-reduced-motion:reduce){.chev{transition:none}}
@media (max-width:600px){.tb{display:none} .st b{font-size:18px} .st small{font-size:13px} .sech{padding:14px 14px;gap:10px} .si{width:38px;height:38px;font-size:22px}}
.pr{cursor:pointer} .lk .hn{color:var(--accent);text-decoration:underline dotted;text-underline-offset:3px} .ic{color:var(--accent);font-weight:700} .pr:hover .hn,.pr:focus-visible .hn{text-decoration:underline solid} .pr:focus-visible{outline:2px solid var(--accent);outline-offset:1px} .lnk{color:var(--accent);text-decoration:underline dotted;text-underline-offset:3px}
dialog.pop{border:1px solid var(--border);border-radius:16px;background:var(--surface-1);color:var(--text-primary);padding:20px 22px;width:min(560px,94vw);max-height:90vh;max-height:90dvh;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;box-shadow:0 18px 50px rgba(0,0,0,.35)}
html.lock,html.lock body{overflow:hidden} body.lock{position:fixed;left:0;right:0;width:100%}
dialog.pop::backdrop{background:rgba(0,0,0,.45)} .popx{position:absolute;top:10px;right:12px;border:0;background:none;color:var(--text-secondary);font-size:26px;line-height:1;cursor:pointer;padding:4px 8px;border-radius:8px} .popx:hover{color:var(--text-primary)}
.poph{display:flex;justify-content:space-between;align-items:center;gap:16px;margin:4px 30px 0 0}
.phl{min-width:0} .pmeta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin-bottom:8px}
.pplc{display:inline-flex;align-items:center;gap:4px;font-size:13.5px;font-weight:700;padding:4px 10px;border-radius:999px;background:color-mix(in srgb,var(--text-secondary) 14%,transparent)} .pplc small{font-weight:400;opacity:.8;font-size:12.5px}
.pplc.m1{background:linear-gradient(180deg,#f2c84b,#c99a12);color:#fff} .pplc.m2{background:linear-gradient(180deg,#c9ced6,#8f97a3);color:#fff} .pplc.m3{background:linear-gradient(180deg,#dba06d,#a8693a);color:#fff}
.pcat{font-size:13px;color:var(--text-secondary)}
.popn{font-size:28px;font-weight:800;line-height:1.15;letter-spacing:-.01em} .pagec{color:var(--text-secondary);font-size:15px;margin-top:3px}
.pring{--v:0;flex:none;width:104px;height:104px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(var(--accent) calc(var(--v) * 1%),color-mix(in srgb,var(--text-secondary) 18%,transparent) 0)}
.pring>div{width:84px;height:84px;border-radius:50%;background:var(--surface-1);display:flex;flex-direction:column;align-items:center;justify-content:center}
.pring b{font-size:28px;line-height:1;color:var(--accent);font-variant-numeric:tabular-nums} .pring small{font-size:11.5px;color:var(--text-secondary);margin-top:3px}
.pdiv{margin:16px 0 2px;padding-top:12px;border-top:1px solid var(--border);font-size:12.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--text-secondary);font-weight:600}
.pb{--c:#2e9e5b;margin:14px 0} .pb.y{--c:#d9a300} .pb.r{--c:#d6453d} .pb.na{--c:var(--text-secondary)}
.pbh{display:flex;align-items:baseline;gap:8px;font-size:14px} .pbh .mut{font-size:12px} .pbv{margin-left:auto;font-weight:700;color:var(--c);font-variant-numeric:tabular-nums} .pbv small{color:var(--text-secondary);font-weight:400}
@media (max-width:520px){.age{font-size:.9em} table.dt th{font-size:13px}}
.pbt{position:relative;height:12px;border-radius:7px;background:linear-gradient(90deg,#d6453d 0%,#e07b2c 22%,#d9a300 45%,#9bb83a 68%,#2e9e5b 100%);margin:5px 0 4px} .pbt i{position:absolute;top:0;right:0;bottom:0;border-radius:0 7px 7px 0;background:color-mix(in srgb,var(--surface-1) 78%,transparent)} .pbt b{position:absolute;top:-3px;bottom:-3px;width:4px;margin-left:-2px;border-radius:2px;background:var(--text-primary);box-shadow:0 0 0 2px var(--surface-1)}
.pb.na .pbt i{display:none} .pb.na .pbt{background:repeating-linear-gradient(45deg,transparent 0 6px,color-mix(in srgb,var(--text-secondary) 22%,transparent) 6px 12px)}
.pbf{display:flex;justify-content:space-between;gap:10px;font-size:12.5px;color:var(--text-secondary)} .pbl{white-space:nowrap;color:var(--c);font-weight:600}
.lg{white-space:nowrap;font-weight:600} .lg::before{content:'';display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:4px;background:var(--c)} .lg.g{--c:#2e9e5b} .lg.y{--c:#d9a300} .lg.r{--c:#d6453d}
@media (max-width:520px){.pbf{flex-direction:column;gap:2px} .popn{font-size:23px} .pring{width:84px;height:84px} .pring>div{width:68px;height:68px} .pring b{font-size:22px} .pring small{font-size:10.5px} .poph{gap:12px}}
.pods{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;align-items:end;margin:4px auto 16px;max-width:600px}
.pods+.lead{text-align:center}
.pod{display:flex;flex-direction:column;align-items:center;text-align:center;gap:2px;cursor:pointer;min-width:0;border-radius:14px;padding:0}
.pmd{font-size:34px;line-height:1.1} .p1 .pmd{font-size:46px}
.pnm{font-weight:700;font-size:15px;line-height:1.25;overflow-wrap:anywhere} .p1 .pnm{font-size:17px}
.pag{color:var(--text-secondary);font-size:13px} .psc{font-size:13px;color:var(--text-secondary)} .psc b{font-size:20px;color:var(--text-primary)} .p1 .psc b{font-size:24px}
.pst{align-self:stretch;margin-top:8px;border-radius:12px 12px 4px 4px;display:flex;align-items:flex-start;justify-content:center;padding-top:8px;font-size:26px;font-weight:800;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.25)}
.p1 .pst{height:92px;background:linear-gradient(180deg,#f2c84b,#c99a12)} .p2 .pst{height:66px;background:linear-gradient(180deg,#c9ced6,#8f97a3)} .p3 .pst{height:48px;background:linear-gradient(180deg,#dba06d,#a8693a)}
.pod:hover .pnm,.pod:focus-visible .pnm{color:var(--accent)} .pod:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.ph{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:2px} .ph h4{margin:0}
.howb{font:inherit;font-size:14px;color:var(--accent);background:transparent;border:1px solid var(--border);border-radius:999px;padding:5px 12px;cursor:pointer} .howb:hover{background:color-mix(in srgb,var(--accent) 8%,transparent)}
.poph3{margin:0 0 10px;font-size:19px}
.rank .hr{grid-template-columns:26px minmax(0,170px) 1fr}
.rk{width:24px;height:24px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:12.5px;font-weight:700;color:var(--text-secondary);background:color-mix(in srgb,var(--text-secondary) 12%,transparent)}
.hr.top{font-weight:650} .hr.t1{background:color-mix(in srgb,#e0b020 16%,transparent)} .hr.t2{background:color-mix(in srgb,#9aa3ae 16%,transparent)} .hr.t3{background:color-mix(in srgb,#c07a45 16%,transparent)}
.t1 .rk{background:linear-gradient(180deg,#f2c84b,#c99a12);color:#fff} .t2 .rk{background:linear-gradient(180deg,#c9ced6,#8f97a3);color:#fff} .t3 .rk{background:linear-gradient(180deg,#dba06d,#a8693a);color:#fff}
@media (max-width:520px){.rank .hr{grid-template-columns:26px 1fr;column-gap:8px} .rank .ht{grid-column:2} .pmd{font-size:28px} .p1 .pmd{font-size:38px} .pnm{font-size:14px} .p1 .pnm{font-size:15px}}
#tip{position:fixed;pointer-events:none;background:var(--text-primary);color:var(--surface-1);padding:5px 9px;border-radius:7px;font-size:13px;display:none;z-index:9;max-width:320px}
'''

def nom_card(n):
    rows = n['rows']
    def li(r):
        cls = f'p{r["place"]}' if r['place'] <= 3 else ''
        badge = {1: '🥇', 2: '🥈', 3: '🥉'}.get(r['place'], str(r['place']))
        note = f'<span class="note">{e(r["note"])}</span>' if r['note'] else ''
        return f'<li class="{cls}"><span class="pl">{badge}</span><span class="nm">{e(r["athlete"])}{agespan(r["athlete"])}{note}</span><span class="val">{e(r["value"])}</span></li>'
    top = [r for r in rows if r['place'] <= 3][:5]
    rest = rows[len(top):]
    more = f'<details class="all"><summary>Показати всіх ({len(rows)})</summary><ul class="podium">{"".join(li(r) for r in rest)}</ul></details>' if rest else ''
    cond = f'<div class="c">{e(n["cond"])}</div>' if n['cond'] else ''
    body = ''.join(li(r) for r in top) if rows else '<li><span class="nm">Немає даних</span></li>'
    return f'<div class="nom"><div class="t"><span class="ic">{n["icon"]}</span>{e(n["title"])}</div><div class="w">{e(n["what"])}</div>{cond}<ul class="podium">{body}</ul>{more}</div>'

LEGEND = ('<div class="legend"><span><i style="background:var(--gold)"></i>1-ше місце</span><span><i style="background:var(--silver)"></i>2-ге місце</span>'
          '<span><i style="background:var(--bronze)"></i>3-тє місце</span></div>')

def panel(title, sub, body, cls='panel'):
    return f'<div class="{cls}"><h4>{e(title)}</h4><p class="sub">{e(sub)}</p>{body}</div>'

TOPC = 10
def medal_panel(title, sub, items, top=TOPC):
    """items: [(label, g, s, b)]"""
    items = [it for it in items if sum(it[1:])]
    if not items: return panel(title, sub, '<p class="sub">Медалей немає</p>')
    return panel(title, sub, LEGEND + chart_all([(l, [g, s, b]) for l, g, s, b in items], title, top, stacked=True))

def bar_panel(title, sub, items, fmtv, head=None, top=TOPC):
    """items: [(label, value, ...)]"""
    return panel(title, sub, chart_all([(it[0], it[1]) for it in items], title, top, fmtv=fmtv))

def cat_block(c):
    ppl = [a for a in M if M[a]['cat'] == c]
    if not ppl: return ''
    med = sorted([a for a in ppl if M[a]['medals']], key=lambda a: (-M[a]['medals'], -M[a]['gold'], -M[a]['silver'], a))
    med4 = sorted([a for a in ppl if M[a]['medals4']], key=lambda a: (-M[a]['medals4'], -M[a]['g4'], -M[a]['s4'], a))
    bt = sorted([a for a in ppl if M[a]['beaten'] is not None and M[a]['nb'] >= 5], key=lambda a: -M[a]['beaten'])
    act = sorted(ppl, key=lambda a: (-M[a]['starts'], a))
    km = sorted([a for a in ppl if M[a]['km']], key=lambda a: -M[a]['km'])
    lw = sorted([a for a in ppl if M[a]['legs_won']], key=lambda a: (-M[a]['legs_won'], a))
    bpl = sorted([a for a in ppl if M[a]['best_pace']], key=bp)
    pc = sorted([a for a in ppl if M[a]['pace5'] and M[a]['npace'] >= PACE_MIN_FIN], key=lambda a: M[a]['pace5'])
    bh = sorted([a for a in ppl if M[a]['behind'] is not None and M[a]['npw'] >= 5], key=lambda a: M[a]['behind'])
    st = sum(M[a]['starts'] for a in ppl); g = sum(M[a]['gold'] for a in ppl); md = sum(M[a]['medals'] for a in ppl)
    kmc = sum(M[a]['km'] for a in ppl)
    head = (f'<div class="cathead"><h3>{e(c)}</h3><div class="catstats">'
            f'<span><b>{len(ppl)}</b> {plural(len(ppl), "спортсмен", "спортсмени", "спортсменів")}</span>'
            f'<span><b>{st}</b> {plural(st, "старт", "старти", "стартів")}</span>'
            f'<span><b>{md}</b> {plural(md, "медаль", "медалі", "медалей")}</span><span><b>{g}</b> {plural(g, "перемога", "перемоги", "перемог")}</span>'
            f'<span><b>{num(kmc)}</b> км</span></div></div>')
    return (f'<details class="catsec" open><summary>{head}<span class="chev" aria-hidden="true"></span></summary><div class="two">'
            + medal_panel('Найбільше медалей', '1–3 місця за рік',[(a, M[a]['gold'], M[a]['silver'], M[a]['bronze']) for a in med])
            + medal_panel('Медалі в групах від 4 людей', 'Там, де медаль треба виборювати', [(a, M[a]['g4'], M[a]['s4'], M[a]['b4']) for a in med4])
            + bar_panel('Перевага над суперниками', 'Яку частку суперників випереджає в середньому · від 5 фінішів',
                        [(a, round(M[a]['beaten']), M[a]['finishes']) for a in bt], lambda v: f'{v}%', ['Спортсмен(ка)', 'Випереджає', 'Фінішів'])
            + bar_panel('Найближче до переможця', 'Відставання від переможця в середньому · від 5 фінішів',
                        [(a, round(M[a]['behind']), M[a]['finishes']) for a in bh], lambda v: f'+{v}%', ['Спортсмен(ка)', 'Повільніше', 'Фінішів'])
            + bar_panel('Найактивніші', 'Кількість стартів за рік', [(a, M[a]['starts'], M[a]['events']) for a in act], str, ['Спортсмен(ка)', 'Стартів', 'Змагань'])
            + bar_panel('Найбільше кілометрів', 'За рік, без залу', [(a, round(M[a]['km'], 1)) for a in km], lambda v: f'{num(v, 1)} км', ['Спортсмен(ка)', 'Км'])
            + bar_panel('Виграні перегони', 'Перегони, пройдені найшвидше в групі', [(a, M[a]['legs_won'], M[a]['legs2']) for a in lw], str, ['Спортсмен(ка)', 'Виграно', 'Усього перегонів'])
            + bar_panel('Найшвидший загальний темп', f'{PACE_BEST} найшвидших дистанцій, хв/км · від {PACE_MIN_FIN} фінішів', [(a, round(M[a]['pace5'], 2)) for a in pc], lambda v: f'{pace(v)} хв/км')
            + bar_panel('Найкращий темп на одній дистанції', 'Найшвидша дистанція року, хв/км', [(a, round(bp(a), 2)) for a in bpl], lambda v: f'{pace(v)} хв/км')
            + '</div></details>')

# медалі за віком (усі)
CATL = CATS + ['Вік невідомий']
catof = lambda a: M[a]['cat'] or 'Вік невідомий'
age_med = medal_panel('Медалі за віком', 'Усі медалі за рік',
                      [(c, sum(M[a]['gold'] for a in M if catof(a) == c), sum(M[a]['silver'] for a in M if catof(a) == c),
                        sum(M[a]['bronze'] for a in M if catof(a) == c)) for c in CATL])

age_med4 = medal_panel('Медалі в групах від 4 людей за віком', 'Там, де медаль треба виборювати',
                       [(c, sum(M[a]['g4'] for a in M if catof(a) == c), sum(M[a]['s4'] for a in M if catof(a) == c),
                         sum(M[a]['b4'] for a in M if catof(a) == c)) for c in CATL])
NATRE = r'Чемпіонат України|Кубок України'
nat = sorted([s for s in F if s['place'] and s['place'] <= 3 and is_nat(s)], key=lambda s: (s['day'], s['place']))
nat_rows = ''.join(f'<tr><td>{dmy(s["day"])}</td><td>{ {1:"🥇",2:"🥈",3:"🥉"}[s["place"]] }</td><td>{e(s["athlete"])}{agespan(s["athlete"])}</td><td>{e(s["group"])}</td><td>{s["group_finishers"]}</td><td>{e(short_ev(s["event"]))}</td></tr>' for s in nat)
natc = defaultdict(lambda: [0, 0, 0])
for s in nat: natc[s['athlete']][s['place'] - 1] += 1
nat_ath = medal_panel('Хто привіз медалі', 'Медалі на ЧУ і КУ',
                      [(a, *v) for a, v in sorted(natc.items(), key=lambda x: (-sum(x[1]), -x[1][0], -x[1][1], x[0]))])
natcat = defaultdict(lambda: [0, 0, 0])
for s in nat: natcat[catof(s['athlete'])][s['place'] - 1] += 1
nat_age = medal_panel('Медалі ЧУ і КУ за віком', 'Ті самі медалі за віковими категоріями', [(c, *natcat[c]) for c in CATL])
def nat_label(eid):
    n = EVN[eid]; m = MON[int(ev_first[eid][5:7]) - 1]
    t = ('ЧУ в приміщенні' if 'приміщ' in n else 'КУ «Майстер»' if 'Майстер' in n else 'ЧУ багатоборство' if 'багатоборство' in n
         else 'ЧУ спринт + КУ' if 'спринт' in n else 'ЧУ + КУ' if 'Кубок' in n else 'ЧУ')
    return f'{t}, {m}'
nat_ev = defaultdict(lambda: [0, 0, 0])
for s in nat: nat_ev[s['event_id']][s['place'] - 1] += 1
nat_evp = medal_panel('По змаганнях', 'Скільки медалей з кожних змагань',
                      [(nat_label(k), *v) for k, v in sorted(nat_ev.items(), key=lambda x: ev_first[x[0]])])
nat_n = len(nat); nat_people = len(natc)
nat_starts = sum(1 for s in S if is_nat(s)); nat_ath_n = len({s['athlete'] for s in S if is_nat(s)})

# ---------- таблиця спортсменів ----------
SHORTCAT = {'До 14 років': 'до 14', '15–20 років': '15–20', '21 рік і старші': '21+'}
def td(v, show=None, cls=''):
    sv = '' if v is None else (f'{v:.3f}' if isinstance(v, float) else str(v))
    return f'<td data-v="{e(sv)}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{show if show is not None else ("—" if v is None else v)}</td>'
def pctbar(v, good_high=True):
    if v is None: return td(None)
    w = max(0, min(100, v if good_high else 100 - v))
    return td(float(v), f'<div class="cb"><div class="mbar"><i style="width:{w:.0f}%"></i></div><span>{v:.0f}%</span></div>')
ath_rows = ''
for a in sorted(M, key=lambda a: (-M[a]['starts'], a)):
    m = M[a]
    cat = SHORTCAT.get(m['cat'], '')
    chip = f'<span class="chip">{agetxt(a)} · {m["year"]} р.н.</span>' if cat else '<span class="chip mute">вік невідомий</span>'
    medals = ''.join(f'<span class="md"><i style="background:var(--{k})"></i>{m[n]}</span>' for k, n in (('gold', 'gold'), ('silver', 'silver'), ('bronze', 'bronze')) if m[n]) or '—'
    ath_rows += (f'<tr data-cat="{e(cat or "?")}">'
                 f'<td data-v="{e(a)}" class="nmcell"><b>{e(a)}</b>{chip}</td>'
                 + td(m['starts']) + td(m['events'])
                 + td(round(m['finish_rate'], 1), f'{m["finishes"]}<span class="mut"> / {m["starts"]}</span>')
                 + td(round(m['km'], 1) or None, num(m['km'], 1) if m['km'] else '—')
                 + td(round(m['secs'] / 3600, 1), num(m['secs'] / 3600, 1))
                 + td(None if m['pace'] is None else round(m['pace'], 3), pace(m['pace']))
                 + td(m['longest'], num(m['longest'], 1) if m['longest'] else '—')
                 + td(m['medals'] * 10000 + m['gold'] * 100 + m['silver'] or None, medals, 'mds')
                 + td(m['national'] or None, m['national'] or '—')
                 + td(round(m['grp'], 1), num(m['grp'], 1))
                 + pctbar(m['beaten'])
                 + td(None if m['behind'] is None else round(m['behind'], 1), '—' if m['behind'] is None else f'+{m["behind"]:.0f}%')
                 + td(None if m['prog'] is None else round(m['prog'], 1), '—' if m['prog'] is None else f'<span class="{"up" if m["prog"] > 0 else "dn"}">{"▲" if m["prog"] > 0 else "▼"} {abs(m["prog"]):.0f}</span>')
                 + td(m['legs'] or None, m['legs'] or '—') + td(m['legs_won'] or None, m['legs_won'] or '—')
                 + pctbar(m['legs_top3_share'])
                 + td(None if m['loss'] is None else round(m['loss'], 1), '—' if m['loss'] is None else f'{m["loss"]:.0f}%')
                 + '</tr>')
ATH_HEAD = [('Спортсмен(ка)', 'Ім\'я та вік'), ('Стартів', 'Кількість стартів'), ('Змагань', 'Скільки різних змагань'),
            ('Фініші', 'Зараховані результати'),
            ('Км', 'Кілометри за рік, без залу'), ('Годин', 'Час на дистанціях'), ('Темп', 'Середній темп за рік, хв/км. Менше — швидше'), ('Найдовша', 'Найдовша пройдена дистанція, км'),
            ('Медалі', '1–3 місця'), ('ЧУ/КУ', 'Медалі на Чемпіонатах і Кубках України'),
            ('Сер. група', 'Скільки в середньому людей у групі'),
            ('Випереджає', 'Яку частку суперників випереджає в середньому'), ('До переможця', 'Відставання від переможця в середньому'),
            ('Прогрес', 'Друга половина сезону проти першої: на скільки більше суперників випереджено'),
            ('Перегонів', 'Скільки перегонів зі сплітами'), ('Виграно', 'Перегони, пройдені найшвидше в групі'),
            ('У трійці', 'Частка перегонів у трійці найшвидших (від 60 перегонів)'), ('Втрати', 'Час, втрачений на помилках. Менше — краще')]
ath_head = ''.join(f'<th title="{e(t)}">{e(h)}</th>' for h, t in ATH_HEAD)
ath_groups = '<tr class="grh"><th></th><th colspan="7">Участь</th><th colspan="2">Медалі</th><th colspan="4">Відносно суперників</th><th colspan="4">Перегони</th></tr>'
ath_filters = ''.join(f'<button class="fb{" on" if k == "all" else ""}" data-f="{k}">{l}</button>' for k, l in
                      [('all', 'Усі'), ('до 14', 'До 14'), ('15–20', '15–20'), ('21+', '21+'), ('?', 'Вік невідомий')])

T = [(club['ath'], 'спортсменів'), (club['events'], 'змагань'), (club['days'], 'днів змагань'), (club['gold'] + club['silver'] + club['bronze'], 'медалей'),
     (num(club['km']), 'кілометрів'), (num(club['hours']), 'годин на дистанціях'), (num(club['legs_won']), 'виграних перегонів')]
tiles = ''.join(f'<div class="tile"><div class="n">{v}</div><div class="l">{l}</div></div>' for v, l in T)

def sec(id_, icon, title, lead, body, open_=False):
    return (f'<details class="sec" id="{id_}"{" open" if open_ else ""}><summary class="sech"><span class="si">{icon}</span>'
            f'<span class="st"><b>{e(title)}</b><small>{lead}</small></span><span class="chev" aria-hidden="true"></span></summary>'
            f'<div class="sb">{body}</div></details>')
noms_html = ''.join(f'<h3 class="grp">{e(g)}</h3><div class="noms">' + ''.join(nom_card(n) for n in ns) + '</div>' for g, ns in GROUPS)
NAV = [('records', '🏆', 'Рекорди'), ('year', '📅', 'Рік'), ('charts', '📊', 'Лідери'), ('noms', '🏅', 'Номінації'), ('age', '👶', 'За віком'),
       ('nat', '🎖️', 'ЧУ і КУ'), ('all', '📋', 'Таблиця'), ('help', '❓', 'Пояснення')]
nav_html = ('<nav class="toc"><div class="tin">' + ''.join(f'<a href="#{i}" data-s="{i}"><span>{ic}</span>{e(t)}</a>' for i, ic, t in NAV)
            + '<span class="tsp"></span><button class="tb" id="exp" title="Розгорнути всі розділи">Розгорнути</button><button class="tb" id="col" title="Згорнути всі розділи">Згорнути</button></div></nav>')
_adm = sec('mvp', '⭐', 'Спортсмен(ка) року', 'Два рейтинги: усі спортсмени і до 20 років · видно лише тренерам', mvp_html())
admin_b64 = base64.b64encode(_adm.encode('utf-8')).decode()
sections_html = '\n'.join([
    sec('records', '🏆', 'Клубні рекорди року', 'Найяскравіші досягнення сезону', records_html),
    sec("year", "📅", "Як пройшов рік", "Змагання, спортсмени й медалі по місяцях", months_html),
    sec('charts', '📊', 'Лідери клубу', 'Топ-15 за медалями, кілометрами, темпом і перегонами', f'''<div class="two">
 <div class="panel"><h4>Найбільше медалей</h4><p class="sub">Топ-15 · 1–3 місця</p>{LEGEND}{ch_med}</div>
 <div class="panel"><h4>Найбільше медалей у групах від 4 людей</h4><p class="sub">Топ-15 · там, де медаль треба виборювати</p>{LEGEND}{ch_med4}</div>
</div>
<div class="two">
 <div class="panel"><h4>Найбільше кілометрів</h4><p class="sub">Топ-15 · за рік, без залу</p>{ch_km}</div>
 <div class="panel"><h4>Найшвидший загальний темп</h4><p class="sub">Топ-15 · {PACE_BEST} найшвидших дистанцій, хв/км · від {PACE_MIN_FIN} фінішів</p>{ch_pace}</div>
</div>
<p class="lead" style="margin-top:12px">Перегін — відрізок між двома КП. Виграти перегін — пройти його найшвидше в групі.</p>
<div class="two">
 <div class="panel"><h4>Найбільше виграних перегонів</h4><p class="sub">Топ-15 · за рік</p>{ch_legs}</div>
 <div class="panel"><h4>Найчастіше серед трьох найшвидших</h4><p class="sub">Топ-15 · частка перегонів у трійці найшвидших · від {MIN_LEGS} перегонів</p>{ch_t3}</div>
</div>'''),
    sec('noms', '🏅', 'Номінації року', f'{sum(len(n) for _, n in GROUPS)} номінацій · трійка лідерів і повний список', noms_html),
    sec('age', '👶', 'Лідери за віком', 'Порівнюємо з однолітками: до 14, 15–20, 21+', f'''<div class="two">{age_med}{age_med4}<div class="panel"><h4>Хто у клубі</h4><p class="sub">Скільки спортсменів кожного віку</p>{ch_cat}</div></div>
{''.join(cat_block(c) for c in CATS)}
<p class="sub">Для {catc.get('Вік невідомий', 0)} спортсменів у протоколах немає року народження — їх тут немає.</p>'''),
    sec('nat', '🎖️', 'Чемпіонати й Кубки України', f'''Змагання найвищого рівня: {nat_ath_n} наших спортсменів стартували {nat_starts} {plural(nat_starts, "раз", "рази", "разів")} і привезли {nat_n} {plural(nat_n, "медаль", "медалі", "медалей")} — у {nat_people} {plural(nat_people, "людини", "людей", "людей")}. Групи OPEN і супутні відкриті старти не враховуються.''', f'''<div class="two">{nat_ath}{nat_age}</div>
<div class="two">{nat_evp}<div class="panel"><h4>Кожна медаль</h4><p class="sub">Дата, група і скільки людей фінішувало в групі</p>
<details><summary>Показати список ({nat_n})</summary><div class="scroll"><table class="dt"><tr><th>Дата</th><th>Місце</th><th>Спортсмен(ка)</th><th>Група</th><th>Учасників</th><th>Змагання</th></tr>{nat_rows}</table></div></details></div></div>'''),
    sec('all', '📋', 'Усі спортсмени', 'Пошук, фільтр за віком, сортування', f'''<p class="lead">Натисніть на заголовок колонки — відсортується. Наведіть — побачите пояснення. «—» — даних немає.</p><div class="panel athp"><div class="tools"><input class="search" id="q" placeholder="Пошук за прізвищем…"><div class="fbs">{ath_filters}</div><span class="sub" id="cnt"></span></div>
<div class="scroll tall"><table class="dt" id="ath"><thead>{ath_groups}<tr class="cols">{ath_head}</tr></thead><tbody>{ath_rows}</tbody></table></div></div>'''),
    sec('help', '❓', 'Що означають цифри', 'Коротко про кожен показник', '''<ul class="howto">
<li><b>Випереджає</b> — яку частку суперників у групі спортсмен(ка) випереджає в середньому. 100% — завжди перший, 0% — завжди останній.</li>
<li><b>До переможця</b> — на скільки повільніше за переможця. +20%: переможець пробіг за 30 хв, спортсмен(ка) — за 36.</li>
<li><b>Сер. група</b> — скільки в середньому людей у групі. Що більша група, то вагоміша медаль.</li>
<li><b>Перегін</b> — відрізок між двома КП. Виграти перегін — пройти його найшвидше в групі.</li>
<li><b>Втрати</b> — скільки часу спортсмен(ка) втрачає порівняно з найшвидшими на перегонах. Менше — чистіше пройдена дистанція.</li>
<li><b>Темп</b> — хвилин на 1 км. Довжини в протоколах — по прямій, тож реально бігають швидше. Найчесніше порівнювати однолітків.</li>
<li><b>Кілометри</b> — довжини дистанцій за протоколами, без залу.</li>
<li>Враховано всі старти клубу з сайту events.orienteering.org.ua, однофамільців відсіяно.</li>
</ul>''', False)])

page = f'''<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive">
<title>Центуріон — сезон {YEAR}</title><style>{CSS}</style></head><body><div class="viz-root">
<header class="hero"><div class="in">{f'<img class="logo" src="{logo_src}" alt="Centurion — O-Club Poltava, since 1997">' if logo_src else ''}<h1>Сезон {YEAR} у цифрах</h1>
<p>КСОТ «Центуріон» · спортивне орієнтування · Полтава · за протоколами змагань на events.orienteering.org.ua</p></div></header>
<main>
<div class="tiles">{tiles}</div>
<div class="medals">
 <div class="medal"><span class="dot" style="background:var(--gold)"></span><b>{club['gold']}</b> {plural(club['gold'],'перше місце','перші місця','перших місць')}</div>
 <div class="medal"><span class="dot" style="background:var(--silver)"></span><b>{club['silver']}</b> {plural(club['silver'],'друге','другі','других')}</div>
 <div class="medal"><span class="dot" style="background:var(--bronze)"></span><b>{club['bronze']}</b> {plural(club['bronze'],'третє','треті','третіх')}</div>
</div>
{nav_html}
<template id="adm" data-b64="{admin_b64}"></template>
{sections_html}
</main><div id="tip"></div></div>
<script>
(function(){{try{{const q=new URLSearchParams(location.search).get('coach');
if(q==='1')document.cookie='coach=1; max-age=31536000; path=/; SameSite=Lax';
if(q==='0')document.cookie='coach=; max-age=0; path=/';
if(q!==null)history.replaceState(null,'',location.pathname+location.hash);
if(!/(^|;\\s*)coach=1/.test(document.cookie))return;
const t=document.getElementById('adm');const b=Uint8Array.from(atob(t.dataset.b64),c=>c.charCodeAt(0));
const w=document.createElement('div');w.innerHTML=new TextDecoder().decode(b);const first=document.querySelector('details.sec');first.before(w.firstElementChild);
const a=document.createElement('a');a.href='#mvp';a.dataset.s='mvp';a.innerHTML='<span>⭐</span>Спортсмен(ка) року';document.querySelector('.tin').prepend(a);
const dl=document.createElement('dialog');dl.className='pop';dl.innerHTML='<button class="popx" aria-label="Закрити">×</button><div class="popc"></div>';document.querySelector('.viz-root').appendChild(dl);
const op=r=>{{const tp=document.getElementById(r.dataset.p);if(!tp)return;dl.querySelector('.popc').replaceChildren(tp.content.cloneNode(true));if(!dl.open){{const y=scrollY;dl.dataset.y=y;document.documentElement.classList.add('lock');document.body.classList.add('lock');document.body.style.top=-y+'px';dl.showModal();dl.scrollTop=0}}}};
dl.addEventListener('close',()=>{{const y=+dl.dataset.y||0;document.documentElement.classList.remove('lock');document.body.classList.remove('lock');document.body.style.top='';scrollTo(0,y)}});
document.addEventListener('click',ev=>{{const r=ev.target.closest('.pr');if(r){{tip.style.display='none';op(r)}}}});
document.addEventListener('keydown',ev=>{{const r=ev.target.closest&&ev.target.closest('.pr');if(r&&(ev.key==='Enter'||ev.key===' ')){{ev.preventDefault();op(r)}}}});
const out=ev=>{{const r=dl.getBoundingClientRect();return ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom}};let downOut=false;
dl.addEventListener('pointerdown',ev=>{{downOut=ev.target===dl&&out(ev)}});
dl.addEventListener('click',ev=>{{if(ev.target.closest('.popx')){{dl.close();return}}if(ev.target===dl&&downOut&&out(ev)&&!String(getSelection()))dl.close();downOut=false}})}}catch(err){{}}}})();
const tip=document.getElementById('tip');
document.querySelectorAll('.hit').forEach(g=>{{g.addEventListener('mousemove',ev=>{{tip.textContent=g.dataset.tip;tip.style.display='block';
let x=ev.clientX+14,y=ev.clientY-34;if(x+tip.offsetWidth>innerWidth-8)x=ev.clientX-tip.offsetWidth-14;tip.style.left=x+'px';tip.style.top=y+'px'}});
g.addEventListener('mouseleave',()=>tip.style.display='none')}});
const t=document.getElementById('ath'),tb=t.tBodies[0];
const val=c=>{{const s=c.dataset.v;return s===undefined||s===''?null:(isNaN(+s)?s:+s)}};
t.querySelectorAll('tr.cols th').forEach((th,i)=>th.addEventListener('click',()=>{{
const asc=th.dataset.a?th.dataset.a!=='1':i===0;t.querySelectorAll('tr.cols th').forEach(h=>h.dataset.a='');th.dataset.a=asc?'1':'0';
[...tb.rows].sort((a,b)=>{{const x=val(a.cells[i]),y=val(b.cells[i]);if(x===null&&y===null)return 0;if(x===null)return 1;if(y===null)return -1;
return (typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y),'uk'))*(asc?1:-1)}}).forEach(r=>tb.appendChild(r))}}));
let F='all';const qi=document.getElementById('q'),cnt=document.getElementById('cnt');
function apply(){{const q=qi.value.toLowerCase();let n=0;[...tb.rows].forEach(r=>{{const ok=(F==='all'||r.dataset.cat===F)&&r.cells[0].dataset.v.toLowerCase().includes(q);r.style.display=ok?'':'none';n+=ok}});cnt.textContent='Показано: '+n}}
qi.addEventListener('input',apply);
const secs=[...document.querySelectorAll('details.sec')],links=[...document.querySelectorAll('.toc a')];
links.forEach(l=>l.addEventListener('click',ev=>{{const d=document.getElementById(l.dataset.s);if(d)d.open=true}}));
if(location.hash){{const d=document.querySelector(location.hash);if(d&&d.tagName==='DETAILS')d.open=true}}
document.getElementById('exp').onclick=()=>document.querySelectorAll('details.sec,details.catsec').forEach(d=>d.open=true);
document.getElementById('col').onclick=()=>secs.forEach(d=>d.open=false);
function act(){{let cur=null;for(const d of secs){{if(d.getBoundingClientRect().top<120)cur=d.id}}links.forEach(l=>l.classList.toggle('on',l.dataset.s===cur));
const a=links.find(l=>l.dataset.s===cur);if(a){{const t=a.parentElement;const x=a.offsetLeft-t.clientWidth/2+a.offsetWidth/2;if(Math.abs(t.scrollLeft-x)>40)t.scrollTo({{left:x,behavior:'smooth'}})}}}}
addEventListener('scroll',act,{{passive:true}});act();
document.querySelectorAll('.fb').forEach(b=>b.addEventListener('click',()=>{{F=b.dataset.f;document.querySelectorAll('.fb').forEach(x=>x.classList.toggle('on',x===b));apply()}}));apply();
</script></body></html>'''
open('data/out/Centurion_2026_pidsumky.html', 'w', encoding='utf-8').write(page)
json.dump(dict(club=club, groups=GROUPS), open('data/out/nominations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', len(page), 'nominations', sum(len(n) for _, n in GROUPS))
for g, ns in GROUPS:
    for n in ns: print(f"{n['title']}: {len(n['rows'])} · " + ', '.join(f"{r['athlete']} {r['value']}" for r in n['rows'][:3]))
