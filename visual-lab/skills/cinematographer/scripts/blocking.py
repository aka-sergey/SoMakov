"""Translate a scene decision into a local trajectory. Never infer facts from the move."""
from fractions import Fraction
from copy import deepcopy
import re, math
from moves import compile_move,CATALOG,compatible_params,canonical_name
from vl_coverage import proposal,verify

def useful(x):
    return isinstance(x,str) and any(c.isalnum() for c in x) and x.strip().casefold() not in {
        'не знаю','хз','потом','unknown','tbd','idk','none','undefined','неизвестно','n/a?'}
class Need(Exception):
    def __init__(self,*questions):
        self.questions=list(questions)
        super().__init__(' '.join(questions))

class Restage(Need):pass

def choose(x):
    key=str(x).strip().lower().lstrip('/').strip()
    try:return canonical_name(x)
    except ValueError:pass
    return {'вести объект':'Follow','оставить общий вид':'Wide','общий план':'Wide','наезд':'DollyIn',
            'статично':'Static','без движения':'Static','камера неподвижна':'Static','облёт':'Orbit',
            'крупно':'Close-up','вид сверху':'TopDown','макро':'MacroDive','перевести фокус':'RackFocus'}.get(key)

def parse_selection(text,ids):
    # Deterministic shorthand, including a mixed short answer. Natural dialogue is normalized by Director.
    if not isinstance(text,str):return {}
    result={}
    if choose(text):return {i:choose(text) for i in ids}
    for line in re.split(r'[;\n]+',text):
        key,sep,move=line.strip().partition('=')
        if not sep:continue
        key=key.strip()
        if key not in ids: raise Need('Какая сцена соответствует обозначению '+key+'?')
        if key in result:raise Need('Какой из двух вариантов оставить для '+key+'?')
        if move.strip().casefold() in ('auto','реши сам','на тебе'):result[key]='auto'
        elif choose(move):result[key]=choose(move)
        else:raise Need('Как снять сцену '+key+'? Дайте название или опишите движение.')
    return result

