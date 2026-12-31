"""Curiosity Lab: translation and polygon-area roundoff. Original work: CC0.

Python standard library only. Prints JSON; writes no files. Synthetic polygons.
"""
from fractions import Fraction as F
import json
import math


def shoelace(vertices):
    pairs = list(zip(vertices, vertices[1:] + vertices[:1]))
    return sum(x*y2 - y*x2 for (x, y), (x2, y2) in pairs) / 2


def accurate_sum_only(vertices):
    pairs = list(zip(vertices, vertices[1:] + vertices[:1]))
    # Summation is improved; individual products still round to binary64.
    return math.fsum([x*y2 for (x, y), (x2, y2) in pairs]
                     + [-y*x2 for (x, y), (x2, y2) in pairs]) / 2


def anchored(vertices):
    x0, y0 = vertices[0]
    return shoelace([(x-x0, y-y0) for x, y in vertices])


def exact_triangle_fan(vertices):
    x0, y0 = vertices[0]
    return sum((vertices[i][0]-x0)*(vertices[i+1][1]-y0)
               - (vertices[i][1]-y0)*(vertices[i+1][0]-x0)
               for i in range(1, len(vertices)-1)) / 2


def main():
    shapes = {'unit_square': [(0, 0), (1, 0), (1, 1), (0, 1)],
              'irregular_pentagon': [(0, 0), (3, 0), (4, 2), (2, 4), (0, 2)]}
    rows = []
    for name, shape in shapes.items():
        target = shoelace([(F(x), F(y)) for x, y in shape])
        assert target == exact_triangle_fan([(F(x), F(y)) for x, y in shape])
        for exponent in [0, 2, 4, 6, 7, 8, 9, 10, 12, 14, 15, 16, 17]:
            shift = 10**exponent
            intended = [(F(x+shift), F(y+shift)) for x, y in shape]
            assert shoelace(intended) == target
            stored = [(float(x), float(y)) for x, y in intended]
            exact_stored = [(F(x), F(y)) for x, y in stored]
            represented_area = shoelace(exact_stored)
            assert represented_area == exact_triangle_fan(exact_stored)
            direct, summed, shifted = shoelace(stored), accurate_sum_only(stored), anchored(stored)
            assert F(shifted) == represented_area
            assert math.isclose(anchored(list(reversed(stored))), -shifted, abs_tol=0, rel_tol=0)
            rows.append(dict(shape=name, translation=shift, exponent=exponent,
                             intended_signed_area=float(target), exact_represented_signed_area=float(represented_area),
                             direct_signed_area=direct, fsum_products_signed_area=summed,
                             anchored_signed_area=shifted,
                             number_of_distinct_stored_vertices=len(set(stored)),
                             coordinate_spacing_at_translation=math.ulp(float(shift))))
    print(json.dumps(dict(experiment='polygon_translation_roundoff', rows=rows,
                          exact_translation_triangle_fan_and_orientation_checks_passed=True,
                          all_assertions_passed=True), indent=2))


if __name__ == '__main__':
    main()
