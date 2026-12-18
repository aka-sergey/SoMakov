"""Local deterministic planner. Normalize intent in the conversation first."""
import copy,argparse,hashlib,json,math,sys
from pathlib import Path
from fractions import Fraction

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'cinematographer/scripts'))
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'mechanism-analyst/scripts'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'seecode/scripts'))
from workflow import decision,baseline
from analysis_gate import infer,roles,analyze,visual_inputs
from interview import tailor,followups
from blocking import Need,Restage,prepare,pixels,useful,choose,CATALOG

ROUTES={
 'explain':('graphics','context / working relationship / visible change / consequence','viewer can predict a change'),
 'sell':('product-studio','in use / benefit / detail / hero','silhouette'),
 'assemble':('construction','whole / prerequisites / connection / complete','one insertion'),
 'inside':('teardown','whole / open / isolate / restore','one section'),
 'motion':('machine','input / movement / outcome / repeat','one cycle'),
 'contact':('motion-lab','approach / contact / settle / release','three poses'),
 'space':('construction','entrance / floor / section / route','aligned floors'),
 'compare':('product-studio','baseline / change / matched comparison','same angle'),
 'process':('factory','input / path / bottleneck / outcome','trace one item'),
 'science':('anima','scale / observation / mechanism / consequence','one verified claim'),
 'scale':('cinema','whole / shared anchor / detail / scale reference','two-sided match'),
 'story':('screenwriter','goal / obstacle / action / outcome','blocking'),
 'logic':('seecode','trigger / state / action / result','one state change'),
 'technical':('anatomy','orientation / layers / callout / answer','one label'),
 'edit':('editor','inspect / adjust / verify','one cut')}
OUTPUTS={'site','html','video','both','plan','still'}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
# Every new deliverable or user change has its own interview, including one-word edits.
QUESTIONS = {
    'purpose': 'На какой вопрос зритель должен ответить? Что легко перепутать?',
    'audience': 'Кто это увидит, где и насколько зритель знаком с темой?',
    'scope': 'Какой исходник берём, что меняем и что точно сохраняем?',
    'output': 'Что сдаём, в каком формате, размере и длительности? Нужны исходники?',
    'look': 'Как это должно выглядеть? Что взять за образец и чего избегать?',
    'camera': 'Кто решает, как снять каждую сцену? Можно сочетать режимы, задать приёмы по сценам или описать их своими словами.',
    'action': 'Какие моменты показать по порядку, где замедлиться и чем закончить?',
    'sources': 'С какими документами или замерами сверяемся? Где допустима условность?',
    'labels': 'Какие надписи, язык, фирменные элементы и обозначения нужны?',
    'audio': 'Как поступить с голосом, музыкой, звуками и субтитрами?',
    'limits': 'Что ограничивает срок, затраты, оборудование и использование материалов?',
    'success': 'По какому признаку вы примете результат? Какой момент критичен?',
    'blender': 'Использовать Blender?'
}
CHOICES={'yes':'Да','no':'Нет','auto':'Реши сам'}
def present(x):
    return isinstance(x,str) and bool(x.strip())

def stop(missing,why='intake'):
    return dict(state='ask',reason=why,missing=missing,calls=0,external_calls=0,
                load=[],frame_count=0,production_allowed=False,
                questionnaire=[dict(id=k,title=q,**({'options':list(CHOICES.values())}
                    if k=='blender' else {'options':['Доверяю оператору','Выбираем вместе','Задаю сам по сценам','Часть сцен задам сам']} if k=='camera' else {})) for k,q in QUESTIONS.items()])
def clarify(b,questions,missing=None):
    intake=copy.deepcopy(b['intake'])
    return dict(state='clarify',request_id=intake['request_id'],intake=intake,discovery=copy.deepcopy(b.get('discovery',{})),
                user_gaps=copy.deepcopy(b.get('user_gaps',[])),critical_gaps=list(questions),questions=list(questions)[:3],missing=missing or [],
                calls=0,external_calls=0,load=[],frame_count=0,production_allowed=False)

