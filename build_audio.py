"""
build_audio.py — compose SFX timeline + mix voice + music with sidechain ducking.

v2: title card at start + user-provided music (Dorian Concept - Hide slowed+reverbed).
Voice is mixed LOUDER than music (per user request).

Outputs:
  sfx/fx.wav         — combined SFX timeline aligned to scene cuts.
  audio_final.m4a    — final voice + music (ducked) + fx, normalized to -14 LUFS.
"""
import subprocess


# Scene cuts (after voice atempo=1.13). Each gets a transition sound.
# Times are based on voice.vtt for v2 (with title card prepended).
SCENE_CUTS = [
    (0.0,    "sweep_up"),  # title card appears (rising tension)
    (2.81,   "impact"),    # title -> snowden
    (6.79,   "whoosh"),    # snowden -> BULLRUN
    (8.95,   "glitch"),    # BULLRUN reveal glitch
    (11.43,  "sweep_up"),  # $250M
    (13.94,  "whoosh"),    # -> twist (НЕ ИЗВНЕ)
    (15.18,  "whoosh"),    # ИЗНУТРИ
    (16.39,  "alarm"),     # АНБ -> RSA
    (18.89,  "ding"),      # Dual_EC = СТАНДАРТ
    (21.39,  "ding"),      # NIST одобрил
    (22.93,  "glitch"),    # внутри — бэкдор
    (25.06,  "whoosh"),    # -> IPsec
    (27.89,  "sweep_up"),  # 1024-битный ключ
    (31.00,  "alarm"),     # АНБ взломало
    (33.13,  "glitch"),    # VPN = открытая книга
    (35.71,  "sub_drop"),  # -> PPTP RIP
    (38.26,  "whoosh"),    # OpenVPN устоял
    (40.02,  "ding"),      # без Dual_EC
    (41.75,  "whoosh"),    # 2015 Доненфельд
    (44.27,  "pop"),       # WireGuard
    (45.88,  "pop"),       # С нуля
    (47.02,  "pop"),       # Один
    (48.12,  "ding"),      # ChaCha20
    (49.50,  "ding"),      # Curve25519
    (51.81,  "impact"),    # 4000 строк
    (53.48,  "whoosh"),    # -> Linux
    (56.47,  "sweep_up"),  # бэкдоров больше нет
    (58.97,  "impact"),    # переписал интернет
]

# Heartbeat pulses under the tense BULLRUN/IPsec sections.
PULSE_TIMES = [7.0 + 1.333 * i for i in range(int((35 - 7) / 1.333))]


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
    mix = f"{labels}amix=inputs={n}:duration=longest:normalize=0,atrim=0:63[out]"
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
    """Voice >> music (sidechain ducked) + fx, normalized to -14 LUFS.

    User asked: voice louder than music. So:
      voice  = 2.0
      music  = 0.32, plus sidechain ducking ratio=12.
      fx     = 0.6
    """
    fc = (
        "[0:a]aresample=48000,pan=mono|c0=c0,apad,atrim=0:62.5,volume=2.0[v];"
        "[1:a]aresample=48000,pan=mono|c0=c0,atrim=0:62.5,"
        "afade=t=in:st=0:d=0.4,afade=t=out:st=61.0:d=1.4,volume=0.32[m_raw];"
        "[v]asplit=2[vmain][vsc];"
        "[m_raw][vsc]sidechaincompress=threshold=0.035:ratio=12:"
        "attack=15:release=320:makeup=1[m_duck];"
        "[2:a]aresample=48000,pan=mono|c0=c0,atrim=0:62.5,volume=0.6[f];"
        "[vmain][m_duck][f]amix=inputs=3:duration=longest:normalize=0,"
        "atrim=0:62.5[mix];"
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
