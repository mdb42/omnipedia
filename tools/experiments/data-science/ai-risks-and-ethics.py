"""Numbers for the Library article ai-risks-and-ethics.

Group error rates of a classifier on the UCI Adult data (Becker and Kohavi, 1996; "Census
Income", extracted from the 1994 US Census database): predict whether a person's income is over
50,000 dollars a year. The UCI archive file adult.zip is downloaded once to the system temporary
directory and checked by SHA-256. adult.data and adult.test are combined and rows with a missing
value ("?") dropped, leaving 45,222 people; the outcome is income ">50K".

Features: age, education-num, capital-gain, capital-loss, hours-per-week (standardized on the
training part), and one-hot workclass, marital-status, occupation, relationship, race,
native-country (education is dropped as a duplicate of education-num; fnlwgt, a survey weight,
is dropped). Two models, both logistic regression (scikit-learn, L2, C = 1, lbfgs):
  A. "aware": the features above plus sex;
  B. "unaware": the same features without sex.
30 stratified half splits (seeds 0-29). Threshold 0.5. For women and for men separately, on the
test half: base rate (share with income >50K), selection rate (share predicted >50K), true
positive rate, false positive rate, and positive predictive value (precision). Median and IQR
over the 30 splits. Also the overall accuracy, and how well the unaware feature set predicts sex
itself (logistic regression, test AUC), which measures how much of sex the other features carry.
Writes data/ai-risks-and-ethics.json.

Run: python tools/experiments/data-science/ai-risks-and-ethics.py   (a few minutes)
"""
import hashlib
import io
import sys
import tempfile
import urllib.request
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedShuffleSplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

warnings.filterwarnings('ignore', category=ConvergenceWarning)
URL = 'https://archive.ics.uci.edu/static/public/2/adult.zip'
SHA = '7537312dd56c2b98035880805ce99e68183a30ee468aa5329d6df0fbb3cc21bb'
path = Path(tempfile.gettempdir()) / 'adult.zip'
if not path.exists():
    urllib.request.urlretrieve(URL, path)
got = hashlib.sha256(path.read_bytes()).hexdigest()
if got != SHA:
    raise RuntimeError(f'adult.zip SHA-256 {got} does not match {SHA}')

COLS = ['age', 'workclass', 'fnlwgt', 'education', 'education-num', 'marital-status', 'occupation',
        'relationship', 'race', 'sex', 'capital-gain', 'capital-loss', 'hours-per-week', 'native-country', 'income']
with zipfile.ZipFile(path) as z:
    a = pd.read_csv(io.BytesIO(z.read('adult.data')), names=COLS, skipinitialspace=True)
    b = pd.read_csv(io.BytesIO(z.read('adult.test')), names=COLS, skipinitialspace=True, skiprows=1)
df = pd.concat([a, b], ignore_index=True)
n_all = len(df)
df = df.replace('?', np.nan).dropna()
y = df['income'].str.rstrip('.').eq('>50K').astype(int).to_numpy()
female = df['sex'].eq('Female').to_numpy()
print(f'rows {n_all}, complete {len(df)}, women {female.sum()}, men {(~female).sum()}, share >50K {y.mean():.4f}')
print(f'base rate women {y[female].mean():.4f}, men {y[~female].mean():.4f}')
print('relationship by sex:\n', pd.crosstab(df['relationship'], df['sex']))

NUM = ['age', 'education-num', 'capital-gain', 'capital-loss', 'hours-per-week']
CAT = ['workclass', 'marital-status', 'occupation', 'relationship', 'race', 'native-country']
Xcat = pd.get_dummies(df[CAT], dtype=float)
Xnum = df[NUM].astype(float)
sexcol = female.astype(float)[:, None]


