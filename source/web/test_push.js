// 推近的定格：node test_push.js 页面.html 输出目录 '[["名字",时刻],...]'
const {chromium}=require('playwright'); const [,,file,out,list]=process.argv; const fs=require('fs'); fs.mkdirSync(out,{recursive:true});
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}); const p=await b.newPage({viewport:{width:+(process.env.VW||412),height:+(process.env.VH||892)},deviceScaleFactor:+(process.env.DPR||1)}); p.on('pageerror',e=>console.log('PAGE',e.message));
 await p.goto('file://'+require('path').resolve(file)+'#debug-skip'); await p.waitForFunction(()=>self.YARA&&YARA.scene==='Knit',null,{timeout:60000});
 await p.evaluate(()=>{ YARA.need('opened'); }); await p.waitForFunction(()=>YARA.need('opened')&&YARA.ALL.Push.warm(),null,{timeout:60000});
 await p.evaluate(()=>{ const A=YARA.ALL.Push; self.T=0; const u=A.update; A.update=function(dt){ YARA.S.go=true; YARA.S.t=self.T; }; YARA.go('Push'); });
 for(const [n,t] of JSON.parse(list)){ await p.evaluate(t=>{ self.T=t; },t); await p.waitForTimeout(900); await p.screenshot({path:`${out}/${n}.png`}); }
 await b.close(); })();
