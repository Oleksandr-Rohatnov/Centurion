import re,json,sys
hits=json.load(open('data/hits.json',encoding='utf-8'))
seen=set()
for h in hits:
    f=h[2]; 
    if f in seen: continue
    seen.add(f)
    fn='data/prot/'+(f+'.txt' if f.endswith('.htm') else re.sub(r'\.(pdf|PDF)$','.txt',f))
    L=open(fn,encoding='utf-8',errors='replace').read().split('\n')
    idx=[i for i,l in enumerate(L) if re.search('ЦЕНТУР|Центур',l)]
    i=idx[0]
    hdr=[l for l in L[max(0,i-25):i] if re.search(r'км|КП|[Гг]руп|Довж|Дист',l)]
    print('#####',h[0],f,len(idx))
    for l in hdr[-3:]: print('  H:',re.sub(r'\s+',' ',l)[:170])
    for j in idx[:2]: print('  R:',re.sub(r'\s+',' ',L[j])[:170])