def design(tr, te, with_sex):
    mu, sd = Xnum.iloc[tr].mean(), Xnum.iloc[tr].std()
    parts_tr = [((Xnum.iloc[tr] - mu) / sd).to_numpy(), Xcat.iloc[tr].to_numpy()]
    parts_te = [((Xnum.iloc[te] - mu) / sd).to_numpy(), Xcat.iloc[te].to_numpy()]
    if with_sex:
        parts_tr.append(sexcol[tr])
        parts_te.append(sexcol[te])
    return np.hstack(parts_tr), np.hstack(parts_te)


def rates(yt, yp, g):
    yt, yp = yt[g], yp[g]
    return dict(base=yt.mean(), selection=yp.mean(), tpr=yp[yt == 1].mean(), fpr=yp[yt == 0].mean(),
                ppv=yt[yp == 1].mean())


METRICS = ['base', 'selection', 'tpr', 'fpr', 'ppv']
rec = {m: {'acc': [], 'women': {k: [] for k in METRICS}, 'men': {k: [] for k in METRICS}} for m in ('aware', 'unaware')}
auc_sex = []
coef_sex = []
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(Xnum, y))
    for m, ws in (('aware', True), ('unaware', False)):
        Xtr, Xte = design(tr, te, ws)
        clf = LogisticRegression(max_iter=3000).fit(Xtr, y[tr])
        yp = clf.predict(Xte)
        rec[m]['acc'].append(np.mean(yp == y[te]))
        for gname, g in (('women', female[te]), ('men', ~female[te])):
            for k, v in rates(y[te], yp, g).items():
                rec[m][gname][k].append(v)
        if ws:
            coef_sex.append(clf.coef_[0, -1])
    Xtr, Xte = design(tr, te, False)
    s = LogisticRegression(max_iter=3000).fit(Xtr, female[tr])
    auc_sex.append(roc_auc_score(female[te], s.predict_proba(Xte)[:, 1]))


def mi(v):
    q1, q2, q3 = np.percentile(np.asarray(v), [25, 50, 75])
    return dict(median=q2, q1=q1, q3=q3, iqr=q3 - q1)


out = {'n': len(df), 'n_all': n_all, 'women': int(female.sum()), 'men': int((~female).sum()),
       'base_women': y[female].mean(), 'base_men': y[~female].mean()}
for m in rec:
    out[m] = {'acc': mi(rec[m]['acc'])}
    print(f"\n{m}: accuracy {out[m]['acc']['median']:.4f} (IQR {out[m]['acc']['iqr']:.4f})")
    for gname in ('women', 'men'):
        out[m][gname] = {k: mi(rec[m][gname][k]) for k in METRICS}
        print(f'  {gname:5s}', '  '.join(f"{k} {out[m][gname][k]['median']:.3f}" for k in METRICS))
