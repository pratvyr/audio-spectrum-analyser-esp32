#!/usr/bin/env python3
"""CLI: feed simulated tones through the analyser and print the spectrum.

Examples:
    python3 main.py --freq 440
    python3 main.py --chord a-major --bands 24
    python3 main.py --freq 220 --freq 440 --freq 880 --noise 0.02 --oled
"""
import argparse
import sys

from src.analyser import SpectrumAnalyser
from src.render import render_bars, render_oled_preview
from src.simulate import CHORDS, generate_tones


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freq", type=float, action="append", default=[],
                        help="tone frequency in Hz (repeatable)")
    parser.add_argument("--chord", choices=sorted(CHORDS),
                        help="preset chord instead of --freq")
    parser.add_argument("--sample-rate", type=int, default=8000)
    parser.add_argument("--size", type=int, default=1024,
                        help="FFT size, power of two")
    parser.add_argument("--bands", type=int, default=16)
    parser.add_argument("--window", default="hann",
                        choices=["rect", "hann", "hamming", "blackman"])
    parser.add_argument("--noise", type=float, default=0.0)
    parser.add_argument("--frames", type=int, default=3,
                        help="frames to run (lets smoothing/peak-hold settle)")
    parser.add_argument("--oled", action="store_true",
                        help="also print the OLED-style preview")
    args = parser.parse_args(argv)

    freqs = list(args.freq)
    if args.chord:
        freqs += CHORDS[args.chord]
    if not freqs:
        freqs = [440.0]

    try:
        analyser = SpectrumAnalyser(sample_rate=args.sample_rate,
                                    fft_size=args.size,
                                    num_bands=args.bands,
                                    window=args.window)
        frame = None
        for i in range(max(1, args.frames)):
            samples = generate_tones(freqs, sample_rate=args.sample_rate,
                                     num_samples=args.size,
                                     noise=args.noise, seed=42 + i)
            frame = analyser.process(samples)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"tones: {', '.join(f'{f:g} Hz' for f in freqs)}   "
          f"sample rate {args.sample_rate} Hz, FFT {args.size}, "
          f"window {args.window}")
    print(render_bars(frame))
    if frame.peaks:
        print("peaks: " + ", ".join(
            f"{p.frequency:.1f} Hz (mag {p.magnitude:.3f})"
            for p in frame.peaks))
    if args.oled:
        print(render_oled_preview(frame))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
