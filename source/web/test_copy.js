// 核对文案：node test_copy.js 页面.html 原文.txt  → 原文.txt 每行一句，和网页里真正显示出来的字逐个比对
const {chromium}=require('playwright'); const fs=require('fs'); const [,,file,src]=process.argv;
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}); const p=await b.newPage({viewport:{width:412,height:892}}); await p.goto('file://'+require('path').resolve(file)); await p.waitForFunction(()=>document.querySelector('#w-ending .l'),null,{timeout:60000});
 const got=await p.evaluate(()=>['opening','row6','surprise','ending'].map(k=>document.querySelector('#w-'+k).textContent)); const want=fs.readFileSync(src,'utf8').split('\n').filter(Boolean); const hex=s=>[...s].map(c=>c.codePointAt(0).toString(16)).join(' ');
 got.forEach((g,i)=>console.log(g===want[i]?'一字不差':'不一样！',JSON.stringify(g),g===want[i]?'':hex(g)+' / '+hex(want[i]||''))); await b.close(); })();