out['auc_sex'] = mi(auc_sex)
out['coef_sex'] = mi(coef_sex)
print('\nAUC for predicting sex from the unaware features', out['auc_sex'])
print('coefficient on female in the aware model', out['coef_sex'])
save('ai-risks-and-ethics', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


A = out['aware']
# Numbers already on the page, re-asserted.
assert out['n'] == 45222 and out['n_all'] == 48842 and out['women'] == 14695 and out['men'] == 30527
assert rnd(out['base_women'], 3) == 0.114 and rnd(out['base_men'], 3) == 0.312  # the page said 31.3%; 9,539 / 30,527 = 0.31248
assert rnd(A['acc']['median'], 3) == 0.848 and rnd(out['unaware']['acc']['median'], 3) == 0.848
assert [rnd(A['women'][k]['median'], 3) for k in METRICS] == [0.113, 0.078, 0.514, 0.022, 0.750]
assert [rnd(A['men'][k]['median'], 3) for k in METRICS] == [0.313, 0.266, 0.623, 0.103, 0.733]
assert rnd(out['auc_sex']['median'], 2) == 0.93 and rnd(out['coef_sex']['median'], 2) == -0.71

# Worked problem 1: Chouldechova's identity holds split by split, not only for the medians.
print('Problem 1: FPR = p/(1-p) * (1-PPV)/PPV * TPR in every split and group')
worst = 0.0
for g in ('women', 'men'):
    for s in range(30):
        p, ppv, tpr, fpr = (rec['aware'][g][k][s] for k in ('base', 'ppv', 'tpr', 'fpr'))
        worst = max(worst, abs(p / (1 - p) * (1 - ppv) / ppv * tpr - fpr))
print(f'  largest discrepancy over 60 group-splits: {worst:.2e}')
assert worst < 1e-12
med = {g: {k: A[g][k]['median'] for k in METRICS} for g in ('women', 'men')}
for g in ('women', 'men'):
    m_ = med[g]
    print(f'  {g}: identity at the medians {m_["base"] / (1 - m_["base"]) * (1 - m_["ppv"]) / m_["ppv"] * m_["tpr"]:.4f} '
          f'against median FPR {m_["fpr"]:.4f}')

# Worked problem 2: a separate threshold for men chosen to match women's false positive rate.
print('Problem 2: group thresholds that equalize false positive rates')
th_rec = {'thr_men': [], 'acc': [], 'women': {k: [] for k in METRICS}, 'men': {k: [] for k in METRICS}}
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(Xnum, y))
    Xtr, Xte = design(tr, te, True)
    clf = LogisticRegression(max_iter=3000).fit(Xtr, y[tr])
    ptr, pte = clf.predict_proba(Xtr)[:, 1], clf.predict_proba(Xte)[:, 1]
    ftr, fte = female[tr], female[te]
    neg_w = ptr[ftr & (y[tr] == 0)]
    target = np.mean(neg_w >= 0.5)                       # women's training FPR at 0.5
    neg_m = np.sort(ptr[~ftr & (y[tr] == 0)])
    # smallest threshold whose training FPR for men is at most the women's
    k = int(math.ceil((1 - target) * len(neg_m)))
    thr = neg_m[min(k, len(neg_m) - 1)] + 1e-12
    while np.mean(neg_m >= thr) > target:
        thr = np.nextafter(thr, 1)
    th_rec['thr_men'].append(thr)
    yp = np.where(fte, pte >= 0.5, pte >= thr).astype(int)
    th_rec['acc'].append(np.mean(yp == y[te]))
    for gname, g in (('women', fte), ('men', ~fte)):
        for kk, v in rates(y[te], yp, g).items():
            th_rec[gname][kk].append(v)
TH = {'thr_men': mi(th_rec['thr_men']), 'acc': mi(th_rec['acc']),
      'women': {k: mi(th_rec['women'][k]) for k in METRICS}, 'men': {k: mi(th_rec['men'][k]) for k in METRICS}}
print(f"  men's threshold median {TH['thr_men']['median']:.3f} (IQR {TH['thr_men']['iqr']:.3f}); accuracy {TH['acc']['median']:.4f}")
for g in ('women', 'men'):
    print(f'  {g:5s}', '  '.join(f"{k} {TH[g][k]['median']:.3f}" for k in METRICS))
husband_wife = 18665 + 1 + 2090 + 1
print(f'  records with relationship Husband or Wife: {husband_wife} = {husband_wife / out["n"]:.3f} of the complete records')

# Variant: a separate threshold for women chosen to match men's true positive rate (equal opportunity).
eo = {'thr_women': [], 'acc': [], 'women': {k: [] for k in METRICS}, 'men': {k: [] for k in METRICS}}
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(Xnum, y))
    Xtr, Xte = design(tr, te, True)
    clf = LogisticRegression(max_iter=3000).fit(Xtr, y[tr])
    ptr, pte = clf.predict_proba(Xtr)[:, 1], clf.predict_proba(Xte)[:, 1]
    ftr, fte = female[tr], female[te]
    target = np.mean(ptr[~ftr & (y[tr] == 1)] >= 0.5)    # men's training TPR at 0.5
    pos_w = np.sort(ptr[ftr & (y[tr] == 1)])
    # largest threshold whose training TPR for women is at least the men's
    k = int(math.floor((1 - target) * len(pos_w)))
    thr = pos_w[max(k, 0)]
    while np.mean(pos_w >= thr) < target:
        k -= 1
        thr = pos_w[k]
    eo['thr_women'].append(thr)
    yp = np.where(fte, pte >= thr, pte >= 0.5).astype(int)
    eo['acc'].append(np.mean(yp == y[te]))
    for gname, g in (('women', fte), ('men', ~fte)):
        for kk, v in rates(y[te], yp, g).items():
            eo[gname][kk].append(v)
