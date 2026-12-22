# Yara-christmas

给 Yara 的圣诞礼物「四十行」：一张网页，11 月 16 日到 12 月 25 日正好 40 天，一天织一行。

成品是 [`dist/Yara.html`](dist/Yara.html)，一个文件，图片、声音、字体都在里面，断网也能打开。

## 改文案

用 VS Code 或 Windows 记事本打开 `dist/Yara.html`，最上面就是文案区，每一句都写了出现在哪里、建议多长。只改引号里的字，保存就生效。

不要用 Mac 自带的“文本编辑”：它默认把网页当成排版好的文档打开，一保存就会弄坏文件。

## 目录

| 位置 | 内容 |
| --- | --- |
| `dist/` | 成品 |
| `source/web/` | 网页源码：`config.js` 文案，`app.js` 流程和手势，`knit.js` 织毛线的画面，`gl.js` 画面合成，`sound.js` 声音 |
| `source/web/assets/` | 压缩好的图片，`meta.json` 记录每张图在画面里的位置。布打开的那 71 张（`open_*`）只有第一张是整幅，后面每张是把变了的几块拼在一起，单独看会觉得零碎 |
| `source/render/` | Blender（Cycles）场景、毛线几何、抽线模拟和渲染队列 |
| `source/sound/` | 合成背景音乐的脚本 |
| `source/fonts/` | 从朱雀仿宋里取出来的字 |
| `proposals/`、`source/samples/` | 三个方案的样图和当时的网页 |

## 重新打包

改了源码、没有动图片的话，只需要这一步：

```bash
cd source && python build.py        # 生成 dist/Yara.html，需要 numpy、fonttools、brotli
```

要重新渲染图片：

```bash
uv venv -p 3.13 bvenv && uv pip install -p bvenv "bpy==5.2.6" numpy scipy pillow fonttools brotli
cd source/render && python linen.py                      # 亚麻布纹理
python render_knit.py && python render_mask.py           # 四十行织片，和线圈的遮罩
YARA_PY=$(which python) ./queue_intro.sh                 # 桌面、开场、揭晓和结尾；连同上一步，四核机器上大约五小时
cd .. && python make_assets.py && python build.py          # make_assets.py 需要 cwebp（apt install webp）
```

蝴蝶结抽开的过程已经算好，存在 `source/render/sim/untie.npz`。想重算：

```bash
cd source/render/sim && gcc -O3 -march=native -ffast-math -shared -fPIC -o rope.so rope.c -lm && python untie.py
```

毛线是按纤维建的几何体，不是贴图；所有图都由同一台相机、同一盏灯渲染，网页按坐标把它们拼在一起。

改了 `config.js` 里的文案、想让新用到的字最先加载，重新做一次字库（不做也不会缺字，只是第一句可能晚一点出现）：

```bash
cd source/fonts && npm pack chinese-fonts-zqfs@3.0.0 && tar xf chinese-fonts-zqfs-3.0.0.tgz && mkdir -p tmp
python make_fonts.py package/dist/ZhuqueFangsong-Regular tmp
```

## 检查

```bash
cd source/web
node test_flow.js ../../dist/Yara.html out               # 从头到尾走一遍，再重看一遍
node test_bow.js ../../dist/Yara.html                    # 线头往八个方向拖、只点一下、点别处、按住再松开，是不是都能解开
node test_knit.js ../../dist/Yara.html out               # 滑动、回滑、甩动、点击
node test_hold.js ../../dist/Yara.html                   # 第 6 行停多久、那句话显示多久、是不是只和 11 月 21 日一起出现
node test_rare.js ../../dist/Yara.html out               # 不支持 WebGL2、显卡中断（织毛线时、布打开时）、个别图片解码失败
node test_sound.js ../../dist/Yara.html out              # 录下整个过程的声音，量每一段的响度
node test_speed.js ../../dist/Yara.html 4                # 处理器放慢到四分之一时的每帧耗时
node test_screens.js ../../dist/Yara.html out            # 七种屏幕、加长文案
node test_first.js ../../dist/Yara.html out              # 第一屏在三种屏幕上的样子，多久能看见
node test_drag.js ../../dist/Yara.html out               # 手指把线拖到不同位置停住
node test_onefinger.js ../../dist/Yara.html              # 手指从拉线开始一直不抬，直接拖到织毛线
node test_browsers.js webkit ../../dist/Yara.html out    # 换成 Safari 同源内核或 Firefox（webkit 改成 firefox）再走一遍，驱动要自己装
node test_old.js chrome程序 ../../dist/Yara.html out     # 旧版 Chromium（72、80、90、98）从头走一遍，下载地址写在脚本开头
node film.js ../../dist/Yara.html out                   # 逐帧录下整个过程，不受机器快慢影响
node test_broken.js ../../dist/Yara.html out            # 文案区漏了引号或逗号时，会不会有提示
node test_copy.js ../../dist/Yara.html 原文.txt          # 网页上显示的四句话和原文逐字比对，原文每行一句
```

## 素材来源

- 画面：全部由 `source/render/` 渲染，没有用照片或素材图。
- 声音：全部由程序合成，没有用录音。揭晓时的旋律是《平安夜》（Franz Xaver Gruber，1818 年，已进入公有领域），其余旋律是新写的。
- 字体：[朱雀仿宋](https://github.com/TrionesType/zhuque)，SIL Open Font License 1.1。表情用手机系统自带的字体显示。
