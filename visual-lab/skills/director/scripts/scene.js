/* Visual Lab 4.2, software box rasterizer. Local shots use perspective. Same logic in a browser and Node. */
'use strict';
function visualScene(scene,plan,cam){
 const finite=Number.isFinite, clamp=(n,l=0,h=1)=>Math.min(h,Math.max(l,n)),ease=n=>n*n*(3-2*n);
 const good=(test,msg)=>{if(!test)throw Error(msg)};
 const vec=a=>Array.isArray(a)&&a.length===3&&a.every(finite);
 good(scene.units==='m'&&Array.isArray(scene.parts)&&scene.parts.length&&scene.parts.length<=4000,'Expected 1..4000 metric parts');
 const parts=scene.parts,ids=new Set(),lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 const rgb=parts.map((p,i)=>{
  good(typeof p.id==='string'&&p.id&&!ids.has(p.id)&&vec(p.pos)&&vec(p.size)&&p.size.every(n=>n>0)&&vec(p.offset||[0,0,0]),'bad part '+i);
  good((p.after||[]).every(k=>ids.has(k)),'unsorted dependency: '+p.id);
  ids.add(p.id);
  for(let j=0;j<3;j++){lo[j]=Math.min(lo[j],p.pos[j]-p.size[j]/2);hi[j]=Math.max(hi[j],p.pos[j]+p.size[j]/2)}
  const c=p.color||'#ae8350';good(/^#[a-f0-9]{6}$/i.test(c),'invalid color');
  return c.slice(1).match(/../g).map(s=>parseInt(s,16))
 });
 const mid=lo.map((x,i)=>(hi[i]+x)/2),diag=Math.hypot(...hi.map((x,i)=>x-lo[i]));
 good(finite(diag)&&diag>0,'empty scene');
 const local=plan.shots?.some(o=>o.camera_plan?.camera!==undefined);
 const perspective=Boolean(local||plan.projection==='perspective');
 const tracks=local?plan.shots.map(o=>o.camera_plan):[plan];
 const vsub=(a,b)=>a.map((v,k)=>v-b[k]);
 const dot=(a,b)=>a.reduce((s,v,k)=>s+v*b[k],0);
 const unit=a=>{const r=Math.hypot(...a);good(r>1e-12,'Camera basis is singular');return a.map(v=>v/r)};
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 for(const tr of tracks){
  good(tr&&!tr.spaces,'Multi-space motion requires a scene per space');
  for(const key of tr.camera||[]){
   good(!key.aperture&&!key.dof,'Depth of field requires Blender. Box views do not simulate lens blur.');
   good(perspective||(!key.roll&&!key.position),'Use projection=perspective or Blender for roll or a fixed eye.');
  }
 }
 good(!plan.spaces,'Multi-space motion requires a scene per space');
 const sampler=local?cam.compileFrames(plan):null;
 const pose=local?p=>sampler(Math.round(p*(sampler.count-1))):
    plan.camera?cam.compile(plan):p=>({target:mid,span:diag*1.12,yaw:30+26*p,pitch:24,fov:38});
 const keys=plan.events||[{p:0,built:0},{p:1,built:1}];
 good(keys.length>=2&&keys[0].p===0&&keys.at(-1).p===1&&keys.every((o,i)=>finite(o.p)&&(!i||o.p>keys[i-1].p)&&['cut','built','explode'].every(k=>o[k]===undefined||finite(o[k])&&o[k]>=0&&o[k]<=1)),'events must increase from 0 to 1');
 function state(p){
  let j=1;while(j<keys.length-1&&keys[j].p<p)j++;
  let a=keys[j-1],b=keys[j],t=(p-a.p)/(b.p-a.p);if(!a.linear)t=ease(t);
  let sample=(k,v)=>(a[k]??v)*(1-t)+(b[k]??v)*t;
  return {...pose(p),cut:sample('cut',0),explode:sample('explode',0),built:sample('built',1)}
 }
 function frame(w,h,p,override={}){
  good(Number.isInteger(w)&&w>0&&Number.isInteger(h)&&h>0&&w*h<=10000000&&finite(p)&&p>=0&&p<=1,'bad frame');
  const data={...state(p),...override};
  let {target,span,yaw,pitch,cut,explode,built,position,up,fov,roll=0}=data;
  const W=w*h,buf=new Uint8ClampedArray(W*4),zbuf=new Float32Array(W).fill(-Infinity),hit=new Int32Array(W).fill(-1);
  let a=yaw*Math.PI/180,b=pitch*Math.PI/180,s=Math.sin(a),c=Math.cos(a),q=Math.sin(b),r=Math.cos(b);
  let scale=Math.min(h,w*1.06)/span,X=[c,s,0],Y=[s*q,-c*q,-r],Z=[s*r,-c*r,q];
  // Eye + guide vectors remain valid at both poles. Rotations with manual controls
  // are recomputed from one frozen reference pose, never from the next animation pose.
  let eye,forward,right,top,lens,near;
  if(perspective){
   lens=.5*h/Math.tan(fov*Math.PI/360);
   near=diag*1e-6;
   const distance=span*lens/h;
   if(override.locked||!position){
    const t=roll*Math.PI/180;
    position=target.map((v,i)=>v+Z[i]*distance);
    up=Y.map((v,i)=>-v*Math.cos(t)-X[i]*Math.sin(t));
   }
   eye=position;forward=unit(vsub(target,eye));
   right=unit(cross(forward,up));top=cross(right,forward);
   scale=lens/Math.hypot(...vsub(target,eye));
  }
  function world(v){
   const d=vsub(v,eye);
   return [dot(d,right),-dot(d,top),dot(d,forward)]
  }
  function perspectiveFace(center,size,d,sign,col,light,id){
   const u=(d+1)%3,k=(d+2)%3;
   // Convex near-plane clip in camera space. Depth is reciprocal distance,
   // affine across a projected plane, so oblique overlapping boxes pick correctly.
   const corners=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([m,n])=>{
     const v=center.slice();v[d]+=sign*size[d]/2;v[u]+=m*size[u]/2;v[k]+=n*size[k]/2;
     return world(v)
   });
   const pts=[];
   function add([x,y,z]){const iz=1/z;pts.push([w/2+x*lens*iz,h/2+y*lens*iz,iz])}
   for(let j=0;j<4;j++){
    const a=corners[(j+3)%4], b=corners[j];
    if((a[2]>=near)!==(b[2]>=near)){
      const t=(near-a[2])/(b[2]-a[2]);
      add([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),near]);
    }
    if(b[2]>=near)add(b)
   }
   if(pts.length<3)return;
   let y0=Infinity,y1=-Infinity,x0=Infinity,x1=-Infinity;
   const edges=[];
   for(let j=0;j<pts.length;j++){
    const m=pts[j],n=pts[(j+1)%pts.length];
    y0=Math.min(y0,m[1]);y1=Math.max(y1,m[1]);
    x0=Math.min(x0,m[0]);x1=Math.max(x1,m[0]);
    if(m[1]===n[1])continue;
    const dy=n[1]-m[1],dx=(n[0]-m[0])/dy;
    edges.push([Math.min(m[1],n[1]),Math.max(m[1],n[1]),m[0],m[1],m[2],dx,(n[2]-m[2])/dy,1/Math.hypot(1,dx)])
   }
   if(x1<0||x0>=w||y1<0||y0>=h)return;
   for(let y=Math.max(0,Math.ceil(y0-.5)),end=Math.min(h,Math.ceil(y1-.5));y<end;y++){
    let left=Infinity,right=-Infinity,zl,zr,la,ra;
    const yy=y+.5;
    for(const e of edges){
      if(yy<e[0]||yy>=e[1])continue;
      const xx=e[2]+(yy-e[3])*e[5],zz=e[4]+(yy-e[3])*e[6];
      if(xx<left){left=xx;zl=zz;la=e[7]}
      if(xx>right){right=xx;zr=zz;ra=e[7]}
    }
    if(right<=left)continue;
    const dz=(zr-zl)/(right-left),edge=Math.min(yy-y0,y1-yy);
    for(let x=Math.max(0,Math.ceil(left-.5)),lim=Math.min(w,Math.ceil(right-.5));x<lim;x++){
      const index=y*w+x,rel=x+.5-left,z=zl+rel*dz;
      if(z<=zbuf[index])continue;
      zbuf[index]=z;hit[index]=id;
      const l=light*(.82+.18*clamp(Math.min(rel*la,(right-x-.5)*ra,edge)*.87)),o=4*index;
      buf[o]=col[0]*l;buf[o+1]=col[1]*l;buf[o+2]=col[2]*l;
    }
   }
  }
  function project(v){
   if(perspective){
     const [a,b,z]=world(v);
     return [w/2+a*lens/Math.max(near,z),h/2+b*lens/Math.max(near,z),z]
   }
   let x=v[0]-target[0],y=v[1]-target[1],z=v[2]-target[2];
   return [w*.5+(x*c+y*s)*scale,h*.5+(x*s*q-y*c*q-z*r)*scale,(x*s-y*c)*r+z*q]
  }
  let floor=project([mid[0],mid[1],lo[2]])[1],sx=scale*diag*.38,sy=sx*.20;
  for(let y=0;y<h;y++){
   let t=y/h,dy=(y-floor)/sy,base=247-11*t;
   for(let x=0;x<w;x++){
    let dx=(x-w*.5)/sx,oc=31/(1+Math.pow(1.7*dx*dx+dy*dy,2)),k=(x+y*w)*4;
    buf[k]=base-oc;buf[k+1]=base-oc+1;buf[k+2]=base-oc-3;buf[k+3]=255
   }
  }
  let count=0;
  parts.forEach((v,id)=>{
    let shown=clamp(built*parts.length-id);if(!shown)return;
    const disp=explode+(1-explode)*(1-ease(shown));
    const size=v.size.slice(),center=v.pos.map((val,i)=>val+disp*(v.offset?.[i]||0));
    const clip=lo[1]+cut*(hi[1]-lo[1]);
    let sliced=false;
    if(cut>0&&center[1]-size[1]/2<clip){
      let len=center[1]+size[1]/2-clip;if(len<=1e-8)return;
      center[1]=clip+len/2;size[1]=len;sliced=true
    }
    count++;
    for(let d=0;d<3;d++){
      if(perspective){
        const dist=eye[d]-center[d];
        if(Math.abs(dist)<=size[d]*.5)continue;
        const col=id===override.active?[246,107,48]:sliced&&d===1&&dist<0?[248,113,60]:rgb[id];
        const shade=d===2?(dist>0?1.13:.66):d===0?(dist>0?.72:.90):(dist<0?1:.8);
        perspectiveFace(center,size,d,Math.sign(dist),col,shade*(.94+.06*clamp((center[2]-lo[2])/diag)),id);
        continue;
      }
      if(Math.abs(Z[d])<1e-6)continue;
      let u=(d+1)%3,vv=(d+2)%3;
      let far=center.map((val,n)=>val+size[n]*.5*(n===d?Math.sign(Z[d]):-1));
      let [ox,oy,oz]=project(far),ax=X[u]*size[u]*scale,ay=Y[u]*size[u]*scale,az=Z[u]*size[u],bx=X[vv]*size[vv]*scale,by=Y[vv]*size[vv]*scale,bz=Z[vv]*size[vv],det=ax*by-ay*bx;
      if(Math.abs(det)<.01)continue;
      let minx=Math.max(0,Math.floor(ox+Math.min(0,ax)+Math.min(0,bx))),maxx=Math.min(w,Math.ceil(ox+Math.max(0,ax)+Math.max(0,bx)));
      let miny=Math.max(0,Math.floor(oy+Math.min(0,ay)+Math.min(0,by))),maxy=Math.min(h,Math.ceil(oy+Math.max(0,ay)+Math.max(0,by)));
      let au=by/det,av=-ay/det,bu=-bx/det,bv=ax/det;
      const col=id===override.active?[246,107,48]:sliced&&d===1&&Z[1]<0?[248,113,60]:rgb[id];
      let light=(d===2?1.14:d===0?(Z[d]>0?.72:.90):(Z[d]<0?1:.8))*(.91+.09*clamp((center[2]-lo[2])/diag));
      let hua=Math.abs(det)/Math.hypot(bx,by),hva=Math.abs(det)/Math.hypot(ax,ay);
      for(let y=miny;y<maxy;y++){
        let A=(minx+.5-ox)*au+(y+.5-oy)*bu,B=(minx+.5-ox)*av+(y+.5-oy)*bv;
        for(let x=minx;x<maxx;x++,A+=au,B+=av){
          if(A<0||A>1||B<0||B>1)continue;
          let z=oz+az*A+bz*B,k=y*w+x;
          if(z<zbuf[k])continue;
          zbuf[k]=z;hit[k]=id;
          let dist=Math.min(Math.min(A,1-A)*hua,Math.min(B,1-B)*hva);
          let l=light*(.74+.26*clamp(dist*.82)),m=k*4;
          buf[m]=col[0]*l;buf[m+1]=col[1]*l;buf[m+2]=col[2]*l
        }
      }
    }
  });
  return {buf,hit,count}
 }
 // Pixel ownership after depth testing. A nonzero count alone does not establish readability.
 function visibility(image,width,anchors){
  const indices=new Map();
  for(const name of anchors){
   const id=parts.findIndex(v=>v.id===name);
   good(id>=0,'Unknown visibility anchor: '+name);
   indices.set(id,{name,pixels:0,rect:null});
  }
  for(let i=0;i<image.hit.length;i++){
    const row=indices.get(image.hit[i]);if(!row)continue;
    const x=i%width,y=Math.floor(i/width);row.pixels++;
    if(!row.rect){row.rect=[x,y,x+1,y+1];continue}
    const b=row.rect;
    b[0]=Math.min(b[0],x);b[1]=Math.min(b[1],y);
    b[2]=Math.max(b[2],x+1);b[3]=Math.max(b[3],y+1)
  }
  return [...indices.values()]
 }
 return {state,frame,visibility,parts,mid,diag,perspective,intervals:sampler?.intervals,frames:sampler?.count}
}
function browserView(scene,plan){
 const get=k=>document.getElementById(k),el=get('v'),ctx=el.getContext('2d',{alpha:false}),ui=visualScene(scene,plan,window.VLCamera);
 const text=(k,s)=>get(k).textContent=s;
 const track=Boolean(ui.intervals),frames=ui.frames||1001,den=Math.max(1,frames-1);
 let seek=get('seek'),p=track?0:1,manual={},playing=false,stamp=0,held=null,img,dirty=false,raf;
 seek.max=String(den);
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const dur=plan.seconds||10;
 function stop(){playing=false;cancelAnimationFrame(raf);text('play',reduced?'Вперёд':'▶ Пуск')}
 const run=get('shots');
 if(track)ui.intervals.forEach(({first,endExclusive},index)=>{
    const b=document.createElement('button');b.type='button';
    b.textContent=String(index+1).padStart(2,'0');
    b.title=plan.shots[index].text||('План '+(index+1));b.setAttribute('aria-label',b.title);
    b.onclick=()=>{stop();p=first/den;manual.active=-1;draw()};
    run.appendChild(b);
 });
 function render(){
   const w0=el.clientWidth||1,h0=el.clientHeight||1;
   const d=Math.min(devicePixelRatio,2,1600/w0,1440/h0);
   const w=Math.max(1,Math.round(w0*d)),h=Math.max(1,Math.round(h0*d));
   if(el.width!==w||el.height!==h){el.width=w;el.height=h}
   const frame=Math.round(p*den),q=track?frame/den:p;
   img=ui.frame(w,h,q,manual);
   ctx.putImageData(new ImageData(img.buf,w,h),0,0);
   seek.value=String(frame);
   const time=track?frame/plan.fps:p*dur;
   text('stat',time.toFixed(1)+' / '+dur.toFixed(1)+' с');
   const part=ui.parts[manual.active];
   let ms=0,idx=track?ui.intervals.findIndex(row=>row.first<=frame&&frame<row.endExclusive):
     (plan.shots||[]).findIndex(o=>{ms+=o.seconds;return p*dur<ms});
   if(idx<0)idx=(plan.shots||[]).length-1;
   const shot=plan.shots?.[idx];
   Array.from(run.children).forEach((el,j)=>el.setAttribute('aria-current',idx===j?'step':'false'));
   get('reset').disabled=!manual.locked&&!manual.cut&&!manual.explode&&(manual.active==null||manual.active<0)&&(!track?p===1:true);
   get('slice').setAttribute('aria-pressed',String(Boolean(manual.cut)));
   get('apart').setAttribute('aria-pressed',String(Boolean(manual.explode)));
   text('mode',manual.locked?'Ручной ракурс':track?'Камера по сценарию':'Поворот модели');
   text('caption',part?part.label||part.id:manual.cut?'Разрез по глубине':manual.explode?'Разнесённые детали':(manual.locked&&track?'Свободный обзор':shot?.text||scene.title));
   text('sub',part?(part.group||'Деталь')+'  ·  '+part.size.map(x=>Math.round(x*1000)).join(' × ')+' мм':(manual.locked?(track?'Камера закреплена. Нажмите «К сценарию» для возврата.':'Камера закреплена. Нажмите «Сброс» для возврата.'):scene.note||'Схематическая модель'));
 }
 function draw(){if(!dirty){dirty=true;requestAnimationFrame(()=>{dirty=false;render()})}}
 function tick(t){if(!playing)return;p=Math.min(1,Math.max(0,(t-stamp)/1000/dur));if(p>=1)stop();draw();if(playing)raf=requestAnimationFrame(tick)}
 seek.oninput=()=>{stop();manual.active=-1;if(!track){if(manual.locked){delete manual.cut;delete manual.explode;delete manual.built}else manual={}};p=+seek.value/den;draw()};
 function start(){
  if(playing){stop();return}
  if(p>=1)p=0;
  manual.active=-1;
  if(!track){if(manual.locked){delete manual.cut;delete manual.explode;delete manual.built}else manual={}}
  if(reduced){p=Math.min(1,p+.1);draw();return}
  stamp=performance.now()-p*dur*1000;playing=true;text('play','Ⅱ Пауза');raf=requestAnimationFrame(tick)
 }
 get('play').onclick=start;
 get('repeat').onclick=()=>{stop();p=0;manual.active=-1;draw();if(!reduced)start()};
 function change(opts){stop();manual={...manual,active:-1,...opts};draw()}
 get('reset').onclick=()=>{stop();manual={};if(!track)p=1;draw()};
 get('slice').onclick=()=>{if(!track)p=1;change({cut:manual.cut?0:.46,explode:0,built:1})};
 get('apart').onclick=()=>{
   if(!track)p=1;
   const opts={explode:manual.explode?0:1,cut:0,built:1};
   if(!track&&!manual.locked)opts.span=manual.explode?ui.state(1).span:ui.diag*1.72;
   change(opts);
 };
 function lock(){
   if(manual.locked)return;
   const {target,yaw,pitch,span,fov,roll}=ui.state(track?Math.round(p*den)/den:p);
   Object.assign(manual,{target:target.slice(),yaw,pitch,span,fov,roll,locked:true});
 }
 function shift(dx,dy){lock();change({yaw:manual.yaw+dx,pitch:Math.max(-90,Math.min(90,manual.pitch+dy))})}
 function zoom(f){lock();change({span:Math.max(ui.diag*.0001,Math.min(ui.diag*50,manual.span*f))})}
 el.onpointerdown=e=>{stop();held=[e.clientX,e.clientY,false];el.setPointerCapture(e.pointerId)};
 el.onpointermove=e=>{if(!held)return;let x=e.clientX-held[0],y=e.clientY-held[1];if(held[2]||Math.abs(x)+Math.abs(y)>3){shift(x*.44,y*.31);held=[e.clientX,e.clientY,true]}};
 el.onpointerup=e=>{if(held&&!held[2]&&img){let b=el.getBoundingClientRect();change({active:img.hit[Math.floor((e.clientY-b.top)*el.height/b.height)*el.width+Math.floor((e.clientX-b.left)*el.width/b.width)]??-1})}held=null};
 el.onpointercancel=()=>held=null;
 el.onwheel=e=>{e.preventDefault();zoom(e.deltaY>0?1.1:1/1.1)};
 el.onkeydown=e=>{let k=e.key;if(k==='ArrowLeft'||k==='ArrowRight')shift(k==='ArrowLeft'?-10:10,0);else if(k==='ArrowUp'||k==='ArrowDown')shift(0,k==='ArrowUp'?7:-7);else if(k==='+'||k==='-')zoom(k==='+'?.87:1.15);else return;e.preventDefault()};
 get('plus').onclick=()=>zoom(.82);get('minus').onclick=()=>zoom(1/.82);
 text('title',scene.title||'Модель');document.title=scene.title||'Модель';
 get('apart').hidden=!ui.parts.some(o=>o.offset?.some(v=>v!==0));
 if(!track)text('reset','Сброс');
 window.addEventListener('resize',draw);stop();render()
}
module.exports={visualScene,browserView};
