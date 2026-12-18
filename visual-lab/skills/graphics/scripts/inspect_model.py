"""Read-only glTF 2.0 inventory. No URI resolution, code execution or GPU."""
import argparse, json, struct, sys
from pathlib import Path
LIMIT = 32 * 1024 * 1024

def require(test, msg):
    if not test:
        raise ValueError(msg)

def at(seq, index, label):
    require(type(index) is int and 0 <= index < len(seq), 'invalid '+label+' index')
    return seq[index]

def inspect(path):
    size = path.stat().st_size
    binary = None
    with path.open('rb') as f:
        if f.read(4) == b'glTF':
            version, total, length, kind = struct.unpack('<III4s', f.read(16))
            require(version==2 and total==size and kind==b'JSON' and 0<length<=LIMIT and length%4==0 and length+20<=size,'bad GLB header, alignment or JSON size')
            data = f.read(length)
            while f.tell()<size:
                length,kind=struct.unpack('<I4s',f.read(8))
                require(kind!=b'JSON' and length%4==0 and f.tell()+length<=size,'invalid GLB chunk')
                if kind==b'BIN\x00':
                    require(binary is None,'duplicate BIN')
                    binary=length
                f.seek(length,1)
        else:
            require(size<=LIMIT,'JSON larger than 32 MiB')
            f.seek(0)
            data=f.read()
    doc=json.loads(data)
    require(doc['asset']['version']=='2.0','requires glTF 2.0')
    out={k:len(doc.get(k,[])) for k in ('nodes','meshes','materials','animations','images','skins')}
    for i,b in enumerate(doc.get('buffers',[])):
        if 'uri' not in b:
            require(i==0 and binary is not None and 0<=binary-b['byteLength']<=3,'missing or invalid GLB binary buffer')
    for v in doc.get('bufferViews',[]):
        size_of_buffer=at(doc.get('buffers',[]),v['buffer'],'buffer')['byteLength']
        start,length=v.get('byteOffset',0),v['byteLength']
        require(type(start) is int and type(length) is int and start>=0 and length>0 and start+length<=size_of_buffer,'bufferView out of range')
    def count(index):
        acc=at(doc.get('accessors',[]),index,'accessor')
        n=acc['count']
        require(type(n) is int and 0<n<=4294967295,'invalid accessor count')
        return n
    costs=[]
    for mesh in doc.get('meshes',[]):
        tris=unknown=0
        for p in mesh['primitives']:
            mode=p.get('mode',4)
            if mode not in (4,5,6):
                continue
            idx=p.get('indices',p.get('attributes',{}).get('POSITION'))
            if idx is None:
                unknown+=1
                continue
            n=count(idx)
            tris+=n//3 if mode==4 else max(0,n-2)
        costs.append((tris,unknown,len(mesh['primitives'])))
    nodes=doc.get('nodes',[])
    scenes=doc.get('scenes',[])
    if scenes:
        chosen=doc.get('scene',0)
        stack=list(at(scenes,chosen,'scene').get('nodes',[]))
    else:
        chosen=None
        children={kid for node in nodes for kid in node.get('children',[])}
        stack=[i for i in range(len(nodes)) if i not in children]
    seen=set()
    instances=tris=unknown=primitives=0
    while stack:
        i=stack.pop()
        node=at(nodes,i,'node')
        require(i not in seen,'cycle or repeated node in scene')
        seen.add(i)
        stack.extend(node.get('children',[]))
        if 'mesh' not in node: continue
        t,u,p=at(costs,node['mesh'],'mesh')
        ext=node.get('extensions',{}).get('EXT_mesh_gpu_instancing')
        n=1
        if ext is not None:
            counts={count(ident) for ident in ext['attributes'].values()}
            require(len(counts)==1,'inconsistent instance count')
            n=counts.pop()
        instances+=n
        tris+=t*n
        unknown+=u*n
        primitives+=p*n
    require(scenes or len(seen)==len(nodes),'unrooted cycle')
    external=sum(1 for k in ('buffers','images') for obj in doc.get(k,[]) if 'uri' in obj and not obj['uri'].lower().startswith('data:'))
    out.update(bytes=size,primitives=sum(c[2] for c in costs),triangles_per_definition_total=sum(c[0] for c in costs),
               unknown_triangle_primitives=sum(c[1] for c in costs),external_uris=external,
               required_extensions=doc.get('extensionsRequired',[]),used_extensions=doc.get('extensionsUsed',[]),
               scene_index=chosen,reachable_nodes=len(seen),mesh_instances=instances,scene_triangles=tris,
               scene_unknown_triangle_primitives=unknown,scene_primitive_instances=primitives)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path)
    p.add_argument('--embedded',action='store_true')
    p.add_argument('--max-triangles',type=int)
    args=p.parse_args()
    try:
        o=inspect(args.model)
        failed=[]
        if args.embedded and o['external_uris']: failed.append('external_uris')
        if args.max_triangles is not None and (o['scene_triangles']>args.max_triangles or o['scene_unknown_triangle_primitives']):
            failed.append('triangle_budget')
        print(json.dumps(dict(o,mismatches=failed),ensure_ascii=False))
        sys.exit(1 if failed else 0)
    except (OSError,ValueError,TypeError,IndexError,KeyError,AttributeError,struct.error,RecursionError) as e:
        sys.exit('Cannot inspect model: '+str(e))
