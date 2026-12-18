"""Visual Lab shot design. Geometry here predicts legibility, never proves visibility."""
import math
from moves import compile_move, CATALOG

# A first choice, an alternative with a different purpose, and what the shot must preserve.
VIEWS = {
    'origin': ('Wide','ThreeQuarter','Где находится деталь относительно целого?'),
    'orientation': ('ThreeQuarter','Wide','По чему зритель узнает место после смены вида?'),
    'contact': ('Profile','TopDown','Оба края и просвет видны в один момент?'),
    'path': ('Wide','TopDown','Видны развилка и направление движения той же метки?'),
    'inside': ('ThreeQuarter','Profile','Сохранились граница разреза и связь с внешним действием?'),
    'order': ('Static','Wide','Виден порядок двух событий без разрыва времени?'),
    'contrast': ('Static','Profile','Сопоставимы масштаб, ось, свет и время?'),
    'change': ('Static','ThreeQuarter','Видно, что меняется относительно неподвижной опоры?'),
    'scale': ('Static','Close-up','Сохранился узнаваемый ориентир на обоих масштабах?'),
    'detail': ('Close-up','Static','Можно распознать деталь и указать, откуда она взялась?'),
    'data': ('Static','TopDown','Читаются единицы и опора для сравнения?'),
    'reaction': ('Close-up','OverShoulder','Понятно, на что направлен взгляд?'),
    'reveal': ('ThreeQuarter','Profile','Что именно открылось из-за преграды?'),
    'return': ('Wide','Static','На исходной опоре различим итог изменения?'),
    'observe': ('Static','ThreeQuarter','По чему зритель отличит наблюдение от догадки?')
}
AXES = {'height':'Profile','plane':'TopDown','depth':'ThreeQuarter','reference':'Static'}
ROW = {r['name']:r for r in CATALOG}
MOTION = {'scale':'PushInHold','orientation':'OrbitHold','path':'Follow','reveal':'DriftReveal',
          'return':'DollyOut'}
FIXED = {r['name'] for r in CATALOG[:10]} | {'Dutch'}
RANGES = {'move','start','end'}
OPTIONS = {'axis','motion_gain','hold','bridge','pair','locks','light','focus','axis_note'}

def textual(s):
    return isinstance(s,str) and any(c.isalnum() for c in s)

def positive(v):
    return type(v) in (float,int) and math.isfinite(v) and v>0

def geometry(pair,cp,brief,ask):
    if not isinstance(pair,dict) or set(pair)-{'ids','points','width','min_px','margin'}:
        ask('Уточните описание двух видимых ориентиров.')
    ids=pair.get('ids')
    pts=pair.get('points')
    if not isinstance(ids,list) or len(ids)!=2 or not all(textual(t) and t in cp['anchors'] for t in ids) or ids[0]==ids[1]:
        ask('Укажите два разных ориентира из anchors.')
    if not isinstance(pts,list) or len(pts)!=2 or not all(
        isinstance(p,list) and len(p)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in p)
        for p in pts):
        ask('Нужны координаты двух точек на момент сравнения.')
    width=pair.get('width')
    margin=pair.get('margin',0)
    threshold=pair.get('min_px')
    if type(width)!=int or width<1 or not positive(threshold) or type(margin) not in (int,float) or not 0<=margin<.5:
        ask('Задайте ширину просмотра, минимальный различимый зазор в пикселях и допустимое поле.')
    ratio=brief.get('format','9:16' if brief.get('social') else '16:9')
    w,h=map(int,ratio.split(':'))
    return pts,width,max(1,round(width*h/w)),threshold,margin

def project(key,config):
    """Project two world-space edge points on one still event pose. Same basis as camera.js."""
    pts,width,height,threshold,margin=config
    yaw,pitch,roll,fov=map(math.radians,(key['yaw'],key['pitch'],key.get('roll',0),key['fov']))
    target=key['target']
    def axis(a,b):return [math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)]
    def dot(u,v):return sum(x*y for x,y in zip(u,v))
    if 'position' in key:
        eye=key['position']
        x,y,z=[x-y for x,y in zip(eye,target)]
        if math.hypot(x,y)>math.hypot(x,y,z)*1e-12:yaw=math.atan2(x,-y)
        pitch=math.atan2(z,math.hypot(x,y))
    else:
        distance=key['span']/(2*math.tan(fov/2))
        eye=[t+distance*x for t,x in zip(target,axis(yaw,pitch))]
    right=[math.cos(yaw),math.sin(yaw),0]
    up=[-math.sin(yaw)*math.sin(pitch),math.cos(yaw)*math.sin(pitch),math.cos(pitch)]
    xy=[]
    safe=True
    for p in pts:
        rel=[x-y for x,y in zip(p,eye)]
        depth=-dot(rel,axis(yaw,pitch))
        if depth<=0:return dict(fit=False,issue='behind_camera')
        k=height/(depth*2*math.tan(fov/2))
        x,y=dot(rel,right),dot(rel,up)
        px=width/2+k*(x*math.cos(roll)+y*math.sin(roll))
        py=height/2-k*(y*math.cos(roll)-x*math.sin(roll))
        safe &= margin*width<=px<width*(1-margin) and margin*height<=py<height*(1-margin)
        xy.append([px,py])
    gap=math.dist(*xy)
    return dict(fit=safe and gap>=threshold,inside=safe,gap_px=round(gap,3),min_px=threshold,
                width=width,height=height,xy=[[round(c,3) for c in v] for v in xy])

