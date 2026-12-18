"""Portable trajectory solver and Blender staging. Metres, Z up, +X forward."""
import argparse, json, math, sys
from pathlib import Path
from math import cos, sin, pi, sqrt, hypot, degrees, atan2, acos

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def ease(t):
    x = min(1., max(t, 0.))
    return x*x*(3-2*x)

def mix(a, b, t):
    return [x+(y-x)*t for x,y in zip(a,b)]

def hinge(a,b,l,r,sign=1):
    """Two rigid segments in the sagittal plane, signed bend direction."""
    dx, dz = b[0]-a[0], b[1]-a[1]
    d = hypot(dx,dz)
    check(abs(l-r)<d<l+r, "target outside IK reach; adjust dimensions")
    u = (l*l-r*r+d*d)/(2*d)
    v = sign*sqrt(max(0,l*l-u*u))
    joint = [a[0]+(dx*u-dz*v)/d, a[1]+(dz*u+dx*v)/d]
    flex = degrees(acos(max(-1,min(1,(d*d-l*l-r*r)/(2*l*r)))))
    return joint, flex

def gap(a,b,box):
    # Convex minimum distance from a segment to an axis-aligned rectangle.
    def f(t):
        x,z=mix(a,b,t)
        return hypot(max(box[0]-x,0,x-box[2]), max(box[1]-z,0,z-box[3]))
    lo,hi=0.,1.
    for _ in range(32):
        m=(hi-lo)/3
        if f(lo+m)<f(hi-m):
            hi-=m
        else:
            lo+=m
    return min(f(0),f(1),f((lo+hi)/2))

def sit(a):
    h,w,d=a.height,a.width,a.depth
    check(.36<=h<=.56 and .38<=w<=.85 and .38<=d<=.54, "chair outside supported demonstration range")
    front=-.135
    back=front-d
    pelvis=-.38
    check(pelvis-.119>=back and pelvis+.119<=front, "pelvis outside seat")
    fixed=[0.,.08]
    poses=[]
    worst=0.
    for i in range(a.count):
        t=i/(a.count-1)
        # Lead with the trunk and ease upright once supported. Optional reverse.
        u=(2*min(t,1-t) if a.rise else t)
        k=ease((u-.08)/.74)
        lean=.04+.55*ease(u/.36)-.55*ease((u-.61)/.36)
        hip=[pelvis*k,.971+((h+.103)-.971)*k]
        knee,flex=hinge(hip,fixed,.448,.45)
        check(1<flex<145,"knee flexion out of proxy range")
        shoulder=[hip[0]+.485*sin(lean),hip[1]+.485*cos(lean)]
        head=[hip[0]+.68*sin(lean)+.018,hip[1]+.68*cos(lean)]
        hand=mix([shoulder[0]+.09,shoulder[1]-.54],
                 [knee[0]-.095, mix(hip,knee,.78)[1]+.098],ease((u-.16)/.68))
        elbow,eflex=hinge(shoulder,hand,.295,.286,-1)
        check(0<eflex<157,"elbow flexion out of proxy range")
        seat=[back,h-.041,front,h]
        rest=[back-.04,h,back,h+.44]
        # Conservative capsule checks on links, excluding the intended seat support.
        for start,end,radius in ((hip,knee,.058),(knee,fixed,.049),
                                    (hip,shoulder,.089),(shoulder,elbow,.046),(elbow,hand,.04)):
            for obstacle in (seat,rest):
                worst=max(worst,radius-gap(start,end,obstacle))
        poses.append(dict(hip=hip,knee=knee,ankle=fixed,shoulder=shoulder,
                          elbow=elbow,hand=hand,head=head,knee_deg=flex,elbow_deg=eflex,
                          seated=k,seat_gap=hip[1]-.103-h))
    check(worst<.0005, f"proxy collision {worst*1000:.1f} mm, adjust pose or dimensions")
    check(abs(min(p["seat_gap"] for p in poses))<1e-6,"no contact")
    return dict(kind="sit",chair=dict(height=h,width=w,depth=d,front_x=front),
                model="bilateral sagittal 2-link IK; fixed ankles; proxy contacts",
                max_proxy_overlap_m=worst, samples=poses)

