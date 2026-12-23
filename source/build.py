"""把文案、程序、字体、图片、声音合成一个 HTML 文件。用法：python build.py [输出文件]"""
import json,os,re,sys,base64,glob
import numpy as np
W='web/'; A=os.environ.get('YARA_ASSETS',W+'assets/'); D=os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
out=sys.argv[1] if len(sys.argv)>1 else '../dist/Yara.html'
meta=json.load(open(A+'meta.json')); rd=lambda f: open(W+f,encoding='utf8').read()
img={k:dict(v) for k,v in meta.items() if not k.startswith('_') and k!='strip_00' and os.path.exists(A+k+'.webp')}
big=lambda L: [max(img[k]['s'][i] for k in L) for i in (0,1)] if L else [1,1]                 # 这些小图里最宽、最高的，网页按这个大小开一块贴图反复用
pull=sorted(k for k in img if re.fullmatch(r'pull_\d+',k)); opn=sorted(k for k in img if re.fullmatch(r'open_\d+',k)); half={opn.index(k[:-1]):k for k in sorted(img) if re.fullmatch(r'open_\d+h',k) and k[:-1] in opn}   # 带 h 的是布动得快时补在中间的那些张
info=json.load(open('render/pull_info.json')) if os.path.exists('render/pull_info.json') else {'n':len(pull),'d':[i*.2 for i in range(len(pull))]}
def where(k):
    if k=='parcel' or (k in pull and pull.index(k)<14): return 'core'
    if k in pull: return 'pull'
    if k in opn or k=='opened': return 'open'
    if k in half.values(): return 'half'
    if k in('tree','base_day','night'): return 'end'
    return 'knit'
PART=600000                                                     # 每段的字节数，必须是 3 的倍数
order=['core','font','pull','open','half','knit','end','snd']; P={o:bytearray() for o in order}
for k in sorted(img,key=lambda k:(where(k),k)):
    b=open(A+k+'.webp','rb').read(); p=where(k); img[k].update(p=p,o=len(P[p]),n=len(b)); P[p]+=b
def ur(f):
    from fontTools.ttLib import TTFont
    c=sorted(TTFont(f).getBestCmap()); r=[]; 
    for x in c:
        if r and x==r[-1][1]+1: r[-1][1]=x
        else: r.append([x,x])
    return ','.join(f'U+{a:X}' if a==b else f'U+{a:X}-{b:X}' for a,b in r)
font={}
for k,p in (('zq0','core'),('km','font'),('zq1','font')): b=open(f'fonts/{k}.woff2','rb').read(); font[k]=dict(p=p,o=len(P[p]),n=len(b),u=ur(f'fonts/{k}.woff2')); P[p]+=b
kao=json.load(open('fonts/km.json',encoding='utf8'))                       # 颜文字 → 它在 km 字体里的那个整块字形
emo={}                                                          # 较新的表情备一张图，旧系统没有这个字时用
for f in sorted(glob.glob(W+'emoji/*.webp')): b=open(f,'rb').read(); emo[chr(int(os.path.basename(f)[:-5],16))]=dict(p='font',o=len(P['font']),n=len(b)); P['font']+=b
snd={}
for f in sorted(glob.glob(W+'sound/*.mp3')): b=open(f,'rb').read(); k=os.path.splitext(os.path.basename(f))[0]; snd[k]=dict(p='snd',o=len(P['snd']),n=len(b)); P['snd']+=b
M=dict(img=img,pullS=big(pull),openS=big(opn[1:]),half=half,halfS=big(list(half.values())),packs={k:[len(v),max(1,-(-len(v)//PART))] for k,v in P.items()},pull=pull,pullN=min(info['n'],len(pull)),pullD=[round(x,3) for x in info['d'][:info['n']]],open=opn,font=font,snd=snd,kao=kao,emo=emo)
def pk(n):
    o=[]
    for k in range(M['packs'][n][1]):
        s=base64.b64encode(bytes(P[n][k*PART:(k+1)*PART])).decode(); o.append(f'<script type="text/plain" id="p-{n}-{k}">\n'+'\n'.join(s[i:i+8000] for i in range(0,len(s),8000))+'\n</script>')
    return '\n'.join(o)
strip=lambda s: s.strip()
code='const MANIFEST='+json.dumps(M,separators=(',',':'))+';\n'+'\n'.join(strip(rd(f)) for f in('gl.js','knit.js','sound.js','text.js','plain.js','app.js'))
h=rd('index.src.html'); rep=lambda h,k,v: h.replace(k,v,1)
h=rep(h,'/*{{CONFIG}}*/',strip(rd('config.js'))); h=rep(h,'/*{{STYLE}}*/',strip(rd('style.css'))); h=rep(h,'<!--{{PACK core}}-->',pk('core')); h=rep(h,'/*{{CODE}}*/',code); h=rep(h,'<!--{{PACKS}}-->','\n'.join(pk(n) for n in order if n!='core')+'\n<i hidden></i>')
os.makedirs(os.path.dirname(out) or '.',exist_ok=True); open(out,'w',encoding='utf8').write(h)
print(out,round(os.path.getsize(out)/1e6,2),'MB',{k:round(len(v)/1e6,2) for k,v in P.items()},'pull',len(pull),'open',len(opn),'imgs',len(img))
