// 第一屏：node test_first.js 页面.html 输出目录  → 不同屏幕打开后的样子，以及打开到能看见画面用了多久
const {chromium}=require('playwright'); const [,,file,out]=process.argv; const fs=require('fs'); fs.mkdirSync(out,{recursive:true});
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 for(const [w,h,d] of [[412,892,3],[360,640,2],[1440,860,1]]){ const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:d}); const err=[]; p.on('pageerror',e=>err.push(e.message)); const t=Date.now();
  await p.goto('file://'+require('path').resolve(file)+'#debug',{waitUntil:'commit'}); await p.waitForFunction(()=>self.YARA&&YARA.scene==='Bow'&&document.querySelector('#dark').style.opacity==='0',null,{timeout:60000}); const ms=Date.now()-t; await p.waitForTimeout(3400); await p.screenshot({path:`${out}/first_${w}.png`}); console.log(w+'x'+h,'visible after',ms,'ms','errors',err); await p.close(); }
 await b.close(); })();
