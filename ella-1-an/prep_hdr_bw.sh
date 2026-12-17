#!/usr/bin/env bash
# Prépare une vidéo iPhone HDR (HLG) : conversion SDR, noir et blanc, format 720x1280 30 i/s.
# Usage : ./prep_hdr_bw.sh <entrée.mov> <sortie.mp4> [--garder-rendu]
#   --garder-rendu : la vidéo est déjà passée en noir et blanc par vous -> on ne retouche pas le contraste
set -euo pipefail
GRADE=",curves=all='0/0.02 0.125/0.11 0.44/0.36 0.667/0.60 0.80/0.75 0.90/0.86 1/0.92'"
[ "${3:-}" = "--garder-rendu" ] && GRADE=""
ffmpeg -v error -y -i "$1" -map 0:v:0 -an -vf "\
zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,\
zscale=t=bt709:m=bt709:r=tv,format=yuv420p,hue=s=0${GRADE},\
scale=720:1280:flags=lanczos,fps=30,format=yuv420p" \
  -c:v libx264 -crf 14 -preset slow -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  "$2"
