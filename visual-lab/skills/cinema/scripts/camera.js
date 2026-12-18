/* Visual Lab 4.2. Pure world camera sampler. The same clock drives replay, Blender and scrubbing. */
(function(root){
  'use strict';
  function check(ok,msg){ if (!ok) throw new Error(msg); }
  const vec=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
  const rad=Math.PI/180, subtract=(a,b)=>a.map((v,j)=>v-b[j]);
  const norm=a=>Math.hypot(...a);
  const ordered=a=>Array.isArray(a)&&a.length>0&&a[0]?.p===0&&
    a.every((k,i)=>Number.isFinite(k?.p)&&k.p<=1&&(!i||a[i-1].p<k.p));
  const defaultSpace={p:0,id:'main',origin:[0,0,0],unitsPerMeter:1};
  const fields=new Set(['p','target','span','yaw','pitch','fov','roll','focus','aperture','position']);
  function validateKey(k){
    for(const name of Object.keys(k))check(fields.has(name),'unsupported camera key field: '+name);
    check(vec(k.target)&&[k.span,k.yaw,k.pitch,k.fov].every(Number.isFinite)&&
      k.span>0&&Math.abs(k.pitch)<=90&&k.fov>0&&k.fov<179,'invalid target, span, yaw, pitch or fov');
    if(k.position!==undefined)check(vec(k.position)&&norm(subtract(k.position,k.target))>0,'bad camera position');
    if(k.roll!==undefined)check(Number.isFinite(k.roll),'invalid roll');
    if(k.focus!==undefined)check(Number.isFinite(k.focus)&&k.focus>0,'focus must be positive');
    if(k.aperture!==undefined)check(Number.isFinite(k.aperture)&&k.aperture>=0,'invalid aperture');
  }
  function spacesFor(spaces=[defaultSpace]){
    check(ordered(spaces),'spaces.p must increase from 0');
    for(const s of spaces){
      check(Object.keys(s).every(k=>['p','id','origin','unitsPerMeter'].includes(k)),'unsupported space field');
      check(typeof s.id==='string'&&s.id.trim()&&vec(s.origin)&&Number.isFinite(s.unitsPerMeter)&&s.unitsPerMeter>0,'bad space');
    }
    return p=>{
      let s=spaces[0];
      for(const q of spaces){ if(q.p>p)break; s=q; }
      return s;
    };
  }
  function convert(pose,s){
    const scale=s.unitsPerMeter;
    const local=a=>a.map((v,j)=>(v-s.origin[j])*scale);
    const out={...pose,space:s.id,position:local(pose.position),target:local(pose.target),
      span:pose.span*scale,focus:pose.focus*scale,distance:pose.distance*scale};
    check(vec(out.position)&&vec(out.target)&&[out.span,out.focus,out.distance].every(n=>Number.isFinite(n)&&n>0),
      'invalid camera magnitude');
    return out;
  }
  function track(keys){
    check(ordered(keys)&&keys[keys.length-1].p===1,'camera.p must increase from 0 to 1');
    keys.forEach(validateKey);
    const explicit=keys[0].position!==undefined;
    check(keys.every(k=>(k.position!==undefined)===explicit),'provide position on all keys of an explicit-eye track');
    const t=keys.map(k=>k.p);
    // Legacy monotone cubic with zero endpoint tangents. Hard cuts use separate tracks.
    function curve(read){
      const y=keys.map(read);
      const slopes=y.slice(1).map((v,i)=>(v-y[i])/(t[i+1]-t[i]));
      const m=y.map((_,i)=>{
        if(i===0||i===y.length-1)return 0;
        const a=slopes[i-1],b=slopes[i];
        return a*b>0?2*a*b/(a+b):0;
      });
      return (i,u,h)=>y[i]+u*u*(3-2*u)*(y[i+1]-y[i])+h*u*(1-u)*((1-u)*m[i]-u*m[i+1]);
    }
    const xyz=name=>[0,1,2].map(j=>curve(k=>k[name][j]));
    const targets=xyz('target'), eyes=explicit?xyz('position'):null;
    const yawAt=curve(k=>k.yaw), pitchAt=curve(k=>k.pitch), fovAt=curve(k=>k.fov);
    const rollAt=curve(k=>k.roll??0), apertureAt=curve(k=>k.aperture??0);
    const sizeAt=curve(k=>Math.log(k.span));
    const focusAt=keys.some(k=>k.focus!==undefined)
      ?curve(k=>k.focus??(explicit?norm(subtract(k.position,k.target)):k.span/(2*Math.tan(k.fov*rad/2)))):null;
    return function sample(p){
      check(Number.isFinite(p)&&p>=0&&p<=1,'progress must be 0..1');
      let i=0;
      while(i+2<t.length&&t[i+1]<=p)i++;
      const h=t[i+1]-t[i],u=(p-t[i])/h, at=c=>c(i,u,h);
      const target=targets.map(at), fov=at(fovAt),roll=at(rollAt),aperture=at(apertureAt);
      let yaw=at(yawAt),pitch=at(pitchAt),span=Math.exp(at(sizeAt)),distance,position;
      const extent=2*Math.tan(fov*rad/2);
      if(explicit){
        position=eyes.map(at);
        const delta=subtract(position,target), horizontal=Math.hypot(delta[0],delta[1]);
        distance=norm(delta);
        // Keep the eye fixed even as FOV changes. Only yaw at a pole needs an orientation hint.
        if(horizontal>distance*1e-12){
          const bearing=Math.atan2(delta[0],-delta[1])/rad;
          yaw=bearing+360*Math.round((yaw-bearing)/360);
        }
        pitch=Math.atan2(delta[2],horizontal)/rad;
        span=extent*distance;
      }else{
        distance=span/extent;
        const a=yaw*rad,b=pitch*rad;
        const flat=Math.abs(pitch)===90?0:Math.cos(b);
        const axis=[Math.sin(a)*flat,-Math.cos(a)*flat,Math.sin(b)];
        position=axis.map((v,j)=>target[j]+distance*v);
      }
      const focus=focusAt?at(focusAt):distance;
      // Proper screen up even for a vertical optical axis. Roll is about camera-local +Z.
      const a=yaw*rad,b=pitch*rad,r=roll*rad;
      const right=[Math.cos(a),Math.sin(a),0];
      const upright=[-Math.sin(a)*Math.sin(b),Math.cos(a)*Math.sin(b),Math.cos(b)];
      const up=upright.map((v,j)=>v*Math.cos(r)-right[j]*Math.sin(r));
      check(vec(position)&&vec(target)&&vec(up)&&distance>0&&focus>0&&
        [span,distance,focus,roll,aperture,fov].every(Number.isFinite),'invalid camera magnitude or coincident eye and target');
      return {p,position,target,up,fov,focus,span,yaw,pitch,distance,roll,aperture};
    };
  }

  // Match Fraction(str(seconds)) and cumulative round-to-even in timing.py.
  function fraction(value){
    const text=String(value).trim();
    check(text.length>0&&text.length<160,'invalid duration');
    if(/^\d+\/[1-9]\d*$/.test(text))return text.split('/').map(BigInt);
    const m=/^\+?(\d*)(?:\.(\d*))?(?:e([+-]?\d+))?$/i.exec(text);
    check(m&&(m[1]||m[2])&&Math.abs(Number(m[3]||0))<=150,'invalid duration '+text);
    const places=(m[2]||'').length-Number(m[3]||0);
    return [BigInt(m[1]+(m[2]||''))*10n**BigInt(Math.max(0,-places)),10n**BigInt(Math.max(0,places))];
  }
  function gcd(a,b){while(b)[a,b]=[b,a%b];return a;}
  function roundEven(n,d){
    const q=n/d, r=2n*(n%d);
    return Number(q+(r>d||(r===d&&q%2n===1n)?1n:0n));
  }
  function intervals(plan){
    check(Number.isInteger(plan.fps)&&plan.fps>=1&&plan.fps<=120,'integer fps 1..120 required');
    const fps=BigInt(plan.fps), total=fraction(plan.seconds);
    const shots=plan.shots?.length?plan.shots:[{id:'main',seconds:plan.seconds}];
    check(Array.isArray(shots),'expected shots');
    let t=0n,scale=1n,first=0;
    const ids=new Set();
    const rows=shots.map(s=>{
      check(typeof s.id==='string'&&s.id.trim()&&!ids.has(s.id),'missing or repeated shot id');
      ids.add(s.id);
      const [n,d]=fraction(s.seconds);
      check(n*fps>=d,'shot shorter than one frame: '+s.id);
      const common=gcd(scale,d);
      t=t*(d/common)+n*(scale/common);
      scale*=d/common;
      const endExclusive=roundEven(t*fps,scale);
      check(endExclusive>first&&Number.isSafeInteger(endExclusive),'empty or oversized shot: '+s.id);
      const cp=s.camera_plan;
      if(cp?.interval_frames!==undefined){
        const a=cp.interval_frames;
        check(Array.isArray(a)&&a.length===2&&a[0]===first&&a[1]===endExclusive,'interval_frames mismatch: '+s.id);
      }
      if(cp?.event_frame!==undefined&&cp.event_frame!==null){
        check(Number.isSafeInteger(cp.event_frame)&&first<=cp.event_frame&&cp.event_frame<endExclusive,'event outside shot: '+s.id);
      }
      if(cp?.transition_in!==undefined)check(['cut','continue'].includes(cp.transition_in),'unsupported transition: '+s.id);
      const row={id:s.id,first,endExclusive};first=endExclusive;return row;
    });
    check(t*total[1]===total[0]*scale,'total duration mismatch');
    return rows;
  }

  function verifyJoin(previous,current){
    if(current.cp.transition_in!=='continue')return;
    // Compare in world units so that switching output units cannot invent a jump.
    const sample=(row,offset)=>row.world(Math.max(0,Math.min(row.n-1,offset))/Math.max(1,row.n-1));
    const a=sample(previous,previous.n-1),b=sample(current,0);
    const ref=a.span, id=previous.id+' -> '+current.id;
    function vector(o){
      return [...o.position.map(x=>x/ref),...o.target.map(x=>x/ref),...o.up,
        o.fov*rad, Math.log(o.span), Math.log(o.focus),Math.log1p(o.aperture)];
    }
    const A=vector(a),B=vector(b);
    check(norm(subtract(A,B))<=1e-5,'continue pose mismatch: '+id);
    // An interpolated endpoint can have zero derivative yet jump a large distance in one displayed frame.
    // Compare one-sided sampled velocities. Ease-to-rest gets additional room if actually slowing down.
    const pre=vector(sample(previous,previous.n-2)),post=vector(sample(current,1));
    const left=subtract(A,pre),right=subtract(post,B);
    const slowdown=(step,prior)=>norm(step)<0.6*norm(prior)?norm(step):0;
    const slack=slowdown(left,subtract(pre,vector(sample(previous,previous.n-3))))+
      slowdown(right,subtract(vector(sample(current,2)),post));
    check(norm(subtract(left,right))<=0.035+Math.min(0.10,slack),'continue speed mismatch: '+id);
  }
  function clock(plan){
    const rows=intervals(plan), count=rows[rows.length-1].endExclusive, last=Math.max(1,count-1);
    const local=plan.shots?.some(s=>s.camera_plan?.camera!==undefined);
    check(!(local&&plan.camera!==undefined),'choose either local shot cameras or a global camera');
    const world=local?null:track(plan.camera);
    const space=spacesFor(plan.spaces);
    const tracks=rows.map((row,i)=>{
      const cp=plan.shots?.[i]?.camera_plan||{};
      if(local)check(Array.isArray(cp.camera),'missing local camera: '+row.id);
      if(cp.spaces!==undefined)check(local&&plan.spaces===undefined,'choose one space clock');
      return {...row,n:row.endExclusive-row.first,cp,world:local?track(cp.camera):world,
        space:cp.spaces===undefined?null:spacesFor(cp.spaces)};
    });
    if(local)for(let j=1;j<tracks.length;j++)verifyJoin(tracks[j-1],tracks[j]);
    function sample(index){
      check(Number.isFinite(index)&&index>=0&&index<=count-1,'frame outside timeline');
      let low=0,high=tracks.length;
      while(low+1<high){
        const mid=Math.floor((low+high)/2);
        if(tracks[mid].first<=index)low=mid;else high=mid;
      }
      const row=tracks[low],p=index/last;
      const localP=Math.min(1,(index-row.first)/Math.max(1,row.n-1));
      const pose=row.world(local?localP:p);
      const s=row.space?row.space(localP):space(p);
      return {...convert(pose,s),p,localP,shot:row.id};
    }
    return {sample,count,intervals:rows};
  }
  function compileFrames(plan){
    const m=clock(plan);
    function frame(i){
      check(Number.isSafeInteger(i),'frame index must be an integer');
      return {i,...m.sample(i)};
    }
    return Object.assign(frame,{count:m.count,intervals:m.intervals});
  }
  function compile(plan){
    if(plan.shots?.some(s=>s.camera_plan?.camera!==undefined)){
      const m=clock(plan);
      return p=>{
        check(Number.isFinite(p)&&p>=0&&p<=1,'progress must be 0..1');
        const index=p*(m.count-1),near=Math.round(index);
        // Correct only float roundoff at an exact frame boundary.
        return m.sample(Math.abs(index-near)<=4*Number.EPSILON*Math.max(1,index)?near:index);
      };
    }
    const world=track(plan.camera),space=spacesFor(plan.spaces);
    return p=>convert(world(p),space(p));
  }
  const api={compile,compileFrames,intervals,sample:(plan,p)=>compile(plan)(p)};
  if(typeof module==='object'&&module.exports){
    module.exports=api;
    if(require.main===module){
      const [file,p]=process.argv.slice(2);
      check(file&&p,'node camera.js PLAN.json PROGRESS');
      console.log(JSON.stringify(api.sample(JSON.parse(require('fs').readFileSync(file,'utf8')),Number(p))));
    }
  }else root.VLCamera=api;
})(globalThis);
