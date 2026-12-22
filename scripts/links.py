import re,json,glob,os
ev={o['id']:o for o in json.load(open('data/events2026.json',encoding='utf-8'))}
out={}
for f in glob.glob('data/res/*.html'):
    id=os.path.basename(f)[:-5]
    t=open(f,encoding='utf-8').read()
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',t,flags=re.S)
    links=[]
    for m in re.finditer(r"<a [^>]*href=['\"](http[^'\"]+)['\"][^>]*>(.*?)</a>",t,flags=re.S|re.I):
        u=m.group(1); 
        if 'po.htm' in u: continue
        links.append((u,re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',m.group(2))).strip()))
    out[id]=links
json.dump(out,open('data/links.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
from collections import Counter
c=Counter()
for id,l in out.items():
    for u,_ in l:
        c[re.sub(r'^https?://([^/]+)/.*',r'\1',u)+' '+(os.path.splitext(u.split('?')[0])[1] or '')]+=1
print(sum(len(l) for l in out.values()));print(c.most_common(40))
print([id for id,l in out.items() if not l])
