"""Visual Lab. Metric box scenes, timber courses, sections and linear path checks."""
import argparse, heapq, itertools, json, math, re, sys
from pathlib import Path

EPS, MAX = 1e-8, 2000

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def num(x):
    need(type(x) in (float,int) and math.isfinite(x) and abs(x)<=1e8, 'expected finite number within ±1e8')
    return float(x)

def vec(v,n=3):
    need(isinstance(v,list) and len(v)==n, f'expected {n} coordinates')
    return list(map(num,v))

def name(s):
    need(isinstance(s,str) and s.strip() and len(s)<=200, 'missing or excessive id/label')
    return s

def names(v):
    need(isinstance(v,list),'expected a list of IDs')
    return list(dict.fromkeys(map(name,v)))

def part(p):
    k=name(p['id'])
    pos=vec(p['pos']); size=vec(p['size'])
    need(min(size)>EPS, k+' invalid size')
    for key in ('rot','rotation','quaternion','matrix'):
        need(key not in p, k+' rotated geometry unsupported')
    c=p.get('color','#C99158')
    need(isinstance(c,str) and re.fullmatch('#[0-9a-fA-F]{6}', c),k+' invalid color')
    return dict(p,id=k,pos=pos,size=size,color=c,label=name(p.get('label',k)),
                group=name(p.get('group','Assembly')),offset=vec(p.get('offset',[0,0,0])),
                after=names(p.get('after',[])))

def wall(w, budget):
    k=name(w['id']); a=vec(w['a'],2); b=vec(w['b'],2)
    need((a[0]==b[0]) != (a[1]==b[1]), k+' requires a nonzero axis-aligned centreline')
    u=int(a[0]==b[0]); v=1-u
    L=abs(b[u]-a[u]); sign=1 if b[u]>a[u] else -1
    z,h,t,d=map(num,(w['z'],w['height'],w['thickness'],w['course']))
    need(min(h,t,d,L)>EPS and h/d<=budget,k+' bad dimensions or too many courses')
    off=vec(w.get('offset',[0,0,1])); rise=num(w.get('spread',0.0))
    holes=[]
    for rect in w.get('openings',[]):
        x,y,r,s=vec(rect,4)
        need(min(x,y)>=0 and min(r,s)>EPS and x+r<=L+EPS and y+s<=h+EPS,k+' opening outside wall')
        holes.append((x,x+r,y,y+s))
        need(len(holes)<=64,'limit 64 openings per wall')
    cuts={i*d for i in range(math.ceil(h/d)) if i*d<h-EPS}|{h}
    cuts=sorted(cuts|{q for R in holes for q in R[2:] if q<h-EPS})
    lower=names(w.get('after',[])); out=[]
    for row,(lo,hi) in enumerate(zip(cuts,cuts[1:]),1):
        if hi-lo<=EPS: continue
        spans=[]; left=0.
        for x,right,base,top in sorted(holes):
            if base<(lo+hi)/2<top:
                if x-left>EPS: spans.append((left,x))
                left=max(left,right)
        if L-left>EPS: spans.append((left,L))
        need(spans,k+' opening removes a full row')
        ids=[]
        for j,(x,end) in enumerate(spans,1):
            ident=f'{k}-{row:03d}-{j}'
            size=[t,t,hi-lo];size[u]=end-x
            pos=a+[z+(lo+hi)/2];pos[u]+=sign*(x+end)/2
            label=name(w.get('label',k))
            p=dict(id=ident,wall=k,label=f'{label} · {row}.{j}',group=w.get('group',k),
                   pos=[round(q,10) for q in pos],size=[round(q,10) for q in size],
                   offset=[*off[:2],off[2]+(row-1)*rise],after=lower,color=w.get('color','#C99158'))
            out.append(part(p));ids.append(ident)
            need(len(out)<=budget,'too many parts')
        lower=ids
    return out,lower

def build(d):
    need(d['units']=='m','convert to metres first')
    raw=d.get('parts',[]); walls=d.get('walls',[])
    need(isinstance(raw,list) and isinstance(walls,list) and 0<len(raw)+len(walls)<=MAX,'bad part count')
    items=list(map(part,raw))
    end={}; courses=[]; count=len(items)
    for w in walls:
        k=name(w['id']);need(k not in end,'duplicate wall '+k)
        rows,end[k]=wall(w,MAX-count);count+=len(rows);courses.extend(rows)
    items.extend(sorted(courses,key=lambda p:p['pos'][2]))
    pos={p['id']:n for n,p in enumerate(items)}
    need(len(pos)==len(items) and not pos.keys() & end.keys(),'duplicate part id or wall id')
    deg=[];succ=[[] for p in items]
    edges=0
    for n,p in enumerate(items):
        deps=p['after']=list(dict.fromkeys(q for k in p['after'] for q in end.get(k,[k])))
        edges+=len(deps);need(edges<=80000,'too many dependencies')
        for q in deps:
            need(q in pos,p['id']+' unknown predecessor '+q)
            succ[pos[q]].append(n)
        deg.append(len(deps))
    queue=[n for n,t in enumerate(deg) if not t];out=[]
    while queue:
        n=heapq.heappop(queue);out.append(items[n])
        for child in succ[n]:
            deg[child]-=1
            if not deg[child]:heapq.heappush(queue,child)
    need(len(out)==len(items),'cyclic dependencies')
    return {**{k:v for k,v in d.items() if k!='walls'},'title':name(d['title']),'parts':out}

