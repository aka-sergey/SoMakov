'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{spawn}=require('node:child_process'),{pipeline}=require('node:stream/promises');
const {visualScene,browserView}=require('./scene.js');
const read=f=>fs.readFileSync(f,'utf8');
const readJSON=f=>JSON.parse(read(f));
const local=(...p)=>path.join(__dirname,...p);
const camera=local('../../cinema/scripts/camera.js');
const escaped=data=>JSON.stringify(data).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026');
// Same decimal round-to-even as the shot clock, including half frames.
function countFrames(fps,seconds){
 if(!Number.isInteger(fps))throw Error('Integer fps required');
 const [significand,pow='0']=String(seconds).split('e'),[integer,frac='']=significand.split('.');
 const e=Number(pow)-frac.length;
 const units=BigInt(integer+frac)*BigInt(fps)*10n**BigInt(Math.max(0,e)),scale=10n**BigInt(Math.max(0,-e));
 const whole=units/scale,rest=units%scale*2n;
 return Number(whole+(rest>scale||(rest===scale&&whole%2n===1n)?1n:0n))
}
async function run(){
 const [model,script,out,width='1280']=process.argv.slice(2);
 if(!out)throw Error('node deliver.js SCENE.json PLAN.json NEW.html|NEW.mp4 [width]');
 if(fs.existsSync(out))throw Error('Choose a new path');
 const scene=readJSON(model),plan=readJSON(script),movie=out.toLowerCase().endsWith('.mp4');
 if(!movie&&!out.toLowerCase().endsWith('.html'))throw Error('Choose HTML or MP4');
 if(!Number.isFinite(plan.seconds)||plan.seconds<=0||plan.seconds>600)throw Error('Expected 0 < seconds <= 600');
 if(plan.shots?.length&&(!plan.shots.every(s=>Number.isFinite(s.seconds)&&s.seconds>0)||Math.abs(plan.shots.reduce((t,s)=>t+s.seconds,0)-plan.seconds)>1e-6))throw Error('Shot duration mismatch');
 const localShots=plan.shots?.some(o=>o.camera_plan?.camera!==undefined);
 const track=localShots||plan.camera;
 const engine=visualScene(scene,plan,track?require(camera):null);
 if(!movie){
  const payload={title:scene.title,note:scene.note,units:scene.units,parts:scene.parts.map(({id,label,pos,size,color,offset,after,group})=>({id,label,pos,size,color,offset,after,group}))};
  // Include stage directions needed for playback only. Private interview data
  // and production notes must never become public via the HTML payload.
  const pathKeys=keys=>keys?.map(({p,target,span,yaw,pitch,fov,position,focus,aperture,roll})=>({p,target,span,yaw,pitch,fov,position,focus,aperture,roll}));
  const clock={seconds:plan.seconds,projection:plan.projection,fps:plan.fps,format:plan.format,
   events:plan.events?.map(({p,built,cut,explode,linear})=>({p,built,cut,explode,linear})),
   camera:pathKeys(plan.camera),shots:plan.shots?.map(({id,seconds,text,camera_plan:q})=>({id,seconds,text,
      camera_plan:localShots?{camera:pathKeys(q.camera),interval_frames:q.interval_frames,transition_in:q.transition_in}:undefined}))};
  const js=(track?read(camera):'')+'\n'+visualScene+'\n'+browserView+'\nbrowserView('+escaped(payload)+','+escaped(clock)+');';
  const page=read(local('audience.html')).replace('/*VL_INIT*/',()=>js);
  fs.writeFileSync(out,page,{flag:'wx'});return
 }
 const w=Number(width),aspect={'16:9':9/16,'9:16':16/9,'1:1':1}[plan.format||'16:9'],h=2*Math.round(w*aspect/2),fps=plan.fps||24,n=countFrames(fps,plan.seconds);
 if(!Number.isSafeInteger(w)||w%2||w<160||!h||w*h>8500000||!Number.isInteger(fps)||fps<1||fps>120||n<1)throw Error('Bad dimensions or fps');
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'vl-stage-')),file=path.join(tmp,'master.mp4');
 try{
  const ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-nostdin','-f','rawvideo','-pix_fmt','rgba','-s',w+'x'+h,'-r',String(fps),'-i','pipe:0','-an','-vcodec','libx264','-threads','3','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',file],{stdio:['pipe','ignore','inherit']});
  const done=new Promise((res,rej)=>{ff.once('error',rej);ff.once('close',code=>code===0?res():rej(Error('FFmpeg exit '+code)))});
  async function* frames(){for(let i=0;i<n;i++)yield Buffer.from(engine.frame(w,h,i/Math.max(1,n-1)).buf.buffer)}
  await Promise.all([done,pipeline(frames(),ff.stdin)]);
  fs.copyFileSync(file,out,fs.constants.COPYFILE_EXCL);
  console.log(n+' frames. Silent picture master. Finish captions and audio separately.');
 }finally{fs.rmSync(tmp,{recursive:true,force:true})}
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
