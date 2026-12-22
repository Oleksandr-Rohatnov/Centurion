import re,json,glob,os,sys
TIME=r'(?:\d{2}:\d{2}\.\d{2}|\d{1,2}:\d{2}:\d{2}|\d{1,3}:\d{2})'
STAT=r'(?:MP|OVT|DNF|DSQ|DNS|н/с|н/ф|зн\.?|Знятий|знятий|Зн\.|п\.п\.|в/к)'
ROW=re.compile(r'^\s*(\d{1,3})\.?\s+([А-ЯІЇЄҐA-Z][а-яіїєґ’\'ʼ`A-Za-zА-ЯІЇЄҐ\-]+(?:\s+[А-ЯІЇЄҐA-Zа-яіїєґ][а-яіїєґ’\'ʼ`A-Za-zА-ЯІЇЄҐ\-]+)(?:\s+[А-ЯІЇЄҐA-Z][а-яіїєґ’\'ʼ`A-Za-zА-ЯІЇЄҐ\-]+)?)\s+(.*)$')
def parse_file(fn):
    L=open(fn,encoding='utf-8',errors='replace').read().replace('\f','\n').split('\n')
    group=length=kp=None; out=[]; dist=None
    # join wrapped continuation lines onto the previous participant row
    J=[];inrow=False
    for l in L:
        hdr=re.search(r'Вікова група|Довжина дистанції|Клас+ дистанції|Ранг змагань|^\s*№|Головний|Суддя|Секретар|Начальник',l)
        if ROW.match(l) and not hdr: J.append(l); inrow=True; continue
        if hdr or not l.strip(): inrow=False; J.append(l); continue
        if inrow and len(J[-1])<400: J[-1]=J[-1]+' '+l.strip()
        else: J.append(l)
    # split rows that swallowed the next participant (n+1 Name Name ...)
    K=[]
    for l in J:
        m=ROW.match(l)
        while m:
            n=int(m.group(1))
            mm=re.search(r'\s(%d)\s+[А-ЯІЇЄҐ][а-яіїєґ’\'\-]+\s+[А-ЯІЇЄҐа-яіїєґ][а-яіїєґ’\'\-]+\s'%(n+1),l[m.end(2):])
            if not mm: break
            cut=m.end(2)+mm.start()+1
            K.append(l[:cut]); l=l[cut:]; m=ROW.match(l)
        K.append(l)
    L=K
    for i,l in enumerate(L):
        m=re.search(r'Вікова група\s+(\S+)',l)
        if m: group=m.group(1); length=kp=None; continue
        m=re.search(r'Довжина дистанції:\s*([\d.,]+)\s*км\s*(\d+)?\s*КП',l)
        if m: length=float(m.group(1).replace(',','.')); kp=int(m.group(2)) if m.group(2) else None; continue
        m=re.search(r'(скоpочена|скорочена|середня|довга|спринт|подовжена|маркован|естафет|класична|нічн|заданому напрямку|за вибором|рогейн|багатоборств)[^\n]{0,60}',l,re.I)
        if m and not ROW.match(l) and dist is None: dist=re.sub(r'\s+',' ',m.group(0)).strip()
        if group is None: continue
        r=ROW.match(l)
        if not r: continue
        place_no,name,rest=r.groups()
        if re.search(r'Вікова|Довжина|Начальник|Класс|Ранг',l): continue
        year=None; m=re.search(r'\b(\d{2}\.\d{2}\.((?:19|20)\d{2}))\b',rest)
        dob=None
        if m: dob=m.group(1); year=int(m.group(2))
        else:
            m=re.match(r'\s*((?:19|20)\d{2})\b',rest)
            if m: year=int(m.group(1))
        bib=None
        if not dob and not year:
            m=re.match(r'\s*(\d{1,4})\b',rest)
            if m: bib=int(m.group(1))
        tm=re.search(r'(?<![\d.:])('+TIME+r')(?![\d:.])',rest)
        st=re.search(r'(?<!\w)('+STAT+r')(?!\w)',rest)
        time=status=place=None
        if tm:
            time=tm.group(1); after=rest[tm.end():]
            if '.' in time: time=time.replace('.',':')
            # skip a penalty "(2:00)" etc
            m=re.match(r'\s+(\d{1,3})\b(?![:.])',after); 
            if m: place=int(m.group(1))
            pre=rest[:tm.start()]
        else:
            pre=rest
        if st and (not tm or st.start()<tm.start()+40): status=st.group(1)
        # next line might hold wrapped club text - ignore
        out.append(dict(n=int(place_no),name=re.sub(r'\s+',' ',name),dob=dob,year=year,bib=bib,group=group,length_km=length,kp=kp,
                        time=time,place=place,status=status,raw=re.sub(r'\s+',' ',l).strip(),centurion=bool(re.search('ЦЕНТУР|Центур',l)),line=i))
    return dist,out
if __name__=='__main__':
    d,o=parse_file(sys.argv[1]); print(d)
    for x in o:
        if x['centurion'] or len(sys.argv)>2: print(x['group'],x['length_km'],x['kp'],'|',x['n'],x['name'],x['year'],x['bib'],x['time'],x['place'],x['status'],'||',x['raw'][:120])
