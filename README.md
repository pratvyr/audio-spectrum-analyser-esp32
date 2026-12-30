# Audio Spectrum Analyser (ESP32 + OLED)

I kept using FFT libraries without really knowing what was inside
them, so this is me building the whole chain myself: an ESP32
firmware sketch that samples a mic and draws spectrum bars on a
128x64 SSD1306 OLED, plus a Python host model of the exact same
pipeline so I can test the maths on my laptop before touching
hardware.

Honest status: the Python side is tested and works. The firmware
(`firmware/audio_spectrum_esp32.ino`) is written and mirrors the
Python logic, but it has **not been validated on real hardware yet** -
no bench test with an actual MAX4466 mic module so far.

## How it works

```
samples -> remove DC offset -> Hann window -> FFT (from scratch)
        -> magnitude spectrum -> log-spaced bands (50 Hz - 4 kHz)
        -> fast-attack / slow-decay smoothing + peak hold -> bars
```

- `src/fft.py` - iterative Cooley-Tukey radix-2 FFT, no numpy.
  Verified against a naive O(n^2) DFT in the tests.
- `src/windowing.py` - rect / Hann / Hamming / Blackman windows.
  Hann by default; without a window, off-bin tones smear everywhere.
- `src/bands.py` - maps FFT bins onto 16 log-spaced display bands
  (hearing is roughly logarithmic), peak detection with parabolic
  interpolation for a better frequency estimate.
- `src/simulate.py` - simulated tones/chords/noise, since I can't
  unit-test a microphone.
- `src/analyser.py` - the frame pipeline with smoothing + peak hold.
- `src/render.py` - ASCII bars and a downscaled OLED preview.
- `firmware/` - the ESP32 sketch: GPIO34 ADC in, I2C OLED out
  (SDA 21 / SCL 22), same FFT ported to C++.

## Run it

Python 3, standard library only.

```bash
python3 main.py --chord a-major --oled
python3 main.py --freq 220 --freq 440 --freq 880 --noise 0.02
python3 main.py --freq 440 --window rect --bands 24
python3 -m unittest discover -s tests -v
```

## Sample output

Real run of `python3 main.py --chord a-major --oled`:

```
tones: 440 Hz, 554.37 Hz, 659.25 Hz   sample rate 8000 Hz, FFT 1024, window hann
     57 Hz |                                        | 0.000
     75 Hz |                                        | 0.000
     99 Hz |                                        | 0.000
    130 Hz |                                        | 0.000
    171 Hz |                                        | 0.000
    226 Hz |                                        | 0.000
    297 Hz |                                        | 0.000
    390 Hz |#####################################   | 0.232
    513 Hz |########################################| 0.248
    674 Hz |####################################    | 0.221
    887 Hz |                                        | 0.000
   1166 Hz |                                        | 0.000
   1534 Hz |                                        | 0.000
   2017 Hz |                                        | 0.000
   2652 Hz |                                        | 0.000
   3488 Hz |                                        | 0.000
peaks: 554.4 Hz (mag 0.333), 439.6 Hz (mag 0.312), 658.9 Hz (mag 0.303)
+----------------------------------------------------------------+
|                                ###                             |
|                            ### ###                             |
|                            ### ### ###                         |
...
+----------------------------------------------------------------+
```

The three chord tones (440 / 554.37 / 659.25 Hz) come back as peaks
at 439.6 / 554.4 / 658.9 Hz - within one bin width (7.8 Hz), which is
what I'd expect at this FFT size.

## Limitations / next steps

- Firmware not hardware-validated; the busy-wait sampling loop's real
  sample rate needs measuring, and an I2S mic (INMP441) would be the
  proper upgrade over the ESP32's noisy ADC.
- 8 kHz sample rate means nothing above 4 kHz - fine for bars,
  useless for anything hi-fi.
- Next: bench-test the sketch, add a peak-frequency readout on the
  OLED, maybe a waterfall mode.

MIT licensed. Built 30 Dec 2026.