def prepare(b):
    shots=deepcopy(b.get('shots',[]));static=b['output']=='still'
    defaults=b.get('cinematography',{})
    ids=[sh['id'] for sh in shots]
    if len(set(ids))!=len(ids) or any(not useful(k) for k in ids):raise ValueError('unique shot ids required')
    if 'scene_order' in defaults:
        order=defaults['scene_order']
        if not isinstance(order,list) or not order or len(order)!=len(set(order)) or set(order)-set(ids):
            raise Need('Какие сцены оставить и в каком порядке? Уточните номера или названия.')
        shots=[shots[ids.index(tag)] for tag in order]
        ids=order[:]
    phrase=b['intake']['answers']['camera']
    raw=parse_selection(phrase,ids)
    if not shots:raise Need('Какие события или области изображения необходимо различить?')
    if static and len(shots)!=1:raise Need('Для каждого неподвижного вида нужен отдельный лист. Какой ракурс основной?')
    fps=b['fps']; elapsed=Fraction()
    used_reveals=set()
    if b.get('camera') is not None and (raw or any(sh.get('camera_plan',{}).get('camera') or sh.get('camera_plan',{}).get('move') for sh in shots)):
        raise Need('Сохранить прежнюю общую траекторию или заменить её планами по сценам?')
    for index,sh in enumerate(shots):
        tag=sh['id'];cp=sh.get('camera_plan',{})
        if not isinstance(cp,dict): raise ValueError('invalid camera_plan')
        def ask(q):raise Need('«'+tag+'» — '+q)
        if static:
            sh['seconds']=1
            for k in ('event_frame','event_p','event_offset','interval_frames'):cp.pop(k,None)
            if 'region' not in cp or not cp.get('reading_order'):ask('Где находится главный признак и что зритель читает дальше?')
        a=round(elapsed*fps);elapsed+=Fraction(str(sh['seconds']));z=round(elapsed*fps)
        if z<=a:raise ValueError('empty interval')
        n=z-a
        if not static:
            iv=cp.get('interval_frames')
            if 'event_offset' in cp:
                offset=round(Fraction(str(cp['event_offset']))*fps)
            elif 'event_p' in cp:
                offset=round(Fraction(str(cp['event_p']))*(n-1))
            elif 'event_frame' in cp:
                offset=cp['event_frame']-(iv[0] if iv is not None else a)
            else:offset=(n-1)//2
            if type(offset)!=int or not 0<=offset<n:ask('Событие за границей плана. В какой момент оно должно произойти?')
            cp.update(interval_frames=[a,z],event_frame=a+offset)
        for field,q in [('question','На какой вопрос должен ответить зритель?'),('evidence','По какому видимому признаку он это поймёт?'),
                        ('misread','С каким другим объяснением это можно спутать?'),('fallback','Как сохранить смысл при перекрытии?')]:
            if not useful(cp.get(field)):ask(q)
        if not isinstance(cp.get('anchors'),list) or not cp['anchors'] or not all(useful(i) for i in cp['anchors']):
            ask('Какой ориентир должен остаться виден?')
        if not useful(cp.get('test')):cp['test']='Что произошло и по чему это видно?'
        cp.setdefault('transition_in','cut')
        if cp['transition_in'] not in ['cut','continue']:raise ValueError('unknown transition')
        old_move=cp.get('move')
        control=cp.get('control',defaults.get('control'))
        mode=phrase.strip().casefold().rstrip('!.')
        if 'control' not in cp:
            if mode in ('доверяю оператору','камера на тебе','реши сам','камеру выбери сам','на тебе','auto'):
                control='auto'
            elif mode in ('выбираем вместе','давай вместе','joint'):control='joint'
            elif mode in ('задаю сам','задам сам','задаю сам по сценам','manual'):
                control='manual'
                if not cp.get('user_choice'):ask('Какой приём сохранить? Назовите его или опишите своими словами.')
            elif mode in ('часть сцен задам сам','смешанный','mixed'):
                if not any(x.get('camera_plan',{}).get('control')=='manual' for x in shots):
                    ask('Какие сцены вы хотите поставить сами, а какие оставить оператору?')
                control='auto'
        if tag in raw:control='auto' if raw[tag]=='auto' else 'manual'
        if control not in ['manual','joint','auto']:ask('Камеру выбрать самостоятельно, вместе или доверить постановщику?')
        cp['control']=control
        if control=='joint':
            alt=cp.get('alternatives',[])
            if len(alt)!=2 or not all(isinstance(v,dict) and all(useful(v.get(k)) for k in ('move','gain','loss')) for v in alt):
                ask('Нужны два ракурса с различимыми преимуществами и потерями.')
            if cp.get('choice') not in ('A','B'):
                ask('Какой вид выбрать? '+' '.join(label+' — '+v['move']+'. '+v['gain']+' '+v['loss'] for label,v in zip(('A','B'),alt)))
            selection=alt[int(cp['choice']=='B')]
            if choose(selection['move'])!=choose(old_move):
                cp.pop('reason',None)
                if 'params' not in selection and choose(selection['move']):
                    cp['params']=compatible_params(selection['move'],cp.get('params',{}))
            if choose(alt[0]['move'])==choose(alt[1]['move']) and all(alt[0].get(k)==alt[1].get(k) for k in ('base','params')):
                ask('Оба ракурса совпадают. Предложите два разных вида.')
            for k in ('move','params','base','reason'):
                if k in selection:cp[k]=deepcopy(selection[k])
        if control=='auto' and not cp.get('locks') and not cp.get('resolution') and (cp.get('conflict') or cp.get('required_visible') is False):
            raise Restage('«'+tag+'» — оператору сменить ракурс, проверить ориентир и повторить оценку видимости.')
        if cp.get('conflict') and not cp.get('resolution'):
            ask(str(cp['conflict'])+' Остановить камеру до события или сохранить движение с согласованным повтором?')
        if cp.get('required_visible') is False and not cp.get('resolution'):
            ask('Ориентир перекрыт. Изменить ракурс или добавить второй вид?')
        base=cp.get('base',defaults.get('base'))
        previous=shots[index-1]['camera_plan'] if index else None
        design,config=proposal(cp,b,base,previous,ask)
        if 'camera' not in b:
            token=raw.get(tag,cp.get('move'))
            if raw.get(tag)=='auto':
                token=cp.get('recommended_move') or design['suggested']
            if token=='Custom' and cp.get('camera'):token=None
            if not token and control=='auto' and not cp.get('camera'):
                token=design['suggested']
                if cp.get('params',{}).get('path') and cp.get('intent')=='path' and token!='Follow':
                    ask('Для слежения укажите пользу движения в staging.motion_gain. Для обзора оставьте маршрут в анимации объекта.')
            if not token and not cp.get('camera'):ask('Какой приём или обязательные точки задать?')
            if token:
                move=choose(token)
                if not move:ask('Выберите приём из каталога или опишите собственную траекторию.')
                if not base:ask('Нужен опорный ракурс по реальной геометрии сцены.')
                params=cp.get('params',{})
                if move=='Follow' and not params.get('path'):ask('За какой меткой следуем? Получите её координаты из сцены.')
                if tag in raw and old_move!=move:
                    params=compatible_params(move,params);cp['params']=params
                    cp.pop('reason',None)
                if static and move!='Dutch' and move not in [r['name'] for r in CATALOG[:10]]:ask('Какой момент движения оставить на неподвижном изображении?')
                cp['camera']=compile_move(move,base,params)
                cp['move']=move
            else:
                if static and any(
                        {k:v for k,v in row.items() if k!='p'}!={k:v for k,v in cp['camera'][0].items() if k!='p'}
                        for row in cp['camera'][1:]):
                    ask('Оставьте один ключевой вид для статичного кадра.')
                cp['move']='Custom'
        else:cp['move']='Global'
        cp['owner']={'auto':'cinematographer','manual':'user','joint':'joint'}[control]
        cp['executor']='studio-3d' if b.get('native')=='blender' else 'cinema'
        verify(cp,design,config,static,ask)
        gain=cp.get('staging',{}).get('motion_gain')
        if gain and control=='auto' and cp['transition_in']=='cut':
            signature=(cp['move'],gain.casefold().strip(),cp['evidence'].casefold().strip())
            if signature in used_reveals:
                ask('Приём и его задача повторены без нового признака. Чем отличается этот эпизод?')
            used_reveals.add(signature)
        sh['camera_plan']=cp
    return shots

def pixels(sh):
    # Render-affecting values only. Written rationale and acceptance wording do not change pixels.
    cp=sh.get('camera_plan',{})
    out={k:v for k,v in sh.items() if k not in ('camera_plan','file')}
    out['track']={k:cp[k] for k in ('camera','spaces','light','effects','speed','overlays','executor',
                      'event_frame','interval_frames','transition_in','region','reading_order','clip') if k in cp}
    return out
