#!/bin/bash
# 依次渲染：棒针等小图、揭晓和结尾的全景、开场（四个核心一次只跑一批；已有的文件会跳过，可以随时中断再继续）
cd "$(dirname "$0")"; PY=${YARA_PY:-python}
[ -f out/tip_l.png ] || $PY render_sprites.py
$PY render_final.py base_day night >> out/render_final.log 2>&1
$PY render_intro.py >> out/queue_intro.log 2>&1
