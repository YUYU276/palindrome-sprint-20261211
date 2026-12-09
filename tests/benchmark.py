"""Alternating, fresh-process CPU/wall timings. No external grader or network."""
import argparse
from bisect import bisect_right
import os
from pathlib import Path
import platform
import random
import resource
from statistics import median
import time

from harness import FileCase, ROOT, decimal_lines, public_cases, select_driver
from test_counter import all_palindromes


def child_cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def measure(name, data, expected, mode, rounds):
    scripts = {"candidate": ROOT / "main.py", "scalar": ROOT / "tests/scalar_baseline.py"}
    times = {x: ([], []) for x in scripts}
    with FileCase(name, data, mode) as case:
        for turn in range(rounds + 1):
            order = ("candidate", "scalar") if turn % 2 else ("scalar", "candidate")
            for label in order:
                case.prepare()
                c0, w0 = child_cpu(), time.perf_counter_ns()
                case.run_process(scripts[label], timeout=5.0)
                wall_ms = (time.perf_counter_ns() - w0) / 1e6
                cpu_ms = (child_cpu() - c0) * 1000
                assert case.collect() == expected, f"Incorrect {label} result on {name}"
                if turn:
                    times[label][0].append(cpu_ms)
                    times[label][1].append(wall_ms)
    for label in scripts:
        c, w = times[label]
        print(f"  {label:10s} CPU median {median(c):7.3f} ms "
              f"[{min(c):.3f}, {max(c):.3f}], wall median {median(w):7.3f} ms")
    ratio = median(times["scalar"][0]) / median(times["candidate"][0])
    print(f"  scalar/candidate median CPU: {ratio:.2f}x", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit", type=Path, help="public kit tarball or extracted examples/ folder")
    p.add_argument("--driver", choices=("auto", "bwrap", "portable"), default="auto")
    p.add_argument("--rounds", type=int, default=11)
    p.add_argument("--pin", action="store_true", help="pin this process and children to one allowed CPU")
    a = p.parse_args()
    if a.rounds < 3:
        p.error("use at least three measured rounds")
    if a.pin:
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})

    mode = select_driver(a.driver)
    print(f"{platform.python_implementation()} {platform.python_version()}, "
          f"{platform.machine()}, driver={mode}, one_cpu={a.pin}, "
          f"one warmup then {a.rounds} measured rounds per program and case")
    if a.kit:
        for name, data, exp in public_cases(a.kit):
            if name == "p2-practice":
                print(f"{name}: official, 120,000 lines")
                measure(name, data, exp, mode, a.rounds)
    pals = all_palindromes()
    rng = random.Random(104729)
    cases = [("independent-mixed", []), ("independent-sequential", range(120_000))]
    for _ in range(120_000):
        d = rng.randrange(1, 13)
        cases[0][1].append(rng.randrange(0 if d == 1 else 10**(d-1), 10**d))
    if not a.kit:
        cases.insert(0, ("independent-twelve", [rng.randrange(10**11, 10**12) for _ in range(120_000)]))
    for name, values in cases:
        print(f"{name}: synthetic, {len(values):,} lines")
        measure(name, decimal_lines(values), decimal_lines(bisect_right(pals, v) for v in values),
                mode, a.rounds)


if __name__ == "__main__":
    main()
