const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
async function exercise(page,steps,view,issues) {
  const tests=[];
  for(const [index,s] of steps.entries()){
    if(!s||typeof s.click!=='string'||typeof s.expect!=='string'||typeof s.contains!=='string'||!s.contains.trim())throw Error('Use steps with click, expect and contains');
    const name=String(index+1);
    try{
      const before=s.changed?await page.locator(s.changed).screenshot({animations:'disabled'}):null;
      await page.locator(s.click).click({timeout:4000});
      const target=page.locator(s.expect);
      await target.waitFor({state:'visible',timeout:3000});
      await target.filter({hasText:s.contains}).first().waitFor({state:'visible',timeout:3000});
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      if(before&&before.equals(await page.locator(s.changed).screenshot({animations:'disabled'})))throw Error('view unchanged');
      await page.screenshot({path:view+'-'+name+'.png'});
      tests.push({step:index+1,passed:true});
    }catch(e){
      issues.push('Step '+name+': '+e.message.slice(0,160));
      tests.push({step:index+1,passed:false});
      break
    }
  }
  return tests
}
async function run(){
 const [file,out,actions]=process.argv.slice(2);
 if(!file || !out || !fs.statSync(file).isFile() || fs.existsSync(out))throw Error('Use an existing local HTML file and a new directory');
 const steps=actions?JSON.parse(fs.readFileSync(actions,'utf8')):[];
 if(!Array.isArray(steps)||steps.length>12||(actions&&!steps.length))throw Error('Supply 1 to 12 explicit local UI checks');
 const {chromium}=require(require.resolve('playwright',{paths:[process.cwd(),__dirname]}));
 const browser=await chromium.launch(process.env.VL_CHROME==='1'?{channel:'chrome'}:{});
 try{
  fs.mkdirSync(out);
  for(const [width,height] of [[1440,900],[390,844]]){
   const ctx=await browser.newContext({viewport:{width,height},offline:true,serviceWorkers:'block',acceptDownloads:false,hasTouch:width<500});
   const page=await ctx.newPage(),issues=[];
   page.setDefaultTimeout(4500);
   page.on('pageerror',e=>issues.push(e.message));
   page.on('console',m=>{if(m.type()==='error')issues.push(m.text())});
   page.on('requestfailed',req=>issues.push('Failed '+req.resourceType()));
   await ctx.route(/^https?:/,route=>{issues.push('External resource');return route.abort()});
   const url=pathToFileURL(path.resolve(file)).href;
   await page.goto(url,{waitUntil:'load',timeout:20000});
   await page.evaluate(()=>document.fonts.ready);
   await page.waitForTimeout(500);
   const report=await page.evaluate(()=>({overflow:document.documentElement.scrollWidth>innerWidth+1,canvases:document.querySelectorAll('canvas').length}));
   const view=path.join(out,String(width));
   await page.screenshot({path:view+'.png'});
   const tests=await exercise(page,steps,view,issues);
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))report.overflow=true;
   if(page.url().split('#')[0]!==url)issues.push('Unexpected navigation');
   console.log(JSON.stringify({width,height,...report,tests,issues:issues.slice(0,5)}));
   if(report.overflow||issues.length)process.exitCode=1;
   await ctx.close();
  }
 }finally{await browser.close()}
}
module.exports={exercise};
if(require.main===module)run().catch(e=>{console.error(e.message);process.exitCode=2});
