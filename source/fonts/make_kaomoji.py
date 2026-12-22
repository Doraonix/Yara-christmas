"""颜文字：每一个排成一整块字形，放进自己的小字体 km.woff2，网页里就不会缺字、错位或从中间断开。
字符和顺序同原文，轮廓取自 Noto（SIL OFL 1.1），这里只调间距、对称和粗细。
另外把用到的每个符号也单独收进来：文案里换成用这些符号拼的新颜文字时，也有字形可用。
用法：python make_kaomoji.py Noto字体目录            需要 pip install fonttools brotli skia-pathops
Noto字体目录里要有：NotoSans-Light NotoSansGujarati-Light NotoSansGeorgian-Light（Ubuntu 包 fonts-noto-extra）、
NotoSansMath-Regular NotoSansYi-Regular（fonts-noto-core）、NotoSansCJK-Light.ttc（fonts-noto-cjk-extra）"""
import sys,os,glob,math,json
import pathops
from pathops import Path,PathOp,op
from fontTools.ttLib import TTFont,TTCollection
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
SRC=sys.argv[1]; find=lambda n: next(iter(glob.glob(f'{SRC}/**/{n}',recursive=True)))
F={'A':TTFont(find('NotoSans-Light.ttf')),'M':TTFont(find('NotoSansMath-Regular.ttf')),'Y':TTFont(find('NotoSansYi-Regular.ttf')),'G':TTFont(find('NotoSansGujarati-Light.ttf')),'O':TTFont(find('NotoSansGeorgian-Light.ttf'))}
F['J']=next(f for f in TTCollection(find('NotoSansCJK-Light.ttc')).fonts if 'CJK SC' in f['name'].getDebugName(1))
GS={k:f.getGlyphSet() for k,f in F.items()}; CM={k:f.getBestCmap() for k,f in F.items()}
def raw(k,ch):
    p=Path(); GS[k][CM[k][ord(ch)]].draw(p.getPen(glyphSet=GS[k])); p.simplify(fix_winding=True,keep_starting_points=False); return p
def tr(p,a=1,d=1,e=0,f=0,b=0,c=0):
    q=Path(); p.draw(TransformPen(q.getPen(),(a,b,c,d,e,f))); return q
def pen(p,w):
    q=Path(p); q.stroke(w,pathops.LineCap.ROUND_CAP,pathops.LineJoin.ROUND_JOIN,4); q.convertConicsToQuads(); return q
def thin(p,n):                                                  # n>0 每边削掉 n，n<0 每边加粗
    if not n: return p
    return op(p,pen(p,abs(n)*2),PathOp.DIFFERENCE if n>0 else PathOp.UNION)
def g(k,ch,s=1,sy=None,t=0,mirror=False):
    p=tr(raw(k,ch),s,sy or s); p=thin(p,t); return tr(p,-1) if mirror else p
def line(pts,w):                                                # 一笔画出来的线
    p=Path(); q=p.getPen(); q.moveTo(pts[0]); [q.lineTo(x) for x in pts[1:]]; q.endPath(); return pen(p,w)
def wave(w,amp,n,th):                                           # ﹏ 波浪
    pts=[(w*i/160,amp*math.sin(2*math.pi*n*i/160)) for i in range(161)]; return line(pts,th)
def tee(w,h,gap,th):                                            # ╥ 哭眼：一横两竖
    p=Path(); 
    for a in (line([(0,h),(w,h)],th),line([(w/2-gap/2,h),(w/2-gap/2,0)],th),line([(w/2+gap/2,h),(w/2+gap/2,0)],th)): p=op(p,a,PathOp.UNION)
    return p
