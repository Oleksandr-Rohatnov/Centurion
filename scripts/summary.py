import json,re
from collections import defaultdict,Counter
D=json.load(open('data/out/centurion_2026.json',encoding='utf-8'))
S=D['starts'];A={a['athlete']:a for a in D['athletes']}
def fmt(s):
    s=int(round(s)); return f'{s//3600}:{s%3600//60:02d}:{s%60:02d}'
by=defaultdict(list)
for s in S: by[s['athlete']].append(s)
def age(a): y=A[a]['birth_year']; return 2026-y if y else None
def cat(a):
    g=age(a)
    if g is None: return '?'
    return 'діти (до 12)' if g<=12 else 'юнаки (13–18)' if g<=18 else 'дорослі (19–34)' if g<35 else 'ветерани (35+)'
R={}
fin=lambda ss:[s for s in ss if s['sec']]
club=dict(athletes=len(A),starts=len(S),finishes=len(fin(S)),events=len({s['event_id'] for s in S}),race_days=len({(s['event_id'],s['day']) for s in S}),
  wins=sum(s['place']==1 for s in S),silver=sum(s['place']==2 for s in S),bronze=sum(s['place']==3 for s in S),
  km=round(sum(a['km_finished'] for a in A.values()),1),time=fmt(sum(s['sec'] for s in fin(S))),
  mp=sum(1 for s in S if s['status'] in ('MP','DNF','OVT','DSQ')),legs=len(D['legs']),
  relay_teams=len({(r['event_id'],r['group'],r['team']) for r in D['relays']}),relay_wins=len({(r['event_id'],r['group'],r['team']) for r in D['relays'] if r['team_place']==1}))
club['finish_rate']=round(100*club['finishes']/club['starts'],1)
cats=Counter(cat(a) for a in A)
def top(key,n=5,rev=True,flt=lambda a:True,fmtv=str):
    L=[(a,key(a)) for a in A if flt(a) and key(a) is not None]
    L.sort(key=lambda x:x[1],reverse=rev)
    return [(a,fmtv(v)) for a,v in L[:n]]
MIN=8
qual=lambda a:len(fin(by[a]))>=MIN
noms=[]
noms.append(('Найбільше стартів',top(lambda a:len(by[a]))))
noms.append(('Найбільше змагань (різних)',top(lambda a:len({s['event_id'] for s in by[a]}))))
noms.append(('Найбільше перемог',top(lambda a:sum(s['place']==1 for s in by[a]))))
noms.append(('Найбільше призових місць (1–3)',top(lambda a:sum(1 for s in by[a] if s['place'] and s['place']<=3))))
noms.append(('Найбільший кілометраж (км на фініші)',top(lambda a:A[a]['km_finished'],fmtv=lambda v:f'{v:.1f} км')))
noms.append(('Найбільше часу на дистанції',top(lambda a:sum(s['sec'] for s in fin(by[a])),fmtv=fmt)))
noms.append((f'Найвище середнє відносне місце (≥{MIN} фінішів; 0 = завжди перший)',top(lambda a:A[a]['avg_place_rel'],rev=False,flt=qual,fmtv=lambda v:f'{v:.2f}')))
noms.append((f'Найближче до переможця (сер. % від часу переможця, ≥{MIN} фінішів)',top(lambda a:A[a]['avg_pct_of_winner'],rev=False,flt=qual,fmtv=lambda v:f'{v:.0f}%')))
noms.append((f'Найстабільніший: частка фінішів (≥{MIN} стартів)',top(lambda a:round(100*len(fin(by[a]))/len(by[a]),1),flt=lambda a:len(by[a])>=MIN,fmtv=lambda v:f'{v:.0f}%')))
noms.append(('Найбільше виграних перегонів (сплітів)',top(lambda a:sum(s['legs_best'] or 0 for s in by[a]))))
def lossavg(a):
    L=[s['loss_pct'] for s in by[a] if s['loss_pct'] is not None]
    return round(sum(L)/len(L),1) if len(L)>=6 else None
noms.append(('Найчистіше проходження (найменші втрати vs найкращі перегони, ≥6 стартів зі сплітами)',top(lossavg,rev=False,fmtv=lambda v:f'{v:.0f}% часу')))
def improve(a):
    L=sorted([s for s in fin(by[a]) if s['place_rel'] is not None],key=lambda s:s['day'])
    if len(L)<8: return None
    h=len(L)//2; f=sum(s['place_rel'] for s in L[:h])/h; l=sum(s['place_rel'] for s in L[h:])/(len(L)-h)
    return round(f-l,2)
noms.append(('Найбільший прогрес (відн. місце: 1-ша половина сезону → 2-га, ≥8 фінішів)',top(improve,fmtv=lambda v:f'+{v:.2f}')))
def bigfield(a):
    W=[s for s in by[a] if s['place']==1]
    return max((s['group_finishers'] for s in W),default=None)
noms.append(('Перемога в найбільшій групі (фінішерів)',top(bigfield,fmtv=lambda v:f'{v} фінішерів')))
def longest(a):
    L=[s['length_km'] for s in fin(by[a]) if s['length_km'] and s['in_km']]
    return max(L) if L else None
noms.append(('Найдовша подолана дистанція',top(longest,fmtv=lambda v:f'{v:.2f} км')))
# per category leaders by wins / rel place
catlead=[]
for c in ['діти (до 12)','юнаки (13–18)','дорослі (19–34)','ветерани (35+)']:
    f=lambda a,c=c:cat(a)==c
    catlead.append((c,cats[c],top(lambda a:sum(1 for s in by[a] if s['place'] and s['place']<=3),n=3,flt=f),
                    top(lambda a:A[a]['avg_place_rel'],n=3,rev=False,flt=lambda a,c=c:cat(a)==c and len(fin(by[a]))>=5,fmtv=lambda v:f'{v:.2f}')))
# best single results: wins at Ukrainian championships / cups
big=[s for s in S if s['place'] and s['place']<=3 and re.search(r'Чемпіонат України|Кубок України',s['event'])]
big.sort(key=lambda s:(s['place'],s['day']))
# month activity
mon=Counter(s['day'][:7] for s in S)
json.dump(dict(club=club,cats=cats,noms=noms,catlead=catlead,big=[dict(day=s['day'][:10],athlete=s['athlete'],group=s['group'],place=s['place'],event=s['event'][:80],fin=s['group_finishers']) for s in big],mon=sorted(mon.items())),open('data/out/summary.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(club);print(cats)
for t,L in noms: print('##',t); print('   ',' | '.join(f'{a}: {v}' for a,v in L))
for c,n,p,r in catlead: print('##',c,n,'| призові:',p,'| відн.місце:',r)
print(len(big)); [print(b['day'],b['athlete'],b['group'],b['place'],b['fin'],b['event'][:60]) for b in json.load(open('data/out/summary.json',encoding='utf-8'))['big']]
print(sorted(mon.items()))
