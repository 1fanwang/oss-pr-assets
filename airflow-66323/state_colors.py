"""Generate an SVG showing failed/upstream_failed/up_for_retry color swatches
in normal vision and Brettel-1997 piecewise colorblind simulations,
before vs after #66324.

OKLCH → sRGB via standard formulas (no external lib).
Colorblind simulation via daltonlens.simulate.Simulator_Brettel1997 (the
standard accurate piecewise algorithm — what the PR's table is based on).
"""
import math
import numpy as np
from daltonlens import simulate

# ---------- OKLCH → sRGB ----------

def oklch_to_oklab(L, C, H_deg):
    h = math.radians(H_deg)
    return L, C * math.cos(h), C * math.sin(h)

def oklab_to_linear_srgb(L, a, b):
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_ = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return r, g, b_

def linear_to_srgb(c):
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1 / 2.4)) - 0.055

def clamp01(c):
    return max(0.0, min(1.0, c))

def oklch_to_rgb_tuple(L, C, H):
    """Return (r, g, b) as ints 0..255 from OKLCH."""
    Ll, a, b = oklch_to_oklab(L, C, H)
    r, g, b_ = oklab_to_linear_srgb(Ll, a, b)
    rs = clamp01(linear_to_srgb(clamp01(r)))
    gs = clamp01(linear_to_srgb(clamp01(g)))
    bs = clamp01(linear_to_srgb(clamp01(b_)))
    return round(rs * 255), round(gs * 255), round(bs * 255)

def rgb_to_hex(r, g, b):
    return "#%02X%02X%02X" % (r, g, b)

# ---------- Colorblind simulation (Brettel 1997 piecewise) ----------

SIM = simulate.Simulator_Brettel1997()

def simulate_cvd(rgb_uint8, deficiency):
    """rgb_uint8 = (r, g, b) ints; returns simulated (r, g, b) ints."""
    arr = np.array([[list(rgb_uint8)]], dtype=np.uint8)  # shape (1,1,3)
    out = SIM.simulate_cvd(arr, deficiency, severity=1.0)
    return tuple(int(c) for c in out[0, 0])

# ---------- Colors ----------

STATE_BEFORE = [
    ("failed",          "red.600",    (0.577,  0.245, 27.325)),
    ("upstream_failed", "orange.600", (0.5902, 0.198, 35.93)),
    ("up_for_retry",    "yellow.600", (0.681,  0.162, 75.834)),
]
STATE_AFTER = [
    ("failed",          "red.600",    (0.577,  0.245, 27.325)),
    ("upstream_failed", "amber.600",  (0.666,  0.179, 58.318)),
    ("up_for_retry",    "yellow.600", (0.681,  0.162, 75.834)),
]

DEFICIENCY = {
    "Normal vision":          None,
    "Deuteranopia (Brettel)": simulate.Deficiency.DEUTAN,
    "Protanopia (Brettel)":   simulate.Deficiency.PROTAN,
}

def resolve(states, deficiency):
    out = []
    for name, token, oklch in states:
        rgb = oklch_to_rgb_tuple(*oklch)
        if deficiency is not None:
            rgb = simulate_cvd(rgb, deficiency)
        out.append((name, token, rgb_to_hex(*rgb), rgb))
    return out

# ---------- SVG ----------

def swatch_row(x, y, items, label, swatch_w, swatch_h, gap):
    parts = [
        f'<text x="{x}" y="{y - 12}" font-size="13" font-weight="600" fill="#222">{label}</text>'
    ]
    for i, (name, token, hx, _rgb) in enumerate(items):
        sx = x + i * (swatch_w + gap)
        parts.append(
            f'<rect x="{sx}" y="{y}" width="{swatch_w}" height="{swatch_h}" '
            f'fill="{hx}" stroke="#222" stroke-width="0.5" rx="6"/>'
        )
        parts.append(
            f'<text x="{sx + swatch_w / 2}" y="{y + swatch_h + 16}" font-size="11" '
            f'text-anchor="middle" fill="#222">{name}</text>'
        )
        parts.append(
            f'<text x="{sx + swatch_w / 2}" y="{y + swatch_h + 30}" font-size="10" '
            f'text-anchor="middle" fill="#666">{token} → {hx}</text>'
        )
    return "\n".join(parts)


def build_svg():
    swatch_w, swatch_h, gap = 150, 70, 18
    col_x = 60
    label_w = 170
    after_x = col_x + label_w + 3 * (swatch_w + gap) + 60
    W = after_x + 3 * (swatch_w + gap) + 60
    row_h = 130
    H = 90 + len(DEFICIENCY) * row_h + 60

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}" font-family="-apple-system, BlinkMacSystemFont, system-ui, sans-serif">',
        f'<rect width="{W}" height="{H}" fill="white"/>',
        f'<text x="{W/2}" y="32" font-size="18" font-weight="700" '
        f'text-anchor="middle" fill="#111">Airflow task-state palette: '
        f'failed vs upstream_failed (#66323 / #66324)</text>',
        f'<text x="{col_x + label_w}" y="64" font-size="15" font-weight="700" fill="#b33">'
        f'BEFORE — orange.600</text>',
        f'<text x="{after_x}" y="64" font-size="15" font-weight="700" fill="#1a7a3a">'
        f'AFTER (this PR) — amber.600</text>',
    ]

    for ri, (label, deficiency) in enumerate(DEFICIENCY.items()):
        y = 100 + ri * row_h
        parts.append(swatch_row(col_x + label_w, y, resolve(STATE_BEFORE, deficiency), label,
                                swatch_w, swatch_h, gap))
        parts.append(swatch_row(after_x, y, resolve(STATE_AFTER, deficiency), label,
                                swatch_w, swatch_h, gap))

    parts.append(
        f'<text x="{W/2}" y="{H - 35}" font-size="11" text-anchor="middle" fill="#555">'
        f'OKLCH→sRGB via Bjorn Ottosson reference. Colorblind simulation via Brettel-1997 '
        f'piecewise (severity 1.0) from daltonlens.</text>'
    )
    parts.append(
        f'<text x="{W/2}" y="{H - 18}" font-size="11" text-anchor="middle" fill="#555">'
        f'Note BEFORE / Deuteranopia: failed and upstream_failed collapse to '
        f'near-identical pixels. AFTER (amber.600) restores ~20+ ΔE separation.</text>'
    )
    parts.append('</svg>')
    return "\n".join(parts)

if __name__ == "__main__":
    svg = build_svg()
    with open("/tmp/airflow_state_colors.svg", "w") as f:
        f.write(svg)
    print(f"wrote /tmp/airflow_state_colors.svg ({len(svg)} bytes)")
    print("\nResolved hex (Brettel piecewise, severity 1.0):")
    for label, deficiency in DEFICIENCY.items():
        print(f"\n  {label}:")
        for variant_name, states in [("BEFORE", STATE_BEFORE), ("AFTER ", STATE_AFTER)]:
            for name, token, hx, rgb in resolve(states, deficiency):
                print(f"    {variant_name} {name:18} {token:13} {hx}  rgb{rgb}")
