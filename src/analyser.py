"""The frame pipeline: samples -> window -> FFT -> bands -> smoothing.

Smoothing uses fast attack / slow decay, which is what makes bars on
a real display look alive instead of jittery: they jump up instantly
on a beat and fall back gradually. Peak-hold markers linger a bit
longer on top of each bar.
"""
from dataclasses import dataclass, field

from .bands import find_peaks, map_to_bands, to_db
from .fft import magnitude_spectrum
from .windowing import apply_window


@dataclass
class Frame:
    band_levels: list          # linear magnitudes per band
    band_centres: list         # Hz
    band_db: list
    peaks: list                # Peak objects, strongest first
    peak_hold: list = field(default_factory=list)


class SpectrumAnalyser:
    def __init__(self, sample_rate=8000, fft_size=1024, num_bands=16,
                 window="hann", decay=0.82, peak_decay=0.94,
                 f_min=50.0, f_max=None):
        if fft_size <= 0 or (fft_size & (fft_size - 1)) != 0:
            raise ValueError("fft_size must be a power of two")
        if not (0 <= decay < 1 and 0 <= peak_decay < 1):
            raise ValueError("decay factors must be in [0, 1)")
        self.sample_rate = sample_rate
        self.fft_size = fft_size
        self.num_bands = num_bands
        self.window = window
        self.decay = decay
        self.peak_decay = peak_decay
        self.f_min = f_min
        self.f_max = f_max
        self._smoothed = [0.0] * num_bands
        self._peak_hold = [0.0] * num_bands

    def reset(self):
        self._smoothed = [0.0] * self.num_bands
        self._peak_hold = [0.0] * self.num_bands

    def process(self, samples):
        if len(samples) != self.fft_size:
            raise ValueError(
                f"expected {self.fft_size} samples, got {len(samples)}")
        # remove DC offset first - on hardware this is the ADC bias,
        # and it otherwise shows up as a fake huge low-frequency bar
        mean = sum(samples) / len(samples)
        centred = [s - mean for s in samples]
        windowed = apply_window(centred, self.window)
        mags = magnitude_spectrum(windowed)
        levels, centres = map_to_bands(
            mags, self.sample_rate, self.fft_size,
            num_bands=self.num_bands, f_min=self.f_min, f_max=self.f_max)

        for i, level in enumerate(levels):
            if level >= self._smoothed[i]:
                self._smoothed[i] = level            # fast attack
            else:
                self._smoothed[i] = max(level,
                                        self._smoothed[i] * self.decay)
            self._peak_hold[i] = max(self._smoothed[i],
                                     self._peak_hold[i] * self.peak_decay)

        return Frame(
            band_levels=list(self._smoothed),
            band_centres=centres,
            band_db=[to_db(v) for v in self._smoothed],
            peaks=find_peaks(mags, self.sample_rate, self.fft_size),
            peak_hold=list(self._peak_hold),
        )
