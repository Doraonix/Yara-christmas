// 用真实手势测试织毛线：node test_knit.js 页面.html 输出目录
const {chromium}=require('playwright'); const [,,file,out]=process.argv; const fs=require('fs'); fs.mkdirSync(out,{recursive:true});
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}); const p=await b.newPage({viewport:{width:412,height:892},deviceScaleFactor:+(process.env.DPR||1),hasTouch:true,isMobile:true});
 const err=[]; p.on('pageerror',e=>err.push('PAGE '+e.message)); p.on('console',m=>{ if(m.type()!=='log') err.push(m.type()+' '+m.text()); });
 await p.goto('file://'+require('path').resolve(file)+'#debug-skip'); await p.waitForFunction(()=>self.YARA&&YARA.scene==='Knit',null,{timeout:60000});
 await p.evaluate(()=>{ YARA.S.gate=null; YARA.S.t=YARA.S.pos=8; }); await p.waitForFunction(()=>YARA.ALL.Knit.stock(8),null,{timeout:60000}).catch(()=>err.push('stock timeout')); 
 const st=()=>p.evaluate(()=>({t:+YARA.S.t.toFixed(3),pos:+YARA.S.pos.toFixed(3),tex:Object.keys(YARA.G.tex).length,date:document.querySelector('#w-date b:last-child')?.textContent}));
 const shot=async n=>p.screenshot({path:`${out}/${n}.png`});
 const c=await p.context().newCDPSession(p); const touch=(type,x,y)=>c.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y}]});
 const swipe=async(y0,y1,n,ms,end=true)=>{ await touch('touchStart',206,y0); for(let i=1;i<=n;i++){ await touch('touchMove',206,y0+(y1-y0)*i/n); await p.waitForTimeout(ms); } if(end) await touch('touchEnd'); };
 console.log('start',await st()); await shot('k0'); if(process.env.STILL){ for(const [n,v] of JSON.parse(process.env.STILL)){ await p.evaluate(v=>{ const K=YARA.ALL.Knit; K.update=()=>{}; YARA.S.t=v; YARA.S.sway=0; K.stock(v); },v); await p.waitForFunction(v=>YARA.ALL.Knit.stock(v),v,{timeout:20000,polling:50}); await p.waitForTimeout(250); await shot(n); } await b.close(); return; }
 await swipe(300,345,8,16,false); await p.waitForTimeout(350); console.log('half a row, finger still down',await st()); await shot('k1'); await touch('touchEnd'); await p.waitForTimeout(900); console.log('released',await st());
 await swipe(300,560,10,16); await p.waitForTimeout(1200); console.log('normal swipe down',await st()); await shot('k2');
 await swipe(560,300,10,16); await p.waitForTimeout(1200); console.log('swipe back',await st());
 for(let i=0;i<4;i++) await swipe(200,760,5,10); console.log('fast fling',await st()); await p.waitForTimeout(300); await shot('k3'); await p.waitForTimeout(1800); console.log('after fling',await st());
 await touch('touchStart',200,500); await touch('touchEnd'); await p.waitForTimeout(900); console.log('tap',await st());
 console.log('errors',err.slice(0,8)); await b.close(); })();
