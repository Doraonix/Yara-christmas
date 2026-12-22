/* 备用：手机不支持 WebGL2 时，用整张图片代替动画，点一下往下走一步。文案一句不少 */
const Plain={async start(o){ const {M,bytes,say,hush,words}=o, $=i=>document.getElementById(i), box=$('plain'), stage=$('stage'), wait=ms=>new Promise(r=>setTimeout(r,ms)); box.style.display='block'; $('cv').style.display='none';
  const W=()=>stage.clientWidth, H=()=>stage.clientHeight, load=async n=>{ const im=new Image(); im.src=URL.createObjectURL(new Blob([await bytes(M.img[n])],{type:'image/webp'})); await im.decode().catch(()=>{}); return im; };
  // 和正常版同样的取景：包裹对中，织片从上边对齐
  const put=(el,r,mid)=>{ const k=Math.max(W()/28.4,H()/61.49), x0=W()/2-11*k, h=61.49*k, y0=(mid?Math.min(0,Math.max(H()-h,H()/2-(6.3+30.745-5.9)*k)):0)+(6.3+30.745)*k; Object.assign(el.style,{left:x0+r[0]*k+'px',top:y0-r[3]*k+'px',width:(r[2]-r[0])*k+'px',height:(r[3]-r[1])*k+'px'}); };
  const show=async(n,mid)=>{ const im=await load(n); put(im,M.img[n].r,mid); box.append(im); im.getBoundingClientRect(); im.classList.add('on'); return im; };
  const row6=async()=>{ const c=document.createElement('canvas'), d=Math.min(devicePixelRatio||1,2), g=c.getContext('2d'), k=W()*d/10, yb=5*.72, top=yb+1.235+H()*d/k*.38; c.width=W()*d; c.height=H()*d; for(const [n,lo,hi] of [['linen_a',-99,99],['linen_b',-99,99],['full_0',-99,yb-.88],['strip_06',yb-1.1,99]]){ const im=await load(n), r=M.img[n].r, p=im.naturalHeight/(r[3]-r[1]), b=Math.max(lo,r[1]), t=Math.min(hi,r[3]); g.drawImage(im,0,(r[3]-t)*p,im.naturalWidth,(t-b)*p,(r[0]-5)*k,(top-t)*k,(r[2]-r[0])*k,(t-b)*k); } c.style.cssText='position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity 1.6s ease'; box.append(c); c.getBoundingClientRect(); c.style.opacity=1; };
  const steps=[
    async()=>{ await show('parcel',1); $('dark').style.opacity=0; $('mute').classList.add('on'); say('opening'); },
    async()=>{ hush('opening'); await show('opened',1); },
    async()=>{ await row6(); o.date(6); await wait(900); say('row6'); },
    async()=>{ hush('row6'); o.date(0); await show('base_day'); Sound.reveal(); await wait(2600); await show('tree'); await wait(2000); $('shade').style.opacity=1; say('surprise'); },
    async()=>{ hush('surprise'); await show('night'); for(const p of words.ending.querySelectorAll('.p')){ await wait(2800); p.classList.add('on'); } } ];
  let k=0,busy=false; const next=async()=>{ if(busy||k>=steps.length) return; busy=true; try{ await steps[k++](); }catch(e){ console.warn(e); } await wait(700); busy=false; };
  $('mute').addEventListener('click',e=>{ e.stopPropagation(); Sound.start(); $('mute').classList.toggle('off',Sound.toggle()); });
  stage.addEventListener('click',()=>{ Sound.start(); next(); }); document.addEventListener('touchmove',e=>e.preventDefault(),{passive:false}); Sound.prepare(bytes,M.snd); await next(); }};
