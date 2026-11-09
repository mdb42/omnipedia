"""The check-interval table in /wiki/monitoring-websites. Standard library only.

A watched page changes as a Poisson process, on average once a week (lam = 1/7 per day), and is
checked every I hours. For each interval: checks per year, the fraction of checks that find a
change (1 - exp(-lam I)), and the mean delay from a change to the check that detects it (I/2,
since Poisson changes fall uniformly in time). The delay is also simulated: 30 seeded runs of
one simulated year each, median and IQR.

Run:  python monitor_schedule.py
"""
import math
import random
import statistics

LAM = 1 / 7 / 24          # changes per hour
INTERVALS = [5 / 60, 1, 6, 24]  # hours


def simulate(I, rng, hours=24 * 365):
    t, delays = 0.0, []
    while True:
        t += rng.expovariate(LAM)
        if t > hours:
            return statistics.mean(delays) if delays else float('nan')
        delays.append(math.ceil(t / I) * I - t)


if __name__ == "__main__":
    for I in INTERVALS:
        per_year = 24 * 365 / I
        p_change = 1 - math.exp(-LAM * I)
        sims = [simulate(I, random.Random(s)) for s in range(30)]
        q = statistics.quantiles(sims, n=4, method='inclusive')
        print(f"every {I:6.3f} h: {per_year:9.0f} checks a year, {p_change:.4f} of checks see a change, "
              f"mean delay {I / 2 * 60:7.1f} min (simulated median {statistics.median(sims) * 60:.1f} min, "
              f"IQR {q[0] * 60:.1f} to {q[2] * 60:.1f})")
