"""Standalone checks: brute scan, independently enumerated palindromes, public kit."""
import argparse
from array import array
from bisect import bisect_left, bisect_right
from pathlib import Path
import random

from harness import FileCase, ROOT, decimal_lines, public_cases, select_driver

LIMIT = 10**12


def all_palindromes():
    # Build outside-in, not with the entry's rank formula or its prefix comparisons.
    # Layers include zero-padded inner strings: wrapping 00 with 1 gives 1001.
    indexed = array("Q", range(10))
    layers = [array("Q", [0]), array("Q", range(10))]
    for width in range(2, 13):
        inner = [10 * x for x in layers[width % 2]]
        place = 10 ** (width - 1) + 1
        layer = array("Q")
        for digit in range(10):
            outside = digit * place
            layer.extend(outside + center for center in inner)
        indexed.extend(layer[len(inner):])  # no leading zero in an actual number
        layers[width % 2] = layer
    assert len(indexed) == 1_999_999 and indexed[-1] == 999_999_999_999
    return indexed


def synthetic():
    # Absolutely no harness reads stdin. The dotted case ID exercises path mapping.
    values = [0, 9, 10, 100, 1_000_000, LIMIT]
    yield "six.stated", decimal_lines(values), b"1\n10\n10\n19\n1999\n1999999\n"
    running = 0
    # Contiguous, independent brute-force truth through one million inclusive.
    for start in range(0, 1_000_001, 120_000):
        values = range(start, min(start + 120_000, 1_000_001))
        want = []
        for value in values:
            text = str(value)
            running += text == text[::-1]
            want.append(running)
        yield f"brute.{start}", decimal_lines(values), decimal_lines(want)

    pal = all_palindromes()
    rng = random.Random(20261211)
    groups = []
    for d in range(1, 13):
        low = 0 if d == 1 else 10 ** (d - 1)
        groups.append((bisect_left(pal, low), bisect_left(pal, 10 ** d)))

    def case(name, values):
        assert 1 <= len(values) <= 120_000 and all(0 <= v <= LIMIT for v in values)
        return name, decimal_lines(values), decimal_lines(bisect_right(pal, n) for n in values)

    values = {0, 1, 2, LIMIT}
    for base in [10 ** d for d in range(13)]:
        values.update(n for n in range(base - 4, base + 5) if 0 <= n <= LIMIT)
    for low, high in groups:
        for idx in (low, low + 1, low + 2, (low + high) // 2, high - 2, high - 1):
            values.update(p for p in range(pal[idx] - 2, pal[idx] + 3) if 0 <= p <= LIMIT)
    yield case("decimal.edges", sorted(values))

    neighbors = []
    for _ in range(40_000):
        low, high = rng.choice(groups)
        p = pal[rng.randrange(low, high)]
        neighbors.extend((max(0, p - 1), p, min(LIMIT, p + 1)))
    rng.shuffle(neighbors)
    yield case("inclusive.shuffled", neighbors)

    mixed = []
    for _ in range(119_999):
        d = rng.randint(1, 12)
        mixed.append(rng.randrange(0 if d == 1 else 10**(d-1), 10**d))
    mixed.insert(42_359, LIMIT)
    yield case("varied.digits", mixed)
    yield case("uniform.odd", [rng.randrange(10**10, 10**11) for _ in range(120_000)])
    large = [rng.randrange(10**11, 10**12) for _ in range(119_999)]
    large.insert(32_764, LIMIT)
    yield case("one.longer.row", large)
    yield case("extra.newlines.in.apparent.stride", [123, 4, 5] * 900)
    yield case("one.digit.lanes", list(range(10)) * 1900)
    yield case("upper.limit.lanes", [LIMIT] * 1100)
    # Hit every width on the packed path with repeated values, edge-neighbours,
    # carries and borrows, as well as matching and nonmatching mirrored suffixes.
    for d, (low, high) in enumerate(groups, 1):
        seeds = (low, high - 1, (low + high) // 2)
        near = [s for idx in seeds for s in (pal[idx]-1, pal[idx], pal[idx]+1)
                if 0 <= s <= LIMIT and len(str(s)) == d]
        yield case(f"uniform.width.{d}", near * 800)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, help="public .tar.gz or extracted examples/ directory")
    parser.add_argument("--driver", choices=("auto", "bwrap", "portable"), default="auto")
    args = parser.parse_args()
    driver = select_driver(args.driver)
    print(f"driver={driver} (bwrap: real /input and /output; portable: mapped paths)")
    totals = [0, 0]
    def check(name, raw, expected, public=False):
        count = raw.count(b"\n")
        cap = 2.2 if count > 185 else 0.6
        # Local time caps apply to the actual CLI path on Linux; portable is for correctness.
        timeout = cap if driver == "bwrap" else max(5.0, cap)
        with FileCase(name, raw, driver) as c:
            for _ in range(2):
                c.prepare()
                c.run_process(ROOT / "main.py", timeout)
                assert c.collect() == expected, f"Mismatch in {name}"
        totals[0] += 1
        totals[1] += count
        print(f"{'public' if public else 'synthetic'} {name}: {count:,} lines, two exact runs")

    if args.kit:
        for name, raw, expected in public_cases(args.kit):
            check(name, raw, expected, True)
    for name, raw, expected in synthetic():
        check(name, raw, expected)
    print(f"PASS: {totals[0]} cases, {totals[1]:,} input lines, two fresh runs per case.")


if __name__ == "__main__":
    main()
