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
