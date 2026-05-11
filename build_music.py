"""
build_music.py — dark cinematic bed for NSA/BULLRUN shorts.

Layers:
1. Sub-bass drone (A1 ~55 Hz) with slow tremolo.
2. Minor-key pad: A2 + C3 + E3 (Am triad) sustained, low-passed.
3. Mid-tempo kick (90 BPM, every 2 beats = 1.33 s) for tension heartbeat.
4. Atmospheric noise sweep — dark wind on top.
5. Single "alarm pulse" at intro and a glitchy stutter at 25 s.

Output: bg_music.wav (60 s, mono, 48 kHz).
"""
import os
import subprocess
import shutil

SR = 48000
DUR = 60.0
OUT = "bg_music.wav"
TMP = "_music_tmp"

os.makedirs(TMP, exist_ok=True)


def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if p.returncode != 0:
        print("CMD FAILED:", cmd)
        print(p.stderr)
        raise SystemExit(1)


# 1) Sub-bass drone — A1 (~55 Hz) with very slow tremolo for movement.
run(f"sox -n -r {SR} {TMP}/sub.wav synth {DUR} sine 55 vol 0.55 "
    f"tremolo 0.4 35 fade t 1.5 {DUR} 3.0")

# 2) Minor-triad pad: A2 (110), C3 (~130.8), E3 (~164.8) — low-passed.
run(f"sox -n -r {SR} {TMP}/pad1.wav synth {DUR} sine 110 vol 0.20 lowpass 1200")
run(f"sox -n -r {SR} {TMP}/pad2.wav synth {DUR} sine 130.81 vol 0.16 lowpass 1100")
run(f"sox -n -r {SR} {TMP}/pad3.wav synth {DUR} sine 164.81 vol 0.13 lowpass 1000")
# Mix pad layers and add reverb + slow filter sweep feel.
run(f"sox -m {TMP}/pad1.wav {TMP}/pad2.wav {TMP}/pad3.wav -r {SR} {TMP}/pad.wav "
    f"reverb 35 50 50 fade t 2.0 {DUR} 4.0 vol 1.0")

# 3) Single kick (synthesized) — sine 80→40 Hz, 0.18 s, with click on top.
run(f"sox -n -r {SR} {TMP}/kick_tone.wav synth 0.18 sine 80-40 vol 0.95 "
    f"fade 0.001 0.18 0.16")
run(f"sox -n -r {SR} {TMP}/kick_click.wav synth 0.005 pinknoise vol 0.6 "
    f"highpass 1500 fade 0.001 0.005 0.003")
run(f"sox -m {TMP}/kick_tone.wav {TMP}/kick_click.wav -r {SR} {TMP}/kick.wav "
    f"vol 1.0")

# 4) Build kick sequence: hit every 1.33 s (90 BPM, every 2 beats), 0..58 s.
#    Use silence + concat. We do it via ffmpeg adelay for accuracy in final mix.
#    Here we just keep a single kick.wav sample.

# 5) Dark "wind" texture — filtered pink noise, slow LP sweep.
run(f"sox -n -r {SR} {TMP}/wind.wav synth {DUR} pinknoise vol 0.20 "
    f"highpass 80 lowpass 800 tremolo 0.25 25 fade t 2.5 {DUR} 4.0")

# 6) Alarm pulse at 0 s (intro) and stutter at ~14 s + 30 s.
run(f"sox -n -r {SR} {TMP}/alarm_pulse.wav synth 0.40 sine 660 vol 0.35 "
    f"fade 0.01 0.40 0.30 tremolo 12 80")
run(f"sox -n -r {SR} {TMP}/glitch_stut.wav synth 0.25 whitenoise vol 0.5 "
    f"highpass 800 lowpass 3500 echo 0.7 0.5 60 0.4 fade 0.005 0.25 0.10")

# Now assemble with ffmpeg, scheduling kicks every 1.33 s starting at 0.5 s.
kick_times = [0.5 + i * 1.333 for i in range(int((DUR - 1.0) / 1.333))]
kick_inputs = []
kick_filters = []
for i, t in enumerate(kick_times):
    kick_inputs += ["-i", f"{TMP}/kick.wav"]
    delay_ms = int(t * 1000)
    # Vary volume: louder on every 4th hit for accent.
    vol = 0.95 if i % 4 == 0 else 0.55
    kick_filters.append(
        f"[{3 + i}:a]adelay={delay_ms}|{delay_ms},volume={vol}[k{i}]"
    )

# Inputs: 0=sub, 1=pad, 2=wind, then kicks..., then alarm/glitch.
inputs = ["-i", f"{TMP}/sub.wav", "-i", f"{TMP}/pad.wav", "-i", f"{TMP}/wind.wav"]
inputs += kick_inputs

alarm_idx = 3 + len(kick_times)
glitch_idx = alarm_idx + 1
glitch2_idx = glitch_idx + 1
inputs += [
    "-i", f"{TMP}/alarm_pulse.wav",
    "-i", f"{TMP}/glitch_stut.wav",
    "-i", f"{TMP}/glitch_stut.wav",
]

extra_filters = [
    f"[{alarm_idx}:a]adelay=200|200,volume=0.6[al0]",
    f"[{glitch_idx}:a]adelay=14000|14000,volume=0.6[gl0]",
    f"[{glitch2_idx}:a]adelay=30000|30000,volume=0.6[gl1]",
]

# Sub/pad/wind base streams (just pad through with volume).
base_filters = [
    "[0:a]volume=1.0[b0]",
    "[1:a]volume=1.0[b1]",
    "[2:a]volume=1.0[b2]",
]

kick_labels = "".join(f"[k{i}]" for i in range(len(kick_times)))
mix_inputs = (
    f"[b0][b1][b2]{kick_labels}[al0][gl0][gl1]"
    f"amix=inputs={3 + len(kick_times) + 3}:duration=longest:normalize=0[mix]"
)

filter_complex = ";".join(base_filters + kick_filters + extra_filters + [mix_inputs])

cmd = (
    "ffmpeg -y "
    + " ".join(inputs)
    + f' -filter_complex "{filter_complex}" '
    + f' -map "[mix]" -t {DUR} -ar {SR} -ac 1 -c:a pcm_s16le {OUT}'
)
print("Running final ffmpeg mix...")
run(cmd)

print(f"Done: {OUT}")
shutil.rmtree(TMP, ignore_errors=True)
