"""Mapping FFT bins onto display bands + peak detection.

Human hearing is roughly logarithmic, so the OLED bars use log-spaced
bands between f_min and f_max instead of one bar per bin (which would
waste half the display on stuff above 4 kHz that music barely uses).
"""
import math
from dataclasses import dataclass


@dataclass
class Peak:
    bin_index: int
    frequency: float
    magnitude: float


def band_edges(num_bands, f_min, f_max):
    if num_bands <= 0:
        raise ValueError("num_bands must be positive")
    if not (0 < f_min < f_max):
        raise ValueError("need 0 < f_min < f_max")
    ratio = (f_max / f_min) ** (1.0 / num_bands)
    return [f_min * ratio ** i for i in range(num_bands + 1)]


def map_to_bands(magnitudes, sample_rate, fft_size, num_bands=16,
                 f_min=50.0, f_max=None):
    """Average bin magnitudes into log bands. Returns (levels, centres)
    where centres are geometric-mean frequencies of each band."""
    if f_max is None:
        f_max = sample_rate / 2
    if f_max > sample_rate / 2:
        raise ValueError("f_max cannot exceed Nyquist (sample_rate/2)")
    edges = band_edges(num_bands, f_min, f_max)
    bin_width = sample_rate / fft_size
    levels = []
    centres = []
    for b in range(num_bands):
        lo, hi = edges[b], edges[b + 1]
        start = max(1, int(math.floor(lo / bin_width)))
        end = min(len(magnitudes), int(math.ceil(hi / bin_width)))
        if end <= start:
            # band narrower than one bin (happens at low freq):
            # just take the nearest bin
            nearest = min(len(magnitudes) - 1,
                          max(1, round(math.sqrt(lo * hi) / bin_width)))
            levels.append(magnitudes[nearest])
        else:
            # peak-ish average: plain mean buries a single strong tone
            chunk = magnitudes[start:end]
            levels.append(max(chunk) * 0.7 + (sum(chunk) / len(chunk)) * 0.3)
        centres.append(math.sqrt(lo * hi))
    return levels, centres


def find_peaks(magnitudes, sample_rate, fft_size, threshold_ratio=0.15,
               max_peaks=5):
    """Local maxima above threshold_ratio * strongest bin, strongest
    first. Bin 0 (DC) is ignored - it's usually just ADC offset."""
    if len(magnitudes) < 3:
        return []
    strongest = max(magnitudes[1:])
    if strongest <= 0:
        return []
    cutoff = strongest * threshold_ratio
    peaks = []
    for i in range(1, len(magnitudes) - 1):
        m = magnitudes[i]
        if m >= cutoff and m >= magnitudes[i - 1] and m >= magnitudes[i + 1]:
            # parabolic interpolation for a better frequency estimate
            alpha, beta, gamma = magnitudes[i - 1], m, magnitudes[i + 1]
            denom = alpha - 2 * beta + gamma
            offset = 0.5 * (alpha - gamma) / denom if denom != 0 else 0.0
            offset = max(-0.5, min(0.5, offset))
            freq = (i + offset) * sample_rate / fft_size
            peaks.append(Peak(bin_index=i, frequency=freq, magnitude=m))
    peaks.sort(key=lambda p: p.magnitude, reverse=True)
    return peaks[:max_peaks]


def to_db(magnitude, reference=1.0, floor_db=-80.0):
    if magnitude <= 0 or reference <= 0:
        return floor_db
    return max(floor_db, 20 * math.log10(magnitude / reference))
