import json,html
S=json.load(open('data/out/summary.json',encoding='utf-8'))
D=json.load(open('data/out/centurion_2026.json',encoding='utf-8'))
e=html.escape;C=S['club']
MON=['','січ','лют','бер','кві','тра','чер','лип','сер','вер','жов','лис','гру']
mon=dict(S['mon']); months=[(f'2026-{m:02d}',MON[m]) for m in range(1,13)]
mx=max(mon.values())
# bar chart (single series, one hue)
W,H,pl,pb,pt=640,220,36,24,12
bw=(W-pl)/12
bars=[]
for i,(k,lab) in enumerate(months):
    v=mon.get(k,0); h=(H-pb-pt)*v/mx if mx else 0; x=pl+i*bw+4; y=H-pb-h
    r=min(4,h/2) if h else 0
    path=f'M{x:.1f},{H-pb} V{y+r:.1f} Q{x:.1f},{y:.1f} {x+r:.1f},{y:.1f} H{x+bw-8-r:.1f} Q{x+bw-8:.1f},{y:.1f} {x+bw-8:.1f},{y+r:.1f} V{H-pb}Z' if v else ''
    bars.append(f'<g class="bar" data-tip="{lab}: {v} стартів"><rect x="{pl+i*bw:.1f}" y="{pt}" width="{bw:.1f}" height="{H-pb-pt}" fill="transparent"/>'
                f'<path d="{path}" fill="var(--series-1)"/><text x="{x+(bw-8)/2:.1f}" y="{H-6}" text-anchor="middle" class="ax">{lab}</text>'
                +(f'<text x="{x+(bw-8)/2:.1f}" y="{y-4:.1f}" text-anchor="middle" class="val">{v}</text>' if v else '')+'</g>')
grid=''.join(f'<line x1="{pl}" x2="{W}" y1="{H-pb-(H-pb-pt)*t:.1f}" y2="{H-pb-(H-pb-pt)*t:.1f}" class="grid"/>' for t in (0.5,1))
chart=f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Кількість стартів клубу по місяцях 2026 року">{grid}{"".join(bars)}<line x1="{pl}" x2="{W}" y1="{H-pb}" y2="{H-pb}" class="base"/></svg>'
montable=''.join(f'<td>{mon.get(k,0)}</td>' for k,_ in months)
def tiles():
    T=[('Спортсменів',C['athletes']),('Змагань',C['events']),('Стартових днів',C['race_days']),('Індивідуальних стартів',C['starts']),
       ('Фінішів',f"{C['finishes']} <small>({C['finish_rate']}%)</small>"),('Кілометрів на фініші',f"{C['km']:.0f}"),('Годин на дистанції',C['time'].split(':')[0]),
       ('Перегонів зі сплітами',f"{C['legs']:,}".replace(',',' '))]
    return ''.join(f'<div class="tile"><div class="num">{v}</div><div class="lab">{e(l)}</div></div>' for l,v in T)
medals=f'''<div class="medals"><div><span class="m g">1</span><b>{C["wins"]}</b> перших місць</div><div><span class="m s">2</span><b>{C["silver"]}</b> других</div><div><span class="m b">3</span><b>{C["bronze"]}</b> третіх</div>
<div class="muted">Естафета 11.04: {C["relay_teams"]} команд клубу, {C["relay_wins"]} перемоги</div></div>'''
def nom(t,L):
    rows=''.join(f'<tr class="{"first" if i==0 else ""}"><td class="rk">{i+1}</td><td>{e(a)}</td><td class="v">{e(str(v))}</td></tr>' for i,(a,v) in enumerate(L))
    return f'<div class="card"><h3>{e(t)}</h3><table>{rows}</table></div>'
noms=''.join(nom(t,L) for t,L in S['noms'])
cats=''
for c,n,p,r in S['catlead']:
    pp=', '.join(f'{e(a)} ({v})' for a,v in p); rr=', '.join(f'{e(a)} ({v})' for a,v in r)
    cats+=f'<tr><td><b>{e(c)}</b></td><td>{n}</td><td>{pp}</td><td>{rr or "—"}</td></tr>'
