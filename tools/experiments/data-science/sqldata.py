"""The SQLite database used by the articles of the Databases collection (Library).

build(path=None) loads eleven tables from the public files of the National Health and Nutrition
Examination Survey (NHANES) 2017-2018, every one downloaded once into the system temporary
directory, checked by SHA-256 (dsdata, exploredata and the Applied Statistics helpers pin them)
and read by statdata.read_xpt(), which restores the exact zeros that pandas.read_sas returns as
numbers near 5e-79. Values are stored as published, codes included (7, 9, 77777, 99999 for refused
or don't know), except drug names given as the codes 55555, 77777 or 99999, stored as NULL, so that the articles can show how SQL handles them. Nothing is imputed.

Tables (SCHEMA below is the exact DDL):
- race        6 rows       RIDRETH3 codes and labels (DEMO_J documentation)
- person      9,254 rows   DEMO_J: seqn, sex, age (top-coded at 80), race, status (RIDSTATR:
                           1 interviewed only, 2 interviewed and examined), education (DMDEDUC2,
                           adults 20 and over; DMDEDUC3, ages 6-19, is not loaded), income_ratio (INDFMPIR, top-coded at 5)
- exam        8,704 rows   BMX_J: weight (kg), height (cm), bmi, waist (cm)
- bp_reading  one row per reading k = 1..4 of BPX_J that has a systolic or diastolic value:
                           sbp (BPXSYk), dbp (BPXDIk; a published 0 is kept as 0)
- lab         7,435 rows   TCHOL_J total cholesterol, HDL_J HDL cholesterol (mg/dL), GHB_J
                           glycohemoglobin (%), outer-joined on seqn
- smoking     6,724 rows   SMQ_J: smq020 (smoked 100 cigarettes in life: 1 yes, 2 no, 7, 9),
                           smq040 (smoke now: 1 every day, 2 some days, 3 not at all; NULL when
                           the question was skipped)
- questionnaire 9,254 rows HUQ_J HUQ010 general health (1 excellent .. 5 poor, 7, 9) and RXQ_RX_J
                           RXDUSE (taken a prescription medicine in the past 30 days: 1, 2, 7, 9)
- prescription 14,434 rows RXQ_RX_J rows with RXDUSE = 1: rx_id (file order), seqn, drug_id
                           (RXDDRGID; NULL when the drug name is the code 55555, 77777 or 99999),
                           days (RXDDAYS, as published, codes included)
- drug        666 rows     RXDDRGID and its generic name RXDDRUG
- rx_reason   one row per non-blank reason code RXDRSCk, k = 1..3: rx_id, position, icd10
- condition   241 rows     ICD-10-CM code and description (RXDRSCk, RXDRSDk; the description is
                           NULL for the codes 55555, 77777 and 99999, as published)
The adults are a finite data set here, without the survey weights, as in the other articles.
"""
import sqlite3
import sys
import tempfile
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import exploredata  # noqa: E402,F401  (registers the lab, smoking and prescription files)
import statdata as sd  # noqa: E402

DEFAULT = Path(tempfile.gettempdir()) / 'omnipedia-nhanes-2017-2018.db'