class Row:                                                      # 从左到右一个个放，间距按笔画的边到边算
    def __init__(s): s.p=Path(); s.x=0; s.at=[]
    def put(s,q,gap=0,y=None,cy=None):                          # y：底边放在哪；cy：中心放在哪；都不给就用原来的高度
        a=q.bounds; dy=0 if y is None and cy is None else (y-a[1] if y is not None else cy-(a[1]+a[3])/2); x0=s.x+gap; r=tr(q,1,1,x0-a[0],dy); s.p=op(s.p,r,PathOp.UNION); s.x=x0+a[2]-a[0]; s.at.append((x0,a[1]+dy,s.x,a[3]+dy)); return s
    def on(s,q,i,y):                                            # 附在第 i 个上面或下面，左右居中
        a=q.bounds; b=s.at[i]; s.p=op(s.p,tr(q,1,1,(b[0]+b[2])/2-(a[0]+a[2])/2,y-a[1]),PathOp.UNION); return s
L,R=lambda:g('A','('),lambda:g('A',')')
CY=278                                                          # 括号的中线，脸上的东西都对着它
def k1():                                                       # ૮₍ꐦ -᷅ ⤙ -᷄ ₎ა   原文里有空格的地方间距大一些
    r=Row(); r.put(g('G','૮')); r.put(g('A','₍',t=-4),48); r.put(g('Y','ꐦ',.88,t=1),50,cy=330); r.put(g('A','-',1.0,t=-4),205); r.put(g('M','⤙',.86,t=-3),190,cy=255); r.put(g('A','-',1.0,t=-4),190); r.put(g('A','₎',t=-4),190); r.put(g('O','ა'),48)
    r.on(g('A','\u1dc5',t=-4),3,515); r.on(g('A','\u1dc4',t=-4),5,515); return r
def k2(): r=Row(); r.put(L()); r.put(tee(560,392,140,48),50,y=60); r.put(wave(470,31,2.5,46),66,cy=92); r.put(tee(560,392,140,48),66,y=60); r.put(R(),50); return r        # (╥﹏╥)
def k3(): r=Row(); r.put(L()); r.put(g('M','⋟',.94,t=2),82,cy=CY); r.put(wave(470,31,2.5,46),66,cy=92); r.put(g('M','⋞',.94,t=2),66,cy=CY); r.put(R(),82); return r        # (⋟﹏⋞)
def k4():                                                       # ̋(ˊ•͈ꇴ•͈ˋ)  前面两小撇在脸的左上角外面
    r=Row(); r.put(g('A','\u030b',.96,t=-6),0,y=610); r.put(L(),-6); r.put(g('A','ˊ',1.0,t=-5),70,y=560); r.put(g('A','•',.84),-10,cy=360); r.put(g('Y','ꇴ',.82,t=1),128,cy=300); r.put(g('A','•',.84),128,cy=360); r.put(g('A','ˋ',1.0,t=-5),-10,y=560); r.put(R(),70)
    for i in (3,5): r.on(g('A','\u0348',.82,t=-3),i,62)
    return r