big=''.join(f'<tr><td>{b["day"][8:10]}.{b["day"][5:7]}</td><td>{e(b["athlete"])}</td><td>{e(b["group"])}</td><td class="c"><span class="m {"gsb"[b["place"]-1]}">{b["place"]}</span></td><td class="c">{b["fin"]}</td><td>{e(b["event"])}</td></tr>' for b in S['big'])
ath=''
for a in sorted(D['athletes'],key=lambda a:-a['starts']):
    ath+=(f'<tr><td>{e(a["athlete"])}</td><td>{a["birth_year"] or ""}</td><td>{a["starts"]}</td><td>{a["events"]}</td><td>{a["finishes"]}</td><td>{a["wins"]}</td>'
          f'<td>{a["podiums"]}</td><td>{a["km_finished"]:.1f}</td><td>{a["time_total"]}</td><td>{"" if a["avg_place_rel"] is None else f"{a[chr(97)+"vg_place_rel"]:.2f}"}</td>'
          f'<td>{a["avg_pct_of_winner"] or ""}</td><td>{e(a["groups"])}</td></tr>')
page=f'''<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>КСОТ «Центуріон» — підсумки 2026 року</title>
<style>
.viz-root{{color-scheme:light;--surface-0:#f6f6f4;--surface-1:#ffffff;--border:#e3e3df;--text-primary:#191919;--text-secondary:#666666;--series-1:#257de0;--gold:#c9a227;--silver:#9aa3ad;--bronze:#b07144}}
@media (prefers-color-scheme:dark){{.viz-root{{color-scheme:dark;--surface-0:#111;--surface-1:#191919;--border:#2e2e2e;--text-primary:#efefef;--text-secondary:#9c9c9c;--series-1:#338ced}}}}
*{{box-sizing:border-box}} body{{margin:0}}
.viz-root{{background:var(--surface-0);color:var(--text-primary);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh;padding:32px 16px}}
main{{max-width:1120px;margin:0 auto}} h1{{font-size:28px;margin:0 0 4px}} h2{{font-size:20px;margin:40px 0 12px}} h3{{font-size:14px;margin:0 0 8px;color:var(--text-secondary);font-weight:600}}
.muted,small{{color:var(--text-secondary)}} .sub{{color:var(--text-secondary);margin-bottom:24px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}}
.tile,.card,.panel{{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;padding:16px}}
.num{{font-size:30px;font-weight:700;font-variant-numeric:tabular-nums}} .lab{{color:var(--text-secondary);font-size:13px}}
.medals{{display:flex;flex-wrap:wrap;gap:24px;align-items:center;margin-top:16px}} .medals b{{font-size:22px;margin:0 4px}}
.m{{display:inline-flex;width:22px;height:22px;border-radius:50%;align-items:center;justify-content:center;font-size:12px;font-weight:700;color:#fff}}
.m.g{{background:var(--gold)}} .m.s{{background:var(--silver)}} .m.b{{background:var(--bronze)}}
.grid3{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}} td,th{{padding:5px 6px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}}
.card td{{border:none;padding:3px 4px}} .card tr.first td{{font-weight:700}} .rk{{width:20px;color:var(--text-secondary)}} .v{{text-align:right;white-space:nowrap}} .c{{text-align:center}}
th{{font-size:12px;color:var(--text-secondary);font-weight:600;cursor:pointer;user-select:none;white-space:nowrap}}
.scroll{{overflow-x:auto}} svg{{width:100%;max-width:720px;height:auto;display:block}}
.ax{{font-size:11px;fill:var(--text-secondary)}} .val{{font-size:11px;fill:var(--text-primary)}} .grid{{stroke:var(--border)}} .base{{stroke:var(--text-secondary);stroke-width:1}}
.bar:hover path{{opacity:.8}} #tip{{position:fixed;pointer-events:none;background:var(--text-primary);color:var(--surface-1);padding:4px 8px;border-radius:6px;font-size:12px;display:none}}
details summary{{cursor:pointer;color:var(--text-secondary);margin-top:8px}} .note li{{margin:4px 0;color:var(--text-secondary)}}
</style></head><body><div class="viz-root"><main>
<h1>КСОТ «Центуріон» — підсумки сезону 2026</h1>
<div class="sub">Полтава · за протоколами events.orienteering.org.ua · станом на 22.12.2026</div>
<div class="tiles">{tiles()}</div>
{medals}
<h2>Активність по місяцях</h2>
<div class="panel">{chart}
<details><summary>Таблиця</summary><div class="scroll"><table><tr>{"".join(f"<th>{l}</th>" for _,l in months)}</tr><tr>{montable}</tr></table></div></details></div>
<h2>Найкращі за номінаціями</h2>
<div class="grid3">{noms}</div>
<h2>Лідери за віковими категоріями</h2>
<div class="panel scroll"><table><tr><th>Категорія</th><th>Спортсменів</th><th>Найбільше призових місць</th><th>Найкраще сер. відносне місце (≥5 фінішів)</th></tr>{cats}</table>
<div class="muted" style="margin-top:8px">Для {S["cats"].get("?",0)} спортсменів рік народження в протоколах не вказано — їх у категоріях немає.</div></div>
<h2>Призові місця на Чемпіонатах і Кубках України</h2>
<div class="panel scroll"><table><tr><th>Дата</th><th>Спортсмен</th><th>Група</th><th>Місце</th><th>Фінішерів у групі</th><th>Змагання</th></tr>{big}</table></div>
<h2>Усі спортсмени</h2>
<div class="panel scroll"><table id="ath"><thead><tr><th>Спортсмен</th><th>Рік</th><th>Стартів</th><th>Змагань</th><th>Фінішів</th><th>1-х</th><th>Призових</th><th>Км</th><th>Час</th><th>Відн. місце</th><th>% від переможця</th><th>Групи</th></tr></thead><tbody>{ath}</tbody></table>
<div class="muted" style="margin-top:8px">Клік по заголовку — сортування.</div></div>
<h2>Як рахувалось</h2>
<ul class="note">
<li><b>Відносне місце</b> = (місце − 1) / (фінішерів − 1): 0 — перше, 1 — останнє серед фінішерів. Середнє — лише для тих, хто має ≥ 8 фінішів (у категоріях ≥ 5).</li>
<li><b>% від переможця</b> — час спортсмена відносно часу переможця групи (100% = переміг).</li>
<li><b>Втрати</b> — сума різниць між часом спортсмена й найкращим часом у групі на кожному перегоні; показує, скільки часу «з'їли» помилки й повільні ділянки.</li>
<li><b>Прогрес</b> — наскільки покращилось середнє відносне місце в другій половині сезону порівняно з першою.</li>
<li><b>Кілометраж</b> — сума довжин дистанцій за протоколами для фінішованих стартів; змагання в приміщеннях (31.01, 14–15.02, 21–22.02 ЧУ) у кілометраж не входять.</li>
<li>Враховано старти під «Центуріоном» та під регіоном/школою, знайдені за ПІБ; однофамільців відсіяно. Не охоплено результати, опубліковані лише поза сайтом.</li>
</ul></main><div id="tip"></div></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.bar').forEach(b=>{{b.addEventListener('mousemove',ev=>{{tip.textContent=b.dataset.tip;tip.style.display='block';tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY-28)+'px'}});b.addEventListener('mouseleave',()=>tip.style.display='none')}});
const t=document.getElementById('ath');
t.querySelectorAll('th').forEach((th,i)=>th.addEventListener('click',()=>{{const tb=t.tBodies[0];const rows=[...tb.rows];const asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';
const val=r=>{{const s=r.cells[i].textContent.trim();const n=parseFloat(s.replace(':',''));return s===''?null:(/^[\\d.:]+$/.test(s)?(s.includes(':')?s.split(':').reduce((a,x)=>a*60+ +x,0):n):s)}};
rows.sort((a,b)=>{{const x=val(a),y=val(b);if(x===null)return 1;if(y===null)return -1;return (typeof x==='number'?x-y:String(x).localeCompare(y,'uk'))*(asc?1:-1)}});rows.forEach(r=>tb.appendChild(r))}}));
</script></body></html>'''
open('data/out/Centurion_2026_pidsumky.html','w',encoding='utf-8').write(page); print('ok',len(page))
