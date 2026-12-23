"""朱雀仿宋（OFL 1.1）子集：
  zq0.woff2 开场、第 6 行、惊喜、结尾和日期要用到的字，最先加载
  zq1.woff2 原字体里其余的全部汉字（6520 字）+ 标点、字母、数字，改文案时不会缺字
emoji 一律不收进来，交给手机系统自带的彩色表情字体。
用法：python make_fonts.py 原字体目录 临时目录
原字体用 npm 包 chinese-fonts-zqfs@3.0.0 里的 dist/ZhuqueFangsong-Regular"""
import glob,sys,os,re
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.merge import Merger
SRC=sys.argv[1]; TMP=sys.argv[2]
def common():
    s={chr(c) for c in range(0x4E00,0xA000)}|{chr(c) for c in range(0x3400,0x4DC0)}|{chr(c) for c in range(0x20000,0x2A6E0)}
    s|=set('，。！？、；：“”‘’（）《》〈〉【】…—～·「」『』〇')|set(chr(c) for c in range(0x20,0x7f)); return s
EMO=lambda c: ord(c)>=0x1F000 or 0x2600<=ord(c)<=0x27BF or ord(c) in(0xFE0F,0x200D,0x2B50,0x203C,0x2049)
def cut(src,chars,dst,flavor=None):
    o=subset.Options(); o.layout_features=['*']; o.name_IDs=['*']; o.notdef_outline=True; o.flavor=flavor; o.hinting=False; o.drop_tables+=['GSUB','GPOS','GDEF','vhea','vmtx','VORG','DSIG','BASE']
    f=TTFont(src); s=subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in chars]); s.subset(f); f.flavor=flavor; f.save(dst); return f
want={c for c in common() if not EMO(c)}; parts=[]; have=set()
for i,p in enumerate(sorted(glob.glob(SRC+'/*.woff2'))):
    f=TTFont(p); cm=set(map(chr,f.getBestCmap() or {})); k=(cm&want)-have
    if not k: continue
    have|=k; q=f'{TMP}/part{i:03d}.ttf'; cut(p,k,q); parts.append(q)
print('chunks',len(parts),'chars',len(have),'其中汉字',sum(1 for c in have if ord(c)>=0x3400 and ord(c)<0xFF00))
m=Merger().merge(parts); m.save(TMP+'/all.ttf')
cfg=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/config.js'),encoding='utf8').read() if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/config.js')) else ''
cfg=re.sub(r'(?m)//.*$','',re.sub(r'(?s)/\*.*?\*/','',cfg))        # 先去掉注释：注释里落单的引号会让下面把引号内外弄反
cfg=re.sub(r'(?s)\bdays:\s*\{.*?\n  \},','',cfg)                       # 每次约会的长文字到织毛线时才出现，用后加载的大字库，不拖慢第一屏
first=set(''.join(re.findall(r"'((?:[^'\\]|\\.)*)'",cfg)))|set('0123456789月日. ，。Yara'); first={c for c in first if not EMO(c)}&have
cut(TMP+'/all.ttf',first,'zq0.woff2','woff2'); cut(TMP+'/all.ttf',have-first,'zq1.woff2','woff2')
print({f:os.path.getsize(f)//1000 for f in('zq0.woff2','zq1.woff2')},'first',''.join(sorted(first)))
