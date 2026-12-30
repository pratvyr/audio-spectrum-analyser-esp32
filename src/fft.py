"""Iterative Cooley-Tukey FFT, written from scratch.

I wanted to actually understand what the arduinoFFT library was doing
for me, so this is the radix-2 decimation-in-time version: bit-reverse
the input, then combine butterflies of doubling size. O(n log n).
Only power-of-two lengths are accepted, same constraint the firmware
has with its fixed sample buffer.
"""
import cmath
import math


def is_power_of_two(n):
    return n > 0 and (n & (n - 1)) == 0


def _bit_reverse_copy(values):
    n = len(values)
    bits = int(math.log2(n))
    out = [0j] * n
    for i, v in enumerate(values):
        rev = 0
        x = i
        for _ in range(bits):
            rev = (rev << 1) | (x & 1)
            x >>= 1
        out[rev] = complex(v)
    return out


def fft(values):
    """Return the DFT of `values` as a list of complex numbers."""
    n = len(values)
    if n == 0:
        raise ValueError("fft of an empty signal makes no sense")
    if not is_power_of_two(n):
        raise ValueError(f"length must be a power of two, got {n}")
    if n == 1:
        return [complex(values[0])]

    a = _bit_reverse_copy(values)
    size = 2
    while size <= n:
        half = size // 2
        # twiddle factor step for this stage
        w_step = cmath.exp(-2j * math.pi / size)
        for start in range(0, n, size):
            w = 1 + 0j
            for k in range(half):
                even = a[start + k]
                odd = a[start + k + half] * w
                a[start + k] = even + odd
                a[start + k + half] = even - odd
                w *= w_step
        size *= 2
    return a


def magnitude_spectrum(values):
    """Single-sided magnitude spectrum, scaled so a full-scale sine
    sitting exactly on a bin reads back close to its amplitude."""
    n = len(values)
    spectrum = fft(values)
    half = n // 2
    mags = []
    for i in range(half + 1):
        m = abs(spectrum[i]) / n
        if 0 < i < half:
            m *= 2  # energy from the mirrored negative-frequency bin
        mags.append(m)
    return mags


def bin_frequency(bin_index, sample_rate, fft_size):
    if sample_rate <= 0:
        raise ValueError("sample_rate must be positive")
    if fft_size <= 0:
        raise ValueError("fft_size must be positive")
    return bin_index * sample_rate / fft_size