def interview(b,old):
    i=b.get('intake')
    if not isinstance(i,dict):return stop(['intake'])
    req=i.get('request_id')
    if not useful(req) or req!=i.get('asked_for') or req!=i.get('answered_for'):
        return stop(['new_interview'],'unanswered_or_stale')
    if not present(i.get('response')):return stop(['response'])
    if old and old.get('blocked_request_id')==req:
        return stop(['new_interview'],'reused_request')
    if old and old.get('state')=='ask' and old.get('request_id') and old['request_id']!=req:
        return stop(['new_interview'],'wrong_reply')
    if old and old.get('request_id')==req:
        if old.get('state') in ('plan','preview','final'):
            return stop(['new_interview'],'reused_request')
        if old.get('state') in ('clarify','develop','offer','diagram'):
            b['discovery']={**old.get('discovery',{}),**b.get('discovery',{})}
            if 'critical_gaps' not in b:b['critical_gaps']=old.get('user_gaps',[])
            prev=old['intake']
            if isinstance(i.get('answers',{}),dict):
                i['answers']={**prev.get('answers',{}),**i.get('answers',{})}
            if 'blender' in prev:i.setdefault('blender',prev['blender'])
    a=i.get('answers')
    if not isinstance(a,dict):a={};i['answers']=a
    gaps=b.get('critical_gaps') or []
    if not isinstance(gaps,list):gaps=[str(gaps)]
    gaps=[q.strip() for q in gaps if present(q)]
    b['user_gaps']=gaps[:]
    gaps.extend(q for q in followups(b) if q not in gaps)
    if not useful(i['response']):gaps.append('Уточните, что зритель должен суметь показать после просмотра.')
    missing=[k for k in QUESTIONS if k!='blender' and not useful(a.get(k))]
    if not isinstance(i.get('blender'),str) or i.get('blender') not in CHOICES:missing.append('blender')
    if gaps:return clarify(b,gaps,missing)
    if missing:
        questions=[QUESTIONS[k] for k in missing]
        if 'purpose' in missing and useful(a.get('audience')):
            questions=['Что должен уметь зритель после просмотра — проследить путь, объяснить причину или повторить действие?']
        return clarify(b,questions,missing)
    return None

def blender_plan(d):
    mode=d['intake']['blender']
    if d['output']=='plan' or d.get('stage')=='eco':return 'plan_only'
    if mode=='no':return 'excluded'
    if mode=='yes':return 'required'
    if d.get('native') in ('machine','teardown-kit'):return 'other'
    # The assistant records the reason when the user explicitly delegates.
    if d.get('native')=='blender' or d.get('auto_blender') is True:return 'selected'
    return 'other'

def scene_options(b):
    labels={m['name']:m for m in CATALOG}
    result=[]
    defaults={'path':['Wide','Follow'],'origin':['Wide','ThreeQuarter'],'inside':['ThreeQuarter','Close-up'],
              'orientation':['Wide','OrbitHold'],'scale':['PushInHold','MacroDive'],'order':['Static','TopDown'],
              'contact':['Profile','Close-up'],'data':['TopDown','Static'],'reaction':['OverShoulder','Close-up'],
              'detail':['Close-up','Static'],'change':['Static','Profile'],'contrast':['Static','Wide']}
    for shot in (b.get('shots') or []):
        if not isinstance(shot,dict) or not useful(shot.get('id')):continue
        cp=shot.get('camera_plan') or {}
        if not isinstance(cp,dict):continue
        choices=[]
        for item in (cp.get('alternatives') or defaults.get(cp.get('intent',b.get('goal')),['Static','ThreeQuarter'])):
            item=item if isinstance(item,dict) else {'move':item}
            key=choose(item.get('move'))
            if key is None:continue
            move=labels[key]
            if b.get('output')=='still' and int(move['id'])>10 and key!='Dutch':continue
            choices.append(dict(id=move['id'],move=key,title=move['ru'],gain=item.get('gain',move['purpose']),loss=item.get('loss',move['risk'])))
        result.append(dict(id=shot['id'],scene=shot.get('title') or shot.get('visual') or shot['id'],choices=choices,
                       free_entry=True,delegate='Оставляю оператору'))
    return result

