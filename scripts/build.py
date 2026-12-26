import json,re,os,csv
from collections import defaultdict,Counter
ev={o['id']:o for o in json.load(open('data/events2026.json',encoding='utf-8'))}
rows=json.load(open('data/all_rows.json',encoding='utf-8'))
relay=json.load(open('data/all_relay.json',encoding='utf-8'))
splits=json.load(open('data/all_splits.json',encoding='utf-8'))
files=json.load(open('data/files.json',encoding='utf-8'))
os.makedirs('data/out',exist_ok=True)
def norm(n):
    w=[x[:1].upper()+x[1:].lower() for x in re.split(r'\s+',n.strip()) if x]
    if len(w)>2 and re.search(r'(ович|евич|івна|ївна|овна)$',w[2]): w=w[:2]
    return ' '.join(w[:2]).replace('Кузнецов','Кузнєцов') if False else ' '.join(w[:2])
def secs(t):
    if not t or not re.fullmatch(r'\d{1,3}:\d{2}(:\d{2})?',t): return None
    p=[int(x) for x in t.split(':')]
    return p[0]*3600+p[1]*60+p[2] if len(p)==3 else p[0]*60+p[1]
def fmt(s):
    if s is None: return ''
    s=int(round(s)); return f'{s//3600}:{s%3600//60:02d}:{s%60:02d}' if s>=3600 else f'{s//60}:{s%60:02d}'
def day_of(r):
    e=ev[r['event']]; m=re.search(r'\b(\d{2})\.(\d{2})(?:\.(?:20)?26)?\b',r.get('label','') or '')
    if m and 1<=int(m.group(2))<=12: return f'2026-{m.group(2)}-{m.group(1)}'
    m=re.findall(r'(\d{2})[_.\-](\d{2})[_.\-](?:20)?26',r['file'])
    if m: return f'2026-{m[0][1]}-{m[0][0]}'
    d=re.findall(r'(\d{2})-(\d{2})',e['date'])
    return f'2026-{d[0][1]}-{d[0][0]}' if len(d)==1 else f'2026-{d[0][1]}-{d[0][0]}..{d[-1][1]}-{d[-1][0]}'
def gender(g):
    g=(g or '').upper()
    if g.startswith(('ЧЖ','МЖ','МІКС','OPEN','ДОВГ','КОРОТ','KIDS','ПК')): return ''
    return 'Ж' if g.startswith(('Ж','W')) else 'Ч' if g.startswith(('Ч','M','М')) else ''
# roster
roster=defaultdict(set)
for r in rows:
    if r['centurion']: roster[norm(r['name'])].add(r['year'])
for r in relay:
    if r['centurion']: roster[norm(r['name'])].add(r['year'])
roster_dob=defaultdict(set)
for r in rows+relay:
    if r['centurion'] and r.get('dob') and len(r['dob'])==10: roster_dob[norm(r['name'])].add(r['dob'])
# clubs/towns that clearly mean another person when the protocol does not say Центуріон
OTHER_CLUBS=['О-Компас','Вертикаль','Хорол','Кременчук','В.Рублівка','Кіровоградська']
dropped=[]
MANUAL_KEEP={('9001','Кузнєцов Олександр')}   # наш, хоча в протоколі «Ліцей Кременчук» (підтвердив користувач 26.12.2026)
MANUAL_DROP={('4105','Сердюк Ксенія'):'номер 110 поза блоком номерів клубу (260–315), поруч зі спортсменами Вертикалі; у клубі інша дата народження'}
def age_pick(yrs,group):
    m=re.search(r'(\d+)',group or ''); n=int(m.group(1)) if m else 99
    ys=sorted(yrs)
    return ys[-1] if n<=18 else ys[0]
cent_groups=defaultdict(Counter)
for r in rows:
    if r['centurion']: cent_groups[norm(r['name'])][gender(r['group'])]+=1
