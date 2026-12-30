# Report - Audio Spectrum Analyser (ESP32 + OLED)

Date: 2026-12-30
Track: Electronics / embedded

## Objective

Understand the full audio-spectrum pipeline well enough to explain
every stage: sampling, DC removal, windowing, FFT, band mapping and
display smoothing. Deliverable is a tested Python host model plus an
ESP32 + SSD1306 firmware sketch implementing the same logic.

## How it works

- FFT is an iterative radix-2 Cooley-Tukey implementation written
  from scratch (bit-reversal + butterflies), power-of-two sizes only.
- Hann window by default to control spectral leakage; rect, Hamming
  and Blackman also available, with gain compensation so magnitudes
  stay comparable.
- Bins are averaged into 16 log-spaced bands from 50 Hz to Nyquist;
  peak detection uses local maxima plus parabolic interpolation.
- Smoothing is fast-attack / slow-decay with a slower peak-hold,
  matching what the OLED bars need to look stable.
- Simulated tones/chords/noise stand in for microphone input on the
  host; the firmware samples GPIO34 (planned MAX4466 mic) and draws
  bars on an I2C SSD1306 at 0x3C.

## Tests actually run

Command: `python3 -m unittest discover -s tests -v` (Python 3.12.3)

Result: **26 tests ran, all passed** (`Ran 26 tests in 0.044s - OK`
on the final run).

Coverage highlights: FFT checked against a naive DFT and a pure-tone
magnitude; windowing leakage comparison; band mapping puts a 440 Hz
tone in the nearest band; chord peak detection finds all three
A-major tones; DC offset removal; peak-hold decay behaviour;
input validation errors.

CLI also run for real: `python3 main.py --chord a-major --oled`
detected peaks at 439.6, 554.4 and 658.9 Hz for input tones
440 / 554.37 / 659.25 Hz (sample output in README).

## Honest limitations

- **Firmware is not hardware-validated.** It has not been compiled
  against a board or run with a real mic/OLED in this session; pin
  choices, the busy-wait sampling rate and ADC noise behaviour all
  need a bench test.
- Host input is simulated, so nothing here proves real-world audio
  performance (mic response, room noise, clipping).
- 8 kHz sampling caps analysis at 4 kHz.
- Python FFT is for understanding/testing, not speed.

## Next steps

1. Bench-test the sketch with a MAX4466 + SSD1306, measure the real
   sample rate, tune gain/decay on actual music.
2. Consider an INMP441 I2S mic to skip the ESP32 ADC's non-linearity.
3. Add peak-frequency text readout and a waterfall display mode.
