"""ASCII rendering of a spectrum frame.

Two views: horizontal bars with frequency labels (easy to read in a
terminal) and a little 128x64-style OLED preview scaled down to text,
which is roughly what the SSD1306 in the firmware draws.
"""


def render_bars(frame, width=40):
    if width <= 0:
        raise ValueError("width must be positive")
    peak = max(frame.band_levels + frame.peak_hold + [1e-9])
    lines = []
    for centre, level, hold in zip(frame.band_centres, frame.band_levels,
                                   frame.peak_hold):
        filled = int(round(level / peak * width))
        hold_pos = int(round(hold / peak * width))
        bar = ["#"] * filled + [" "] * (width - filled)
        if 0 < hold_pos <= width and hold_pos > filled:
            bar[hold_pos - 1] = "|"   # peak-hold marker
        label = f"{centre:7.0f} Hz"
        lines.append(f"{label} |{''.join(bar)}| {level:.3f}")
    return "\n".join(lines)


def render_oled_preview(frame, cols=64, rows=16):
    """Downscaled stand-in for the 128x64 OLED: one column group per
    band, '#' pixels, peak-hold dot floating above each bar."""
    if cols < len(frame.band_levels) or rows <= 0:
        raise ValueError("preview too small for the number of bands")
    peak = max(frame.band_levels + frame.peak_hold + [1e-9])
    band_width = cols // len(frame.band_levels)
    grid = [[" "] * cols for _ in range(rows)]
    for b, (level, hold) in enumerate(zip(frame.band_levels,
                                          frame.peak_hold)):
        height = int(round(level / peak * rows))
        hold_row = rows - 1 - int(round(hold / peak * (rows - 1)))
        x0 = b * band_width
        for r in range(rows - height, rows):
            for x in range(x0, x0 + band_width - 1):
                grid[r][x] = "#"
        if hold > 0.02 * peak and 0 <= hold_row < rows - height:
            for x in range(x0, x0 + band_width - 1):
                grid[hold_row][x] = "-"
    border = "+" + "-" * cols + "+"
    body = ["|" + "".join(row) + "|" for row in grid]
    return "\n".join([border] + body + [border])