def drop(a):
    """Piecewise ballistic sphere/plane impact, finding impact times analytically."""
    g,e,r=a.gravity,a.restitution,a.radius
    check(.001<=r<=2 and r<a.start<=100 and .01<=g<=100 and 0<=e<=1,"invalid drop parameters")
    impacts=[]; poses=[]; z=a.start; v=0.; base=0.; rest=False
    for i in range(a.count):
        now=i/a.fps
        while not rest:
            dt=(v+sqrt(v*v+2*g*max(0,z-r)))/g
            if base+dt>now: break
            base+=dt
            v=abs(v-g*dt)*e
            impacts.append(dict(seconds=base,up_speed=v))
            z=r
            rest=v<.01
        t=now-base
        poses.append(dict(center=[0,0,r if rest else max(r,z+v*t-g*t*t/2)]))
    return dict(kind="drop",model="rigid sphere and fixed horizontal plane",radius=r,
                gravity=g,restitution=e,impacts=impacts,samples=poses)

def stage(data,dst):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC'
    s.render.fps=data["fps"]
    s.frame_start=1
    s.frame_end=len(data["samples"])
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=6
    s.cycles.max_bounces=3
    s.cycles.use_denoising=True
    s.render.resolution_x=960
    s.render.resolution_y=720
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.world=bpy.data.worlds.new("Studio ambience")
    s.world.color=(.31,.36,.44)
    colors={"ivory":(.73,.79,.79),"cloth":(.025,.31,.32),"wood":(.52,.246,.089),
            "denim":(.031,.063,.123),"skin":(.72,.39,.247),"charcoal":(.025,.023,.028),
            "accent":(.97,.37,.075),"white":(.9,.93,.91)}
    mats={}
    for key,c in colors.items():
        m=bpy.data.materials.new(key)
        m.diffuse_color=(*c,1)
        m.roughness=.60
        if m.node_tree is None:
            m.use_nodes=True
        bsdf=next(node for node in m.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value=(*c,1)
        bsdf.inputs["Roughness"].default_value=.60
        mats[key]=m
    def shape(name,p,size,mat,rounding=None):
        if rounding is None:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=p)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1,location=p)
        o=bpy.context.object
        o.name=name
        o.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        if rounding is not None:
            m=o.modifiers.new("Soft edge","BEVEL")
            m.width=rounding
            m.segments=3
            m.harden_normals=True
        else:
            for poly in o.data.polygons:poly.use_smooth=True
        o.data.materials.append(mats[mat])
        return o

    shape('ground',(0,0,-.045),(42,42,.09),'ivory',.004)
    bindings=[]
    def attach(name,key,y,size,mat,dx=0,dz=0):
        obj=shape(name,(0,0,0),size,mat)
        bindings.append((obj,key,None,y,dx,dz))
    def limb(name,key,end,y,width,depth,mat,length):
        obj=shape(name,(0,0,0),(width,depth,length),mat)
        bindings.append((obj,key,end,y,0,0))
    if data["kind"]=="sit":
        h,d,w,front=[data['chair'][k] for k in ('height','depth','width','front_x')]
        x=front-d/2
        back=front-d
        shape("seat",(x,0,h-.0205),(d,w,.041),"wood",.01)
        shape("backrest",(back-.02,0,h+.34),(.038,w-.087,.185),"wood",.015)
        for side,sign in [('L',1),('R',-1)]:
            y=sign*(w/2-.028)
            shape("front_leg."+side,(front-.033,y,(h-.041)/2),(.045,.045,h-.041),"wood",.008)
            shape("back_leg."+side,(back-.02,y,(h+.42)/2),(.04,.044,h+.42),"wood",.007)
            y=sign*.095
            limb("thigh."+side,"hip","knee",y,.116,.139,"denim",.526)
            limb("shin."+side,"knee","ankle",y,.098,.103,"denim",.490)
            attach("knee."+side,"knee",y,(.109,.112,.109),"denim")
            shape("sole."+side,(.057,y,.013),(.244,.111,.026),"white",.011)
            shape("trainer."+side,(.057,y,.05),(.241,.109,.087),"charcoal")
            shape("heel."+side,(0,y,.077),(.112,.111,.089),"charcoal")
            y=sign*.207
            attach("shoulder."+side,"shoulder",y,(.108,.116,.12),"cloth")
            limb("sleeve."+side,"shoulder","elbow",y,.092,.10,"cloth",.359)
            attach("elbow."+side,"elbow",y,(.083,.081,.087),"cloth")
            limb("forearm."+side,"elbow","hand",y,.079,.081,"cloth",.332)
            attach("hand."+side,"hand",y,(.11,.066,.071),"skin")
            attach("eye."+side,"head",sign*.038,(.014,.016,.018),"charcoal",.090,.006)
            attach("ear."+side,"head",sign*.088,(.04,.026,.057),"skin",-.008,-.013)
        attach("trousers","hip",0,(.238,.346,.206),"denim")
        limb("sweater","hip","shoulder",0,.215,.380,"cloth",.591)
        attach("chest","shoulder",0,(.191,.401,.163),"cloth",0,-.020)
        limb("neck","shoulder","head",0,.106,.11,"skin",.226)
        attach("head","head",0,(.20,.18,.246),"skin")
        attach("nose","head",0,(.045,.035,.038),"skin",.093,-.012)
        attach("hair","head",0,(.210,.193,.119),"charcoal",-.013,.082)
    else:
        r=data["radius"]
        ball=shape("sphere",(0,0,0),(2*r,)*3,"accent")
    for f,pose in enumerate(data["samples"],1):
        if data['kind']=='drop':
            ball.location=pose['center']
            ball.keyframe_insert(data_path='location',frame=f)
        for obj,key,end,y,dx,dz in bindings:
            x,z=pose[key]
            if end:
                xx,zz=pose[end]
                obj.rotation_euler.y=atan2(xx-x,zz-z)
                obj.keyframe_insert(data_path='rotation_euler',frame=f)
                x,z=(x+xx)/2,(z+zz)/2
            if obj.name.startswith(('hand.', 'forearm.')):
                blend=1 if obj.name.startswith('hand.') else .5
                y*=1-.42*blend*pose['seated']
                if end:
                    aim=Vector((xx-pose[key][0],-math.copysign(.207*.42*pose['seated'],y),zz-pose[key][1]))
                    obj.rotation_euler=aim.to_track_quat('Z','Y').to_euler()
                    obj.keyframe_insert(data_path='rotation_euler',frame=f)
            obj.location=(x+dx,y,z+dz)
            obj.keyframe_insert(data_path='location',frame=f)
    # Linear playback through samples, avoiding overshoot around floor impacts.
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for k in curve.keyframe_points:k.interpolation='LINEAR'
    framing=1.84 if data['kind']=='sit' else data['samples'][0]['center'][2]+data['radius']
    target=Vector((-.20 if data['kind']=='sit' else 0,0,framing*.49))
    for loc,power,radius in [((2,-3,4),330,3),((-2,2,3),180,2)]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        light=bpy.context.object
        light.data.energy=power
        light.data.size=radius
        light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=target+Vector((2.7,-4,.93)))
    cam=s.camera=bpy.context.object
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=framing*1.57
    cam.data.clip_end=max(100,framing*4)
    s.frame_set(1)
    if dst.suffix=='.blend':
        bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
    else:
        bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',export_apply=True,
                                   export_animations=True, export_animation_mode='SCENE', export_anim_scene_split_object=False)
    check(dst.is_file() and dst.stat().st_size>1000,'export failed')

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind',choices=['sit','drop'])
    p.add_argument('out',type=Path)
    p.add_argument('--fps',type=int,default=24)
    p.add_argument('--seconds',type=float,default=3.)
    p.add_argument('--height',type=float,default=.46)
    p.add_argument('--depth',type=float,default=.42)
    p.add_argument('--width',type=float,default=.46)
    p.add_argument('--rise',action='store_true')
    p.add_argument('--start',type=float,default=1.5)
    p.add_argument('--radius',type=float,default=.09)
    p.add_argument('--gravity',type=float,default=9.81)
    p.add_argument('--restitution',type=float,default=.64)
    a=p.parse_args(argv)
    check(1<=a.fps<=120 and .2<=a.seconds<=60,"bad duration or fps")
    a.count=round(a.seconds*a.fps)
    check(8<=a.count<=1440,"choose 8–1440 frames")
    dst=a.out.absolute()
    check(dst.suffix in ('.json','.glb','.blend') and not dst.exists() and not dst.is_symlink(),
          "use a new JSON, GLB or blend path")
    data=sit(a) if a.kind=='sit' else drop(a)
    data.update(units='m',up='Z',fps=a.fps)
    if dst.suffix=='.json':
        with dst.open('x') as out:json.dump(data,out,allow_nan=False,separators=(',',':'))
    else:
        import bpy
        check(bpy.app.background,"only run Blender in factory-startup background mode")
        stage(data,dst)
    print(a.kind,a.count,"frames",dst.name)

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
