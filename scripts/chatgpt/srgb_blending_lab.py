"""Deterministic sRGB blending experiment; Python standard library only.

Original Curiosity Lab work, released under CC0. Prints JSON; writes no files.
Transfer function source: W3C CSS Color Module Level 4, predefined sRGB.
Domain: normalized, in-gamut grayscale with black/white normalized endpoints.
"""
import json
import math


def decode(s):
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def encode(light):
    return 12.92 * light if light <= 0.0031308 else 1.055 * light ** (1 / 2.4) - 0.055


def main():
    grid = [i / 10000 for i in range(10001)]
    probes = grid + [0.04045, math.nextafter(0.04045, 1),
                     0.0031308, math.nextafter(0.0031308, 1)]
    error_s = max(abs(encode(decode(x)) - x) for x in probes)
    error_l = max(abs(decode(encode(x)) - x) for x in probes)
    # Maximum of s - decode(s): solve derivative 1 - decode'(s) = 0.
    peak = 1.055 * (1.055 / 2.4) ** (1 / 1.4) - 0.055
    sampled_peak = max(grid, key=lambda x: x - decode(x))
    half = decode(0.5)
    checks = {
        "roundtrip_encoded_max_abs_error": error_s,
        "roundtrip_linear_max_abs_error": error_l,
        "roundtrip_tolerance": 1e-7,
        "grid_decode_strictly_increasing": all(decode(a) < decode(b) for a, b in zip(grid, grid[1:])),
        "grid_encode_strictly_increasing": all(encode(a) < encode(b) for a, b in zip(grid, grid[1:])),
        "endpoint_max_abs_error": max(abs(decode(0)), abs(decode(1)-1), abs(encode(0)), abs(encode(1)-1)),
        "half_direct_formula_abs_difference": abs(half - (0.555 / 1.055) ** 2.4),
        "peak_grid_vs_analytic_weight_difference": abs(peak - sampled_peak),
    }
    assert error_s < 1e-7 and error_l < 1e-7
    assert checks["grid_decode_strictly_increasing"] and checks["grid_encode_strictly_increasing"]
    assert checks["endpoint_max_abs_error"] < 1e-15
    assert abs(peak - sampled_peak) <= 0.00005
    rows = [{"white_fraction": t, "naive_encoded_value": t,
             "naive_linear_intensity": decode(t),
             "linear_mix_encoded_value": encode(t), "target_linear_intensity": t}
            for t in [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1]]
    print(json.dumps({"experiment": "srgb_black_white_blending", "grid_points": len(grid),
        "rows": rows, "half_mix_relative_intensity_shortfall": 1-half/0.5,
        "max_absolute_intensity_shortfall": {"white_fraction": peak, "shortfall": peak-decode(peak)},
        "validation": checks, "all_assertions_passed": True}, indent=2))


if __name__ == "__main__":
    main()
