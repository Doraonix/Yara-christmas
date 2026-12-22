# Yara-christmas

给 Yara 的圣诞礼物「四十行」：一张网页，11 月 16 日到 12 月 25 日正好 40 天，一天织一行。

## 目录

| 位置 | 内容 |
| --- | --- |
| `proposals/` | 三个方案的样图，已选定方案一 |
| `source/render/` | 方案一的 Blender（Cycles）场景和毛线几何 |
| `source/samples/` | 样图用的网页，以及没选用的方案二、三 |

## 渲染环境

```bash
uv venv -p 3.13 bvenv && uv pip install -p bvenv "bpy==5.2.6" numpy scipy pillow
cd source/render && python linen.py && python scene1.py '{"name":"s1_full.png","spp":52,"w":1236,"h":2676,"q":0.8}'
```

毛线是按纤维建的几何体，不是贴图。4 核机器上渲染这张样图约 6 分半。
