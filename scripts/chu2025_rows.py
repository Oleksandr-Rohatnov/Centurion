"""Протоколи ЧУ 2025 (бігом) → data/chu2025_rows.json для еталону темпу (scripts/chu_top5_pace.py).

Звідки: events.orienteering.org.ua, події 3784 (28–30.03), 3787 (09–10.05), 3788 (23–24.05, Google Drive), 3798 (12–14.09).
PDF лежать у data/prot2025/, текст: pdftotext -enc UTF-8 -raw.
Не беремо: 04–05.01 (масстарт, у протоколі немає довжин), ветерани 28–30.03 (немає довжин), 11.05 і 25.05 (естафети),
дистанцію за вибором, Uzhgorod open, нокаут-спринт (3796), ЗПО/ДЮСШ, рогейни, лижі, велосипед, трейл, приміщення.
Розбирач простий: група + довжина + рядки «місце … час місце»; потрібні лише час, місце й кількість фінішерів.
"""
import re, json, glob, os

FILES = {
    'Rez-CHU_serednya.txt': '2025 28.03 середня', 'Rez-CHU_dovha_.txt': '2025 29.03 довга', 'Rez-CHU_sprint.txt': '2025 30.03 спринт',
    '1_PROT_9_09_05_2025_D1.txt': '2025 09.05 середня', '2_PROT_9_09_05_2025_UU2.txt': '2025 09.05 середня', '3_PROT_9_09_05_2025_V3.txt': '2025 09.05 середня',
    '1_PROT_9_10_05_2025_D1.txt': '2025 10.05 довга', '2_PROT_9_10_05_2025_UU2.txt': '2025 10.05 довга', '3_PROT_9_10_05_2025_V3.txt': '2025 10.05 довга',
    'spr_1.txt': '2025 23.05 спринт', 'spr_4.txt': '2025 23.05 спринт', 'spr_7.txt': '2025 23.05 спринт',
    'spr_2.txt': '2025 24.05 спринт', 'spr_5.txt': '2025 24.05 спринт', 'spr_8.txt': '2025 24.05 спринт',
    'zag_1den_pech.txt': '2025 12.09 багатоборство', 'zag_2den_pech.txt': '2025 13.09 багатоборство', 'zag_3den_pech.txt': '2025 14.09 багатоборство',
}
TIME = r'(\d{1,2}:\d{2}:\d{2}|\d{1,3}:\d{2})'
GRP = re.compile(r'^(?:Вікова група\s+)?([ЖЧMWМ]\d{2}[ЕEАA]?)\b(.*)$')
ROWSTART = re.compile(r'^(\d{1,3})\.?\s+[А-ЯІЇЄҐA-Z][а-яіїєґ’\'ʼ`\-]+(\s|$)')

def secs(t):
    p = [int(x) for x in t.split(':')]; return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]

def length_of(s):
    m = re.search(r'Довжина дистанції:?\s*([\d.,]+)\s*(км)?', s)
    if not m or not m.group(1).strip('.,'): return None
    v = float(m.group(1).replace(',', '.'))
    return v / 1000 if v > 100 else v          # «2430;» — метри

def parse(fn):
    L = open(fn, encoding='utf-8', errors='replace').read().replace('\f', '\n').split('\n')
    out, group, km, cur = [], None, None, None
    def flush():
        if cur and group:
            # «… 20:11 1 1-ю» / «… 9:46 1. І-ю»: перший час, за яким іде місце
            m = re.search(r'(?<![\d:])' + TIME + r'\s+(\d{1,3})\.?(?![\d:])', cur[1])
            if m and int(m.group(2)) >= 1:
                out.append(dict(file=os.path.basename(fn), group=group, length_km=km, n=cur[0], sec=secs(m.group(1)), place=int(m.group(2))))
    for i, l in enumerate(L):
        s = l.strip(); g = GRP.match(s)
        if re.fullmatch(r'\d{1,3}\.?', s) and i + 1 < len(L) and re.match(r'[А-ЯІЇЄҐ][а-яіїєґ’\'ʼ`\-]+(\s|$)', L[i + 1].strip()):
            s = s + ' ' + L[i + 1].strip(); L[i + 1] = ''   # номер окремим рядком, ім'я — на наступному
        if g and not ROWSTART.match(s):
            flush(); cur = None; group = g.group(1); km = length_of(g.group(2)); continue
        if km is None and group and 'Довжина' in s: km = length_of(s); continue
        r = ROWSTART.match(s)
        if r: flush(); cur = [int(r.group(1)), s]; continue
        if cur and s and len(cur[1]) < 400 and not re.match(r'Класс? дистанції|Головний|Суддя|Секретар|№\s*$|ПК «ORIENTIR»|http', s): cur[1] += ' ' + s
    flush()
    return out

rows = []
for f, race in FILES.items():
    rs = parse('data/prot2025/' + f)
    for r in rs: r['race'] = race
    rows += rs
json.dump(rows, open('data/chu2025_rows.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
if __name__ == '__main__':
    from collections import Counter
    c = Counter((r['file'], r['group']) for r in rows)
    for f in FILES:
        gs = sorted({g for ff, g in c if ff == f}); nolen = sorted({r['group'] for r in rows if r['file'] == f and not r['length_km']})
        print(f'{f:30} груп {len(gs):2} рядків {sum(v for (ff, g), v in c.items() if ff == f):4} без довжини {nolen}')
