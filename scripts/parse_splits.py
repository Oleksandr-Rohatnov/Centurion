import re,json,sys,glob,os,urllib.parse
sys.path.insert(0,'scripts')
from htmlrows import events
def parse(fn):
    out=[];group=None;length=kp=None;codes=None;cur=None
    for k,v in events(fn):
        if k=='text':
            m=re.search(r'(\S+)\s*,\s*(\d+)\s*(?:КП|CP)\s*,\s*([\d.,]+)\s*(?:км|km)\s*$',v)
            if m: group,kp,length=m.group(1),int(m.group(2)),float(m.group(3).replace(',','.')); codes=None
            continue
        c=v
        if len(c)>3 and re.search(r'Фамилия|Прізвище|Name',c[1] if len(c)>1 else ''):
            codes=c[4:]; continue
        if codes is None or len(c)<4: continue
        if re.fullmatch(r'\d+',c[0] or '') or (c[1] and c[2] and re.fullmatch(r'\d+',c[2]) and c[0]==''):
            if 'Идеальный' in c[1] or 'Ідеальний' in c[1]: cur=None; continue
            cur=dict(group=group,kp=kp,length_km=length,place=int(c[0]) if c[0].isdigit() else None,name=c[1],bib=c[2],result=c[3],
                     controls=codes,cum=c[4:],legs=None,behind=None,region=None,rank=None)
            out.append(cur)
        elif cur and c[0]=='' and cur['legs'] is None:
            cur['region']=c[1];cur['rank']=c[2];cur['behind']=c[3];cur['legs']=c[4:]
    return out
if __name__=='__main__':
    r=parse(sys.argv[1]);print(len(r))
    for x in r[:3]: print(x)

def parse_pre(fn):
    from htmlrows import load
    import html as H
    t=load(fn); out=[]
    for sec in re.split(r'(?i)<H2>',t)[1:]:
        hm=re.match(r'\s*(\S+)\s*,\s*(\d+)\s*(?:КП|CP)\s*,\s*([\d.,]+)\s*(?:км|km)',re.sub(r'<[^>]+>','',sec[:200]))
        if not hm: continue
        g,kp,ln=hm.group(1),int(hm.group(2)),float(hm.group(3).replace(',','.'))
        pre=re.search(r'(?is)<PRE>(.*?)</PRE>',sec)
        if not pre: continue
        for line in pre.group(1).split('\n'):
            s=H.unescape(re.sub(r'<[^>]+>','',line))
            m=re.match(r'\s*(\d+)\s+(.{20,22}?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d{1,2}:\d{2}:\d{2})\s*(.*)$',s)
            if not m: continue
            pl,name,bib,taken,pen,pts,res,rest=m.groups()
            legs=re.findall(r'(\d+)\s+(\d+:\d{2})/\s*(\d+:\d{2})',rest)
            fin=re.search(r'Finish\s+(\d+:\d{2})\s+(\d{1,2}:\d{2}:\d{2})',rest)
            out.append(dict(group=g,kp=kp,length_km=ln,place=int(pl),name=name.strip(),bib=bib,result=res,points=int(pts),taken=int(taken),penalty=int(pen),
                controls=[c for c,_,_ in legs]+(['Finish'] if fin else []),legs=[l for _,l,_ in legs]+([fin.group(1)] if fin else []),
                cum=[c for _,_,c in legs]+([fin.group(2)] if fin else []),behind=None,region=None,rank=None,fmt='score'))
    return out

def parse_relay(fn):
    from htmlrows import load
    import html as H
    t=load(fn); out=[]
    for sec in re.split(r'(?i)<H2>',t)[1:]:
        g=re.sub(r'<[^>]+>','',sec[:100]).split()[0]
        lines=[H.unescape(re.sub(r'<[^>]+>','',l)) for l in sec.split('\n')]
        team=tplace=None;i=0
        while i<len(lines):
            l=lines[i]
            m=re.match(r'\s*(\d+|-|)\s*(\S.*?)\s*$',l) if re.search(r'^<b>',sec.split('\n')[i].strip()) else None
            raw=sec.split('\n')[i]
            if raw.strip().startswith('<b>'):
                mm=re.match(r'\s*(\d+)?\s*(.+?)\s*$',l); tplace=int(mm.group(1)) if mm.group(1) else None; team=mm.group(2); i+=1; continue
            mm=re.match(r'\s{2,}(\S.+?)\s{2,}(\S+)\s+((?:\d+/\d+\s+)+)Finish',l)
            if mm and i+2<len(lines):
                name,var,codes=mm.groups()
                l2=lines[i+1].split(); l3=lines[i+2].split()
                out.append(dict(group=g,team=team,team_place=tplace,name=name.strip(),variant=var,controls=[c.split('/')[1] for c in codes.split()]+['Finish'],
                    result=l2[0] if l2 else None,legs=l2[1:],team_cum=l3[0] if l3 else None,cum=l3[1:],fmt='relay',kp=len(codes.split()),length_km=None,place=None,bib=None))
                i+=3; continue
            i+=1
    return out