# ---- starts
starts=[];seen={}
for r in rows:
    nm=norm(r['name'])
    if not r['centurion'] and nm not in roster: continue
    # namesake guards: year conflict or gender conflict
    flag=''
    yrs={y for y in roster[nm] if y}
    def drop(why):
        dropped.append(dict(athlete=nm,event_id=r['event'],event=ev[r['event']]['name'],day=day_of(r),group=r['group'],time=r['time'] or r['status'] or '',reason=why,source_file=r['file'],raw=r['raw']))
    if not r['centurion']:
        if r['year'] and yrs and r['year'] not in yrs: continue
        if r['dob'] and roster_dob[nm] and r['dob'] not in roster_dob[nm]:
            drop('інша дата народження (у клубі: '+', '.join(sorted(roster_dob[nm]))+')'); continue
        if (r['event'],nm) in MANUAL_DROP: drop(MANUAL_DROP[(r['event'],nm)]); continue
        oc=[] if (r['event'],nm) in MANUAL_KEEP else [c for c in OTHER_CLUBS if re.search(r'(?<!\w)'+re.escape(c),r['raw'])]
        if oc: drop('в протоколі інший клуб/місто: '+oc[0]); continue
        if re.search(r'б/р ю',r['raw']) and re.search(r'(\d+)',r['group'] or '') and int(re.search(r'(\d+)',r['group']).group(1))>=35 and yrs and max(yrs)<2000:
            drop('юнацький розряд у ветеранській групі'); continue
        g=gender(r['group']); gc=cent_groups[nm].most_common(1)
        if g and gc and gc[0][0] and g!=gc[0][0]: flag='перевірити: група іншої статі'
    score=bool(re.search(r'вибор|рогейн',r.get('dist') or '',re.I))   # змагання за вибором: місце визначають бали, час з переможцем не порівнюємо
    by=r['year'] or (sorted(yrs)[0] if len(yrs)==1 else (age_pick(yrs,r['group']) if len(yrs)>1 else None))
    if len(yrs)>1: nm=f"{nm} ({by})"
    day=day_of(r)
    team=r['raw']
    team=re.sub(r'^\s*\d+\.?\s+'+re.escape(r['name']),'',team).strip()
    st=dict(athlete=nm,birth_year=by,dob=r['dob'],event_id=r['event'],event=ev[r['event']]['name'],
        region=ev[r['event']]['reg'],day=day,discipline=r.get('dist'),group=r['group'],length_km=r['length_km'],kp=r['kp'],bib=r['bib'],
        time=r['time'] if r['sec'] is not None else '',sec=r['sec'],status=r['status'] or ('' if r['sec'] is not None else ('без результату' if not r['time'] else 'поза конкурсом/інше')),
        place=r['place'] if r['sec'] is not None else None,pos=r['n'],group_size=r['group_size'],group_finishers=r['group_finishers'],
        winner=fmt(r['winner_sec']),behind=fmt(r['behind_sec']) if r['behind_sec'] is not None and not score else '',behind_sec=None if score else r['behind_sec'],
        pct_of_winner=round(100*r['sec']/r['winner_sec'],1) if r['sec'] and r['winner_sec'] and r['behind_sec'] is not None and not score else None,score=score,
        club_in_protocol='так' if r['centurion'] else 'ні (за ПІБ)',flag=flag,source_file=r['file'],source_label=r['label'],raw=r['raw'])
    if st['place'] and st['group_finishers']>1: st['place_rel']=round((st['place']-1)/(st['group_finishers']-1),3)
    else: st['place_rel']=0.0 if st['place']==1 else None
    st['pace_min_km']=round(st['sec']/60/st['length_km'],2) if st['sec'] and st['length_km'] else None
    indoor='приміщ' in ev[r['event']]['name'].lower()
    st['in_km']=not indoor and not (st['pace_min_km'] is not None and st['pace_min_km']<2.0)
    if indoor: st['flag']=(st['flag']+'; ' if st['flag'] else '')+'приміщення — не в кілометражі'
    elif not st['in_km']: st['flag']=(st['flag']+'; ' if st['flag'] else '')+'довжина в протоколі сумнівна'
    key=(st['event_id'],st['day'],nm,st['group'],st['time'] or st['status'])
    if key in seen:
        o=seen[key]; o['source_file']+=' | '+st['source_file']; continue
    seen[key]=st; starts.append(st)
# ---- splits join
SP=defaultdict(list)
for s in splits: SP[s['event']].append(s)
grp_best={}
def legsec(x):
    if not x: return None,None
    m=re.match(r'\s*(\d+):(\d{2})(?:/(\d+))?',x)
    if not m: return None,None
    return int(m.group(1))*60+int(m.group(2)),(int(m.group(3)) if m.group(3) else None)