def proposal(cp,brief,base,previous,ask):
    s=cp.get('staging',{})
    if not isinstance(s,dict) or set(s)-OPTIONS:
        ask('Есть неподдержанные параметры постановки. Сверьте staging со справочником coverage.md.')
    if 'axis' in s and (not textual(s['axis']) or s['axis'] not in AXES):ask('Уточните ось сравнения.')
    if 'hold' in s and type(s['hold'])!=bool:ask('Нужно ли зафиксировать камеру на время наблюдения?')
    for name in ('light','focus','axis_note','motion_gain'):
        if name in s and not textual(s[name]):ask('Уточните назначение '+name+'.')
    if 'bridge' in s:
        anchor=s['bridge']
        if not textual(anchor) or anchor not in cp['anchors'] or previous is None or anchor not in previous['anchors']:
            ask('Для перехода между масштабами выберите видимую метку обоих планов или обозначьте смену пространства монтажом.')
    kind=cp.get('intent','observe')
    if not textual(kind):ask('Уточните смысл эпизода.')
    fixed,alt,watch=VIEWS.get(kind,VIEWS['observe'])
    if 'axis' in s:
        axis=AXES[s['axis']]
        if axis!=fixed:fixed,alt=axis,fixed
    candidates=[]
    config=None
    if 'pair' in s:
        config=geometry(s['pair'],cp,brief,ask)
        if brief.get('camera') is not None:ask('Для проверки зазора в общей траектории выделите опорный план.')
    if base and 'camera' not in brief:
        # Fixed comparison from the same world pose. Never invent camera grounds.
        for move in dict.fromkeys([fixed,alt,'Static','Profile','TopDown','ThreeQuarter','Close-up','Wide']):
            key=compile_move(move,base)[0]
            if any(row['key']==key for row in candidates):continue
            item={'move':move,'key':key}
            if config:item['estimate']=project(key,config)
            candidates.append(item)
            if not config and len(candidates)>=2:break
        feasible=[row for row in candidates if row.get('estimate',{}).get('fit',True)]
        if feasible:
            pick=feasible[0]
            candidates.remove(pick)
            candidates.insert(0,pick)
            fixed=pick['move']
    preferred=fixed
    # Moving shots require a concrete reveal. An explicit preset or custom path is resolved separately.
    if s.get('motion_gain') and brief['output']!='still' and not config and not s.get('hold') and 'axis' not in s:
        if kind!='path' or cp.get('params',{}).get('path'):
            preferred=MOTION.get(kind,fixed)
    if not s and kind=='path' and cp.get('params',{}).get('path') and brief['output']!='still':
        # In a 4.2 record the explicit moving target already identifies the task.
        preferred='Follow'
    result={'comparison':watch,'cue':cp['evidence'],'risk':cp['misread'],'anchors':cp['anchors'][:],
            'fixed_options':candidates[:2],'suggested':preferred,'requires_image_review':True}
    return result,config

def pose_in_window(cp,stills,ask):
    keys=cp.get('camera')
    if not keys:ask('Локальная фиксация требует отдельного плана с ключами камеры.')
    if stills:return keys[0]
    a,b=cp['interval_frames']
    window=cp.get('critical_frames',[a,b])
    if not isinstance(window,list) or len(window)!=2:ask('Уточните границы сравнения.')
    lo,hi=window
    if not all(type(v)==int for v in (lo,hi)) or not a<=lo<=cp['event_frame']<hi<=b:
        ask('Интервал наблюдения должен включать событие и помещаться в плане.')
    first=(lo-a)/max(1,b-a-1)
    last=(hi-1-a)/max(1,b-a-1)
    # Require a stationary segment covering the window, including lens and focus.
    if len(keys)<2:ask('Для проверки фиксации нужны начало и конец плана.')
    i=max((j for j,k in enumerate(keys) if k['p']<=first+1e-12),default=0)
    end=next((j for j,k in enumerate(keys) if k['p']>=last-1e-12),len(keys)-1)
    if i>end:ask('Проверьте порядок ключей.')
    poses=[{k:v for k,v in row.items() if k!='p'} for row in keys[i:end+1]]
    if any(p!=poses[0] for p in poses[1:]):
        ask('Во время сравнения меняется камера, объектив или фокус. Закончить движение раньше или оставить его и дать отдельный неподвижный повтор?')
    return keys[i]

def verify(cp,design,config,stills,ask):
    s=cp.get('staging',{})
    move=cp['move']
    locks=s.get('locks',{})
    if not isinstance(locks,dict) or set(locks)-RANGES:ask('Уточните обязательные параметры камеры.')
    if 'move' in locks and locks['move']!=move:ask('Выбранный приём расходится с обязательным указанием. Какой сохранить?')
    for name,i in [('start',0),('end',-1)]:
        if name not in locks:continue
        fields=locks[name]
        if not cp.get('camera') or not isinstance(fields,dict) or not fields or any(
                k not in cp['camera'][i] or cp['camera'][i][k]!=v for k,v in fields.items()):
            ask('Ключ '+name+' не сохраняет обязательные параметры. Уточните постановку.')
    if config or s.get('hold'):
        pose=pose_in_window(cp,stills,ask)
        if config:
            estimate=project(pose,config)
            design['event_estimate']=estimate
            if not estimate['fit']:
                ask('В выбранном виде две точки за кадром или слишком близки. Измените постановку либо предложите согласованную врезку.')
    if move in ROW:design['preset_risk']=ROW[move]['risk']
    if cp['control']=='auto' and move not in FIXED and move not in ('Global','Custom') and s and not s.get('motion_gain'):
        ask('Задайте конкретную пользу движения для этой сцены или оставьте опорный ракурс.')
    why=cp.get('reason')
    if not textual(why) or any(why==m['purpose'] for m in CATALOG):
        cp['reason']=(s.get('motion_gain') if move not in FIXED else None) or (
            (ROW[move]['ru'] if move in ROW else move)+' — '+cp['evidence'])
    cp['coverage']=design