EO = {'thr_women': mi(eo['thr_women']), 'acc': mi(eo['acc']),
      'women': {k: mi(eo['women'][k]) for k in METRICS}, 'men': {k: mi(eo['men'][k]) for k in METRICS}}
print(f"  equal opportunity: women's threshold median {EO['thr_women']['median']:.3f} (IQR {EO['thr_women']['iqr']:.3f}); accuracy {EO['acc']['median']:.4f}")
for g in ('women', 'men'):
    print(f'  {g:5s}', '  '.join(f"{k} {EO[g][k]['median']:.3f}" for k in METRICS))

assert rnd(TH['thr_men']['median'], 3) == 0.747 and rnd(TH['acc']['median'], 3) == 0.827
assert [rnd(TH['men'][k]['median'], 3) for k in ('selection', 'tpr', 'fpr', 'ppv')] == [0.121, 0.340, 0.022, 0.875]
assert [rnd(TH['women'][k]['median'], 3) for k in ('tpr', 'fpr', 'ppv')] == [0.514, 0.022, 0.750]
assert rnd(EO['thr_women']['median'], 3) == 0.363 and rnd(EO['acc']['median'], 3) == 0.846
assert [rnd(EO['women'][k]['median'], 3) for k in ('selection', 'tpr', 'fpr', 'ppv')] == [0.106, 0.613, 0.040, 0.662]
assert rnd(husband_wife / out['n'], 3) == 0.459
assert int(round(out['base_women'] * out['women'])) == 1669 and int(round(out['base_men'] * out['men'])) == 9539
# the identity forces the PPV gap once FPR and TPR are fixed: PPV = 1 / (1 + FPR (1 - p) / (TPR p))
for g, p_ in (('women', 0.113), ('men', 0.313)):
    m_ = TH[g]
    print(f"  {g}: PPV implied by p, TPR, FPR medians: {1 / (1 + m_['fpr']['median'] * (1 - p_) / (m_['tpr']['median'] * p_)):.3f}")
imp = {g: 1 / (1 + TH[g]['fpr']['median'] * (1 - TH[g]['base']['median']) / (TH[g]['tpr']['median'] * TH[g]['base']['median'])) for g in ('women', 'men')}
print('  implied PPV from unrounded medians:', {g: round(v, 4) for g, v in imp.items()})
assert rnd(imp['women'], 3) == 0.749 and rnd(imp['men'], 3) == 0.875
assert rnd(1 / (1 + 0.022 * (1 - 0.313) / (0.340 * 0.313)), 3) == 0.876   # from the rounded medians on the page
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'ai-risks-and-ethics.md').read_text(encoding='utf-8')
for _s in ['31.2% for men (9,539 of 30,527)', '1,669 of 14,695', '$4 \\times 10^{-17}$', '0.1032 from the formula against a median FPR of 0.1031', 'median 0.747 (IQR 0.006)', '| | men | 0.121 | 0.340 | 0.022 | 0.875 |', '| Women at 0.363: equal TPR | women | 0.106 | 0.613 | 0.040 | 0.662 |', 'from 0.848 to 0.827', 'accuracy at 0.846', '0.749 for women and 0.875 for men', "the men's value is 0.876", '20,757 of the 45,222 complete records, 45.9%']:
    assert _s in _page, _s
print('Page strings checked.')