def best_legs(file,group):
    k=(file,group)
    if k in grp_best: return grp_best[k]
    rs=[s for s in splits if s['file']==file and s['group']==group and s.get('legs') and secs(s.get('result') or '')]
    b={}
    for s in rs:
        if s.get('fmt')=='score': continue
        for i,(c,l) in enumerate(zip(s['controls'],s['legs'])):
            v,_=legsec(l)
            if v is not None and v>0: b[i]=min(b.get(i,10**9),v)
    grp_best[k]=b; return b
leg_rows=[]
for st in starts:
    cands=[]
    for s in SP.get(st['event_id'],[]):
        if s.get('fmt')=='relay': continue
        sn=norm(s['name'])
        if not (sn==st['athlete'] or (len(s['name'])>=18 and st['athlete'].startswith(s['name'].strip()[:18]))): continue
        sc=0
        if s['group']==st['group']: sc+=2
        rs=secs(s.get('result') or '')
        if rs and st['sec'] and abs(rs-st['sec'])<=1: sc+=5
        if st['day'] and re.search(r'(\d{2})(\d{2})26',s['file']) and re.search(r'(\d{2})(\d{2})26',s['file']).group(0)[:4]==st['day'][8:10]+st['day'][5:7]: sc+=3
        if s['label'] and re.search(r'(\d{2})\.(\d{2})',s['label']):
            m=re.search(r'(\d{2})\.(\d{2})',s['label']); 
            if f"2026-{m.group(2)}-{m.group(1)}"==st['day']: sc+=3
        cands.append((sc,s))
    cands.sort(key=lambda x:-x[0])
    st['split_file']='';st['n_legs']=None;st['legs_best']=None;st['avg_leg_place']=None;st['loss_vs_best_sec']=None;st['loss_pct']=None
    if not cands or cands[0][0]<4: continue
    s=cands[0][1]; st['split_file']=s['file']
    if not st['length_km'] and s.get('length_km') and s.get('fmt')!='score': st['length_km']=s['length_km']; st['kp']=st['kp'] or s.get('kp')
    if st['sec'] and st['length_km'] and not st['pace_min_km']: st['pace_min_km']=round(st['sec']/60/st['length_km'],2)
    b=best_legs(s['file'],s['group'])
    places=[];loss=0;nb=0;prev=0
    for i,c in enumerate(s['controls']):
        leg=s['legs'][i] if s.get('legs') and i<len(s['legs']) else None
        cum=s['cum'][i] if i<len(s['cum']) else None
        lv,lp=legsec(leg); cv,cp=legsec(cum)
        if lv is None and cv is not None and s.get('fmt')!='score': lv=cv-prev
        if cv is not None: prev=cv
        bl=b.get(i)
        leg_rows.append(dict(athlete=st['athlete'],event_id=st['event_id'],event=st['event'],day=st['day'],group=s['group'],leg_no=i+1,control=c,
            leg_time=fmt(lv),leg_sec=lv,leg_place=lp,cum_time=fmt(cv),cum_place=cp,best_leg=fmt(bl) if bl else '',
            loss_sec=(lv-bl) if lv is not None and bl and st['sec'] else None,split_file=s['file']))
        if lp: places.append(lp); nb+= lp==1
        if lv is not None and bl and st['sec']: loss+=max(0,lv-bl)
    st['n_legs']=len(s['controls']); st['legs_best']=nb if places else None
    st['avg_leg_place']=round(sum(places)/len(places),2) if places else None
    if st['sec'] and b and loss<=st['sec']: st['loss_vs_best_sec']=loss; st['loss_pct']=round(100*loss/st['sec'],1)
# ---- relays
rel=[]
teams=defaultdict(list)
for r in relay: teams[(r['file'],r['group'],r['team'])].append(r)
for k,ms in teams.items():
    if not any(m['centurion'] for m in ms) and not re.match(r'Ц(ент)?\d+$',ms[0]['team'] or ''): continue
    for m in ms:
        rel.append(dict(athlete=norm(m['name']),birth_year=m['year'],event_id=m['event'],event=ev[m['event']]['name'],day=day_of(m),group=m['group'],
            length_km=m['length_km'],kp=m['kp'],team=m['team'],team_place=m['team_place'],leg=m['leg'],leg_time=m['leg_time'],team_time=m['team_time'],
            member_centurion='так' if m['centurion'] else 'ні',source_file=m['file']))
