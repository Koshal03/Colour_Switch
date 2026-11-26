import wave
import math
import struct
import os

SR = 22050
OUT = os.path.join(os.path.dirname(__file__), "assets", "sounds")
os.makedirs(OUT, exist_ok=True)


def tone(freq_start, freq_end, duration, volume=0.4, wave_type="sine", fade=True):
    n = int(SR * duration)
    samples = []
    for i in range(n):
        t = i / SR
        freq = freq_start + (freq_end - freq_start) * (i / n)
        if wave_type == "sine":
            val = math.sin(2 * math.pi * freq * t)
        elif wave_type == "square":
            val = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
        env = 1.0
        if fade:
            attack = min(n * 0.1, SR * 0.01)
            release = n * 0.3
            if i < attack:
                env = i / attack
            elif i > n - release:
                env = (n - i) / release
        samples.append(val * volume * env)
    return samples


def write_wav(name, samples):
    path = os.path.join(OUT, name)
    with wave.open(path, "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        frames = b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32767)) for s in samples)
        f.writeframes(frames)
    print("wrote", path)


# jump: quick upward blip
write_wav("jump.wav", tone(400, 750, 0.12, volume=0.35))

# pass/score: bright two-note chime
s1 = tone(700, 700, 0.08, volume=0.3)
s2 = tone(1000, 1000, 0.12, volume=0.3)
write_wav("pass.wav", s1 + s2)

# star pickup: sparkly ping
write_wav("star.wav", tone(1200, 1800, 0.15, volume=0.3))

# game over: descending buzz
write_wav("gameover.wav", tone(300, 90, 0.5, volume=0.4, wave_type="square"))

# button click (menu)
write_wav("click.wav", tone(500, 500, 0.06, volume=0.25))