def section(d,axis,at):
    idx='xyz'.index(axis); at=num(at);result=[];kept={}
    for p in d['parts']:
        c=p['pos'][idx];w=p['size'][idx];lower=c-w/2
        deps=list(dict.fromkeys(v for k in p['after'] for v in kept[k]))
        if lower>=at-EPS:
            kept[p['id']]=deps
            continue
        q=dict(p,after=deps,pos=p['pos'][:],size=p['size'][:])
        if c+w/2>at:
            q['size'][idx]=at-lower;q['pos'][idx]=(at+lower)/2
        result.append(q);kept[p['id']]=[p['id']]
    need(result,'section is empty')
    return dict(d,section=dict(axis=axis,maximum=at),parts=result)

def hit(a,b,mode):
    # Test interior intersection over a normalized linear sweep. Grazing is allowed.
    start=0.;end=1.
    for i in range(3):
        h=(a['size'][i]+b['size'][i])/2-EPS
        gap=b['pos'][i]-a['pos'][i]
        vel=0.
        if mode=='insertion':
            gap+=b['offset'][i];vel=-b['offset'][i]
        elif mode=='explode':
            vel=b['offset'][i]-a['offset'][i]
        if vel==0:
            if abs(gap)>=h:return None
            continue
        p=(-h-gap)/vel;q=(h-gap)/vel
        start=max(start,min(p,q));end=min(end,max(p,q))
        if end<=start:return None
    return [round(start,8),round(end,8)]

def check(d):
    kinds=('assembled','insertion','explode')
    counts=dict.fromkeys(kinds,0);flags=[]
    for a,b in itertools.combinations(d['parts'],2):
        for kind in kinds:
            span=hit(a,b,kind)
            if span:
                counts[kind]+=1
                if len(flags)<24:flags.append([kind,a['id'],b['id'],span])
                if kind=='assembled':break
    return dict(parts=len(d['parts']),counts=counts,first24=flags)

def measure(d):
    def length(pair):
        a,b=pair;return math.dist(vec(a,2),vec(b,2))
    n=length(d['reference']);r=num(d['metres']);need(n>EPS and r>EPS,'invalid reference')
    return dict(units='m',method='coplanar estimate',perPixel=r/n,
                distances={name(k):length(pair)*r/n for k,pair in d['segments'].items()})

def dxf(raw,unit):
    lines=raw.splitlines();need(len(lines)%2==0,'bad DXF tag/value pairs')
    factor={'m':1,'cm':.01,'mm':.001,'in':.0254,'ft':.3048}[unit]
    sectionName=None;edges=[];skipped={}
    def emit(kind,data):
        nonlocal sectionName
        tags=dict(data)
        if kind=='SECTION':sectionName=tags.get(2);return
        if kind=='ENDSEC': sectionName=None;return
        if sectionName!='ENTITIES':return
        if kind not in ('LINE','LWPOLYLINE') or tags.get(67,'0')!='0' or any(num(float(v))!=0 for c,v in data if c in (42,210,220,30,31,38)) or float(tags.get(230,1))!=1:
            skipped[kind]=skipped.get(kind,0)+1;return
        def seq(c):return [num(float(v))*factor for t,v in data if t==c]
        if kind=='LINE':
            pts=[(seq(c)[0],seq(c+10)[0]) for c in (10,11)]
        else:
            xs,ys=seq(10),seq(20)
            need(len(xs)==len(ys)==int(tags[90]) and len(xs)>1,'bad polyline')
            pts=list(zip(xs,ys))
            if int(tags.get(70,0))&1:pts.append(pts[0])
        for a,b in zip(pts,pts[1:]):
            if a!=b:edges.append(dict(a=a,b=b,layer=tags.get(8,'0')))
            need(len(edges)<=50000,'too many DXF edges')
    kind=None;data=[]
    for c,v in zip(lines[::2],lines[1::2]):
        c=int(c)
        if c==0:
            if kind:emit(kind,data)
            kind=v.strip();data=[]
        else:data.append((c,v.strip()))
    if kind:emit(kind,data)
    need(edges,'no supported plan geometry')
    return dict(units='m',sourceUnit=unit,segments=edges,skipped=skipped)

def main():
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(dest='op',required=True)
    for op in ('dxf','measure','build','section','check'):
        sc=sub.add_parser(op);sc.add_argument('source',type=Path)
        if op!='check':sc.add_argument('out',type=Path)
        if op=='dxf':sc.add_argument('--unit',choices=('m','cm','mm','in','ft'),required=True)
        if op=='section':
            sc.add_argument('--axis',choices=('x','y','z'),required=True)
            sc.add_argument('--at',type=float,required=True)
    args=cli.parse_args()
    need(args.source.stat().st_size<=16000000,'input exceeds 16 MB')
    raw=args.source.read_text(encoding='utf-8-sig')
    if args.op=='dxf':data=dxf(raw,args.unit)
    elif args.op=='measure':data=measure(json.loads(raw))
    else:
        data=build(json.loads(raw))
        if args.op=='section':data=section(data,args.axis,args.at)
        if args.op=='check':
            report=check(data)
            print(json.dumps(report,ensure_ascii=False))
            return int(any(report['counts'].values()))
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    with args.out.open('x',encoding='utf-8') as f:f.write(payload+'\n')
    print(args.out,len(payload),'chars')
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,TypeError,KeyError,AttributeError,OSError,OverflowError,IndexError) as err:
        sys.exit('construction: '+str(err))
