"""A structural check on the assistant's normalized account. No NLP oracle or fact certification."""
import copy,re
from collections import defaultdict

TASKS={'mechanism','sequence','observe','compare','procedure','story','edit'}
PROOFS={
    'map':('graphics',),'ui':('seecode',),'chart':('graphics',),'articulation':('anima','motion-lab'),
    'biology':('anima',),'contact':('motion-lab',),'apparatus':('machine',),'flow':('factory',),
    'reaction':('cinema',),'material':('cinema',),'section':('teardown',),'form':('motion-lab',),
    'wildlife':('anima','motion-lab'),'anatomical':('anima',),'ecology':('anima','graphics'),
    'transport':('motion-lab','graphics'),'field':('graphics','motion-lab'),'orbit':('motion-lab','graphics'),
    'feedback':('machine','graphics'),'algorithm':('seecode',),'timeline':('screenwriter','graphics'),
    'relationship':('screenwriter',),'geometry':('anatomy',),'behavior':('motion-lab',),
    'data':('graphics',),'abstract':('graphics',),'counterfactual':('screenwriter','graphics')}
MEANS={'relative_motion','deformation','state_change','field','cross_section','trace','measurement',
       'matched_comparison','mapping','performance','diagram','distribution','feedback','time_series'}
def has(t):
    return (isinstance(t,str) and any(c.isalnum() for c in t)
        and t.strip().casefold() not in {'none','n/a','tbd','unknown','todo','пример','не знаю','нет данных','потом','реши сам','...'})
def infer(d):
    # Explicit interpretation in conversation takes precedence over fallbacks.
    mode=d.get('intent_type')
    if mode is not None and mode not in TASKS:raise ValueError('unknown intent_type')
    if d.get('claims_cause') is True or 'mechanism' in d or d.get('goal')=='explain':return 'mechanism'
    answers=d['intake']['answers']
    purpose=' '.join(str(v or '') for v in [d.get('subject'),answers.get('purpose'),answers.get('success')]).casefold()
    causal=bool(re.search(r'\b(почему|зачем|отчего|механизм действия|что вызывает|что заставляет|за сч[её]т чего|как устроен\w*|как работает|как возникает|от чего зависит|каким образом|что происходит внутри|чем объясняется|благодаря чему|почему же|чем вызван\w*|what makes|what causes|what makes|why|how (does|do|can|it works)|causal|underlying mechanism)\b',purpose))
    if causal and not has(d.get('scope_note')):return 'mechanism'
    if mode:return mode
    if d.get('goal')=='science' and d.get('evidence_kind') not in ('map','chart','data'):return 'mechanism'
    return {'compare':'compare','process':'sequence','assemble':'procedure','story':'story','edit':'edit'}.get(d.get('goal'),'observe')

def roles(d):
    keys=list(filter(None,[d.get('evidence_kind')]))
    extra=d.get('evidence_kinds',[])
    if not isinstance(extra,list) or not all(isinstance(s,str) for s in extra):raise ValueError('invalid evidence_kinds')
    result=[]
    for k in keys+extra:
        if k not in PROOFS:raise ValueError('unknown evidence kind: '+str(k))
        result.extend(PROOFS[k])
    return list(dict.fromkeys(result))

