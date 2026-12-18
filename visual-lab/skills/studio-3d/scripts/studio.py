"""Low-cost Blender GLB proof. Use a fresh background session and a trusted asset."""
import argparse, hashlib, json, math, struct, sys, tempfile
from pathlib import Path

def inspect_glb(src):
    with src.open('rb') as f:
        magic,version,length,n,kind=struct.unpack('<4sIII4s',f.read(20))
        if (magic,version,length,kind)!=(b'glTF',2,src.stat().st_size,b'JSON') or not 1<=n<=16000000:
            raise ValueError('Expected GLB 2 with JSON under 16 MB')
        doc=json.loads(f.read(n).decode('utf8'))
    for k in ('buffers','images'):
        for entry in doc.get(k,[]):
            if 'uri' in entry and not entry['uri'].startswith('data:'):
                raise ValueError('External GLB dependency, embed before rendering')
    return doc

def main(args):
    import bpy
    from mathutils import Vector
    a=argparse.ArgumentParser()
    a.add_argument('src',type=Path);a.add_argument('dst',type=Path)
    a.add_argument('--size',type=int,default=720)
    a.add_argument('--samples',type=int,default=12)
    a.add_argument('--frame',type=int)
    a.add_argument('--ignore-bounds',action='append',default=[],metavar='NAME')
    a.add_argument('--view',choices=['hero','front','top','side'],default='hero')
    opt=a.parse_args(args)
    src,dst=opt.src,opt.dst
    if src.suffix.lower()!='.glb' or dst.exists() or dst.suffix.lower()!='.png' or not bpy.app.background:
        raise ValueError('Expected background GLB to new PNG')
    if not 64<=opt.size<=4096 or not 1<=opt.samples<=256:raise ValueError('Check proof size and samples')
    inspect_glb(src)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(src.resolve())):
        raise ValueError('GLB import failed')
    s=bpy.context.scene
    if opt.frame is not None:s.frame_set(opt.frame)
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    pts=[]
    unknown=set(opt.ignore_bounds)-{o.name for o in s.objects if o.type=='MESH'}
    if unknown:raise ValueError('Unknown mesh names: '+str(sorted(unknown)))
    for o in s.objects:
        if o.type=='LIGHT':o.hide_render=True
        if o.type=='MESH' and not o.hide_render and o.name not in opt.ignore_bounds:
            obj=o.evaluated_get(graph)
            pts.extend(obj.matrix_world@Vector(v) for v in obj.bound_box)
    if not pts or any(not math.isfinite(x) for p in pts for x in p):raise ValueError('Invalid mesh')
    center=Vector([(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in range(3)])
    r=max((p-center).length for p in pts)
    if not math.isfinite(r) or r<1e-6:raise ValueError('Invalid bounds')
    def aim(o,pos):
        o.location=center+Vector(pos)*r
        o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    s.camera=bpy.context.object
    aim(s.camera,dict(hero=(3,-4,2),front=(0,-5,0),side=(5,0,0),top=(0,0,5))[opt.view])
    if opt.view=='top':s.camera.rotation_euler=(0,0,0)
    cam=s.camera.data
    cam.type='ORTHO';cam.ortho_scale=r*2.35;cam.clip_start=r*.001;cam.clip_end=r*20
    for pos,w in [((-3,-4,5),550),((4,-1,2),230),((1,3,4),490)]:
        bpy.ops.object.light_add(type='AREA')
        o=bpy.context.object;aim(o,pos);o.data.energy=w*r*r;o.data.size=3*r
    s.render.engine='CYCLES';s.cycles.samples=opt.samples
    s.render.resolution_x=s.render.resolution_y=opt.size;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'proof.png'
        s.render.filepath=str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):raise ValueError('Render failed')
        raw=path.read_bytes()
        if raw[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',raw[16:24])!=(opt.size,opt.size):
            raise ValueError('Invalid PNG')
        with dst.open('xb') as f:f.write(raw)
    print(json.dumps(dict(blender=bpy.app.version_string,operation=s.render.engine+" GLB proof",sha256=hashlib.sha256(raw).hexdigest(),view=opt.view,size=opt.size,frame=s.frame_current,samples=opt.samples,radius=r)))

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
