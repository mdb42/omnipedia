"""Data shared by the Multivariate Statistics unit of the statistics collection. Not run on its own.

System Python (pandas, through ../applied-statistics/descdata.py, which pins the NHANES 2017-2018
files DEMO_J, BPX_J, BMX_J and HUQ_J by SHA-256 and caches them in the system temp folder).

All three loaders start from descdata.nhanes_describe(): the 5,247 adults (age 18 and over) with at
least one systolic reading, in the same order as statdata.nhanes_sbp(). Pressures in mm Hg are the
means of the available readings (systolic BPXSY1-3; diastolic BPXDI1-3 with a reading of 0 treated
as missing, as in descdata); height in cm (BMXHT), weight in kg (BMXWT). As in the other units the
adults are treated as a finite population and the survey weights are ignored.

bp_pairs():      the 5,232 adults with both a systolic and a diastolic value: columns sbp, dbp,
                 age, sex (1 male, 2 female).
four_measures(): the 5,161 adults with systolic, diastolic, height and weight: columns sbp, dbp,
                 height, weight, age, sex.
three_readings(): the 4,730 adults with all three systolic readings, as an array of shape
                 (4730, 3) (the population of expectation-variance-and-covariance).

pop_moments(X): mean vector and covariance matrix with divisor N (population moments).
mahalanobis_sq(X, m, S): squared Mahalanobis distance of each row of X from m under S.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import descdata as dd  # noqa: E402

N_PAIRS = 5232
N_FOUR = 5161
N_THREE = 4730


def _base():
    return dd.nhanes_describe()


def bp_pairs():
    d = _base()
    out = d[['sbp', 'dbp', 'age', 'sex']].dropna().reset_index(drop=True)
    assert len(out) == N_PAIRS, len(out)
    return out


def four_measures():
    d = _base()
    out = d[['sbp', 'dbp', 'height', 'weight', 'age', 'sex']].dropna().reset_index(drop=True)
    assert len(out) == N_FOUR, len(out)
    return out


def three_readings():
    d = _base()
    out = d[['sbp1', 'sbp2', 'sbp3']].dropna().to_numpy(dtype=float)
    assert len(out) == N_THREE, len(out)
    return out


def pop_moments(X):
    X = np.asarray(X, dtype=float)
    m = X.mean(axis=0)
    D = X - m
    return m, (D.T @ D) / len(X)


def mahalanobis_sq(X, m, S):
    D = np.asarray(X, dtype=float) - m
    return np.einsum('ij,ij->i', D @ np.linalg.inv(S), D)
