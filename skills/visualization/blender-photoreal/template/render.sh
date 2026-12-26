#!/bin/bash
# Walk-through video: frames shared across all GPUs, then camera look, encode, check.
# ./render.sh NAME FRAMES [SCALE=50] [SAMPLES=64] [EXPOSURE=0] [indoor|outdoor]
set -o pipefail; cd "$(dirname "$0")" || exit 1
name=${1:?name}; last=${2:?frames}; scale=${3:-50}; samples=${4:-64}; ev=${5:-0}; look=${6:-indoor}; d=renders/$name
[ -e "$d" ] && { echo "ERROR: $d exists; pick a new name so old frames cannot end up in the new video"; exit 1; }
mkdir -p "$d"; gpus=$(nvidia-smi -L | wc -l); [ "$gpus" -gt 0 ] || { echo "ERROR: no NVIDIA GPU"; exit 1; }
for ((g = 0; g < gpus; g++)); do
  CUDA_VISIBLE_DEVICES=$g blender -b --factory-startup -P scene.py -- --fly $((g+1)) "$last" "$gpus" --fly-dir "$d" --scale "$scale" --samples "$samples" --exposure "$ev" > "$d/gpu$g.log" 2>&1 &
done; wait
seq 1 "$last" | xargs -P 10 -I{} sh -c 'f=$(printf %04d "$1"); python3 grade.py "$2/raw_$f.png" "$2/g_$f.png" "$1" "$3"' _ {} "$d" "$look" 2> "$d/grade.log"
n=$(find "$d" -name 'g_*.png' | wc -l); echo "frames $n/$last"; [ "$n" = "$last" ] || { grep -hE "Error|ERROR|Traceback" "$d"/*.log | sort | uniq -c | head; exit 1; }
ffmpeg -v error -y -framerate 24 -i "$d/g_%04d.png" -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -movflags +faststart "renders/$name.mp4" && python3 check.py "renders/$name.mp4" "$last"
