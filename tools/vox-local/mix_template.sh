#!/bin/zsh
# voice normalised to -16 LUFS, soft whooshes at scene cuts, one low thud at the alert wash, mixed under the silent render
set -e
cd "$(dirname "$0")"
ffmpeg -v error -y -i vo/one-take.wav -af "loudnorm=I=-16:TP=-1.5:LRA=7" -ar 48000 vo/voice-norm.wav
fc=""; mix=""; i=0
for t in 3.2 6.9 10.4 12.6 16.3 19.2; do
  d=$(( ($t*1000) - 180 )); d=${d%.*}
  fc+="anoisesrc=d=0.5:c=pink:a=0.5,highpass=f=500,lowpass=f=5000,afade=t=in:d=0.18,afade=t=out:st=0.2:d=0.3,adelay=${d}|${d}[w$i];"
  mix+="[w$i]"; i=$((i+1))
done
fc+="sine=f=55:d=0.5,afade=t=out:st=0.05:d=0.45,volume=2,adelay=21300|21300[th];"
mix+="[th]"
ffmpeg -v error -y -filter_complex "${fc}${mix}amix=inputs=$((i+1)):normalize=0,volume=-14dB,apad=whole_dur=25.0,atrim=0:25.0[o]" -map "[o]" -ar 48000 vo/sfx.wav
ffmpeg -v error -y -i out/silent.mp4 -i vo/voice-norm.wav -i vo/sfx.wav -filter_complex "[1:a]apad=whole_dur=25.0[v];[2:a]apad=whole_dur=25.0[s];[v][s]amix=inputs=2:normalize=0,volume=-1.5dB,alimiter=limit=0.8[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest out/ayoub-vox-test.mp4
ffprobe -v error -show_entries format=duration,size -of csv=p=0 out/ayoub-vox-test.mp4