def route(b,old=None):
    old=old or {}
    result=_route(b,old)
    if result['state']=='ask':
        closed=old.get('request_id') if old.get('state') in ('plan','preview','final') else old.get('blocked_request_id')
        if closed:result['blocked_request_id']=closed
    if (result['state']=='clarify' and result['request_id']==old.get('request_id')
            and 'workflow' not in result):
        if old.get('state')=='diagram':
            result['workflow']=dict(request_id=result['request_id'],choice='show')
        elif old.get('workflow'):
            result['workflow']=old['workflow']
    if result['state'] in ('ask','clarify','offer','diagram','develop') and baseline(old):
        result['baseline']=baseline(old)
    return result

def _route(b,old):
    require(isinstance(b,dict),'brief must be an object')
    b=copy.deepcopy(b)
    denied=interview(b,old)
    if denied is not None:
        if denied['state']=='ask':denied['questionnaire']=tailor(b,denied['questionnaire'])
        if denied['state']=='ask' or QUESTIONS['camera'] in denied.get('questions',[]):
            denied['scene_menu']=scene_options(b)
        if denied['state']=='ask' and isinstance(b.get('intake'),dict) and useful(b['intake'].get('request_id')) and denied['reason']!='reused_request':
            denied['request_id']=b['intake']['request_id']
        return denied
    d=dict(b)
    if d.get('delegate') and not d.get('goal') and infer(d)=='mechanism':d['goal']='explain'
    missing=[]
    for field in ('subject','goal','output'):
        if not str(d.get(field) or '').strip():
            if d.get('delegate') is True and field!='subject':
                d[field]=('sell' if d.get('social') else 'story') if field=='goal' else ('video' if d.get('social') else 'html')
            else:missing.append(field)
    if missing:return clarify(b,[{'subject':'Какой объект показываем?', 'output':QUESTIONS['output'],'goal':QUESTIONS['purpose']}[k] for k in missing],missing)
    require(isinstance(d['subject'],str) and d['goal'] in ROUTES and d['output'] in OUTPUTS,'invalid subject, goal or output')
    d.setdefault('stage','eco')
    require(d['stage'] in ('eco','preview','final'),'bad stage')
    if d['output']=='plan':d['stage']='eco'
    d['critical_gaps']=[]
    if d.get('cause_status') in ('unknown','unverified') and d.get('claims_cause') is True:
        return clarify(d,['Причина не подтверждена. Показать наблюдаемую последовательность или указать источник причины?'])
    if d.get('cause_status')=='illustrative' and not useful(d.get('model_label') or (d['mechanism'].get('label') if isinstance(d.get('mechanism'),dict) else None)):
        return clarify(d,['Как в самом материале обозначить условность модели?'])
    d.setdefault('discovery',{})
    task=infer(d)
    pending,choice=decision(d,old,task,blender_plan(d),digest)
    if pending is not None:return pending
    result=_plan(d,baseline(old),task)
    result['workflow']=choice
    return result