def analyze(d,shots=None):
    """Return missing internal work, and the witness cards derived from deliberate visible actions."""
    issues=[];cards=[]
    if infer(d)!='mechanism':return issues,cards
    m=d.get('mechanism')
    if d.get('intent_type') not in ('mechanism',None):
        issues.append('Согласуйте intent_type с причинным вопросом. Для суженного наблюдения сохраните scope_note и снимите причинный вывод.')
    if not isinstance(m,dict):
        return ['Сформулируйте наблюдение, механизм и границы доказательства. Укажите проверяемое изменение в кадре.'],[]
    def fields(obj,keys,prefix):
        for k in keys.split():
            if not has(obj.get(k)):issues.append(prefix+' — '+k)
    fields(m,'question scope answer alternative test','Механизм')
    basis=m.get('basis')
    if basis not in ('sourced','model','hypothesis'):issues.append('Нужны источник или явно ограниченная модель.')
    if basis in ('hypothesis','model') and not has(m.get('label')):issues.append('Подпишите реконструкцию или гипотезу прямо в материале.')
    if d.get('cause_status')=='illustrative' and basis=='sourced':
        issues.append('Согласуйте статус модели и основания вывода.')
    if d.get('model_label') and d['model_label']!=m.get('label'):
        issues.append('Согласуйте видимую подпись модели с брифом.')
    if basis=='hypothesis' and d.get('claims_cause') is True:issues.append('Гипотеза не подтверждает причинное утверждение.')
    if d.get('cause_status') in ('unknown','unverified') and basis!='hypothesis':
        issues.append('Неизвестный механизм нельзя представить как установленный.')
    sources=m.get('sources')
    if not isinstance(sources,dict) or not sources:
        sources={};issues.append('Дайте основание для каждого перехода.')
    for k,src in sources.items():
        if not has(k) or not isinstance(src,dict):issues.append('Некорректная запись источника.');continue
        fields(src,'ref supports','Основание '+k)
        if src.get('status') not in ('checked','model','hypothesis'):issues.append('Статус проверки источника '+k)
    links=m.get('links')
    if not isinstance(links,list) or not links:return issues+['Не хватает самого взаимодействия между исходом и результатом.'],[]
    ids=set();bindings={} if shots is None else {s['id']:s for s in shots}
    for i,link in enumerate(links):
        if not isinstance(link,dict):
            issues.append('Опишите звено '+str(i+1));continue
        tag=link.get('id');head='Звено '+str(i+1)
        if not has(tag) or tag in ids:issues.append(head+' — нужен уникальный id'); continue
        ids.add(tag)
        fields(link,'before interaction after scale cue discriminator source shot',head)
        if not has(link.get('shot')) or not has(link.get('source')):continue
        a=link.get('actors')
        if not isinstance(a,list) or not a or not all(has(k) for k in a) or len(set(a))!=len(a):
            issues.append(head+' — определите наблюдаемые объекты или состояния.');continue
        ref=sources.get(link['source'])
        if not isinstance(ref,dict):issues.append(head+' — нет основания.')
        elif (basis=='sourced' and ref.get('status')!='checked') or (basis=='model' and ref.get('status')=='hypothesis'):
            issues.append(head+' — надёжность источника недостаточна для этого вывода.')
        method=link.get('show')
        if method not in MEANS:issues.append(head+' — камера сама по себе не доказывает механизм.');continue
        if method=='state_change' and not has(link.get('binding')):
            issues.append(head+' — укажите меняющееся свойство объекта или состояния.')
        bound=str(link.get('binding') or '').strip().casefold().lstrip('/')
        if bound in {'camera','move','dolly','dollyin','dollyout','zoom','zoomin','zoomout','pan','crop','pushinhold','macrodive','фокус','наезд','зум','ракурс','камера'}:
            issues.append(head+' — опишите изменение в самой сцене, отдельно от камеры.')
        if method=='relative_motion' and len(a)<2:issues.append(head+' — нужен объект и опора.')
        if len({str(link.get(k,'')).casefold().strip() for k in ('before','interaction','after')})<3:
            issues.append(head+' — покажите отличие взаимодействия от исходного состояния и результата.')
        if link.get('scale_change') and not has(link.get('bridge')):
            issues.append(head+' — соедините два масштаба общим ориентиром или объявленной сменой модели.')
        if link.get('time_change') and not has(link.get('time_label')):issues.append(head+' — укажите изменение времени.')
        if d.get('output') in ('site','html','both') and not all(has(link.get(k)) for k in ('action','reset')):
            issues.append(head+' — укажите действие зрителя и возврат к исходному состоянию.')
        card=copy.deepcopy(link)
        if shots is not None:
            sh=bindings.get(link['shot'])
            if sh is None:
                issues.append(head+' — доказывающая сцена удалена или не существует.');continue
            cp=sh['camera_plan']
            if not set(a)<=set(cp['anchors']):issues.append(head+' — участники взаимодействия отсутствуют среди ориентиров.')
            if cp.get('required_visible') is False:
                issues.append(head+' — привяжите свидетельство к плану, где оно действительно видно.')
            if d['output']=='still':
                card.update(region=cp['region'],reading_order=cp['reading_order'])
            else:
                start,stop=cp['interval_frames'];event=cp['event_frame']
                if stop-start<3 and method not in ('diagram','mapping','matched_comparison'):
                    issues.append(head+' — недостаточно кадров для наблюдения изменения.')
                card.update(interval_frames=[start,stop],event_frame=event)
            card['move']=cp['move']
        cards.append(card)
    contrast=m.get('contrast')
    if not isinstance(contrast,dict) or not all(has(contrast.get(k)) for k in ('change','prediction')):
        issues.append('Какое одно изменение позволило бы отличить альтернативу и какой результат ожидается?')
    elif contrast.get('shown') is True and not has(contrast.get('where')):
        issues.append('Укажите, где выполнено сравнение. Прогноз не равен проведённой пробе.')
    return list(dict.fromkeys(issues)),cards

def visual_inputs(cards):
    index=defaultdict(list)
    for c in cards:
        index[c['shot']].append({k:c[k] for k in
            ('actors','show','bridge','time_label','action','reset','before','interaction','after','binding') if k in c})
    return index
