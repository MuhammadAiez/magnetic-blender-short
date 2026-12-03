#!/usr/bin/env bash
set -e

# Check what this build of ffmpeg actually has.
ffmpeg -filters 2>/dev/null | grep -E 'chromashift|halation|vignette|noise' || true

ffmpeg -y -i moshed.mp4 -i magnetic.wav -filter_complex "\
[0:v]chromashift=cbh=4:crv=-4,\
noise=alls=14:allf=t+u,\
gblur=sigma=0.4,\
eq=contrast=1.08:saturation=1.15,\
vignette=PI/4,\
scale=1920:1080,\
format=yuv420p[v]" \
-map "[v]" -map 1:a \
-c:v libx264 -profile:v high -level 4.1 \
-b:v 25M -maxrate 25M -bufsize 50M \
-c:a aac -b:a 320k -ar 48000 \
-movflags +faststart \
final.mp4
