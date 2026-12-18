"""Bake the sampled Visual Lab camera, verify Blender's evaluated poses and optionally render.
Use only trusted, self-contained projects with --disable-autoexec. No network access.
"""
import argparse,sys,json,math,hashlib
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(value,msg):
    if not value: raise ValueError(msg)

def vec(x):
    need(isinstance(x,list) and len(x)==3 and all(math.isfinite(a) for a in x),"bad xyz")
    return Vector(x)

def orientation(row):
    eye=vec(row["position"])
    back=(eye-vec(row["target"])).normalized()
    right=vec(row["up"]).cross(back).normalized()
    need(right.length>.99 and back.length>.99,"invalid camera basis")
    return Matrix((right,back.cross(right),back)).transposed().to_quaternion()

def probe(scene,cam,names):
    # Test name, projection, and visibility separately. Sample centre then vertices. This is not a silhouette test.
    deps=bpy.context.evaluated_depsgraph_get()
    out={}
    for name in names:
        src=scene.objects.get(name)
        if src is None:
            out[name]={"state":"missing"}
            continue
        o=src.evaluated_get(deps)
        center=o.matrix_world.translation.copy()
        if o.type=="MESH":
            center=o.matrix_world @ (sum((Vector(c) for c in o.bound_box),Vector((0,0,0)))/8)
        q=world_to_camera_view(scene,cam,center)
        status="offscreen"
        if 0<=q.x<=1 and 0<=q.y<=1 and cam.data.clip_start<q.z<cam.data.clip_end:
            ray=center-cam.matrix_world.translation
            hit,_,_,_,first,_=scene.ray_cast(deps,cam.matrix_world.translation,ray.normalized(),distance=ray.length+1e-5)
            if hit and first.original!=src:status="occluded"
            elif o.hide_render or (not hit and o.type=="MESH"):status="unconfirmed"
            else:status="clear"
        if status=="occluded" and o.type=="MESH" and not o.hide_render:
            # Raised trim may cover the centre while the body remains readable.
            verts=o.data.vertices
            for i in range(0,len(verts),max(1,len(verts)//96)):
                p=o.matrix_world @ verts[i].co
                p=center.lerp(p,.96)
                test=world_to_camera_view(scene,cam,p)
                if not (0<test.x<1 and 0<test.y<1 and test.z>0):continue
                ray=p-cam.matrix_world.translation
                ok,_,_,_,obj,_=scene.ray_cast(deps,cam.matrix_world.translation,ray.normalized(),distance=ray.length+1e-5)
                if ok and obj.original==src:
                    status="partial";break
        out[name]={"world_center":list(center),"xy":[round(q.x,6),round(1-q.y,6)],"state":status}
    return out

def bake(a):
    s=bpy.context.scene
    state=read(a.state)
    need(state.get("production_allowed") is True and state["state"] in ("preview","final")
         and state["blender_status"] in ("selected","required"),"live Blender-enabled Director state required")
    scene_file=Path(bpy.data.filepath)
    if state.get('scene_sha256'):
        need(scene_file.is_file() and sha(scene_file)==state['scene_sha256'],'wrong prepared scene, check revision')
    tr=read(a.track)
    plan=read(a.source)
    need(tr.get("source_sha256")==sha(a.source),"stale or foreign pose export")
    plan=plan.get("timeline",plan)
    need(plan==state["timeline"],"source and state timeline mismatch")
    rows=tr["frames"]; total=len(rows)
    need(total>0 and total==state["frame_count"] and tr['fps']==plan['fps'] and tr['format']==plan['format'],"track mismatch")
    need([r["i"] for r in rows]==list(range(total)),"bad frame order")
    need(not a.out.exists() and not a.out.is_symlink(),"choose a fresh output directory")
    need(32<=a.width<=8192 and 0<=a.samples<=2048 and a.start>=1,"bad dimensions, samples or frame offset")
    need(not any(r.get("space","main")!=rows[0].get("space","main") for r in rows),"split multi-space project into aligned scenes first")
    checks={q["id"]:q.get("camera_plan",{}) for q in plan.get('shots',[])}
    a.out.mkdir(parents=True)
    obj=bpy.data.objects.new("Visual Lab | Camera",bpy.data.cameras.new("Cinema 4.2"))
    s.collection.objects.link(obj)
    for marker in s.timeline_markers:
        if marker.camera: marker.camera=None
    s.camera=obj; cam=obj.data
    cam.type="PERSP";cam.sensor_fit="VERTICAL";cam.sensor_height=24
    cam.clip_start=a.near;cam.clip_end=a.far
    obj.rotation_mode="QUATERNION"
    rr=s.render
    rr.fps=tr["fps"];rr.fps_base=1;rr.resolution_percentage=100
    rr.pixel_aspect_x=rr.pixel_aspect_y=1
    w,h=map(int,tr['format'].split(':'))
    rr.resolution_x=a.width;rr.resolution_y=round(a.width*h/w)
    rr.use_border=False
    rr.use_motion_blur=False
    rr.image_settings.file_format='PNG';rr.image_settings.color_mode='RGB'
    rr.image_settings.color_depth='8';rr.image_settings.compression=15
    s.frame_start=a.start;s.frame_end=a.start+total-1
    if a.samples:
        rr.engine="CYCLES";s.cycles.samples=a.samples;s.cycles.device='CPU'
    last=None
    for row in rows:
        k=row["i"]+a.start
        rot=orientation(row)
        if last is not None and last.dot(rot)<0: rot.negate()
        last=rot.copy()
        obj.location=vec(row["position"]);obj.rotation_quaternion=rot
        cam.lens=cam.sensor_height/(2*math.tan(math.radians(row["fov"])*.5))
        cam.dof.use_dof=row["aperture"]>0
        cam.dof.aperture_fstop=row["aperture"] or 2.8
        cam.dof.focus_distance=row["focus"]
        for field in ("location","rotation_quaternion"):obj.keyframe_insert(data_path=field,frame=k)
        for field in ("lens","dof.use_dof","dof.aperture_fstop","dof.focus_distance"):
            cam.keyframe_insert(data_path=field,frame=k)
    # A sampled frame owns its full interval. Hard cuts must not borrow a neighbour.
    for block in (obj,cam):
        action=block.animation_data.action
        if hasattr(action,"layers"):
            curves=[f for l in action.layers for st in l.strips for bag in st.channelbags for f in bag.fcurves]
        else:curves=action.fcurves
        for curve in curves:
            for key in curve.keyframe_points:key.interpolation='CONSTANT'
    results=[]
    for row in rows:
        s.frame_set(a.start+row['i'])
        need(s.camera==obj,"unexpected camera switch")
        pose=obj.matrix_world
        err=max((pose.translation-vec(row["position"])).length,
                (pose.to_3x3()@Vector((0,1,0))-vec(row["up"])).length,
                (pose.to_3x3()@Vector((0,0,-1))-(vec(row['target'])-vec(row['position'])).normalized()).length,
                abs(math.degrees(2*math.atan(cam.sensor_height/(2*cam.lens)))-row["fov"]),
                abs(cam.dof.focus_distance-row["focus"]) / max(1,row["focus"]),
                abs(cam.dof.aperture_fstop-(row["aperture"] or 2.8)))
        need(err<.0005 and cam.dof.use_dof==(row["aperture"]>0),"pose mismatch at "+str(row["i"])+" err "+str(err))
        anchors=checks.get(row['shot'],{}).get("anchors",[])
        obs=probe(s,obj,anchors) if not a.no_probe else {}
        results.append(dict(i=row['i'],shot=row['shot'],error=err,anchors=obs,
                            eye=list(pose.translation),up=list(pose.to_3x3()@Vector((0,1,0))),
                            lens=cam.lens,focus=cam.dof.focus_distance,dof=cam.dof.use_dof))
    s.frame_set(a.start)
    save=a.out/'camera.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(save.resolve()),copy=True,compress=True)
    meta=dict(blender=bpy.app.version_string,operation="bake and evaluate perspective camera",sha256=sha(save),
              scene_sha256=sha(scene_file) if scene_file.is_file() else None,review_hash=state.get("review_hash"),camera=obj.name,scene_fps=rr.fps,frames=total,engine=rr.engine,source_sha256=sha(a.source),track_sha256=sha(a.track),
              visibility='skipped' if a.no_probe else 'centre-plus-surface-samples',size=[rr.resolution_x,rr.resolution_y])
    print(json.dumps(meta),flush=True)
    (a.out/'evaluated.json').write_text(json.dumps(dict(**meta,observations=results)),encoding="utf-8")
    if a.render:
        if a.render=="all":inds=range(total)
        else:inds=sorted(set(int(f) for f in a.render.split(',')))
        need(inds and min(inds)>=0 and max(inds)<total,"render indices are zero-based")
        rr.use_persistent_data=True
        receipts={}
        for i in inds:
            s.frame_set(a.start+i)
            path=a.out/('f%05d.png'%i)
            rr.filepath=str(path.resolve())
            need("FINISHED" in bpy.ops.render.render(write_still=True) and path.stat().st_size>64,"frame render failed")
            receipts[str(i)]=sha(path)
            print(json.dumps(dict(blender=bpy.app.version_string,operation=rr.engine+" render",i=i,sha256=receipts[str(i)])),flush=True)
        (a.out/'renders.json').write_text(json.dumps(dict(review_hash=state.get('review_hash'),track_sha256=meta['track_sha256'],frames=receipts)),encoding='utf-8')
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("state","source","track","out"):p.add_argument(arg,type=Path)
    p.add_argument("--width",type=int,default=540)
    p.add_argument("--samples",type=int,default=0,help="positive for Cycles CPU override")
    p.add_argument("--near",type=float,default=.0001)
    p.add_argument("--far",type=float,default=10000)
    p.add_argument("--start",type=int,default=1)
    p.add_argument("--render",help="all or comma-separated zero-based indices")
    p.add_argument("--no-probe",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    need(bpy.app.background and args.far>args.near>0,"headless Blender, valid clipping range required")
    bake(args)