# ---- team results
team_rows=[]
for f in files:
    if f['kind']!='team': continue
    base,ext=os.path.splitext(f['file']); p='data/prot/'+(f['file']+'.txt' if ext.lower() in ('.htm','.html') else base+'.txt')
    if not os.path.exists(p): continue
    for l in open(p,encoding='utf-8',errors='replace'):
        if re.search(r'ЦЕНТУР|Центур',l):
            s=re.sub(r'(&nbsp;|\s)+',' ',l).strip()
            m=re.search(r'(?:^|\s)(\d{1,3})\s+(КСОТ\s+)?(ЦЕНТУР[ІI]ОН[\s_\-]*\d?|Центуріон[\s_\-]*\d?)((?:\s+[\d.]+)*)',s)
            if m: team_rows.append(dict(event_id=f['event'],event=ev[f['event']]['name'],day=day_of(dict(event=f['event'],label=f['label'],file=f['file'])),
                file=f['file'],label=f['label'],place=int(m.group(1)),team=m.group(3).strip(),numbers=m.group(4).strip()))
# dedupe team rows
tr=[];ts=set()
for t in team_rows:
    k=(t['file'],t['team'],t['place'])
    if k not in ts: ts.add(k); tr.append(t)
team_rows=tr
# ---- athletes summary
A=defaultdict(list)
for s in starts: A[s['athlete']].append(s)
ath=[]
for nm,ss in A.items():
    fin=[s for s in ss if s['sec']]
    yrs=Counter(s['birth_year'] for s in ss if s['birth_year'])
    ath.append(dict(athlete=nm,birth_year=yrs.most_common(1)[0][0] if yrs else None,starts=len(ss),
        starts_with_club=sum(s['club_in_protocol']=='так' for s in ss),events=len({s['event_id'] for s in ss}),finishes=len(fin),
        dnf_mp=sum(1 for s in ss if s['status'] in ('MP','DNF','OVT','DSQ','Знятий','знятий')),wins=sum(1 for s in fin if s['place']==1),
        podiums=sum(1 for s in fin if s['place'] and s['place']<=3),
        km_total=round(sum(s['length_km'] for s in ss if s['length_km'] and s['in_km']),2),
        km_finished=round(sum(s['length_km'] for s in fin if s['length_km'] and s['in_km']),2),
        time_total=fmt(sum(s['sec'] for s in fin)),avg_place_rel=round(sum(s['place_rel'] for s in fin if s['place_rel'] is not None)/max(1,len([1 for s in fin if s['place_rel'] is not None])),3) if fin else None,
        avg_pct_of_winner=round(sum(s['pct_of_winner'] for s in fin if s['pct_of_winner'])/max(1,len([1 for s in fin if s['pct_of_winner']])),1) if fin else None,
        groups=', '.join(sorted({s['group'] for s in ss})),with_splits=sum(1 for s in ss if s['split_file']),
        relay_legs=sum(1 for r in rel if r['athlete']==nm),first=min(s['day'][:10] for s in ss),last=max(s['day'][:10] for s in ss)))
ath.sort(key=lambda a:(-a['starts'],a['athlete']))
starts.sort(key=lambda s:(s['day'],s['event_id'],s['group'],s['place'] or 999))
evs=[]
for eid in sorted({s['event_id'] for s in starts}|{r['event_id'] for r in rel},key=lambda e:min([s['day'] for s in starts if s['event_id']==e]+['9'])):
    e=ev[eid]; ss=[s for s in starts if s['event_id']==eid]
    evs.append(dict(event_id=eid,date=e['date'],event=e['name'],region=e['reg'],organizer=e['org'],url=f'https://events.orienteering.org.ua/index.php?event={eid}&inf=2',
        athletes=len({s['athlete'] for s in ss}),starts=len(ss),wins=sum(1 for s in ss if s['place']==1),podiums=sum(1 for s in ss if s['place'] and s['place']<=3)))
json.dump(dict(dropped=dropped,starts=starts,legs=leg_rows,athletes=ath,relays=rel,teams=team_rows,events=evs),open('data/out/centurion_2026.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('dropped',len(dropped));print('starts',len(starts),'athletes',len(ath),'legs',len(leg_rows),'with splits',sum(1 for s in starts if s['split_file']),'relay',len(rel),'teams',len(team_rows),'events',len(evs))
print('by club flag',Counter(s['club_in_protocol'] for s in starts)); print('flags',Counter(s['flag'] for s in starts))
