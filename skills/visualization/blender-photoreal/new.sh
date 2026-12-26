#!/bin/bash
# Start a project from the template. new.sh ~/projects/my-scene
set -e; t=${1:?target folder}; [ -e "$t" ] && { echo "ERROR: $t exists"; exit 1; }
cp -r "$(dirname "$(realpath "$0")")/template" "$t"; mkdir -p "$t/renders" "$t/refs"; echo "ready: $t"
