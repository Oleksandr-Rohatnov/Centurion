import json,re,os,sys,urllib.parse
sys.path.insert(0,'scripts')
from parse_splits import parse,parse_pre,parse_relay
links=json.load(open('data/links.json',encoding='utf-8'))
hit_ev=sorted({h[0] for h in json.load(open('data/hits.json',encoding='utf-8'))})
allsp=[]
for e in links:
    for u,lab in links[e]:
        fn=urllib.parse.unquote(u.strip().split('/')[-1])
        if re.search(r'pl[iі]t|spl|спл|сліт',fn+lab,re.I) and fn.lower().endswith(('.htm','.html')):
            p='data/prot/'+fn
            if not os.path.exists(p): print('missing',p); continue
            rows=parse(p) or parse_pre(p) or parse_relay(p)
            for r in rows: r.update(event=e,file=fn,label=lab)
            allsp+=rows
            if e in hit_ev: print(e,fn,lab,len(rows))
json.dump(allsp,open('data/all_splits.json','w',encoding='utf-8'),ensure_ascii=False)
print('total',len(allsp))
