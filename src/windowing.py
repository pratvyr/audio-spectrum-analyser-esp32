"""Window functions.

Without a window, a tone that doesn't land exactly on an FFT bin
smears energy across the whole spectrum (spectral leakage). Hann is
the default here and in the firmware; it costs a bit of frequency
resolution but the bars on the OLED look much cleaner.
"""
import math

WINDOWS = ("rect", "hann", "hamming", "blackman")


def window_coefficients(name, n):
    if n <= 0:
        raise ValueError("window length must be positive")
    name = name.lower()
    if name not in WINDOWS:
        raise ValueError(f"unknown window {name!r}, pick one of {WINDOWS}")
    if n == 1:
        return [1.0]
    coeffs = []
    for i in range(n):
        phase = 2 * math.pi * i / (n - 1)
        if name == "rect":
            c = 1.0
        elif name == "hann":
            c = 0.5 - 0.5 * math.cos(phase)
        elif name == "hamming":
            c = 0.54 - 0.46 * math.cos(phase)
        else:  # blackman
            c = (0.42 - 0.5 * math.cos(phase)
                 + 0.08 * math.cos(2 * phase))
        coeffs.append(c)
    return coeffs


def apply_window(samples, name="hann"):
    """Multiply samples by the window and undo the average gain loss,
    so magnitudes stay comparable between window choices."""
    coeffs = window_coefficients(name, len(samples))
    gain = sum(coeffs) / len(coeffs)
    if gain == 0:
        raise ValueError("window has zero average gain")
    return [s * c / gain for s, c in zip(samples, coeffs)]
