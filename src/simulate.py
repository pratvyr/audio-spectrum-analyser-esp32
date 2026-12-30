"""Simulated audio so the host pipeline can be tested without a mic.

Generates the same kind of frames the ESP32 would sample: sum of
sines (+ optional seeded noise), normalised so nothing clips.
"""
import math
import random


def generate_tones(frequencies, sample_rate=8000, num_samples=1024,
                   amplitudes=None, noise=0.0, seed=42):
    if sample_rate <= 0:
        raise ValueError("sample_rate must be positive")
    if num_samples <= 0:
        raise ValueError("num_samples must be positive")
    freqs = list(frequencies)
    if not freqs:
        raise ValueError("give me at least one frequency")
    for f in freqs:
        if f <= 0 or f >= sample_rate / 2:
            raise ValueError(
                f"frequency {f} Hz is outside (0, {sample_rate / 2}) "
                "for this sample rate")
    if amplitudes is None:
        amplitudes = [1.0 / len(freqs)] * len(freqs)
    if len(amplitudes) != len(freqs):
        raise ValueError("amplitudes must match frequencies in length")

    rng = random.Random(seed)
    samples = []
    for n in range(num_samples):
        t = n / sample_rate
        value = sum(a * math.sin(2 * math.pi * f * t)
                    for f, a in zip(freqs, amplitudes))
        if noise > 0:
            value += rng.uniform(-noise, noise)
        samples.append(max(-1.0, min(1.0, value)))
    return samples


# a few chords I kept typing by hand, so they live here now
CHORDS = {
    "a-major": [440.0, 554.37, 659.25],
    "c-major": [261.63, 329.63, 392.0],
    "g-major": [392.0, 493.88, 587.33],
    "power": [110.0, 220.0, 330.0],
}
