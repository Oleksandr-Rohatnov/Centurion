import json,re,sys,os,glob,urllib.parse
sys.path.insert(0,'scripts')
from parse_prot import parse_file
from parse_relay_prot import parse as parse_relay
from collections import defaultdict
ev={o['id']:o for o in json.load(open('data/events2026.json',encoding='utf-8'))}
fmap={}
for l in open('data/dl.tsv',encoding='utf-8'):
    id,u,lab=l.rstrip('\n').split('\t'); fn=urllib.parse.unquote(u.strip().split('/')[-1])
    fmap.setdefault(fn,(id.strip(),lab.strip()))
def kind(f,lab):
    s=f+' '+lab
    if re.search(r'KLUB|KOMPROT|komand|^kom_|klubprot|командн|Kom_|_rom_|очки команд|Залікові очки',s,re.I): return 'team'
    if re.search(r'Suma|_sum|MNOGOBOR|по сумі|Сума|багатоборство\)|_33_M',s,re.I): return 'sum'
    if re.search(r'pl[iі]t|spl|спл|сліт',s,re.I): return 'split'
    if re.search(r'_est_|естафет',s,re.I): return 'relay'
    return 'indiv'
def secs(t):
    if not t: return None
    t=t.replace('.',':')
    p=[int(x) for x in t.split(':')]
    return p[0]*3600+p[1]*60+p[2] if len(p)==3 else p[0]*60+p[1]
res=[];relay=[];files=[]
for fn,(id,lab) in fmap.items():
    base,ext=os.path.splitext(fn)
    txt='data/prot/'+(fn+'.txt' if ext.lower() in ('.htm','.html') else base+'.txt')
    if not os.path.exists(txt): continue
    k=kind(fn,lab); files.append(dict(event=id,file=fn,label=lab,kind=k))
    if k=='indiv':
        try: dist,rows=parse_file(txt)
        except Exception as e: print('ERR',fn,e); continue
        for r in rows: r.update(event=id,file=fn,label=lab,dist=dist); res.append(r)
    elif k=='relay':
        for r in parse_relay(txt): r.update(event=id,file=fn,label=lab); relay.append(r)
G=defaultdict(list)
for r in res: G[(r['file'],r['group'])].append(r)
for k,rows in G.items():
    fin=[r for r in rows if r['time'] and not r['status'] and secs(r['time'])<6*3600]
    win=min((secs(r['time']) for r in fin),default=None)
    w1=[secs(r['time']) for r in fin if r.get('place')==1]
    if w1: win=w1[0]      # час переможця = час 1-го місця (на змаганнях за вибором місце визначають бали, а не час)
    for r in rows:
        r['group_size']=len(rows); r['group_finishers']=len(fin); r['winner_sec']=win
        r['sec']=secs(r['time']) if r['time'] and not r['status'] and secs(r['time'])<6*3600 else None
        r['behind_sec']=r['sec']-win if r['sec'] is not None and win is not None and r['sec']>=win else None   # швидше за переможця з меншими балами — порівняння за часом не рахуємо
json.dump(res,open('data/all_rows.json','w',encoding='utf-8'),ensure_ascii=False)
json.dump(relay,open('data/all_relay.json','w',encoding='utf-8'),ensure_ascii=False)
json.dump(files,open('data/files.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
c=[r for r in res if r['centurion']]
print('rows',len(res),'centurion',len(c),'relay',len(relay),'relayC',sum(r['centurion'] for r in relay))
print('files with centurion rows',len({r['file'] for r in c}))
