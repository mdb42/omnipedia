"""Datasets shared by the Data Science experiment scripts.

- diabetes(): the diabetes study of Efron, Hastie, Johnstone and Tibshirani (2004), 442 patients,
  ten baseline variables and a measure of disease progression one year later. Shipped with
  scikit-learn (sklearn.datasets.load_diabetes); loaded here in its original units.
- ANSCOMBE: the four data sets of Anscombe (1973), "Graphs in statistical analysis",
  The American Statistician 27(1), 17-21, Table 1.
- CHALLENGER: the 23 space shuttle flights before the Challenger accident, from the UCI Machine
  Learning Repository, "Challenger USA Space Shuttle O-Ring" (donated by David Draper, 1993),
  file o-ring-erosion-or-blowby.data. Columns: O-rings at risk (6), O-rings with thermal distress
  (erosion or blowby), launch temperature (deg F), leak-check pressure (psi), flight order.
"""
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / 'data'


def diabetes():
    """Return (X, y, names) in original units: age, sex (coded 1/2), bmi, bp, s1..s6."""
    from sklearn.datasets import load_diabetes
    d = load_diabetes(scaled=False)
    return d.data, d.target, list(d.feature_names)


ANSCOMBE = {
    'x123': [10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
    'y1': [8.04, 6.95, 7.58, 8.81, 8.33, 9.96, 7.24, 4.26, 10.84, 4.82, 5.68],
    'y2': [9.14, 8.14, 8.74, 8.77, 9.26, 8.10, 6.13, 3.10, 9.13, 7.26, 4.74],
    'y3': [7.46, 6.77, 12.74, 7.11, 7.81, 8.84, 6.08, 5.39, 8.15, 6.42, 5.73],
    'x4': [8, 8, 8, 8, 8, 8, 8, 19, 8, 8, 8],
    'y4': [6.58, 5.76, 7.71, 8.84, 8.47, 7.04, 5.25, 12.50, 5.56, 7.91, 6.89],
}


def anscombe_sets():
    a = ANSCOMBE
    x = np.array(a['x123'], float)
    return [(x, np.array(a['y1'])), (x, np.array(a['y2'])), (x, np.array(a['y3'])),
            (np.array(a['x4'], float), np.array(a['y4']))]


# at risk, distress, temperature F, pressure psi, flight
CHALLENGER = [
    (6, 0, 66, 50, 1), (6, 1, 70, 50, 2), (6, 0, 69, 50, 3), (6, 0, 68, 50, 4),
    (6, 0, 67, 50, 5), (6, 0, 72, 50, 6), (6, 0, 73, 100, 7), (6, 0, 70, 100, 8),
    (6, 1, 57, 200, 9), (6, 1, 63, 200, 10), (6, 1, 70, 200, 11), (6, 0, 78, 200, 12),
    (6, 0, 67, 200, 13), (6, 2, 53, 200, 14), (6, 0, 67, 200, 15), (6, 0, 75, 200, 16),
    (6, 0, 70, 200, 17), (6, 0, 81, 200, 18), (6, 0, 76, 200, 19), (6, 0, 79, 200, 20),
    (6, 2, 75, 200, 21), (6, 0, 76, 200, 22), (6, 1, 58, 200, 23),
]


def challenger():
    """Return (temperature, pressure, any_distress 0/1, distress count, flight)."""
    a = np.array(CHALLENGER, float)
    return a[:, 2], a[:, 3], (a[:, 1] > 0).astype(float), a[:, 1], a[:, 4]


def save(slug, obj):
    DATA.mkdir(exist_ok=True)
    path = DATA / f'{slug}.json'
    path.write_text(json.dumps(obj, indent=1, default=float), encoding='utf-8')
    print('wrote', path)


def ols(X, y):
    """Least squares with an intercept column prepended. Returns (b, fitted, residuals)."""
    A = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.solve(A.T @ A, A.T @ y)
    f = A @ b
    return b, f, y - f
