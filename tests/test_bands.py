import unittest

from src.analyser import SpectrumAnalyser
from src.bands import band_edges, find_peaks, map_to_bands, to_db
from src.fft import magnitude_spectrum
from src.render import render_bars, render_oled_preview
from src.simulate import CHORDS, generate_tones


class TestBands(unittest.TestCase):
    def test_edges_are_log_spaced(self):
        edges = band_edges(4, 100, 1600)
        self.assertEqual(len(edges), 5)
        ratios = [edges[i + 1] / edges[i] for i in range(4)]
        for r in ratios:
            self.assertAlmostEqual(r, ratios[0], places=9)

    def test_band_edges_validation(self):
        with self.assertRaises(ValueError):
            band_edges(0, 100, 1000)
        with self.assertRaises(ValueError):
            band_edges(4, 1000, 100)

    def test_tone_lights_up_its_band(self):
        samples = generate_tones([440.0])
        mags = magnitude_spectrum(samples)
        levels, centres = map_to_bands(mags, 8000, 1024, num_bands=16)
        loudest = max(range(16), key=lambda i: levels[i])
        # loudest band centre should be the closest one to 440 Hz
        closest = min(range(16), key=lambda i: abs(centres[i] - 440))
        self.assertEqual(loudest, closest)

    def test_f_max_above_nyquist_raises(self):
        with self.assertRaises(ValueError):
            map_to_bands([0.0] * 513, 8000, 1024, f_max=9000)

    def test_to_db(self):
        self.assertAlmostEqual(to_db(1.0), 0.0)
        self.assertAlmostEqual(to_db(0.1), -20.0)
        self.assertEqual(to_db(0.0), -80.0)


class TestPeaks(unittest.TestCase):
    def test_finds_chord_tones(self):
        samples = generate_tones(CHORDS["a-major"])
        mags = magnitude_spectrum(samples)
        peaks = find_peaks(mags, 8000, 1024, max_peaks=5)
        found = sorted(p.frequency for p in peaks)
        for want in CHORDS["a-major"]:
            self.assertTrue(
                any(abs(f - want) < 12 for f in found),
                f"no peak near {want} Hz in {found}")

    def test_silence_has_no_peaks(self):
        self.assertEqual(find_peaks([0.0] * 513, 8000, 1024), [])

    def test_dc_is_ignored(self):
        mags = [5.0] + [0.0] * 512
        self.assertEqual(find_peaks(mags, 8000, 1024), [])


class TestAnalyser(unittest.TestCase):
    def test_frame_shape_and_peak(self):
        analyser = SpectrumAnalyser()
        frame = analyser.process(generate_tones([440.0, 880.0]))
        self.assertEqual(len(frame.band_levels), 16)
        self.assertEqual(len(frame.peak_hold), 16)
        self.assertTrue(frame.peaks)
        self.assertAlmostEqual(frame.peaks[0].frequency, 440.0, delta=12)

    def test_wrong_frame_length_raises(self):
        with self.assertRaises(ValueError):
            SpectrumAnalyser().process([0.0] * 100)

    def test_bad_fft_size_raises(self):
        with self.assertRaises(ValueError):
            SpectrumAnalyser(fft_size=1000)

    def test_peak_hold_decays_slower_than_level(self):
        analyser = SpectrumAnalyser()
        loud = analyser.process(generate_tones([440.0]))
        band = max(range(16), key=lambda i: loud.band_levels[i])
        quiet = analyser.process([0.0] * 1024)
        self.assertLess(quiet.band_levels[band], loud.band_levels[band])
        self.assertGreater(quiet.peak_hold[band], quiet.band_levels[band])

    def test_dc_offset_removed(self):
        analyser = SpectrumAnalyser()
        frame = analyser.process([0.5] * 1024)  # pure DC, like ADC bias
        self.assertLess(max(frame.band_levels), 0.01)

    def test_simulate_validation(self):
        with self.assertRaises(ValueError):
            generate_tones([9000.0])          # above Nyquist
        with self.assertRaises(ValueError):
            generate_tones([])
        with self.assertRaises(ValueError):
            generate_tones([440.0], amplitudes=[1.0, 0.5])

    def test_renderers_produce_output(self):
        frame = SpectrumAnalyser().process(generate_tones([440.0]))
        bars = render_bars(frame)
        self.assertEqual(len(bars.splitlines()), 16)
        self.assertIn("Hz", bars)
        oled = render_oled_preview(frame)
        self.assertIn("#", oled)
        with self.assertRaises(ValueError):
            render_bars(frame, width=0)


if __name__ == "__main__":
    unittest.main()
