import cmath
import math
import unittest

from src.fft import bin_frequency, fft, is_power_of_two, magnitude_spectrum
from src.windowing import apply_window, window_coefficients


def naive_dft(values):
    n = len(values)
    return [sum(values[t] * cmath.exp(-2j * math.pi * k * t / n)
                for t in range(n)) for k in range(n)]


class TestFFT(unittest.TestCase):
    def test_matches_naive_dft(self):
        signal = [0.3, -1.2, 2.0, 0.5, -0.7, 1.1, 0.0, -0.4]
        for got, want in zip(fft(signal), naive_dft(signal)):
            self.assertAlmostEqual(got.real, want.real, places=9)
            self.assertAlmostEqual(got.imag, want.imag, places=9)

    def test_dc_signal_lands_in_bin_zero(self):
        out = fft([1.0] * 16)
        self.assertAlmostEqual(out[0].real, 16.0)
        for value in out[1:]:
            self.assertAlmostEqual(abs(value), 0.0, places=9)

    def test_rejects_non_power_of_two_and_empty(self):
        with self.assertRaises(ValueError):
            fft([1, 2, 3])
        with self.assertRaises(ValueError):
            fft([])

    def test_single_sample(self):
        self.assertEqual(fft([3.5]), [3.5 + 0j])

    def test_pure_tone_magnitude(self):
        # 1000 Hz at 8000 Hz sample rate, 1024 samples -> bin 128 exactly
        samples = [math.sin(2 * math.pi * 1000 * n / 8000)
                   for n in range(1024)]
        mags = magnitude_spectrum(samples)
        best = max(range(1, len(mags)), key=lambda i: mags[i])
        self.assertEqual(best, 128)
        self.assertAlmostEqual(mags[128], 1.0, places=6)

    def test_bin_frequency(self):
        self.assertEqual(bin_frequency(128, 8000, 1024), 1000.0)
        with self.assertRaises(ValueError):
            bin_frequency(1, 0, 1024)

    def test_is_power_of_two(self):
        self.assertTrue(is_power_of_two(512))
        self.assertFalse(is_power_of_two(500))
        self.assertFalse(is_power_of_two(0))


class TestWindowing(unittest.TestCase):
    def test_hann_endpoints_are_zero(self):
        coeffs = window_coefficients("hann", 64)
        self.assertAlmostEqual(coeffs[0], 0.0)
        self.assertAlmostEqual(coeffs[-1], 0.0)
        self.assertAlmostEqual(max(coeffs), 1.0, places=2)

    def test_rect_is_identity(self):
        self.assertEqual(apply_window([1.0, -2.0, 3.0], "rect"),
                         [1.0, -2.0, 3.0])

    def test_unknown_window_raises(self):
        with self.assertRaises(ValueError):
            window_coefficients("triangle-ish", 16)

    def test_window_reduces_leakage(self):
        # tone between bins: Hann should keep far-away bins much lower
        samples = [math.sin(2 * math.pi * 1030 * n / 8000)
                   for n in range(1024)]
        rect = magnitude_spectrum(samples)
        hann = magnitude_spectrum(apply_window(samples, "hann"))
        self.assertLess(hann[300], rect[300])


if __name__ == "__main__":
    unittest.main()
