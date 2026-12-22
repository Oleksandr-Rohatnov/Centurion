import re,html
def load(fn):
    b=open(fn,'rb').read()
    enc='utf-8' if re.search(rb'charset=["\']?utf-8',b[:3000],re.I) else 'cp1251'
    return b.decode(enc,errors='replace')
def events(fn):
    """yield ('text',str) for text outside tables and ('row',[cells]) for table rows"""
    t=load(fn)
    t=re.sub(r'(?is)<script.*?</script>|<style.*?</style>|<!--.*?-->','',t)
    pos=0
    for m in re.finditer(r'(?is)<tr\b.*?</tr>',t):
        pre=t[pos:m.start()]
        txt=html.unescape(re.sub(r'<[^>]+>',' ',pre)); txt=re.sub(r'\s+',' ',txt).strip()
        if txt: yield ('text',txt)
        cells=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',c))).strip() for c in re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)(?=<t[dh]\b|</tr>)',m.group(0))]
        yield ('row',cells)
        pos=m.end()
