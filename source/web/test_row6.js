// 从头滑到第 6 行：检查停顿、那句话、日期、继续、回滑。node test_row6.js 页面.html 输出目录
const {chromium}=require('playwright'); const [,,file,out]=process.argv; const fs=require('fs'); fs.mkdirSync(out,{recursive:true});
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=user-gesture-required']}); const p=await b.newPage({viewport:{width:412,height:892},deviceScaleFactor:+(process.env.DPR||1),hasTouch:true,isMobile:true});
 const err=[]; p.on('pageerror',e=>err.push('PAGE '+e.message)); p.on('console',m=>{ if(m.type()==='error'||(m.type()==='warning'&&!/GPU stall/.test(m.text()))) err.push(m.type()+' '+m.text()); });
 await p.goto('file://'+require('path').resolve(file)+'#debug-skip'); await p.waitForFunction(()=>self.YARA&&YARA.scene==='Knit'&&YARA.G.tex.strip_00b,null,{timeout:60000});
 const st=()=>p.evaluate(()=>({t:+YARA.S.t.toFixed(2),pos:+YARA.S.pos.toFixed(2),gate:YARA.S.gate,date:document.querySelector('#w-date b:last-child')?.textContent,gold:document.querySelector('#w-date').className,row6:document.querySelector('#w-row6').className,snd:YARA.Sound.state}));
 const shot=async n=>p.screenshot({path:`${out}/${n}.png`}); const c=await p.context().newCDPSession(p); const touch=(type,x,y)=>c.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y}]});
 const swipe=async(y0,y1,n,ms)=>{ await touch('touchStart',206,y0); for(let i=1;i<=n;i++){ await touch('touchMove',206,y0+(y1-y0)*i/n); await p.waitForTimeout(ms); } await touch('touchEnd'); };
 await p.waitForTimeout(1500); console.log('idle hint',JSON.stringify(await st())); await shot('r0');
 await swipe(300,420,8,16); await p.waitForTimeout(1500); console.log('first swipe',JSON.stringify(await st())); await shot('r1');
 for(let i=0;i<5;i++){ await swipe(250,700,8,12); await p.waitForTimeout(250); } console.log('five fast swipes',JSON.stringify(await st()));
 await p.waitForFunction(()=>YARA.S.t>=5.99,null,{timeout:20000}); await p.waitForTimeout(1500); console.log('at the gold row',JSON.stringify(await st())); await shot('r2');
 await swipe(250,600,8,12); await p.waitForTimeout(700); console.log('swipe while it is held',JSON.stringify(await st()));
 await p.waitForTimeout(1800); await swipe(250,520,8,12); await p.waitForTimeout(1500); console.log('goes on',JSON.stringify(await st())); await shot('r3');
 await swipe(700,250,8,12); await p.waitForTimeout(2200); console.log('back past row 6',JSON.stringify(await st())); await shot('r4');
 console.log('errors',err.slice(0,6)); await b.close(); })();