def _plan(d,prev,task):
    goal=d['goal'];primary,beats,proof=ROUTES[goal]
    causal=task=='mechanism'
    domain=roles(d)
    def develop(issues):
        # Problems owned by the crew. Never bounce missing research/geometry to a novice.
        intake=copy.deepcopy(d['intake'])
        pending=['researcher','mechanism-analyst','screenwriter','cinematographer'] if causal else ['screenwriter','cinematographer']
        return dict(state='develop',policy='4.4',request_id=intake['request_id'],intake=intake,
             intake_hash=digest(intake),discovery=copy.deepcopy(d.get('discovery',{})),intent_type=task,
             internal_work=issues,load=pending,planned_modules=pending,production_allowed=False,
             blender_choice=intake['blender'],blender_status='plan_only',frame_count=0,external_calls=0,calls=0,
             questions=[],critical_gaps=[])
    issues,cards=analyze(d)
    if issues:return develop(issues)
    needs=d.get('needs',[])
    allowed={'sources':'researcher','photos':'studio-3d','cad':'cad','urdf':'cad','assembly':'construction','character':'motion-lab','physics':'motion-lab','camera':'cinema','audio':'cinema','grade':'cinema','product':'product-studio','lighting':'studio-3d','performance':'graphics','cutaway':'teardown','biology':'anima','mechanism':'machine','microscopy':'cinema'}
    require(isinstance(needs,list) and all(t in allowed for t in needs),'unknown need')
    # A single apparatus is not a factory. Optical scale alone is not biology.
    if 'mechanism' in needs and goal in ('process','science','inside','scale'):
        primary='machine'
        beats='input / internal path / visible change / separate outputs'
        proof='one active flow or mechanical state'
    elif goal=='science' and 'microscopy' in needs and 'biology' not in needs:
        primary='cinema'
    evidence=d.get('evidence_kind')
    if domain:
        primary=domain[0]
        beats='establish reference / observe event / rule out alternative / answer'
        proof=d.get('takeaway') or proof
    elif goal=='science' and 'biology' not in needs and 'mechanism' not in needs:
        primary='graphics'
    if causal:
        proof=d['mechanism']['test']
        beats='question / context / interaction / competing explanation / consequence / prediction'
        d['takeaway']=d['mechanism']['answer']
    if d['output']=='still':
        d['fps']=1
        d['seconds']=1
    engine=blender_plan(d)
    if engine in ('required','selected'):d['native']='blender'
    elif d.get('native')=='blender':d.pop('native')
    native=d.get('native')
    if native:
        require(native in ['teardown-kit','machine','blender'],'unknown native runtime')
        override={'teardown-kit':'teardown','machine':'machine','blender':'studio-3d'}[native]
    else: override=primary
    video=d['output'] in ('video','both')
    working=d['stage']!='eco'
    helpers=[override,primary]+domain+[allowed[k] for k in needs]
    if causal:helpers+=['researcher','mechanism-analyst','screenwriter']
    if task in ('sequence','procedure','compare') and not d.get('has_script'):helpers+=['screenwriter']
    if set([evidence]+d.get('evidence_kinds',[])).intersection(('wildlife','biology','ecology','anatomical','orbit','field','feedback','transport')) or d.get('factual') is True:
        helpers+=['researcher']
    if d['output'] in ('site','html','both') and (causal or engine in ('required','selected')):helpers+=['graphics']
    if engine=='excluded':
        # Studio can also stage a non-Blender model, but never silently add it here.
        helpers=[mod for mod in helpers if mod!='studio-3d']
        if 'photos' in needs or 'lighting' in needs:helpers.append('graphics')
    if video and goal!='edit' and not d.get('has_script'):helpers+=['screenwriter']
    if working and video: helpers+=['producer','editor']
    helpers+=['cinematographer']
    if working: helpers+=['visual-qa']
    if working and d.get('output')!='still':helpers+=['cinema']
    if not working: helpers=[k for k in ('researcher','mechanism-analyst','screenwriter','cinematographer') if k in helpers]
    if 'microscopy' in needs and 'researcher' not in helpers:
        helpers.append('researcher')
    order=['researcher','mechanism-analyst','screenwriter','cinematographer','producer','cad','construction','machine','teardown',
           'factory','anima','anatomy','motion-lab','seecode','product-studio','studio-3d',
           'graphics','cinema','editor','visual-qa']
    helpers=[h for h in order if h in helpers]
    shots=d.get('shots',[])
    require(isinstance(shots,list),'bad shots')
    d.setdefault('fps',24)
    if causal and not shots and working:return develop(['Разложите доказательство по сценам с привязкой к реальным участникам.'])
    if working or shots:
        try:shots=prepare(d)
        except Restage as e:return develop(e.questions)
        except Need as e:return clarify(d,e.questions)
    if causal and shots:
        issues,cards=analyze(d,shots)
        if issues:return develop(issues)
    dependencies=visual_inputs(cards)
    files=d.get('assets',{})
    require(isinstance(files,dict),'assets should map IDs to content fingerprints')
    base={k:d.get(k) for k in ('subject','revision','geometry','native','facts','scene_sha256')}
    base['renderer_policy']=engine
    scene_hash=digest(base)
    fmt=d.get('format','9:16' if d.get('social') else '16:9')
    require(fmt in ('9:16','16:9','1:1'),'format')
    look=digest([scene_hash,goal,d.get('style'),d.get('camera'),fmt,d.get('fps',24),d.get('direction'),d.get('audience'),d.get('spaces'),d.get('events'),d['stage'],needs])
    hashes={}
    edges={}
    total=Fraction()
    fps=d.get('fps',24)
    require(type(fps)==int and 1<=fps<=120,'fps')
    for s in shots:
        require(isinstance(s,dict),'bad shot')
        key=s.get('id')
        require(isinstance(key,str) and key.strip() and key not in hashes,'missing or duplicate shot id')
        require(isinstance(s.get('visual'),str) and s['visual'].strip(),'shot needs visual')
        length=Fraction(str(s['seconds']))
        require(length*fps>=1,'short shot')
        total+=length
        used=s.get('assets',list(files))
        require(isinstance(used,list) and all(k in files for k in used),'unresolved asset')
        hashes[key]=digest([look,pixels(s),dependencies.get(key),{k:files[k] for k in used}])
        track=s['camera_plan'].get('camera')
        if track:edges[key]=[track[:2],track[-2:]]
    # Neighbours at a cut are independent. Continuous joins depend on boundary conditions.
    for left,right in zip(shots,shots[1:]):
        if right['camera_plan']['transition_in']=='continue' and edges:
            x,y=left['id'],right['id']
            hashes[x]=digest([hashes[x],edges[y][0]])
            hashes[y]=digest([hashes[y],edges[x][1]])
    seconds=d.get('seconds',float(total) if shots else 15)
    require(isinstance(seconds,(int,float)) and math.isfinite(seconds) and seconds>0,'duration')
    require(not shots or total==Fraction(str(seconds)),'duration mismatch')
    camera_answer=digest(d['intake']['answers']['camera'])
    camera_hash=digest([d.get('camera'),d.get('spaces'),[[s['id'],s['camera_plan'].get('camera'),s['camera_plan'].get('spaces')] for s in shots]])
    if (working and prev.get('camera_hash')==camera_hash and prev.get('camera_answer_hash')!=camera_answer
        and not useful(d.get('camera_equivalence'))):
        return clarify(d,['Новое указание оставляет прежнюю траекторию. Какое видимое изменение нужно или почему постановка эквивалентна?'])
    intent_hash=digest([task,d.get('evidence_kind'),d.get('evidence_kinds'),{k:d['intake']['answers'].get(k) for k in
            ('purpose','audience','scope','action','sources','success')}])
    staging_hash=digest([hashes,task,d.get('mechanism'),d.get('facts'),d.get('scope_note')])
    if (working and prev.get('intent_hash') and prev['intent_hash']!=intent_hash
            and prev.get('staging_hash')==staging_hash and not useful(d.get('intent_equivalence'))):
        return develop(['Смысл ответа изменился, постановка осталась прежней. Сопоставьте признак с новым вопросом или запишите обоснованную intent_equivalence.'])
    changed=[k for k in hashes if hashes[k]!=prev.get('shot_hashes',{}).get(k)]
    retired=sorted(set(prev.get('shot_hashes',{}))-set(hashes))
    master=digest([look,seconds,d.get('mechanism',{}).get('label'),d.get('fx'),d.get('overlays'),files,list(hashes.items()),fmt,fps,d.get('audio'),d.get('grade'),d.get('cues'),d.get('output'),d.get('stage')])
    blocked=bool(d.get('critical_gaps'))
    result={'state': 'clarify' if blocked else ('plan' if not working else d['stage']),
            'takeaway':d.get('takeaway',''),'treatment':beats,'proof':proof,'delivery':d['output'],
            'primary':override,'load':list(dict.fromkeys(helpers)) if not blocked else [],
            'critical_gaps':d.get('critical_gaps',[]),'scene_hash':scene_hash,
            'shot_hashes':hashes,'master_hash':master,'refresh':changed,'retire':retired,
            'reuse_geometry':prev.get('scene_hash')==scene_hash,
            'reassemble':prev.get('master_hash')!=master,'external_calls':0,
            'frame_count':round(total*fps) if working and not blocked and shots else 0}
    if video or shots:
        result['timeline']={'title':d['subject'],'format':fmt,'fps':fps,'seconds':seconds,'shots':shots}
        for key in ('camera','spaces','cues','grade','overlays','fx','events'):
            if key in d: result['timeline'][key]=d[key]
    # A route is a proposal. Only the separate run log records actual work.
    result.update(request_id=d['intake']['request_id'],intake_hash=digest(d['intake']),
                  camera_answer_hash=camera_answer,camera_hash=camera_hash,camera_equivalence=d.get('camera_equivalence'),
                  evidence_kind=evidence,content_module=primary,
                  operator=[dict(id=q['id'],**{k:q['camera_plan'][k] for k in ('move','control','owner','executor','reason')}) for q in shots],
                  policy='4.4',intent_hash=intent_hash,staging_hash=staging_hash,intent_type=task,intent_equivalence=d.get('intent_equivalence'),production_allowed=working and not blocked,
                  blender_choice=d['intake']['blender'],blender_status=engine,
                  execution_log=[],planned_modules=list(result['load']))
    if d.get('scene_sha256'):result['scene_sha256']=d['scene_sha256']
    if causal:
        result.update(mechanism=copy.deepcopy(d['mechanism']),witnesses=cards,
            review_hash=digest([d['mechanism'],cards,master]),
            visual_proof='pending' if working else 'plan_only')
    result['route_notes']=explain_route(d,result)
    return result