SCHEMA = """
CREATE TABLE race (
    code   INTEGER PRIMARY KEY,
    label  TEXT NOT NULL
);
CREATE TABLE person (
    seqn          INTEGER PRIMARY KEY,
    sex           TEXT NOT NULL,
    age           INTEGER NOT NULL,
    race          INTEGER NOT NULL REFERENCES race (code),
    status        INTEGER NOT NULL,
    education     INTEGER,
    income_ratio  REAL
);
CREATE TABLE exam (
    seqn    INTEGER PRIMARY KEY REFERENCES person (seqn),
    weight  REAL,
    height  REAL,
    bmi     REAL,
    waist   REAL
);
CREATE TABLE bp_reading (
    seqn     INTEGER NOT NULL REFERENCES exam (seqn),
    reading  INTEGER NOT NULL,
    sbp      REAL,
    dbp      REAL,
    PRIMARY KEY (seqn, reading)
);
CREATE TABLE lab (
    seqn   INTEGER PRIMARY KEY REFERENCES exam (seqn),
    chol   REAL,
    hdl    REAL,
    hba1c  REAL
);
CREATE TABLE smoking (
    seqn    INTEGER PRIMARY KEY REFERENCES person (seqn),
    smq020  INTEGER,
    smq040  INTEGER
);
CREATE TABLE questionnaire (
    seqn    INTEGER PRIMARY KEY REFERENCES person (seqn),
    health  INTEGER,
    rx_use  INTEGER
);
CREATE TABLE drug (
    drug_id  TEXT PRIMARY KEY NOT NULL,
    name     TEXT NOT NULL
);
CREATE TABLE prescription (
    rx_id    INTEGER PRIMARY KEY,
    seqn     INTEGER NOT NULL REFERENCES person (seqn),
    drug_id  TEXT REFERENCES drug (drug_id),
    days     INTEGER
);
CREATE TABLE condition (
    icd10        TEXT PRIMARY KEY NOT NULL,
    description  TEXT
);
CREATE TABLE rx_reason (
    rx_id     INTEGER NOT NULL REFERENCES prescription (rx_id),
    position  INTEGER NOT NULL,
    icd10     TEXT NOT NULL REFERENCES condition (icd10),
    PRIMARY KEY (rx_id, position)
);
"""

RACE = {1: 'Mexican American', 2: 'Other Hispanic', 3: 'Non-Hispanic White',
        4: 'Non-Hispanic Black', 6: 'Non-Hispanic Asian', 7: 'Other or multiracial'}


def _text(s):
    return s.map(lambda v: v.decode('latin-1') if isinstance(v, bytes) else v).str.strip()


def _num(v):
    """A pandas value as a Python int or float, NaN as None."""
    if v is None or v != v:
        return None
    f = float(v)
    return int(f) if f.is_integer() else f


def rx_raw():
    """RXQ_RX_J as published (text columns decoded and stripped): 19,643 rows, 13 columns."""
    rx = sd.read_xpt('RXQ_RX_J.xpt')
    for c in rx.columns:
        if rx[c].dtype == object:
            rx[c] = _text(rx[c])
    return rx


