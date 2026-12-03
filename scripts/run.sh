#!/usr/bin/env bash
set -euo pipefail

# 0 — drop magnetic.wav next to this script, then:
python3 analyze.py                                  # -> channels.npz, channels.json, spectrogram.npy
python3 plot_check.py                               # eyeball the spectrogram + event spans

# 1 — build the world once
blender -b -P build.py -- --preview                 # contact sheets first
blender -b -P build.py                              # real scene

# 2 — install the driver and render in chunks
blender -b scene.blend -P drive.py -o //render/f_ -F PNG -x 1 -f   0-155
blender -b scene.blend -P drive.py -o //render/f_ -F PNG -x 1 -f 156-311
blender -b scene.blend -P drive.py -o //render/f_ -F PNG -x 1 -f 312-467
blender -b scene.blend -P drive.py -o //render/f_ -F PNG -x 1 -f 468-623

ffmpeg -framerate 30 -i render/f_%04d.png -c:v libx264 -crf 12 \
       -pix_fmt yuv420p render_nograin.mp4

# 3 — glitch + grade
python3 mosh.py
bash post.sh

# 4 — prove the loop
python3 seam_check.py
