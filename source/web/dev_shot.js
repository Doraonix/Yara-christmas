/* 开发截图：node dev_shot.js 页面 输出 "js 表达式1;;表达式2" */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const [,,url,out,exprs='',w=412,h=892,dsf=1.5]=process.argv;const root=__dirname;
const mt={'.html':'text/html','.css':'text/css','.webp':'image/webp','.png':'image/png','.js':'text/javascript','.woff2':'font/woff2','.json':'application/json','.mp3':'audio/mpeg'};
(async()=>{const s=http.createServer((q,r)=>{const p=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mt[path.extname(p)]||'application/octet-stream'});r.end(d)})}).listen(0);
const port=s.address().port;const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const c=await b.newContext({viewport:{width:+w,height:+h},deviceScaleFactor:+dsf,isMobile:true,hasTouch:true});const p=await c.newPage();p.on('console',m=>{if(!/GPU stall|GL Driver/.test(m.text()))console.log('console:',m.text())});p.on('pageerror',e=>console.log('pageerror:',e.message));
await p.goto(`http://127.0.0.1:${port}/${url}`);await p.waitForFunction(()=>/^(ready|ERR)/.test(document.title),null,{timeout:60000});console.log(await p.title());
const L=exprs.split(';;').filter(Boolean);let i=0;for(const e of L.length?L:['0']){await p.evaluate(e=>new Promise(r=>requestAnimationFrame(()=>{eval(e);requestAnimationFrame(()=>r())})),e);await p.screenshot({path:out.replace('.png',(L.length>1?'_'+i:'')+'.png')});i++}
await b.close();s.close()})().catch(e=>{console.log(e);process.exit(1)});
