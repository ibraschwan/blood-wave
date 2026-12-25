#!/bin/sh
# Makes the example WAV (if missing) and renders it three ways.
set -eu
cd "$(dirname "$0")"
[ -f speech-like.wav ] || python3 make-example.py
../blood-wave speech-like.wav --info
../blood-wave speech-like.wav --width 800 --height 120 -o wave.svg
../blood-wave speech-like.wav --width 20 --bits 8 > wave-20px.json
../blood-wave speech-like.wav --zoom 256 -o wave.dat
echo "wrote wave.svg, wave-20px.json, wave.dat"; cat wave-20px.json
