import json,csv,os
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
D=json.load(open('data/out/centurion_2026.json',encoding='utf-8'))
SHEETS=[
 ('Спортсмени','athletes',[('athlete','Спортсмен'),('birth_year','Рік нар.'),('starts','Стартів'),('starts_with_club','З них під «Центуріоном»'),('events','Змагань'),('finishes','Фінішів'),('dnf_mp','Зняття (MP/DNF/OVT)'),('wins','1-х місць'),('podiums','Призових (1–3)'),('km_total','Км усього (стартовано)'),('km_finished','Км (фініш)'),('time_total','Час на дистанції'),('avg_place_rel','Сер. відносне місце (0=перше)'),('avg_pct_of_winner','Сер. % від часу переможця'),('groups','Групи'),('with_splits','Стартів зі сплітами'),('relay_legs','Етапів естафет'),('first','Перший старт'),('last','Останній старт')]),
 ('Старти','starts',[('day','Дата'),('event_id','ID'),('event','Змагання'),('region','Регіон'),('discipline','Дисципліна'),('athlete','Спортсмен'),('birth_year','Рік нар.'),('group','Група'),('length_km','Довжина, км'),('kp','КП'),('bib','Номер'),('time','Час'),('status','Статус'),('place','Місце'),('group_size','Учасників у групі'),('group_finishers','Фінішувало'),('place_rel','Відн. місце (0..1)'),('winner','Час переможця'),('behind','Відставання'),('pct_of_winner','% від переможця'),('pace_min_km','Темп, хв/км'),('n_legs','Перегонів'),('legs_best','Найкращих перегонів'),('avg_leg_place','Сер. місце на перегоні'),('loss_vs_best_sec','Втрати vs найкращі перегони, с'),('loss_pct','Втрати, % часу'),('club_in_protocol','Клуб у протоколі'),('flag','Примітка'),('source_file','Протокол'),('split_file','Файл сплітів'),('raw','Рядок протоколу')]),
 ('Спліти','legs',[('day','Дата'),('event_id','ID'),('event','Змагання'),('athlete','Спортсмен'),('group','Група'),('leg_no','№ перегону'),('control','КП (код)'),('leg_time','Час перегону'),('leg_sec','Перегін, с'),('leg_place','Місце на перегоні'),('cum_time','Накопичений час'),('cum_place','Місце після КП'),('best_leg','Найкращий у групі'),('loss_sec','Втрата, с'),('split_file','Файл')]),
 ('Естафети','relays',[('day','Дата'),('event_id','ID'),('event','Змагання'),('group','Група'),('length_km','Довжина, км'),('kp','КП'),('team','Команда'),('team_place','Місце команди'),('leg','Етап'),('athlete','Спортсмен'),('birth_year','Рік нар.'),('leg_time','Час етапу'),('team_time','Час команди'),('member_centurion','Клуб у протоколі'),('source_file','Протокол')]),
 ('Командний залік','teams',[('day','Дата'),('event_id','ID'),('event','Змагання'),('label','Протокол'),('team','Команда'),('place','Місце'),('numbers','Очки / числа з рядка'),('file','Файл')]),
 ('Відсіяні однофамільці','dropped',[('day','Дата'),('event_id','ID'),('event','Змагання'),('athlete','Спортсмен'),('group','Група'),('time','Час/статус'),('reason','Чому відсіяно'),('source_file','Протокол'),('raw','Рядок протоколу')]),
 ('Змагання','events',[('date','Дата'),('event_id','ID'),('event','Змагання'),('region','Регіон'),('organizer','Організатор'),('athletes','Спортсменів клубу'),('starts','Стартів'),('wins','1-х місць'),('podiums','Призових'),('url','Посилання')]),
]
wb=Workbook(); wb.remove(wb.active)
os.makedirs('data/out/csv',exist_ok=True)
hdr=PatternFill('solid',fgColor='DDE6F0')
for title,key,cols in SHEETS:
    ws=wb.create_sheet(title); ws.append([c[1] for c in cols])
    for c in ws[1]: c.font=Font(bold=True); c.fill=hdr; c.alignment=Alignment(wrap_text=True,vertical='top')
    for r in D[key]: ws.append([r.get(k) for k,_ in cols])
    ws.freeze_panes='B2' if key!='legs' else 'E2'; ws.auto_filter.ref=ws.dimensions
    for i,(k,h) in enumerate(cols,1):
        w=max([len(str(h))]+[len(str(r.get(k) or '')) for r in D[key][:300]])
        ws.column_dimensions[get_column_letter(i)].width=min(max(8,w+2),48)
    with open(f'data/out/csv/{key}.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';'); w.writerow([c[1] for c in cols])
        for r in D[key]: w.writerow([r.get(k) for k,_ in cols])
ws=wb.create_sheet('Про дані')
notes=["Джерело: events.orienteering.org.ua — усі змагання 2026 року з опублікованими на сайті протоколами (PDF/HTM). Зібрано 22.12.2026.",
"Клуб у протоколах: «КСОТ Центуріон», «Центуріон_1..4», «ЦЕНТУРІОН-1», команди естафет «Ц1..Ц21», «Цент8».",
"«Клуб у протоколі = ні (за ПІБ)»: спортсмен зі складу клубу виступав під регіоном («Полтавська»), школою (ЗОШ_30/33/34) тощо; знайдено за прізвищем та ім'ям (з перевіркою року народження, якщо він є).",
"Відн. місце = (місце−1)/(фінішувало−1): 0 — перше місце, 1 — останнє серед фінішерів.",
"Втрати vs найкращі перегони — сума (перегін − найкращий перегін у групі) за всіма перегонами; грубий показник помилок.",
"Змагання в приміщеннях у кілометраж не входять (позначка «приміщення — не в кілометражі» в колонці «Примітка»).",
"Не охоплено: результати, опубліковані лише на зовнішніх ресурсах (Google Drive, event-o.tech, o-results.online, livelox), та змагання без результатів на сайті.",
"Однофамільці: старти «за ПІБ» відсіяно, якщо в протоколі інша дата народження, інший клуб/місто (Вертикаль, О-Компас, Хорол, Кременчук, В.Рублівка, Кіровоградська) або явна невідповідність; перелік — на аркуші «Відсіяні однофамільці». Дві різні Фурман Юлії (1997 і 2016) розведені окремо.",
"Підсумкові протоколи (сума днів, багатоборство) не дублюються у «Старти» — там лише окремі дні."]
for n in notes: ws.append([n])
ws.column_dimensions['A'].width=150
wb.save('data/out/Centurion_2026.xlsx'); print('ok')
