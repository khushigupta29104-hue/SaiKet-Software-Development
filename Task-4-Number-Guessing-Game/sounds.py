"""Tiny synthesized sound effects (no audio files or external services).

Tones are generated with the standard ``wave`` module and played through
``st.audio(..., autoplay=True)``. Browsers may block autoplay until the page
has had a click, which is why effects are triggered right after a button press.
"""
from __future__ import annotations

import io
import math
import struct
import wave
from functools import lru_cache

SAMPLE_RATE = 22050

# effect name -> list of (frequency Hz, seconds)
EFFECTS: dict[str, list[tuple[float, float]]] = {
    "miss": [(220.0, 0.12)],
    "near": [(440.0, 0.08), (520.0, 0.08)],
    "hint": [(660.0, 0.07)],
    "win": [(523.25, 0.12), (659.25, 0.12), (783.99, 0.12), (1046.5, 0.28)],
    "lose": [(392.0, 0.18), (329.6, 0.18), (261.6, 0.34)],
    "round": [(587.3, 0.1), (880.0, 0.2)],
}


@lru_cache(maxsize=None)
def effect_wav(name: str) -> bytes:
    """Return WAV bytes for a named effect (cached)."""
    frames = bytearray()
    for freq, seconds in EFFECTS[name]:
        count = int(SAMPLE_RATE * seconds)
        for i in range(count):
            envelope = min(1.0, i / 200, (count - i) / 400)  # avoid clicks
            value = int(12000 * envelope * math.sin(2 * math.pi * freq * i / SAMPLE_RATE))
            frames += struct.pack("<h", value)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(bytes(frames))
    return buffer.getvalue()
