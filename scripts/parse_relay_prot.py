import re,json,sys
T=r'(\d{2}:\d{2}:\d{2}|DNF|MP|OVT|DSQ)'
def parse(fn):
    L=open(fn,encoding='utf-8').read().split('\n')
    out=[];group=length=kp=None;buf=[]
    def flush():
        s=' '.join(buf); pos=0; team=tplace=None; leg=0
        for m in re.finditer(r'([А-ЯІЇЄҐ][а-яіїєґ’\'\-]+\s+[А-ЯІЇЄҐ][а-яіїєґ’\'\-]+(?:\s+[А-ЯІЇЄҐ][а-яіїєґ’\'\-]+ович|\s+[А-ЯІЇЄҐ][а-яіїєґ’\'\-]+івна)?)\s+(\d{2}\.\d{2}\.(\d{4}))(.*?)\s'+T+r'\s+'+T+r'(?:\s+(\d+)(?=\s))?',s):
            pre=s[pos:m.start()].strip()
            # prefix after previous member's trailing quals: find team token at end
            pm=re.search(r'(?:^|\s)(?:(\d{1,3})\s+)?([\"”][^\"”]+[\"”]|(?:[A-Za-zА-Яа-яІіЇїЄєҐґ\-]+(?:\s?\d{1,2})?))$',pre)
            quals_only=re.fullmatch(r'(?:[ІIVю\-/бр ]|ІІІ|ІІ|І|КМСУ|МСУ|\d+(?:\.\d+)?)*',pre)
            if pre and not quals_only and pm:
                tplace=int(pm.group(1)) if pm.group(1) else None; team=pm.group(2).strip(); leg=0
            leg+=1
            out.append(dict(group=group,length_km=length,kp=kp,team=team,team_place=tplace,leg=leg,name=m.group(1),dob=m.group(2),year=int(m.group(3)),
                centurion='Центур' in m.group(4),leg_time=m.group(5),team_time=m.group(6),raw=m.group(0)[:200]))
            pos=m.end()
    for l in L:
        g=re.search(r'Вікова група\s+(\S+)',l)
        if g: flush(); buf=[]; group=g.group(1); length=kp=None; continue
        d=re.search(r'Довжина дистанції:\s*([\d.,]+)\s*км\s*(\d+)?',l)
        if d: length=float(d.group(1)); kp=int(d.group(2)) if d.group(2) else None; continue
        if re.search(r'Класс дистанції|Ранг змагань',l): flush(); buf=[]; continue
        buf.append(l)
    flush()
    return out
if __name__=='__main__':
    for r in parse(sys.argv[1]):
        if r['centurion'] or re.match(r'Ц',r['team'] or ''): print(r['group'],r['length_km'],r['team'],r['team_place'],r['leg'],r['name'],r['leg_time'],r['team_time'])
