#!/bin/bash
# 依次渲染：棒针等小图、开场、揭晓和结尾的全景（四个核心一次只跑一批；已有的文件会跳过，可以随时中断再继续）
cd "$(dirname "$0")"; PY=${YARA_PY:-python}
$PY render_sprites.py >> out/render_sprites.log 2>&1
$PY render_intro.py >> out/queue_intro.log 2>&1
$PY render_final.py base_day night >> out/render_final.log 2>&1
