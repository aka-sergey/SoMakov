/* Compile one validated local frame clock without resampling across cuts. Node 18+. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const camera=require('./camera.js');

function writeTrajectory(source,destination){
  if(!source||!destination)throw Error('node export.js PLAN.json NEW.json');
  const bytes=fs.readFileSync(source);
  const source_sha256=require('node:crypto').createHash('sha256').update(bytes).digest('hex');
  const input=JSON.parse(bytes.toString('utf8'));
  if(input.state&&!['preview','final','plan'].includes(input.state))throw Error('unresolved Director brief');
  const plan=input.timeline??input;
  if(!['9:16','16:9','1:1'].includes(plan.format))throw Error('expected format 9:16, 16:9 or 1:1');
  const sample=camera.compileFrames(plan);
  if(input.frame_count&&input.frame_count!==sample.count)throw Error('Director frame count mismatch');
  const header={source_sha256,fps:plan.fps,format:plan.format,count:sample.count,intervals:sample.intervals};
  const dir=fs.mkdtempSync(path.join(path.dirname(path.resolve(destination)),'.vl-camera-'));
  const temp=path.join(dir,'trajectory.json');
  try{
    const fd=fs.openSync(temp,'wx');
    try{
      fs.writeFileSync(fd,JSON.stringify(header).slice(0,-1)+',"frames":[\n');
      for(let i=0;i<sample.count;i++){
        fs.writeFileSync(fd,(i?',\n':'')+JSON.stringify(sample(i)));
      }
      fs.writeFileSync(fd,'\n]}\n');
    }finally{fs.closeSync(fd);}
    fs.copyFileSync(temp,destination,fs.constants.COPYFILE_EXCL);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
  return header;
}
module.exports={writeTrajectory};
if(require.main===module)try{
  console.log(JSON.stringify(writeTrajectory(...process.argv.slice(2))));
}catch(e){console.error(e.message);process.exitCode=1;}
