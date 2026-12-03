#!/usr/bin/env bash
set -e
blender -b scene.blend -o //render/f_ -F PNG -x 1 -f   0-155
blender -b scene.blend -o //render/f_ -F PNG -x 1 -f 156-311
blender -b scene.blend -o //render/f_ -F PNG -x 1 -f 312-467
blender -b scene.blend -o //render/f_ -F PNG -x 1 -f 468-623
ffmpeg -framerate 30 -i render/f_%04d.png -c:v libx264 -crf 12 \
       -pix_fmt yuv420p render_nograin.mp4