def build(path=None):
    """Create the database at path (default: a file in the system temporary directory),
    replacing any earlier copy, and return an open sqlite3 connection to it."""
    path = Path(path) if path else DEFAULT
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.execute('PRAGMA foreign_keys = ON')
    con.executescript(SCHEMA)

    con.executemany('INSERT INTO race VALUES (?, ?)', sorted(RACE.items()))

    demo = sd.read_xpt('DEMO_J.xpt')
    con.executemany('INSERT INTO person VALUES (?, ?, ?, ?, ?, ?, ?)', [
        (int(r.SEQN), 'male' if r.RIAGENDR == 1 else 'female', int(r.RIDAGEYR), int(r.RIDRETH3),
         int(r.RIDSTATR), _num(r.DMDEDUC2), _num(r.INDFMPIR))
        for r in demo.itertuples()])

    bmx = sd.read_xpt('BMX_J.xpt')
    con.executemany('INSERT INTO exam VALUES (?, ?, ?, ?, ?)', [
        (int(r.SEQN), _num(r.BMXWT), _num(r.BMXHT), _num(r.BMXBMI), _num(r.BMXWAIST))
        for r in bmx.itertuples()])

    bpx = sd.read_xpt('BPX_J.xpt')
    rows = []
    for r in bpx.itertuples():
        for k in (1, 2, 3, 4):
            s, d = _num(getattr(r, f'BPXSY{k}')), _num(getattr(r, f'BPXDI{k}'))
            if s is not None or d is not None:
                rows.append((int(r.SEQN), k, s, d))
    con.executemany('INSERT INTO bp_reading VALUES (?, ?, ?, ?)', rows)

    tc = sd.read_xpt('TCHOL_J.xpt')[['SEQN', 'LBXTC']]
    hdl = sd.read_xpt('HDL_J.xpt')[['SEQN', 'LBDHDD']]
    ghb = sd.read_xpt('GHB_J.xpt')[['SEQN', 'LBXGH']]
    lab = tc.merge(hdl, on='SEQN', how='outer', validate='one_to_one').merge(
        ghb, on='SEQN', how='outer', validate='one_to_one').sort_values('SEQN')
    con.executemany('INSERT INTO lab VALUES (?, ?, ?, ?)', [
        (int(r.SEQN), _num(r.LBXTC), _num(r.LBDHDD), _num(r.LBXGH)) for r in lab.itertuples()])

    smq = sd.read_xpt('SMQ_J.xpt')
    con.executemany('INSERT INTO smoking VALUES (?, ?, ?)', [
        (int(r.SEQN), _num(r.SMQ020), _num(r.SMQ040)) for r in smq.itertuples()])

    rx = rx_raw()
    huq = sd.read_xpt('HUQ_J.xpt')[['SEQN', 'HUQ010']]
    use = rx[['SEQN', 'RXDUSE']].drop_duplicates()
    assert use.SEQN.is_unique
    q = huq.merge(use, on='SEQN', how='outer', validate='one_to_one').sort_values('SEQN')
    con.executemany('INSERT INTO questionnaire VALUES (?, ?, ?)', [
        (int(r.SEQN), _num(r.HUQ010), _num(r.RXDUSE)) for r in q.itertuples()])

    used = rx[rx.RXDUSE == 1].reset_index(drop=True)
    drugs = used[used.RXDDRGID != ''][['RXDDRGID', 'RXDDRUG']].drop_duplicates()
    assert drugs.RXDDRGID.is_unique
    con.executemany('INSERT INTO drug VALUES (?, ?)', sorted(drugs.itertuples(index=False)))
    pres, reasons, conds = [], [], {}
    for i, r in enumerate(used.itertuples(), start=1):
        pres.append((i, int(r.SEQN), r.RXDDRGID or None, _num(r.RXDDAYS)))
        for k in (1, 2, 3):
            code, desc = getattr(r, f'RXDRSC{k}'), getattr(r, f'RXDRSD{k}')
            if code:
                reasons.append((i, k, code))
                assert conds.setdefault(code, desc or None) == (desc or None)
    con.executemany('INSERT INTO prescription VALUES (?, ?, ?, ?)', pres)
    con.executemany('INSERT INTO condition VALUES (?, ?)', sorted(conds.items()))
    con.executemany('INSERT INTO rx_reason VALUES (?, ?, ?)', reasons)
    con.commit()
    assert con.execute('PRAGMA foreign_key_check').fetchall() == []
    return con


def connect(path=None):
    """Build the database and return a connection with foreign keys enforced."""
    return build(path)


def rows(con, sql, params=()):
    return con.execute(sql, params).fetchall()


def show(con, sql, params=(), limit=None):
    """Print a query and its result, and return the rows."""
    cur = con.execute(sql, params)
    res = cur.fetchall()
    cols = [d[0] for d in cur.description] if cur.description else []
    print('\n' + sql.strip())
    print('  ' + ' | '.join(cols))
    for r in (res if limit is None else res[:limit]):
        print('  ' + ' | '.join('NULL' if v is None else (f'{v:.6g}' if isinstance(v, float) else str(v)) for v in r))
    if limit is not None and len(res) > limit:
        print(f'  ... ({len(res)} rows)')
    return res


if __name__ == '__main__':
    c = build()
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY rowid"):
        print(t, c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0])
    print(sqlite3.sqlite_version)