def k5(): r=Row(); r.put(g('A','<',.86,t=-4),0,cy=CY); r.put(L(),46); r.put(g('A','ˋ',1.12,t=-4),66,y=490); r.put(g('A','^',.82,t=-5),24,cy=285); r.put(g('A','ˊ',1.12,t=-4),24,y=490); r.put(R(),66); r.put(g('A','>',.86,t=-4),46,cy=CY); return r        # <(｀^´)>
def k6(): r=Row(); r.put(L()); r.put(g('J','｡',.74,t=-5),56,y=-6); r.put(g('A','>',.86,t=-4),64,cy=335); r.put(g('M','∀',.70,t=1),84,cy=CY); r.put(g('A','<',.86,t=-4),84,cy=335); r.put(g('J','｡',.74,t=-5),64,y=-6); r.put(R(),56); return r        # (｡>∀<｡)
def k7(): r=Row(); r.put(L()); r.put(g('M','≧',.92),66,cy=CY); r.put(g('M','∇',.76,t=3),76,cy=268); r.put(g('M','≦',.92),76,cy=CY); r.put(R(),66); r.put(g('A','/'),40); return r        # (≧∇≦)/
def k8(): r=Row(); r.put(L()); r.put(g('A','o',.82,t=-3),56,cy=250); r.put(g('A','^',.82,t=-5),58,cy=370); r.put(g('A','з',.88,t=-2),58,cy=220); r.put(g('A','^',.82,t=-5),58,cy=370); r.put(g('A','o',.82,t=-3),58,cy=250); r.put(R(),56); return r        # (o^з^o)
def k9(): r=Row(); r.put(L()); r.put(g('J','っ',.76,t=-6),58,cy=250); r.put(g('A','>',.86,t=-4),76,cy=330); r.put(g('A','ω',.86,t=-2),76,cy=240); r.put(g('A','<',.86,t=-4),76,cy=330); r.put(g('A','c',.90,t=-1),78,cy=250); r.put(R(),58); return r        # (っ>ω<c)
def k10(): r=Row(); r.put(L()); r.put(g('M','≧',.92),66,cy=CY); r.put(g('A','ω',.92,t=-1),70,cy=250); r.put(g('M','≦',.92),70,cy=CY); r.put(R(),66); return r        # (≧ω≦)
ALL=[('૮₍ꐦ -᷅ ⤙ -᷄ ₎ა',k1),('(╥﹏╥)',k2),('(⋟﹏⋞)',k3),('\u030b(ˊ•͈ꇴ•͈ˋ)',k4),('<(｀^´)>',k5),('(｡>∀<｡)',k6),('(≧∇≦)/',k7),('(o^з^o)',k8),('(っ>ω<c)',k9),('(≧ω≦)',k10)]
UP=60; SB=44; ZOOM=1.13                                                    # 整体上移，和汉字的中线对齐；两侧留白；放大到和汉字一样高
# 整块字形放在 U+E900 起的私用区：E001–E537 是早年的旧表情编码，有的老浏览器会自作主张换成表情
glyphs={}; adv={}; cmap={}; order=['.notdef']; names={}
def add(name,p,w,code):
    t=TTGlyphPen(None); p.simplify(fix_winding=True,keep_starting_points=False); p.draw(Cu2QuPen(t,.6,reverse_direction=False)); glyphs[name]=t.glyph(); adv[name]=round(w); cmap[code]=name; order.append(name)
glyphs['.notdef']=TTGlyphPen(None).glyph(); adv['.notdef']=500
for i,(s,f) in enumerate(ALL):
    r=f(); a=r.p.bounds; add(f'km{i}',tr(r.p,ZOOM,ZOOM,SB-a[0]*ZOOM,UP),(a[2]-a[0])*ZOOM+2*SB,0xE900+i); names[s]=chr(0xE900+i)
SINGLE={'A':'₍₎ˊˋ´•зω\u030b\u0348\u1dc4\u1dc5','M':'⤙⋟⋞∀∇≧≦','Y':'ꐦꇴ','G':'૮','O':'ა','J':'﹏｀｡っ╥'}
for k,cs in SINGLE.items():
    for ch in cs: n=CM[k][ord(ch)]; add(f'{k}_{ord(ch):04X}',raw(k,ch),GS[k][n].width,ord(ch))
fb=FontBuilder(1000,isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs); fb.setupHorizontalMetrics({n:(adv[n],fb.font['glyf'][n].xMin if hasattr(fb.font['glyf'][n],'xMin') else 0) for n in order}); fb.setupHorizontalHeader(ascent=880,descent=-120)
fb.setupNameTable(dict(familyName='Yara Kaomoji',styleName='Regular',copyright='Outlines from the Noto fonts, Copyright Google LLC / Adobe, SIL Open Font License 1.1')); fb.setupOS2(sTypoAscender=880,sTypoDescender=-120,usWinAscent=1000,usWinDescent=300); fb.setupPost()
here=os.path.dirname(os.path.abspath(__file__)); fb.font.flavor='woff2'; fb.save(here+'/km.woff2'); json.dump(names,open(here+'/km.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
print('km.woff2',os.path.getsize(here+'/km.woff2'),'字节',{s:adv[f'km{i}'] for i,(s,_) in enumerate(ALL)})
