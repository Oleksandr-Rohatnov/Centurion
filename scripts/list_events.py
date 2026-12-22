import re,sys,json
cl=lambda s:re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',s)).strip()
allev={}
for m in range(1,13):
    t=open(f'data/m{m}.html',encoding='utf-8').read()
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',t,flags=re.S)
    for r in re.findall(r"<tr bgcolor='#[0-9a-f]+'>(.*?)(?=<tr bgcolor=|</table>)",t,flags=re.S):
        ids=set(re.findall(r"event=(\d+)",r))
        if not ids: continue
        r2=re.sub(r"<form.*?</form>","",r,flags=re.S)
        tds=[cl(x) for x in re.findall(r"<td[^>]*>(.*?)</td>",r2,flags=re.S)]
        eid=sorted(ids)[0] if len(ids)==1 else sorted(ids)[0]
        allev[eid]=dict(id=eid,res='inf=2' in r,date=tds[0] if tds else '',name=tds[1] if len(tds)>1 else '',reg=tds[2] if len(tds)>2 else '',org=tds[3] if len(tds)>3 else '')
out=sorted(allev.values(),key=lambda x:x['date'][-5:]+x['date'])
json.dump(out,open('data/events2026.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(out),sum(o['res'] for o in out))
for o in out: print(o['id'],o['res'],o['date'],o['name'][:60],'|',o['reg'])
