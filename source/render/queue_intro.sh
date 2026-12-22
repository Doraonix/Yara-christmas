#!/bin/bash
# 等织片那一批渲染完，再依次渲染：小图、揭晓和结尾的全景、开场（四个核心一次只跑一批）
cd "$(dirname "$0")"; PY=${YARA_PY:-/tmp/claude-0/s/871220695623/scratchpad/env/bvenv/bin/python}
while pgrep -f "python render_knit.py" >/dev/null; do sleep 4; done
$PY render_sprites.py
$PY render_final.py base_day night > out/render_final.log 2>&1
$PY render_intro.py