def explain_route(d,result):
    details={
        'researcher':'Сверить факты, масштаб и ограничения с источниками или заданной моделью.',
        'mechanism-analyst':'Проверить звенья объяснения и исключить альтернативное прочтение.',
        'screenwriter':'Объяснить переходы в нужном порядке, согласовать время и повторы.',
        'cinematographer':'К каждому признаку подобрать читаемый ракурс и независимый ориентир.',
        'studio-3d':'Проверить геометрию, затем применить постановку и подтвердить результат в Blender.' if result['blender_status'] in ('required','selected') else 'Проверить геометрию и материалы.',
        'cinema':'Скомпилировать ключи камеры, проверить стыки, оптику и результат.',
        'visual-qa':'Открыть конкретный файл и проверить, виден ли признак. Отделить оценку от ответа зрителя.',
        'producer':'Проверить объём работы, ресурсы и допустимые расходы.',
        'editor':'Проверить итоговый темп, переходы и совпадение со шкалой событий.',
        'graphics':'Проверить читаемость в целевой проекции, размер кадра и взаимодействие.',
        'anima':'Привязать строение и наблюдаемый процесс к нужному виду и масштабу.',
        'motion-lab':'Согласовать движение, опоры и взаимодействие объектов.',
        'seecode':'Сопоставить действие со сменой состояния по реальным правилам.',
        'machine':'Проверить рабочую пару, направления движения и передаваемое действие.',
        'teardown':'Открыть скрытый участок и сохранить внешние ориентиры.',
        'cad':'Уточнить размеры и ограничения модели.',
        'construction':'Проверить пространственные связи и порядок сборки.',
        'factory':'Проследить единицу потока и развилки.',
        'product-studio':'Сопоставить варианты при общих условиях.',
        'anatomy':'Выделить структуру в технической иллюстрации.'}
    return [dict(module=k,task=details[k],status='planned') for k in result['load']]
def main():
    a=argparse.ArgumentParser()
    a.add_argument('brief',type=Path);a.add_argument('new',type=Path);a.add_argument('--previous',type=Path)
    p=a.parse_args();read=lambda f:json.loads(f.read_text(encoding='utf-8'))
    r=route(read(p.brief),read(p.previous) if p.previous else None)
    data=json.dumps(r,ensure_ascii=False,allow_nan=False,indent=2)
    with p.new.open('x',encoding='utf-8') as fp:fp.write(data+'\n')
    print(json.dumps({k:r[k] for k in ('state','missing','primary','load','frame_count','refresh','reassemble','request_id','blender_status','production_allowed','internal_work','questions','options','diagram','diagram_hash') if k in r},ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,KeyError,OSError,ZeroDivisionError,AttributeError) as e:sys.exit(str(e))
