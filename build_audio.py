"""
build_audio.py — compose SFX timeline + mix voice + music with sidechain ducking.

Outputs:
  sfx/fx.wav         — combined SFX timeline aligned to scene cuts.
  audio_final.m4a    — final voice + music (ducked) + fx, normalized to -14 LUFS.
"""
import subprocess


# Scene cuts (after voice atempo=1.13). Each gets a transition sound.
SCENE_CUTS = [
    (0.0,    "impact"),    # Snowden hook
    (4.18,   "whoosh"),    # BULLRUN
    (6.20,   "glitch"),    # BULLRUN glitch
    (8.82,   "sweep_up"),  # $250M reveal
    (11.33,  "whoosh"),    # НЕ ИЗВНЕ
    (12.57,  "whoosh"),    # ИЗНУТРИ
    (13.78,  "alarm"),     # АНБ → RSA
    (16.28,  "ding"),      # Dual_EC = СТАНДАРТ
    (18.78,  "ding"),      # NIST одобрил
    (20.32,  "glitch"),    # внутри — бэкдор
    (22.45,  "whoosh"),    # IPsec
    (25.28,  "sweep_up"),  # 1024-битный ключ
    (28.39,  "alarm"),     # АНБ взломало
    (30.52,  "glitch"),    # VPN = открытая книга
    (33.10,  "sub_drop"),  # PPTP RIP
    (35.65,  "whoosh"),    # OpenVPN устоял
    (37.41,  "ding"),      # Без Dual_EC
    (39.14,  "whoosh"),    # 2015 Доненфельд
    (41.66,  "pop"),       # WireGuard
    (43.27,  "pop"),       # С нуля
    (44.41,  "pop"),       # Один
    (45.50,  "ding"),      # ChaCha20
    (46.89,  "ding"),      # Curve25519
    (49.20,  "impact"),    # 4000 строк
    (50.87,  "whoosh"),    # WireGuard в ядре Linux
    (53.86,  "sweep_up"),  # бэкдоров больше нет
    (56.35,  "impact"),    # переписал интернет
]

# Background heartbeat-style sub-low pulse every 1.5 s, low volume — only for
# tension in the BULLRUN/IPsec sections. We'll trigger between 4 s and 33 s.
PULSE_TIMES = [4.5 + 1.333 * i for i in range(int((33 - 4.5) / 1.333))]


def to_inputs_and_filters(items):
    """Convert list of (t, sfx_name) -> ffmpeg input list + filter list."""
    inputs = []
    filters = []
    for i, (t, name) in enumerate(items):
        path = f"sfx/{name}.wav"
        inputs += ["-i", path]
        delay_ms = int(t * 1000)
        # Per-sfx volume
        vol = {
            "impact": 0.7,
            "whoosh": 0.65,
            "ding": 0.55,
            "pop": 0.55,
            "glitch": 0.55,
            "alarm": 0.45,
            "sub_drop": 0.65,
            "sweep_up": 0.45,
            "typewriter": 0.35,
            "keyclick": 0.35,
        }.get(name, 0.6)
        filters.append(
            f"[{i}:a]adelay={delay_ms}|{delay_ms},volume={vol}[s{i}]"
        )
    return inputs, filters


def build_fx_track():
    items = list(SCENE_CUTS)
    # add heartbeat pulses
    items += [(t, "keyclick") for t in PULSE_TIMES]

    inputs, filters = to_inputs_and_filters(items)
    n = len(items)
    labels = "".join(f"[s{i}]" for i in range(n))
    mix = f"{labels}amix=inputs={n}:duration=longest:normalize=0,atrim=0:60[out]"
    fc = ";".join(filters + [mix])

    cmd = (
        "ffmpeg -y " + " ".join(inputs)
        + f' -filter_complex "{fc}" -map "[out]" -c:a pcm_s16le sfx/fx.wav'
    )
    print("Building FX track...")
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-2000:])
        raise SystemExit(1)


def build_final_mix():
    """Voice + music (sidechain ducked) + fx, normalized to -14 LUFS."""
    fc = (
        "[0:a]aresample=48000,pan=mono|c0=c0,apad,atrim=0:59.5,volume=1.7[v];"
        "[1:a]aresample=48000,pan=mono|c0=c0,atrim=0:59.5,"
        "afade=t=in:st=0:d=0.3,afade=t=out:st=58.5:d=1.0,volume=0.45[m_raw];"
        "[v]asplit=2[vmain][vsc];"
        "[m_raw][vsc]sidechaincompress=threshold=0.04:ratio=10:"
        "attack=20:release=350:makeup=1[m_duck];"
        "[2:a]aresample=48000,pan=mono|c0=c0,atrim=0:59.5,volume=0.65[f];"
        "[vmain][m_duck][f]amix=inputs=3:duration=longest:normalize=0,"
        "atrim=0:59.5[mix];"
        "[mix]loudnorm=I=-14:LRA=11:TP=-1.5[out]"
    )
    cmd = (
        "ffmpeg -y "
        "-i voice_final.mp3 -i bg_music.wav -i sfx/fx.wav "
        f'-filter_complex "{fc}" -map "[out]" -c:a aac -b:a 192k audio_final.m4a'
    )
    print("Building final mix...")
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-2000:])
        raise SystemExit(1)


if __name__ == "__main__":
    build_fx_track()
    build_final_mix()
    print("Done.")
