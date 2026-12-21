"""The check-interval table and worked problems in /library/monitoring-websites. Standard library only.

A watched page changes as a Poisson process, on average once a week (lam = 1/7 per day), and is
checked every I hours. For each interval: checks per year, the fraction of checks that find a
change (1 - exp(-lam I)), and the mean delay from a change to the check that detects it (I/2,
since Poisson changes fall uniformly in time). The delay is also simulated: 30 seeded runs of
one simulated year each, median and IQR.

Run:  python monitor_schedule.py
"""
import math
from fractions import Fraction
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
    table = []
    for I in INTERVALS:
        per_year = 24 * 365 / I
        p_change = 1 - math.exp(-LAM * I)
        sims = [simulate(I, random.Random(s)) for s in range(30)]
        q = statistics.quantiles(sims, n=4, method='inclusive')
        table.append(tuple(round(v * 60, 1) for v in (statistics.median(sims), q[0], q[2])))
        print(f"every {I:6.3f} h: {per_year:9.0f} checks a year, {p_change:.4f} of checks see a change, "
              f"mean delay {I / 2 * 60:7.1f} min (simulated median {statistics.median(sims) * 60:.1f} min, "
              f"IQR {q[0] * 60:.1f} to {q[2] * 60:.1f})")

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    row = lambda I: (round(24 * 365 / I), 1 - math.exp(-LAM * I), I / 2)
    assert [row(I)[0] for I in INTERVALS] == [105120, 8760, 1460, 365]
    assert [round(100 * row(I)[1], 2) for I in INTERVALS] == [0.05, 0.59, 3.51, 13.31]
    assert 105120 / 365 == 288 and abs(LAM - 1 / 168) < 1e-15
    # simulated mean delays in minutes: median of 30 runs, lower and upper quartile (the page's table)
    assert table == [(2.6, 2.4, 2.7), (29.4, 28.0, 30.6), (181.1, 174.4, 193.0), (709.0, 691.6, 760.0)], table
    p5 = row(5 / 60)[1]
    print(f"  five-minute checks that find nothing: {100 * (1 - p5):.2f}%")
    assert round(100 * (1 - p5), 2) == 99.95
    # changes in a year, and daily checks that find one (changes in the same day are found by one check)
    daily = 365 * row(24)[1]
    print(f"  changes a year 365/7 = {365 / 7:.2f}; daily checks that find a change {daily:.2f} a year")
    assert round(365 / 7, 2) == 52.14 and round(365 / 7, 1) == 52.1 and round(daily, 1) == 48.6
    # the mean delay does not depend on the change rate: simulate hourly checks with changes twice a day
    def simulate_rate(I, lam, rng, hours=24 * 365):
        t, delays = 0.0, []
        while True:
            t += rng.expovariate(lam)
            if t > hours:
                return statistics.mean(delays)
            delays.append(math.ceil(t / I) * I - t)
    sims = [simulate_rate(1, 1 / 12, random.Random(s)) * 60 for s in range(30)]
    q = statistics.quantiles(sims, n=4, method='inclusive')
    print(f"  hourly checks, changes twice a day: mean delay median {statistics.median(sims):.1f} min (IQR {q[0]:.1f} to {q[2]:.1f}); I/2 = 30")
    assert abs(statistics.median(sims) - 30) < 1.5
    assert (round(statistics.median(sims), 1), round(q[0], 1), round(q[2], 1)) == (29.9, 29.5, 30.5)

    # Problem: mean delay of at most 10 minutes
    I = 20 / 60
    print(f"  I = 20 min: {24 * 365 / I:.0f} checks a year, {100 * (1 - math.exp(-LAM * I)):.3f}% find a change")
    assert round(24 * 365 / I) == 26280 and round(100 * (1 - math.exp(-LAM * I)), 2) == 0.20
    found = 24 * 365 / I * (1 - math.exp(-LAM * I))
    print(f"  1 - exp(-1/504) = {1 - math.exp(-1 / 504):.5f}; checks a year that find a change {found:.2f}, changes a year {365 / 7:.2f}")
    assert round(1 - math.exp(-1 / 504), 5) == 0.00198 and round(found, 2) == 52.09
    # Problem: 95 percent of changes noticed within an hour: delay is uniform on (0, I), so 0.95 I <= ... no: P(delay <= 1) = 1/I
    I95 = 1 / 0.95
    print(f"  P(delay <= 1 h) = min(1, 1/I) >= 0.95 needs I <= {I95:.4f} h = {I95 * 60:.1f} min")
    assert round(I95 * 60, 1) == 63.2
    # Problem: changes twice a day (lam = 1/12 per hour), checked every 6 hours
    lam, I = 1 / 12, 6
    p1 = 1 - math.exp(-lam * I)
    p2 = 1 - math.exp(-lam * I) * (1 + lam * I)
    print(f"  lam I = {lam * I}: P(check finds a change) = {p1:.4f}; P(two or more changes in one interval) = {p2:.4f};"
          f" changes per detection {lam * I / p1:.3f}; share of changes not reported separately {1 - p1 / (lam * I):.3f}")
    assert (round(p1, 3), round(p2, 3), round(lam * I / p1, 2), round(1 - p1 / (lam * I), 3)) == (0.393, 0.090, 1.27, 0.213)
    # naive and corrected rate estimates from the detection fraction (see /library/crawl-freshness)
    print(f"  naive rate {p1 / I * 24:.3f} a day; corrected -ln(1 - p)/I = {-math.log(1 - p1) / I * 24:.3f} a day")
    assert round(p1 / I * 24, 2) == 1.57
    assert round(-math.log(1 - p1) / I * 24, 3) == 2.000
    # exact: 1 - p = exp(-lam I), so -ln(1 - p) = lam I = 1/2 and the estimate is (1/2)/6 = 1/12 per hour
    exact = Fraction(1, 2) / 6
    print(f"  exact corrected estimate: {exact} per hour = {exact * 24} a day")
    assert exact == Fraction(1, 12) and exact * 24 == 2 and math.isclose(-math.log(1 - p1) / I, float(exact))
    # the same two estimates from simulated checks: one year of 6-hourly checks, 30 seeded runs
    naive, corr = [], []
    for seed in range(30):
        rng = random.Random(seed)
        n = 4 * 365
        X = sum(rng.expovariate(lam) < I for _ in range(n))
        naive.append(X / n / I * 24); corr.append(-math.log(1 - X / n) / I * 24)
    print(f"  simulated: naive median {statistics.median(naive):.2f} a day, corrected median {statistics.median(corr):.2f} a day (true 2)")
    assert abs(statistics.median(naive) - 1.57) < 0.06 and abs(statistics.median(corr) - 2.0) < 0.1
