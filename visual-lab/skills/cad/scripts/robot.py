"""Local URDF tree extraction. Never fetch resources or execute xacro."""
import hashlib,sys,json,math,xml.etree.ElementTree as ET
from pathlib import Path
def check(ok,msg):
    if not ok: raise ValueError(msg)
def vec(s):
    v=list(map(float,s.split()))
    check(len(v)==3 and all(map(math.isfinite,v)),'bad vector')
    return v
def origin(node):
    o=node.find('origin')
    if o is None: o=ET.Element('origin')
    return [vec(o.get(k,'0 0 0')) for k in ('xyz','rpy')]
def model(path):
    check(path.stat().st_size<16000000,'large input')
    content=path.read_bytes()
    raw=content.decode('utf-8-sig')
    check('<!DOCTYPE' not in raw and '<!ENTITY' not in raw,'unsupported XML')
    r=ET.fromstring(raw)
    check(r.tag=='robot','expected robot')
    links={}
    visuals={}
    for l in r.findall('link'):
        n=l.attrib['name']
        check(n and n not in links,'duplicate link')
        links[n]=[]
        visuals[n]=[]
        for index,v in enumerate(l.findall('visual')):
            xyz,rpy=origin(v)
            geometry=v.find('geometry')
            check(geometry is not None and len(geometry)==1,'missing or ambiguous visual '+n)
            g=geometry[0]
            item=dict(index=index,kind=g.tag,xyz=xyz,rpy=rpy)
            if g.tag=='mesh':
                filename=g.attrib['filename']
                check(filename.strip(),'empty mesh name')
                scale=vec(g.get('scale','1 1 1'))
                check(all(scale),'zero mesh scale')
                links[n].append(filename)
                item.update(filename=filename,scale=scale)
            elif g.tag=='box':
                item['size']=vec(g.attrib['size'])
                check(min(item['size'])>0,'bad box')
            elif g.tag in ('sphere','cylinder','capsule'):
                for key in (('radius',) if g.tag=='sphere' else ('radius','length')):
                    value=float(g.attrib[key])
                    check(math.isfinite(value) and value>0,'bad '+key)
                    item[key]=value
            else:
                item['unsupported']=True
            visuals[n].append(item)
    names=set()
    bychild={}
    for j in r.findall('joint'):
        t,n=j.attrib['type'],j.attrib['name']
        check(t in ('fixed','revolute','continuous','prismatic') and j.find('mimic') is None,'unsupported joint '+n)
        p,c=[j.find(k).attrib['link'] for k in ('parent','child')]
        check(n and n not in names and p in links and c in links and c not in bychild,'bad joint '+n)
        names.add(n)
        xyz,rpy=origin(j)
        a=vec(next(j.iterfind('axis'),ET.Element('axis')).get('xyz','1 0 0'))
        if t=='fixed': a=[1,0,0]
        length=math.hypot(*a)
        check(math.isfinite(length) and length>0,'bad axis')
        lo=hi=0
        if t=='continuous':lo,hi=-math.pi,math.pi
        elif t!='fixed':
            lim=j.find('limit')
            check(lim is not None,'missing limits '+n)
            lo,hi=[float(lim.attrib[k]) for k in ('lower','upper')]
            check(math.isfinite(lo) and math.isfinite(hi) and lo<=hi,'bad limits')
        bychild[c]=dict(name=n,type=t,parent=p,child=c,xyz=xyz,rpy=rpy,axis=[x/length for x in a],lo=lo,hi=hi)
    root=set(links)-set(bychild)
    check(len(root)==1,'need one root')
    start=next(iter(root))
    seq=[]
    queue=[start]
    edges={}
    for j in bychild.values(): edges.setdefault(j['parent'],[]).append(j)
    for p in queue:
        for j in edges.get(p,[]):
            seq.append(j);queue.append(j['child'])
    check(len(seq)==len(bychild),'disconnected or cyclic')
    return dict(name=r.get('name','robot'),root=start,meshes=links,joints=seq,visuals=visuals,
                units={'length':'m','angle':'rad'},source_sha256=hashlib.sha256(content).hexdigest())
if __name__=='__main__':
    data=model(Path(sys.argv[1]))
    with open(sys.argv[2],'x',encoding='utf8') as f:json.dump(data,f,allow_nan=False)
    print(len(data['joints']),'joints,',sum(j['type']!='fixed' for j in data['joints']),'movable')
