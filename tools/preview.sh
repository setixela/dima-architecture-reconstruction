#!/bin/zsh
# tools/preview.sh <spp> <ширина> <экспозиция> кадр… — рендер с калиброванных ракурсов и сборка сравнения (сверху 3D, снизу видео; только локально)
S=${SCR:?}; P=${0:A:h}/..; spp=$1; w=$2; ex=$3; shift 3
blender -b $S/scene.blend -P $P/blender/render.py -- $S/r $spp $w 1 ${@/#/REF_} 2>&1 | grep -E 'RENDER|Error'
for n in $@; do (python3 $P/tools/grade.py $S/r/REF_$n.exr $S/r/$n.png $ex; magick $S/r/$n.png \( $S/ref/f/$n.jpg -resize ${w}x \) -append $S/r/cmp_$n.jpg) & done; wait
