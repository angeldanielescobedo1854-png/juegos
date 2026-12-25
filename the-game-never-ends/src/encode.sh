#!/bin/bash
# encode.sh <workdir> <out dir>: 4K master + 1080p copy
W=$1; O=$2; mkdir -p "$O"
A="loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000"
C="-pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -c:a aac -b:a 320k -ar 48000 -frames:v 720 -t 30"
V="scale=out_color_matrix=bt709:out_range=tv"
ffmpeg -y -v error -framerate 24 -i $W/png/%04d.png -i $W/audio.wav -af "$A" -vf "$V" -c:v libx264 -preset medium -crf 19 -maxrate 24M -bufsize 40M -profile:v high -level 5.1 $C "$O/the-game-never-ends-4k.mp4"
ffmpeg -y -v error -framerate 24 -i $W/png/%04d.png -i $W/audio.wav -af "$A" -vf "scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv" -c:v libx264 -preset medium -crf 19 -maxrate 10M -bufsize 16M $C "$O/the-game-never-ends-1080p.mp4"
